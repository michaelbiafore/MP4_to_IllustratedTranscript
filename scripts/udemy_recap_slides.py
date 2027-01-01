#!/usr/bin/env python3
"""
Map a *recap* slide deck onto the curriculum.

`udemy_pdf_slides.py map` handles the other deck shape this repo has met: a whole-course
deck with one title card per lecture, indexed by a strict font hierarchy (96/72/57 pt).
The CCAR-F Training course (slug `ccar-f-claude-certified-architect-foundations`, id
7334569) ships something different -- a 71-page Google Slides deck of *recap cards*:

    33 pt  x11   section card   "Section 2: What You Are Running, ..."
    24 pt  x57   recap card     one per CONCEPT lecture, titled with the lecture title
     0 pt  x3    image-only     p1 the course roadmap; p2/p3 deck housekeeping

There is no card-per-lecture font hierarchy to walk, but there is an equally strict
invariant, measured 2026-11-27: within every section, the recap cards correspond
one-to-one and *in order* with that section's concept lectures -- the lectures that are
neither the section `Intro`, nor a `[Section Recap]`, nor a `[Hands-On Demo]`:

    S02 5<->5   S03 7<->7   S04 5<->5   S05 6<->6   S06 4<->4   S07 6<->6
    S08 4<->4   S09 4<->4   S10 5<->5   S11 5<->5   S12 6<->6        = 57<->57

So the mapping needs no fuzzy search: walk both sequences in order. Titles are then
*verified* rather than searched -- they agree closely (the deck normalises punctuation
and shortens one title, "What The Message Batches API Trades Away" ->
"What The Batch API Trades Away"), so a similarity floor catches a misalignment without
being fooled by that drift. Both the per-section count and the floor are asserted, and
the command refuses to continue on any failure, exactly as `pdf_slides map` does --
every figure in every document depends on the alignment being exact.

Output is the same `pdf_map.json` shape `udemy_pdf_slides.py render` already reads, so
the rest of the chain runs unmodified.

Usage:
    python scripts/udemy_recap_slides.py <recap.pdf> <catalog.json> [--out pdf_map.json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import fitz

sys.path.insert(0, str(Path(__file__).resolve().parent))

from udemy_pdf_slides import page_signature, slide_caption  # noqa: E402

SECTION_PT = 33.0
RECAP_PT = 24.0
TITLE_FLOOR = 0.55        # below this, the walk has drifted -- fail loudly

_SECTION_RE = re.compile(r"^\s*Section\s+(\d+)\s*:", re.I)

# Lectures that carry no recap card. The deck recaps the teaching lectures only: the
# section Intro, the hands-on demos and the section's own recap video are all skipped.
_NOT_CONCEPT = re.compile(r"^\s*(intro\b|\[section recap\]|\[hands[- ]on demo\]|"
                          r"\[roadmap to success\]|\[fast learning\])", re.I)

# p2/p3 of this deck explain how to download the deck itself. They are about the
# artefact, not the course, so they are never figures. Matched on text, not page
# number, so a re-export that adds a page does not silently admit them.
_HOUSEKEEPING = re.compile(r"do not request edit access|file,\s*download,\s*pick a format",
                           re.I)


def norm(s: str) -> str:
    """Fold ligatures, punctuation and case so two spellings of a title compare."""
    s = unicodedata.normalize("NFKD", s or "")
    s = s.replace("’", "'").replace("‘", "'")
    s = re.sub(r"[^a-z0-9 ]+", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def similar(a: str, b: str) -> float:
    return SequenceMatcher(None, norm(a), norm(b)).ratio()


def is_concept(lec: dict) -> bool:
    return lec["kind"] == "regular" and not _NOT_CONCEPT.match(lec["title"])


def do_map(pdf_path: Path, catalog_path: Path, out_path: Path) -> int:
    cat = json.loads(catalog_path.read_text(encoding="utf-8"))
    lectures = cat["lectures"]
    sections = cat["sections"]

    doc = fitz.open(pdf_path)
    pages = []
    for i in range(doc.page_count):
        mx, title, elems, n = page_signature(doc[i])
        text = doc[i].get_text("text")
        pages.append({"p": i + 1, "max_pt": mx, "title": title, "nspans": n,
                      "_elems": elems, "_text": text})

    # --- classify ----------------------------------------------------------
    housekeeping = {p["p"] for p in pages if _HOUSEKEEPING.search(p["_text"] or "")}
    # p1 is image-only, so its text is empty: identify the housekeeping *images* by
    # being image-only pages that are not the first one.
    imageonly = [p["p"] for p in pages if p["nspans"] == 0]
    roadmap_p = imageonly[0] if imageonly else None
    housekeeping |= {p for p in imageonly[1:]}

    section_cards = [p for p in pages
                     if p["max_pt"] == SECTION_PT and _SECTION_RE.match(p["title"])]
    recaps = [p for p in pages
              if p["max_pt"] == RECAP_PT and p["p"] not in housekeeping]

    print(f"{doc.page_count} pages: {len(section_cards)} section cards, "
          f"{len(recaps)} recap cards, {len(housekeeping)} housekeeping"
          f"{f', p{roadmap_p} roadmap' if roadmap_p else ''}")

    # --- group recap cards under their section card ------------------------
    starts = [c["p"] for c in section_cards]
    groups: dict[int, list[dict]] = {}
    for card in section_cards:
        n = int(_SECTION_RE.match(card["title"]).group(1))
        nxt = next((s for s in starts if s > card["p"]), doc.page_count + 1)
        groups[n] = [r for r in recaps if card["p"] < r["p"] < nxt]

    # --- the invariant: per section, recap cards <-> concept lectures -------
    by_section = {s["index"]: s for s in sections}
    assign: dict[int, list[int]] = {}        # seg -> [page, ...]
    failures: list[str] = []
    walked = 0

    for n, cards in sorted(groups.items()):
        sec = by_section.get(n)
        if sec is None:
            failures.append(f"deck has a card for Section {n}; the curriculum has none")
            continue
        segs = [l for l in lectures
                if sec["first_seg"] <= l["seg"] <= sec["last_seg"]]
        concepts = [l for l in segs if is_concept(l)]
        if len(cards) != len(concepts):
            failures.append(
                f"Section {n}: {len(cards)} recap cards vs {len(concepts)} concept "
                f"lectures ({', '.join(l['title'][:28] for l in concepts)})")
            continue
        # the section card itself opens the section -- give it to the first lecture
        card_p = next(c["p"] for c in section_cards
                      if int(_SECTION_RE.match(c["title"]).group(1)) == n)
        assign.setdefault(segs[0]["seg"], []).append(card_p)
        for lec, card in zip(concepts, cards):
            r = similar(lec["title"], card["title"])
            walked += 1
            if r < TITLE_FLOOR:
                failures.append(
                    f"Section {n} p{card['p']}: title similarity {r:.2f} < {TITLE_FLOOR} "
                    f"-- {lec['title'][:44]!r} vs {card['title'][:44]!r}")
            assign.setdefault(lec["seg"], []).append(card["p"])

    # the roadmap page belongs to the lecture that presents it
    if roadmap_p:
        rm = next((l for l in lectures
                   if "roadmap to success" in l["title"].lower()), None)
        if rm:
            assign.setdefault(rm["seg"], []).insert(0, roadmap_p)
        else:
            failures.append("roadmap page found but no [Roadmap To Success] lecture")

    if failures:
        print(f"FATAL: {len(failures)} alignment failures; refusing to guess.",
              file=sys.stderr)
        for f in failures:
            print("  - " + f, file=sys.stderr)
        return 2
    print(f"recap/lecture alignment: {walked}/{walked} in order, 0 mismatches "
          f"(min title similarity {min((similar(l['title'], c['title']) for n, cs in groups.items() for l, c in zip([x for x in lectures if by_section[n]['first_seg'] <= x['seg'] <= by_section[n]['last_seg'] and is_concept(x)], cs)), default=1):.2f})")

    # --- duplicate pass ----------------------------------------------------
    # One page per lecture leaves nothing to collapse within a lecture, but a deck can
    # still repeat a card across sections. Drop a page whose element signature exactly
    # repeats an earlier kept page, and a page that is a strict subset of the next one
    # (a partial reveal), which is the same rule `pdf_slides map` applies.
    by_p = {p["p"]: p for p in pages}
    seen: dict[frozenset, int] = {}
    decisions: dict[str, dict] = {}
    kept_total = dropped = 0
    for seg in sorted(assign):
        plist = sorted(assign[seg])
        drop: dict[int, str] = {}
        for a, b in zip(plist, plist[1:]):
            ea, eb = by_p[a]["_elems"], by_p[b]["_elems"]
            if ea and ea < eb:
                drop[a] = f"partial reveal of p{b}"
        for p in plist:
            e = by_p[p]["_elems"]
            if not e or p in drop:
                continue
            if e in seen:
                drop[p] = f"repeat of p{seen[e]}"
            else:
                seen[e] = p
        kept = [p for p in plist if p not in drop]
        kept_total += len(kept)
        dropped += len(drop)
        decisions[str(seg)] = {
            "pages": plist,
            "kept": kept,
            "dropped": {str(k): v for k, v in sorted(drop.items())},
            "titles": {str(p): by_p[p]["title"] for p in kept},
            "nspans": {str(p): by_p[p]["nspans"] for p in kept},
        }
    print(f"pages {kept_total + dropped} -> kept {kept_total} (dropped {dropped})")

    out = {
        "pdf": str(pdf_path),
        "pdf_pages": doc.page_count,
        "course_slug": cat["course_slug"],
        "deck_kind": "recap",
        "cards": len(section_cards),
        "slide_lectures": len(assign),
        "kept_total": kept_total,
        "excluded_housekeeping": sorted(housekeeping),
        "by_segment": decisions,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"map -> {out_path}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("catalog")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    cat = Path(a.catalog)
    out = Path(a.out) if a.out else cat.parent / "pdf_map.json"
    return do_map(Path(a.pdf), cat, out)


if __name__ == "__main__":
    sys.exit(main())
