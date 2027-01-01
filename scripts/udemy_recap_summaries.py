#!/usr/bin/env python3
"""
Seed each document's `summaries.json` from a recap slide deck, and report what is left
to write by hand.

A course that ships a per-lecture recap deck has already written three to five
substantive bullets for every teaching lecture -- the decision and the reason for it,
in the instructor's own words. Those are exactly what the summary box under that
lecture's heading should say, so there is no reason to paraphrase them.

What this does NOT seed, and why:

* the section's own Intro and Recap lectures, the hands-on demos, and any Article --
  the deck has no card for them, so those boxes are a judgement call and stay
  `TODO(summary)` for a human;
* **Course Downloads** and **Resources** -- those are filled from `downloads/index.json`
  and `downloads/links.json`, because they are statements of fact about the tables
  underneath them, not judgements.

**Merge, never clobber.** Any bullet list already in `summaries.json` that is not the
`TODO(summary)` placeholder is kept exactly as it is, so this can be re-run after the
hand-written boxes exist (for instance when a rebuild changes an anchor) without
throwing that work away.

Anchors come from the BUILT HTML, never from the markdown headings: pandoc's slug is
the only thing `summary_boxes.py apply` will match.

Usage:
    python scripts/udemy_recap_summaries.py <catalog.json> <recap.pdf> [--docs all|01,03]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import fitz

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from summary_boxes import sections                       # noqa: E402
from udemy_editorial import structural_heading           # noqa: E402

TODO = "TODO(summary)"


def norm(t: str) -> str:
    """pandoc wraps headings across lines and curls their apostrophes."""
    t = t.replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", t).strip()


def heading_of(les: dict) -> str:
    t = les["title"]
    s = structural_heading(t)
    return norm(s if s != t else t.replace("—", "-"))


def card_bullets(page: fitz.Page) -> list[str]:
    """One bullet per text block; the lines inside a block are one wrapped sentence."""
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") == 1:
            continue
        lines = []
        for ln in b.get("lines", []):
            txt = unicodedata.normalize(
                "NFKC", "".join(sp["text"] for sp in ln.get("spans", [])))
            txt = re.sub(r"\s+", " ", txt).strip()
            if txt:
                lines.append(txt)
        if lines:
            joined = " ".join(lines)
            if joined.startswith("•"):              # a bullet, not the card title
                out.append(joined.lstrip("• ").strip())
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("catalog")
    ap.add_argument("pdf")
    ap.add_argument("--docs", default="all")
    ap.add_argument("--out-dir", default="Output/Formatted")
    a = ap.parse_args()

    cat_p = Path(a.catalog)
    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    root = cat_p.parent
    pdf_map = json.loads((root / "pdf_map.json").read_text(encoding="utf-8"))
    doc = fitz.open(a.pdf)

    by_seg_bullets = {}
    for seg, ent in pdf_map["by_segment"].items():
        bs = []
        for p in ent["kept"]:
            bs += card_bullets(doc[p - 1])
        if bs:
            by_seg_bullets[int(seg)] = bs

    want = None if a.docs.strip().lower() == "all" else {
        f"{int(x):02d}" for x in a.docs.split(",") if x.strip()}

    grand_todo = 0
    for d in cat["documents"]:
        if want and d["n"] not in want:
            continue
        mdir = root / f"{d['n']}_{d['slug']}"
        html = Path(a.out_dir) / f"{d['file_stem']}_FORMATTED_TRANSCRIPT.html"
        if not html.exists():
            print(f"doc {d['n']}: {html} not built yet — skipped")
            continue
        secs = sections(html.read_text(encoding="utf-8", errors="replace"))
        mod = json.loads((mdir / "module.json").read_text(encoding="utf-8"))
        by_head = {heading_of(l): l for l in mod["lessons"]}

        dl_p, lk_p = mdir / "downloads" / "index.json", mdir / "downloads" / "links.json"
        dl = json.loads(dl_p.read_text(encoding="utf-8")) if dl_p.exists() else []
        lk = json.loads(lk_p.read_text(encoding="utf-8")) if lk_p.exists() else []
        auto: dict[str, list[str]] = {}
        if dl:
            auto["course-downloads"] = [
                "The %d zip%s the instructor attaches to this section's hands-on lectures: %s."
                % (len(dl), "" if len(dl) == 1 else "s",
                   ", ".join("<code>%s</code>" % x["original_name"] for x in dl)),
                "Each one is unpacked in full under its own lecture above, because Udemy "
                "serves this course's video under DRM and the screen itself cannot be shown.",
                "The downloaded copies are in <code>%s</code>." % (mdir / "downloads").as_posix()]
        if lk:
            hosts = sorted({x["external_url"].split("/")[2] for x in lk})
            auto["resources"] = [
                "%d link%s the instructor attaches to the lectures in this section, "
                "pointing at %s." % (len(lk), "" if len(lk) == 1 else "s", ", ".join(hosts)),
                "They are the official documentation behind the claims in the narration; "
                "the table gives each one with the lecture it belongs to."]

        prev_p = mdir / "summaries.json"
        prev = json.loads(prev_p.read_text(encoding="utf-8")) if prev_p.exists() else {}

        out, todo = {}, []
        for _level, anchor, text in secs:
            kept = prev.get(anchor)
            if kept and kept != [TODO]:          # hand-written: never overwrite
                out[anchor] = kept
                continue
            les = by_head.get(norm(text))
            seeded = by_seg_bullets.get(les["seg"]) if les else None
            if seeded:
                out[anchor] = seeded
            elif anchor in auto:
                out[anchor] = auto[anchor]
            else:
                out[anchor] = [TODO]
                todo.append((anchor, norm(text)))
        prev_p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n",
                          encoding="utf-8")
        grand_todo += len(todo)
        print(f"doc {d['n']}: {len(out)} boxes — "
              f"{sum(1 for v in out.values() if v != [TODO])} filled, {len(todo)} to write")
        for anchor, text in todo:
            print(f"      - {anchor:<58} {text[:46]}")
    print(f"\n{grand_todo} box(es) still to write by hand")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
