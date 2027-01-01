#!/usr/bin/env python3
"""
Map a whole-course slide PDF onto the curriculum, drop duplicate and partially-revealed
slides, and render what survives as per-lecture figures.

Why this works (measured on CCAR-F, 569 pages / 112 lectures, 2026-11-14)
-------------------------------------------------------------------------
The deck has a strict three-level font hierarchy, and that hierarchy IS the index:

    96 pt  x19   topic card    <-> the 19 "Intro:" lectures
    72 pt  x81   lecture card  <-> the 81 regular lectures
    57 pt  x469  content slide

19<->19 and 81<->81. Walking the 100 cards against the 100 slide-bearing lectures in
order, the font class matches the lecture class 100 times out of 100. So page spans fall
out with no fuzzy title matching at all -- `map` ASSERTS that and refuses to continue on
any mismatch, because every downstream figure depends on the alignment being exact.

Labs and Articles have no slides (no page title anywhere mentions "Lab"), so they are
excluded from the walk rather than being assigned pages they do not own.

Dropping redundant slides
-------------------------
Each page gets an element signature: every text span as (x, y, text) plus every image
block as (x, y, w, h). A progressive build keeps earlier elements at IDENTICAL positions
and adds new ones, so:

    drop page i  <=>  elems(i) is a subset of elems(i+1)

collapses a build chain to its fullest, final member and removes adjacent duplicates in
the same stroke. Exact repeats elsewhere in the same lecture are dropped too, keeping the
first. Pages with no text at all (pure vector art) fall back to a perceptual-hash
comparison, since they have no spans to compare.

Usage:
    python scripts/udemy_pdf_slides.py map    <pdf> <catalog.json> [--out pdf_map.json]
    python scripts/udemy_pdf_slides.py render <pdf> <pdf_map.json> <module_dir> --doc 01
"""
from __future__ import annotations

import argparse
import io
import json
import unicodedata
import sys
from pathlib import Path

import re

import fitz
from PIL import Image

TOPIC_PT = 96.0
LECTURE_PT = 72.0
SLIDE_W = 1280           # house rule: downscale before base64
PHASH_DUP = 6            # conservative -- only near-identical renders

# The deck brands its topic cards with two training-site domains. They are the only
# body text on those cards, so without this they become the whole caption. Frequency
# alone does not catch them: 19 topic cards out of 569 pages is under any sane floor.
_URLISH = re.compile(r"^(https?://|www\.)|^[\w.-]+\.(com|org|net|io|ai|dev|edu)$", re.I)


# ---------------------------------------------------------------------------
# Page analysis
# ---------------------------------------------------------------------------

def page_signature(page: fitz.Page) -> tuple[float, str, frozenset, int]:
    """(max font size, title text, element signature, span count)."""
    spans: list[tuple[float, str]] = []
    elems: set[tuple] = set()
    d = page.get_text("dict")
    for b in d["blocks"]:
        if b.get("type") == 1:                      # image block
            x0, y0, x1, y1 = b["bbox"]
            elems.add(("img", round(x0), round(y0), round(x1 - x0), round(y1 - y0)))
            continue
        for ln in b.get("lines", []):
            for s in ln.get("spans", []):
                t = s["text"].strip()
                if not t:
                    continue
                spans.append((round(s["size"], 1), t))
                elems.add((round(s["bbox"][0]), round(s["bbox"][1]), t))
    if not spans:
        return 0.0, "", frozenset(elems), 0
    mx = max(s[0] for s in spans)
    title = " ".join(t for sz, t in spans if sz == mx)
    return mx, title, frozenset(elems), len(spans)


