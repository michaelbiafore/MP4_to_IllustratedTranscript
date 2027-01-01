#!/usr/bin/env python3
"""Print one document's curation plan: lectures, runtimes, and how many settled slides
`udemy_slide_runs.py` left for each.

The figure budget is per document, not per lecture, and these documents top out around
5 MB of base64. Seeing the lectures and their slide counts side by side is what makes
it possible to decide a split before opening a single contact sheet.

Usage:  python scripts/udemy_doc_plan.py <module_dir> [<module_dir> ...]
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path


def plan(md: Path) -> None:
    mod = json.loads((md / "module.json").read_text(encoding="utf-8"))
    cp = md / "candidates_slides.json"
    cnt: Counter = Counter()
    if cp.exists():
        cnt = Counter(x["ordinal"]
                      for x in json.loads(cp.read_text(encoding="utf-8"))["kept"])
    sheets = len(list((md / "_sheets_slides").glob("slides_*.jpg"))) \
        if (md / "_sheets_slides").exists() else 0

    total_s = sum(l["duration_s"] for l in mod["lessons"])
    print(f"\n=== Doc {mod['document']}  {mod['section_title']}")
    print(f"    {len(mod['lessons'])} lectures · {int(total_s) // 60}m · "
          f"{sum(cnt.values())} slides · {sheets} sheet(s) · dir {md.name}")
    for l in mod["lessons"]:
        d = int(l["duration_s"])
        flag = ""
        if l.get("drmed"):
            flag = "  DRM, no frames"
        elif l.get("caption_source") == "whisper":
            flag = "  whisper transcript"
        print(f"  L{l['ordinal']:02d} {l['udemy_kind']:<7} {d // 60}:{d % 60:02d} "
              f"slides={cnt.get(l['ordinal'], 0):<3} {l['title'][:54]}{flag}")


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    for arg in sys.argv[1:]:
        plan(Path(arg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
