#!/usr/bin/env python3
"""
Map a course that ships ONE SLIDE PDF PER SECTION onto the curriculum.

A third deck shape, alongside `udemy_pdf_slides.py map` (one whole-course deck indexed
by its font hierarchy) and `udemy_recap_slides.py` (one summary card per lecture). It
writes the same `pdf_map.json` shape those two write, so `udemy_pdf_slides.py render`
and `manifest` run unchanged -- with one addition: each segment entry carries the `pdf`
it came from, because here there is no single deck to pass on the command line.

Why this shape needs its own mapper (measured on CCAR-P, id 7365947, 2026-12-06)
--------------------------------------------------------------------------------
`CCAR-P Slides - All Sections.zip` holds 13 PDFs, one per section, 1,300 pages, every
page a full-bleed 1920x1080 JPEG. Two facts drive everything here:

1. **A title card is a page that HAS a text layer.** The content slides are images with
   no text at all -- 1,218 of the 1,300 pages return zero text spans. The 82 that return
   text are exactly the per-lecture title cards. So the card test is not a font
   threshold (there is no hierarchy to read), it is simply `has text`. Asserted below.

2. **Not every lecture has a card.** The 18 `Practice:` lectures are screen recordings
   with no slides, and so is the 2-minute `Exam Day`. So `udemy_pdf_slides.do_map`'s
   zip-in-order walk cannot be used -- it requires card count == lecture count. Cards
   are matched to lectures by title similarity instead, constrained to be monotonic,
   and the unmatched lectures are reported rather than being handed pages they do not
   own.

**The Dec 7 deck.** Ten lectures spread across seven sections carry their slides in a
separate `Section 11 - Exam Update` deck, each card suffixed `(from Dec 7)`, and those
sections' own decks skip them. So cards are matched course-wide, not section-wide, and
`--cross-deck` names the decks allowed to donate to other sections. Without that the
seven host sections each fail their own one-to-one check for a reason that is not an
error.

Captions
--------
`udemy_pdf_slides.slide_caption` reads the PDF text layer, which these content pages do
not have. Captions are OCR'd instead (tesseract TSV, so line height recovers the
title/body split that `slide_caption` gets from font size). `--no-ocr` skips it when a
dry run only needs the page spans.

Usage:
    python scripts/udemy_section_slides.py <deck_dir> <catalog.json> [--out pdf_map.json]
        [--cross-deck 11] [--min-sim 0.60] [--no-ocr] [--jobs 8]
"""
from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path

import fitz
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from udemy_pdf_slides import thumb_hash, PHASH_DUP            # noqa: E402

TESS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
CARD_MAX_SPANS = 40      # a title card is a few lines; a stray page of prose is not
CAPTION_LIMIT = 180


# ---------------------------------------------------------------------------
# title normalisation / matching
# ---------------------------------------------------------------------------

_DEC7 = re.compile(r"\s*\(from Dec(?:ember)?\.?\s*7\)\s*$", re.I)