def boilerplate_strings(doc: fitz.Document, frac: float = 0.2) -> set[str]:
    """Text that appears on a large share of pages is chrome, not content.

    The deck footers every slide with the two training brands, which would otherwise
    become the entire caption of any slide that has no other body text.
    """
    from collections import Counter
    c: Counter = Counter()
    for i in range(doc.page_count):
        seen = set()
        for b in doc[i].get_text("dict")["blocks"]:
            if b.get("type") == 1:
                continue
            for ln in b.get("lines", []):
                for sp in ln.get("spans", []):
                    t = sp["text"].strip().lower()
                    if t:
                        seen.add(t)
        c.update(seen)
    floor = max(3, int(doc.page_count * frac))
    return {t for t, n in c.items() if n >= floor}


def slide_caption(page: fitz.Page, limit: int = 180,
                  boiler: set[str] | None = None) -> str:
    """A concrete caption: the slide's title, then what is actually laid out on it.

    House style forbids "Screenshot at 12:00" -- a caption has to say what is on screen.
    The slide's own body text does that better than the title alone.

    Built from LINES, not spans. A span break is a styling break, not a semantic one, so
    a bullet with two bold runs in it is three spans; joining spans gave captions like
    "The; Agent SDK; runs Claude Code's loop and tools in a process your application;
    starts." Grouping by line first and only then joining puts the sentence back
    together.
    """
    lines: list[tuple[float, float, float, str]] = []     # (max size, y, x, text)
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") == 1:
            continue
        for ln in b.get("lines", []):
            spans = [sp for sp in ln.get("spans", []) if sp["text"].strip()]
            if not spans:
                continue
            # Google Slides exports fi/fl as ligature codepoints; NFKC folds them
            # back so a caption does not read "Deﬁnition".
            text = unicodedata.normalize("NFKC", "".join(sp["text"] for sp in spans))
            text = re.sub(r"\s+", " ", text).strip(" •·-	")
            if text:
                lines.append((max(round(sp["size"], 1) for sp in spans),
                              ln["bbox"][1], ln["bbox"][0], text))
    if not lines:
        return ""
    mx = max(l[0] for l in lines)
    title_lines = [l for l in sorted(lines, key=lambda l: (round(l[1]), l[2])) if l[0] == mx]
    title = " ".join(t for _, _, _, t in title_lines).strip()

    seen: set[str] = set()
    body: list[str] = []
    for _, _, _, t in sorted((l for l in lines if l[0] < mx), key=lambda l: (round(l[1]), l[2])):
        k = t.lower()
        if k in seen or len(t) < 3 or (boiler and k in boiler) or _URLISH.match(t):
            continue
        seen.add(k)
        body.append(t)

    cap = title
    if body:
        tail = " ".join(body)
        tail = re.sub(r"\s+([,.;:])", r"", tail)
        room = max(0, limit - len(cap) - 3)
        if room > 20:
            if len(tail) > room:
                tail = tail[:room].rsplit(" ", 1)[0] + "…"
            cap = f"{cap} — {tail}"
    return cap


def thumb_hash(page: fitz.Page):
    import imagehash
    pm = page.get_pixmap(matrix=fitz.Matrix(0.12, 0.12))
    return imagehash.phash(Image.open(io.BytesIO(pm.tobytes("png"))), hash_size=16)


# ---------------------------------------------------------------------------
# map
# ---------------------------------------------------------------------------

