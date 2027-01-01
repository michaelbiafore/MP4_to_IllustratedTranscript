#!/usr/bin/env python3
"""Replace a `<!--TOC-->` placeholder with a nested H2/H3 Table of Contents.

The anchors are computed with pandoc 3.x's `auto_identifiers` algorithm rather than
guessed, so the §5 "every TOC link resolves" check in
`Notes/FormattedTranscript_Style.md` cannot fail on a hand-typed anchor. Pandoc keeps
`.`, `-` and `_`, drops the rest of the punctuation, lowercases, and turns runs of
whitespace into a single hyphen.

Headings inside fenced code blocks are ignored. Idempotent only in the sense that it
consumes the placeholder: rebuild the TOC by restoring `<!--TOC-->`.

Usage:
    python scripts/insert_toc.py Output/Formatted/<stem>.md [...]
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

HEADING_RE = re.compile(r"^(##|###)\s+(.+?)\s*$", re.MULTILINE)
FENCE_RE = re.compile(r"^(?:```|~~~)", re.MULTILINE)
# inline markup pandoc strips before building the identifier
INLINE_RE = re.compile(r"(\*\*|\*|`|_)")


def pandoc_id(text: str) -> str:
    text = INLINE_RE.sub("", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links -> their label
    out = []
    for ch in text:
        if ch.isspace():
            out.append(" ")
        elif ch in "-_." or ch.isalnum():
            out.append(ch.lower())
        elif unicodedata.category(ch).startswith(("P", "S")):
            continue  # punctuation / symbols are dropped
        else:
            out.append(ch.lower())
    ident = "-".join("".join(out).split())
    ident = re.sub(r"^[^a-z]+", "", ident)  # must start with a letter
    return ident or "section"


def toc_for(md: str) -> str:
    lines: list[str] = []
    fenced = False
    for m in HEADING_RE.finditer(md):
        if FENCE_RE.search(md, 0, m.start()):
            fenced = len(FENCE_RE.findall(md[: m.start()])) % 2 == 1
        if fenced:
            continue
        level, text = m.group(1), m.group(2)
        if pandoc_id(text) in ("table-of-contents",):
            continue
        indent = "" if level == "##" else "  "
        lines.append(f"{indent}- [{text}](#{pandoc_id(text)})")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    if not argv:
        return print(__doc__) or 2
    for p in map(Path, argv):
        md = p.read_text(encoding="utf-8")
        if "<!--TOC-->" not in md:
            print(f"  {p.name}: no <!--TOC--> placeholder, skipped")
            continue
        toc = toc_for(md)
        p.write_text(md.replace("<!--TOC-->", toc), encoding="utf-8")
        print(f"  {p.name}: inserted {len(toc.splitlines())} TOC entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
