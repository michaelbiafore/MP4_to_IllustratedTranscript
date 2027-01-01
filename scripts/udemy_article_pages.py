#!/usr/bin/env python3
"""
Promote an Article lecture's own page text into the document body.

Udemy lets an instructor publish a lecture as a written page instead of a video. Such a
lecture has no caption track, so `skilljar_build_doc` writes a
`TODO(editorial): this lesson has no caption track` stub for it and parks the page text
in a `<!-- LESSON PAGE SOURCE ... -->` comment for a human to mine.

That is the right default when the page merely *supplements* a narrated lecture. It is
the wrong one when the page IS the lecture: the section then renders as a heading with
nothing under it, and the course's own writing -- in this course a 12 KB exam briefing
and a written overview opening each of seven sections -- never reaches the reader.

So: where a lecture has no narration at all and does have page prose, this unwraps the
comment into the body under a line that says what the reader is looking at. A lecture
that has both narration and a page is left exactly as it was, because deciding what the
page adds over the narration really is a judgement call.

The stub and the parked prose are matched INDEPENDENTLY, within one `## ` section,
rather than as an adjacent pair: anything the lecture owns can sit between them, and a
slide figure with its caption usually does, because the section's title card is
assigned to the section's first lecture -- which is exactly the Article in seven of
these documents.

Usage:
    python scripts/udemy_article_pages.py <module_dir> <document.md>
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

STUB_RE = re.compile(
    r"^> TODO\(editorial\): this lesson has no caption track[^\n]*\n", re.M)
PARKED_RE = re.compile(
    r"^<!-- LESSON PAGE SOURCE[^\n]*\n(?P<prose>.*?)\n-->\n", re.M | re.S)
LABEL_RE = re.compile(r"^_Udemy lecture page_\s*\n+")

NOTE = ("> **Udemy publishes this lecture as a written page, not a video**, so there is "
        "no narration to transcribe. What follows is that page.\n")


def promote(section: str) -> tuple[str, bool]:
    """Unwrap one section's parked page prose, if that section has no narration."""
    if not STUB_RE.search(section) or not PARKED_RE.search(section):
        return section, False

    section = STUB_RE.sub(NOTE, section, count=1)

    def sub(m: re.Match) -> str:
        # build_doc prefixes the parked block with the platform's own label line.
        return LABEL_RE.sub("", m.group("prose").strip()) + "\n"

    return PARKED_RE.sub(sub, section, count=1), True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("doc")
    a = ap.parse_args()

    mdir = Path(a.module_dir)
    doc = Path(a.doc)
    mod = json.loads((mdir / "module.json").read_text(encoding="utf-8"))
    n_article = sum(1 for l in mod["lessons"] if l.get("udemy_kind") == "article")

    text = doc.read_text(encoding="utf-8")

    # Split on lecture headings and treat each section on its own, so a stub in one
    # lecture can never be paired with a parked page belonging to the next.
    parts = re.split(r"(?m)^(## )", text)
    out, n = [parts[0]], 0
    for i in range(1, len(parts), 2):
        body, done = promote(parts[i + 1])
        n += done
        out += [parts[i], body]
    doc.write_text("".join(out), encoding="utf-8")

    if n:
        print(f"  + {n} article page(s) promoted into the body "
              f"({n_article} article lecture(s) in this document)")
    else:
        print("  = no article pages to promote")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