def do_map(pdf_path: Path, catalog_path: Path, out_path: Path) -> int:
    cat = json.loads(catalog_path.read_text(encoding="utf-8"))
    lectures = cat["lectures"]
    slide_lectures = [l for l in lectures if l["kind"] in ("intro", "regular")]

    doc = fitz.open(pdf_path)
    pages = []
    for i in range(doc.page_count):
        mx, title, elems, n = page_signature(doc[i])
        pages.append({"p": i + 1, "max_pt": mx, "title": title, "nspans": n,
                      "_elems": elems})

    cards = [p for p in pages if p["max_pt"] in (TOPIC_PT, LECTURE_PT)]

    # --- the invariant -----------------------------------------------------
    if len(cards) != len(slide_lectures):
        print(f"FATAL: {len(cards)} title cards vs {len(slide_lectures)} slide-bearing "
              f"lectures. The deck and the curriculum disagree; refusing to guess.",
              file=sys.stderr)
        return 2
    mismatches = []
    for i, (lec, card) in enumerate(zip(slide_lectures, cards)):
        want = TOPIC_PT if lec["kind"] == "intro" else LECTURE_PT
        if card["max_pt"] != want:
            mismatches.append((i, lec, card))
    if mismatches:
        print(f"FATAL: {len(mismatches)} card/lecture class mismatches:", file=sys.stderr)
        for i, lec, card in mismatches[:10]:
            print(f"  #{i}: seg{lec['seg']} {lec['kind']} {lec['title'][:46]!r} "
                  f"vs p{card['p']} {card['max_pt']}pt {card['title'][:40]!r}", file=sys.stderr)
        return 2
    print(f"card/lecture alignment: {len(cards)}/{len(slide_lectures)} exact, 0 mismatches")

    # --- page spans --------------------------------------------------------
    spans: dict[int, list[int]] = {}
    for i, (lec, card) in enumerate(zip(slide_lectures, cards)):
        end = cards[i + 1]["p"] - 1 if i + 1 < len(cards) else len(pages)
        spans[lec["seg"]] = list(range(card["p"], end + 1))

    # --- drop duplicates and partial reveals -------------------------------
    by_p = {p["p"]: p for p in pages}
    hashes: dict[int, object] = {}
    kept_total = dropped_sub = dropped_dup = dropped_vis = 0
    decisions: dict[str, list] = {}

    for seg, plist in spans.items():
        drop: dict[int, str] = {}
        # build chains / adjacent duplicates: elems(i) subset-or-equal elems(i+1)
        for a, b in zip(plist, plist[1:]):
            ea, eb = by_p[a]["_elems"], by_p[b]["_elems"]
            if ea and ea <= eb:
                drop[a] = "partial reveal of p%d" % b if ea < eb else "duplicate of p%d" % b
            elif not ea:
                # no text to compare -- fall back to the rendered image
                for q in (a, b):
                    if q not in hashes:
                        hashes[q] = thumb_hash(doc[q - 1])
                if int(hashes[a] - hashes[b]) <= PHASH_DUP:
                    drop[a] = "visually identical to p%d" % b
        # exact repeats elsewhere in the same lecture -- keep the first
        seen: dict[frozenset, int] = {}
        for p in plist:
            e = by_p[p]["_elems"]
            if not e:
                continue
            if e in seen and p not in drop:
                drop[p] = "repeat of p%d" % seen[e]
            seen.setdefault(e, p)

        kept = [p for p in plist if p not in drop]
        kept_total += len(kept)
        for r in drop.values():
            if r.startswith("partial"):
                dropped_sub += 1
            elif r.startswith("visually"):
                dropped_vis += 1
            else:
                dropped_dup += 1
        decisions[str(seg)] = {
            "pages": plist,
            "kept": kept,
            "dropped": {str(k): v for k, v in sorted(drop.items())},
            "titles": {str(p): by_p[p]["title"] for p in kept},
            "nspans": {str(p): by_p[p]["nspans"] for p in kept},
        }

    total = sum(len(v) for v in spans.values())
    print(f"pages {total} -> kept {kept_total}  "
          f"(dropped {dropped_sub} partial reveals, {dropped_dup} duplicates, "
          f"{dropped_vis} visually identical)")

    out = {
        "pdf": str(pdf_path),
        "pdf_pages": doc.page_count,
        "course_slug": cat["course_slug"],
        "cards": len(cards),
        "slide_lectures": len(slide_lectures),
        "kept_total": kept_total,
        "by_segment": decisions,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"map -> {out_path}")
    return 0


# ---------------------------------------------------------------------------
# render
# ---------------------------------------------------------------------------