def norm_title(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = _DEC7.sub("", s)
    s = s.replace("\u2013", "-").replace("\u2014", "-").replace("\u2019", "'")
    s = re.sub(r"[^a-z0-9]+", " ", s.lower())
    return " ".join(s.split())


def similarity(a: str, b: str) -> float:
    na, nb = norm_title(a), norm_title(b)
    if not na or not nb:
        return 0.0
    r = SequenceMatcher(None, na, nb).ratio()
    # A card is sometimes an abbreviation of the lecture title ("Packaging Claude Code"
    # vs "Packaging Claude Code Workflows"). Prefix containment should not be punished
    # for the half the card dropped.
    if na.startswith(nb) or nb.startswith(na):
        r = max(r, 0.90)
    return r


# ---------------------------------------------------------------------------
# page analysis
# ---------------------------------------------------------------------------

def page_text_lines(page: fitz.Page) -> list[tuple[float, float, float, str]]:
    """(max span size, y, x, text) per line, skipping image blocks."""
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") == 1:
            continue
        for ln in b.get("lines", []):
            spans = [sp for sp in ln.get("spans", []) if sp["text"].strip()]
            if not spans:
                continue
            text = unicodedata.normalize("NFKC", "".join(sp["text"] for sp in spans))
            text = re.sub(r"\s+", " ", text).strip(" \u2022\u00b7-\t")
            if text:
                out.append((max(round(sp["size"], 1) for sp in spans),
                            ln["bbox"][1], ln["bbox"][0], text))
    return out


def card_title(lines: list[tuple[float, float, float, str]]) -> str:
    """The largest-font text on a card, reading order."""
    if not lines:
        return ""
    mx = max(l[0] for l in lines)
    top = [l for l in sorted(lines, key=lambda l: (round(l[1]), l[2])) if l[0] == mx]
    return " ".join(t for _, _, _, t in top).strip()


# ---------------------------------------------------------------------------
# OCR captions
# ---------------------------------------------------------------------------

def page_png(page: fitz.Page, zoom: float = 1.6) -> tuple[bytes, int]:
    """Greyscale PNG of one page, plus its pixel height.

    Split out from the OCR call because `fitz.Document` is not thread-safe: pages are
    rasterised on one thread and only the tesseract subprocesses are fanned out.
    """
    pm = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
    buf = io.BytesIO()
    Image.open(io.BytesIO(pm.tobytes("png"))).convert("L").save(buf, format="PNG")
    return buf.getvalue(), pm.height


def ocr_lines(png: bytes, ph: int) -> list[tuple[float, float, float, str]]:
    """OCR one rendered page into (height, y-fraction, x, text) lines via tesseract.

    Line height stands in for font size: these pages have no text layer, so the
    title/body split `slide_caption` makes from span size is made from glyph height
    here. TSV keeps the geometry that `image_to_string` throws away.
    """
    r = subprocess.run([TESS, "stdin", "stdout", "--psm", "6", "tsv"],
                       input=png, capture_output=True)
    if r.returncode != 0:
        return []
    rows = r.stdout.decode("utf-8", "replace").splitlines()
    if not rows:
        return []
    hdr = rows[0].split("\t")
    try:
        iw = {k: hdr.index(k) for k in
              ("block_num", "par_num", "line_num", "top", "left", "height", "conf", "text")}
    except ValueError:
        return []
    groups: dict[tuple, list] = {}
    for row in rows[1:]:
        f = row.split("\t")
        if len(f) <= iw["text"]:
            continue
        txt = f[iw["text"]].strip()
        try:
            conf = float(f[iw["conf"]])
        except ValueError:
            continue
        if not txt or conf < 55:
            continue
        key = (f[iw["block_num"]], f[iw["par_num"]], f[iw["line_num"]])
        groups.setdefault(key, []).append(
            (int(f[iw["top"]]), int(f[iw["left"]]), int(f[iw["height"]]), txt))
    ph = float(ph) or 1.0
    lines = []
    for parts in groups.values():
        parts.sort(key=lambda p: p[1])
        h = max(p[2] for p in parts)
        # y is a FRACTION of page height, so the caption pass can insist that a
        # title be near the top of the slide rather than merely tall.
        lines.append((float(h), min(p[0] for p in parts) / ph,
                      float(parts[0][1]), " ".join(p[3] for p in parts)))
    return lines


_URLISH = re.compile(r"^(https?://|www\.)|^[\w.-]+\.(com|org|net|io|ai|dev|edu)$", re.I)


# OCR of an icon, a hairline rule or a chart glyph comes back as punctuation soup.
# A fragment has to be mostly letters and digits to be worth printing in a caption.
_JUNK = re.compile(r"[^A-Za-z0-9]")
# NB no underscore: `tool_use`, `lookup_order` and `start_return` are identifiers the
# slides name on purpose, and stripping it turned them into two words.
_RULEMARKS = re.compile(r"[|~^`\\]+")
TITLE_BAND = 0.42          # a slide title lives in the top 42% of the page


def clean_line(t: str) -> str:
    """Strip what OCR invents: replacement chars, box glyphs, stray rule marks."""
    t = t.replace("\ufffd", " ")
    t = "".join(ch for ch in t if ch.isprintable())
    t = _RULEMARKS.sub(" ", t)
    t = re.sub(r"\s+", " ", t).strip(" .,;:-\u2022\u00b7")
    if len(t) < 3:
        return ""
    letters = len(_JUNK.sub("", t))
    if letters < 3 or letters / len(t) < 0.55:
        return ""
    # Icons and chart marks OCR as runs of lone characters -- "e e e", "y oN",
    # "s&s )", "2 3 4 6 7". A fragment earns its place in a caption only if it has a
    # real word in it, and the lone characters around that word are noise too.
    words = t.split()
    if not any(len(w.strip(".,;:()[]")) >= 3 for w in words):
        return ""
    while words and len(words[0].strip(".,;:()[]")) < 2:
        words.pop(0)
    while words and len(words[-1].strip(".,;:()[]")) < 2:
        words.pop()
    return " ".join(words)


def caption_from_lines(lines, limit: int = CAPTION_LIMIT,
                       boiler: set[str] | None = None) -> str:
    """Same shape as udemy_pdf_slides.slide_caption: title, then what is laid out.

    Two differences, both forced by reading pixels instead of a text layer:

    * **The title must be near the top.** OCR height is not font size -- an arrow
      label next to a tall glyph measures as tall as the headline, and taking the
      global maximum opened one caption with "| result". The title is the tallest
      line in the top `TITLE_BAND` of the page instead.
    * **The deck's running nav is dropped.** Every content page carries the same
      eyebrow ("PATTERNS - STEPS KNOWN - AUTONOMY COST - WORKFLOW SHAPES");
      unfiltered it became the opening of every caption in the section. `boiler` is
      the deck's repeated-line set, built the way `boilerplate_strings` builds one
      from a text layer.
    """
    cleaned = []
    for h, y, x, t in lines:
        t = clean_line(t)
        if t:
            cleaned.append((h, y, x, t))
    if not cleaned:
        return ""
    boiler = boiler or set()
    top = [l for l in cleaned if l[1] <= TITLE_BAND]
    mx = max((l[0] for l in top), default=0.0)
    title_lines = [l for l in sorted(top, key=lambda l: (round(l[1], 3), l[2]))
                   if l[0] >= mx * 0.88 and l[3].lower() not in boiler]
    title = " ".join(t for _, _, _, t in title_lines).strip()
    used = {id(l) for l in title_lines}

    # The deck's eyebrow ("PATTERNS - STEPS KNOWN - AUTONOMY COST") sits above the
    # headline in smaller caps, and its highlighted word changes colour page to page,
    # so OCR groups it differently each time and a frequency test never catches it.
    # Geometry does: anything ABOVE the title and SMALLER than it is furniture.
    if title_lines:
        ty = min(l[1] for l in title_lines)
        th = max(l[0] for l in title_lines)
        for l in cleaned:
            if l[1] < ty and l[0] < th:
                used.add(id(l))

    seen, body = set(), []
    for l in sorted((l for l in cleaned if id(l) not in used),
                    key=lambda l: (round(l[1], 3), l[2])):
        k = l[3].lower()
        if k in seen or k in boiler or _URLISH.match(l[3]):
            continue
        seen.add(k)
        body.append(l[3])
    cap = title
    if body:
        tail = "; ".join(body)
        room = max(0, limit - len(cap) - 3)
        if room > 20:
            if len(tail) > room:
                tail = tail[:room].rsplit(" ", 1)[0] + "\u2026"
            cap = f"{cap} \u2014 {tail}" if cap else tail
    return cap


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def deck_section_no(name: str) -> int | None:
    m = re.match(r"\s*Section\s+(\d+)", name, re.I)
    return int(m.group(1)) if m else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("deck_dir", help="directory of per-section slide PDFs")
    ap.add_argument("catalog")
    ap.add_argument("--out", default=None)
    ap.add_argument("--cross-deck", default="",
                    help="comma-separated deck Section numbers whose cards may belong "
                         "to lectures in OTHER sections (e.g. the Dec 7 update deck)")
    ap.add_argument("--min-sim", type=float, default=0.60)
    ap.add_argument("--cross-min-sim", type=float, default=0.75,
                    help="floor for cross-deck cards, which are matched course-wide "
                         "and so have far more ways to land on the wrong lecture")
    ap.add_argument("--ignore-card", action="append", default=[], metavar="TEXT",
                    help="a card title that is deliberately NOT a video lecture "
                         "(repeatable, matched as a normalised prefix)")
    ap.add_argument("--no-ocr", action="store_true")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()

    deck_dir = Path(a.deck_dir)
    cat_path = Path(a.catalog)
    cat = json.loads(cat_path.read_text(encoding="utf-8"))
    out_path = Path(a.out) if a.out else cat_path.parent / "pdf_map.json"
    cross = {int(x) for x in a.cross_deck.split(",") if x.strip()}

    lectures = [l for l in cat["lectures"] if l["kind"] in ("intro", "regular")]
    by_seg = {l["seg"]: l for l in lectures}
    # section index -> its slide-bearing lectures, in order
    sec_of: dict[int, int] = {}
    for s in cat["sections"]:
        for seg in range(s["first_seg"] or 0, (s["last_seg"] or -1) + 1):
            sec_of[seg] = s["index"]

    decks = sorted(deck_dir.glob("*.pdf"))
    if not decks:
        print(f"FATAL: no PDFs in {deck_dir}", file=sys.stderr)
        return 2

    # --- 1. collect every title card in every deck --------------------------
    cards: list[dict] = []
    pages_of: dict[str, list] = {}
    for pdf in decks:
        secno = deck_section_no(pdf.name)
        doc = fitz.open(pdf)
        plist = []
        ncards = 0
        for i in range(doc.page_count):
            lines = page_text_lines(doc[i])
            plist.append({"p": i + 1, "ntext": len(lines)})
            if lines and len(lines) <= CARD_MAX_SPANS:
                cards.append({"pdf": pdf, "deck_sec": secno, "p": i + 1,
                              "title": card_title(lines)})
                ncards += 1
        pages_of[str(pdf)] = plist
        print(f"  {pdf.name[:62]:<64} {doc.page_count:>4} pp  {ncards:>2} cards")
        doc.close()

    print(f"\n{len(cards)} title cards across {len(decks)} decks; "
          f"{len(lectures)} slide-bearing lectures in the curriculum")

    # A deck can carry a card that is deliberately not a video lecture -- here the
    # Section 03 deck opens the labs with "How to Run the Labs", which Udemy publishes
    # as an Article, not a lecture. Named explicitly, so a re-export that adds a card
    # fails loudly instead of quietly donating its pages to the neighbouring lecture.
    ignore_norm = [norm_title(t) for t in a.ignore_card]
    ignored = [c for c in cards
               if any(norm_title(c["title"]).startswith(i) for i in ignore_norm)]
    for c in ignored:
        print(f"  ignored card: {Path(c['pdf']).name[:34]} p{c['p']:<4} "
              f"{c['title'][:52]!r}")
    unseen = [t for t, i in zip(a.ignore_card, ignore_norm)
              if not any(norm_title(c["title"]).startswith(i) for c in cards)]
    if unseen:
        print(f"FATAL: --ignore-card matched no card in any deck: {unseen}",
              file=sys.stderr)
        return 2
    cards = [c for c in cards if c not in ignored]

    # --- 2. match cards to lectures ----------------------------------------
    # Within a section deck a card may only take that section's lectures, and must take
    # them in order. A cross-deck's cards may take any lecture anywhere.
    assigned: dict[int, dict] = {}      # seg -> card
    unmatched_cards: list[dict] = []

    for pdf in decks:
        secno = deck_section_no(pdf.name)
        my = [c for c in cards if c["pdf"] == pdf]
        if secno in cross:
            pool = [l for l in lectures if l["seg"] not in assigned]
        else:
            # Deck "Section NN" is matched to the catalog section with the best title
            # agreement, not to index NN: the zip skips Section 13 and numbers the rest
            # straight through, so deck 14 is catalog section 13.
            best_sec, best = None, 0.0
            dname = re.sub(r"^\s*Section\s+\d+\s*-\s*", "", pdf.stem)
            dname = re.sub(r"\s*-\s*Slides$", "", dname)
            for s in cat["sections"]:
                r = similarity(dname, s["title"])
                if r > best:
                    best_sec, best = s["index"], r
            if best < 0.5:
                print(f"FATAL: deck {pdf.name!r} matches no catalog section "
                      f"(best {best:.2f})", file=sys.stderr)
                return 2
            pool = [l for l in lectures
                    if sec_of.get(l["seg"]) == best_sec and l["seg"] not in assigned]

        # A section deck presents its lectures in curriculum order, so the walk is
        # monotonic and that ordering is itself evidence. A cross-deck is NOT: the
        # Dec 7 deck groups its three "Smaller Additions" lectures at the end, so its
        # segments run 12, 21, 31, 59, 66, 85, 86, 24, 60, 77. Imposing a floor there
        # pushed two cards past every lecture they owned and handed a third to a
        # lecture in another section. Cross-deck cards are matched course-wide and
        # unordered, against a higher similarity floor instead.
        is_cross = secno in cross
        floor = -1
        for c in my:
            cands = [(similarity(c["title"], l["title"]), l) for l in pool
                     if (is_cross or l["seg"] > floor) and l["seg"] not in assigned]
            if not cands:
                unmatched_cards.append(c)
                continue
            r, lec = max(cands, key=lambda t: (t[0], -t[1]["seg"]))
            if r < (a.cross_min_sim if is_cross else a.min_sim):
                unmatched_cards.append(c)
                continue
            assigned[lec["seg"]] = c
            c["seg"] = lec["seg"]
            c["sim"] = r
            if not is_cross:
                floor = lec["seg"]

    if unmatched_cards:
        print(f"\nFATAL: {len(unmatched_cards)} title cards matched no lecture:",
              file=sys.stderr)
        for c in unmatched_cards[:20]:
            print(f"  {Path(c['pdf']).name[:40]} p{c['p']:<4} {c['title'][:60]!r}",
                  file=sys.stderr)
        print("  (a card that is genuinely not a lecture -- a 'How to run the labs' "
              "page -- belongs in the ignore list, not in a guess)", file=sys.stderr)
        return 2

    worst = min((c["sim"] for c in cards), default=1.0)
    print(f"card/lecture match: {len(assigned)}/{len(cards)} cards placed, "
          f"minimum similarity {worst:.2f}")
    for c in sorted(cards, key=lambda c: c["seg"]):
        flag = "  <- Dec 7 deck" if c["deck_sec"] in cross else ""
        print(f"    seg {c['seg']:>3}  sim {c['sim']:.2f}  p{c['p']:<4} "
              f"{by_seg[c['seg']]['title'][:58]:<60}{flag}")
    noslides = [l for l in lectures if l["seg"] not in assigned]
    print(f"{len(noslides)} lectures have no slides (expected: the screen-recorded "
          f"Practice lectures):")
    for l in noslides:
        print(f"    seg {l['seg']:>3}  {l['title'][:66]}")

    # --- 3. page spans, per deck -------------------------------------------
    spans: dict[int, dict] = {}
    for pdf in decks:
        my = sorted([c for c in cards if c["pdf"] == pdf and "seg" in c],
                    key=lambda c: c["p"])
        npages = len(pages_of[str(pdf)])
        for i, c in enumerate(my):
            end = my[i + 1]["p"] - 1 if i + 1 < len(my) else npages
            spans[c["seg"]] = {"pdf": pdf, "pages": list(range(c["p"], end + 1))}

    # --- 4. drop visual duplicates -----------------------------------------
    decisions: dict[str, dict] = {}
    kept_total = dropped = 0
    for pdf in decks:
        segs = [s for s, v in spans.items() if v["pdf"] == pdf]
        if not segs:
            continue
        doc = fitz.open(pdf)
        hashes: dict[int, object] = {}
        for seg in sorted(segs):
            plist = spans[seg]["pages"]
            drop: dict[int, str] = {}
            for x, y in zip(plist, plist[1:]):
                for q in (x, y):
                    if q not in hashes:
                        hashes[q] = thumb_hash(doc[q - 1])
                if int(hashes[x] - hashes[y]) <= PHASH_DUP:
                    drop[x] = f"visually identical to p{y}"
            kept = [p for p in plist if p not in drop]
            kept_total += len(kept)
            dropped += len(drop)
            decisions[str(seg)] = {
                "pdf": str(pdf), "pages": plist, "kept": kept,
                "dropped": {str(k): v for k, v in sorted(drop.items())},
                "titles": {}, "nspans": {str(p): 0 for p in kept},
            }
        doc.close()

    total = sum(len(v["pages"]) for v in spans.values())
    print(f"\npages {total} -> kept {kept_total} (dropped {dropped} visually identical)")

    # --- 5. OCR captions ----------------------------------------------------
    if not a.no_ocr:
        njobs = sum(len(decisions[str(s)]["kept"]) for s in spans)
        print(f"\nOCR captions for {njobs} pages ...")
        caps: dict[tuple[int, int], str] = {}
        done = 0
        for pdf in decks:
            segs = [s for s in sorted(spans) if spans[s]["pdf"] == pdf]
            if not segs:
                continue
            doc = fitz.open(pdf)
            # Rasterise on this thread (fitz is not thread-safe); fan out only the
            # tesseract subprocesses, which are the whole cost.
            jobs = [(seg, p) for seg in segs for p in decisions[str(seg)]["kept"]]
            pngs = [page_png(doc[p - 1]) for _, p in jobs]
            with ThreadPoolExecutor(max_workers=a.jobs) as ex:
                lines = list(ex.map(lambda t: ocr_lines(*t), pngs))
            doc.close()

            # The deck's running eyebrow repeats on nearly every page. Same test
            # udemy_pdf_slides.boilerplate_strings uses on a text layer: a line on
            # more than a fifth of the deck's pages is furniture, not content.
            freq: dict[str, int] = {}
            for ls in lines:
                for t in {clean_line(l[3]).lower() for l in ls}:
                    if t:
                        freq[t] = freq.get(t, 0) + 1
            boiler = {t for t, n in freq.items() if n > max(2, 0.2 * len(lines))}

            for (seg, p), ls in zip(jobs, lines):
                caps[(seg, p)] = caption_from_lines(ls, boiler=boiler)
            done += len(jobs)
            print(f"  {pdf.name[:58]:<60} {len(jobs):>4} pages, "
                  f"{len(boiler)} boilerplate lines  [{done}/{njobs}]")

        blank = 0
        for seg in spans:
            t = decisions[str(seg)]["titles"]
            for p in decisions[str(seg)]["kept"]:
                c = caps.get((seg, p), "")
                t[str(p)] = c
                if not c:
                    blank += 1
        print(f"captions: {njobs - blank} written, {blank} blank")

    out = {
        "deck_dir": str(deck_dir),
        "deck_kind": "per-section",
        "decks": [p.name for p in decks],
        "course_slug": cat["course_slug"],
        "cards": len(cards),
        "slide_lectures": len(lectures),
        "lectures_without_slides": [l["seg"] for l in noslides],
        "ignored_cards": [{"pdf": Path(c["pdf"]).name, "page": c["p"],
                           "title": c["title"]} for c in ignored],
        "kept_total": kept_total,
        "by_segment": decisions,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"map -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