def render_pages(doc: fitz.Document, page_nums: list[int], out_dir: Path,
                 lecture_id: int, width: int = SLIDE_W,
                 boiler: set[str] | None = None,
                 fmt: str = "png", quality: int = 75) -> list[dict]:
    """Render each page at `width` px.

    `png` quantises to 256 colours, which is lossless on flat vector art and is the
    default for the decks this was written against.

    `webp` is for a deck whose pages are themselves PHOTOGRAPHS OF SLIDES -- the CCAR-P
    decks are 1,300 full-bleed 1920x1080 JPEGs, where a palette cannot help because
    every page carries soft shadows and a spot illustration. Measured on one 21-page
    lecture: PNG-256 at 1280 px is 80 KB a page and would make the largest document
    15.5 MB; WebP at 1440 px / q75 is 22 KB a page and 4.3 MB, at HIGHER resolution
    than the PNG. JPEG at the same size rings visibly on the slides' hairline rules.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    # A re-run that changes --fmt would otherwise leave the previous run's renders
    # beside the new ones, and verify() counts embedded images against the manifest.
    for stale in out_dir.glob(f"pf_{lecture_id}_*"):
        stale.unlink()
    figs = []
    for n, p in enumerate(page_nums, 1):
        page = doc[p - 1]
        zoom = width / page.rect.width
        pm = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
        im = Image.open(io.BytesIO(pm.tobytes("png"))).convert("RGB")
        ref = f"pf_{lecture_id}_{n:02d}"
        if fmt == "webp":
            fp = out_dir / f"{ref}.webp"
            im.save(fp, "WEBP", quality=quality, method=6)
        else:
            fp = out_dir / f"{ref}.png"
            im.quantize(colors=256, method=Image.MEDIANCUT).save(fp, optimize=True)
        figs.append({"ref": ref, "file": fp.name, "rel_path": f"page_figs/{fp.name}",
                     "pdf_page": p, "width": im.size[0], "height": im.size[1],
                     "bytes": fp.stat().st_size,
                     "caption": slide_caption(page, boiler=boiler)})
    return figs


def do_manifest(module_dir: Path) -> int:
    """Collect every lesson's slide figures into module_figs_filtered/ + the manifest
    that skilljar_build_doc.py reads.

    Slides carry no timestamp -- nothing in the PDF says when a slide was on screen, and
    the video that would say so is DRM-locked. They are therefore spread evenly across
    their lecture, which is how skilljar_frames.py already places untimed page figures.
    The document header must say so.
    """
    tl = json.loads((module_dir / "module_timeline.json").read_text(encoding="utf-8"))
    offsets = {e["ordinal"]: (e["offset_s"], e["duration_s"]) for e in tl["timeline"]}

    # A recap deck is not the lecture deck: it carries one summary card per teaching
    # lecture, not every slide shown. The attribution has to say which, because the
    # document header and the figure lines both read off it.
    pm_p = module_dir.parent / "pdf_map.json"
    deck_kind = (json.loads(pm_p.read_text(encoding="utf-8")).get("deck_kind", "")
                 if pm_p.exists() else "")
    attribution = "course recap slides" if deck_kind == "recap" else "course slides"

    out_dir = module_dir / "module_figs_filtered"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("fig_*"):
        old.unlink()

    items = []
    for d in sorted(module_dir.glob("L[0-9][0-9]_*")):
        lj = d / "lesson.json"
        if not lj.exists():
            continue
        rec = json.loads(lj.read_text(encoding="utf-8"))
        figs = rec.get("page_figs") or []
        if not figs:
            continue
        offset, dur = offsets.get(rec["ordinal"], (0.0, 0.0))
        for i, f in enumerate(figs, 1):
            items.append({
                "module_t": round(offset + dur * i / (len(figs) + 1), 2),
                "ordinal": rec["ordinal"], "lesson_title": rec["title"],
                "ref": f["ref"], "src": d / f["rel_path"],
                "caption": f.get("caption") or f.get("title") or "",
                "pdf_page": f.get("pdf_page"), "width": f.get("width"),
            })

    items.sort(key=lambda x: (x["module_t"], x["ref"]))
    manifest = []
    for n, it in enumerate(items, 1):
        name = f"fig_{n:03d}_{it['ref']}{Path(it['src']).suffix}"
        (out_dir / name).write_bytes(Path(it["src"]).read_bytes())
        manifest.append({
            "figure_num": n, "filename": name, "ref": it["ref"], "source": "page",
            "lesson_ordinal": it["ordinal"], "lesson_title": it["lesson_title"],
            "module_t": it["module_t"], "timestamp": None,
            "attribution": attribution, "caption": it["caption"],
            "pdf_page": it["pdf_page"], "width": it["width"],
            "bytes": (out_dir / name).stat().st_size,
            "original": str(Path(it["src"]).relative_to(module_dir)),
        })
    (module_dir / "module_frames_manifest.json").write_text(
        json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    mb = sum(m["bytes"] for m in manifest) / 1e6
    print(f"{len(manifest)} figures, {mb:.2f} MB -> {out_dir}")
    print(f"manifest -> {module_dir / 'module_frames_manifest.json'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("manifest")
    f.add_argument("module_dir")

    m = sub.add_parser("map")
    m.add_argument("pdf")
    m.add_argument("catalog")
    m.add_argument("--out", default=None)

    r = sub.add_parser("render")
    r.add_argument("pdf", help="the deck; ignored for a map whose segments name "
                               "their own PDF (a per-section deck set)")
    r.add_argument("pdf_map")
    r.add_argument("module_dir")
    r.add_argument("--width", type=int, default=SLIDE_W)
    r.add_argument("--fmt", choices=["png", "webp"], default="png")
    r.add_argument("--quality", type=int, default=75, help="webp quality")

    a = ap.parse_args()

    if a.cmd == "map":
        cat = Path(a.catalog)
        out = Path(a.out) if a.out else cat.parent / "pdf_map.json"
        return do_map(Path(a.pdf), cat, out)

    if a.cmd == "manifest":
        return do_manifest(Path(a.module_dir))

    # render: walk the module dir's lesson dirs and give each its slides
    mod = Path(a.module_dir)
    pm = json.loads(Path(a.pdf_map).read_text(encoding="utf-8"))
    # A per-section deck set has no single PDF: each segment entry names the deck its
    # pages live in, and one document can draw on two of them (the Dec 7 update deck
    # holds the slides for ten lectures that sit in seven other sections).
    _docs: dict[str, fitz.Document] = {}
    _boiler: dict[str, set] = {}

    def deck_for(ent) -> tuple[fitz.Document, set]:
        key = ent.get("pdf") or str(a.pdf)
        if key not in _docs:
            _docs[key] = fitz.open(key)
            _boiler[key] = boilerplate_strings(_docs[key])
        return _docs[key], _boiler[key]

    total = 0
    for d in sorted(mod.glob("L[0-9][0-9]_*")):
        lj = d / "lesson.json"
        if not lj.exists():
            continue
        rec = json.loads(lj.read_text(encoding="utf-8"))
        ent = pm["by_segment"].get(str(rec.get("seg")))
        if not ent:
            print(f"  - L{rec['ordinal']:02d} {rec['title'][:44]}: no slides "
                  f"(kind={rec.get('kind')})")
            continue
        doc, boiler = deck_for(ent)
        figs = render_pages(doc, ent["kept"], d / "page_figs", rec["id"], a.width,
                            boiler, a.fmt, a.quality)
        for f in figs:
            f["title"] = ent["titles"].get(str(f["pdf_page"]), "")
        rec["page_figs"] = figs
        lj.write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
        total += len(figs)
        kb = sum(f["bytes"] for f in figs) // 1024
        print(f"  + L{rec['ordinal']:02d} {rec['title'][:44]:<46} {len(figs):>2} slides  {kb:>5} KB")
    print(f"{total} slide figures rendered into {mod}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
