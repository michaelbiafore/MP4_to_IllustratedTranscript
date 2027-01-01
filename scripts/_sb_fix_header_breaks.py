#!/usr/bin/env python3
"""Give the metadata header block hard line breaks.

`**Source:** ...` / `**Author:** ...` on consecutive lines is one paragraph in Markdown,
so the whole block renders as a run-on sentence. Two trailing spaces make each a hard
break. Only the header block — from the H1 to the first blank-line-separated non-`**`
line — is touched, so bold text in the body is left alone.

Usage: _sb_fix_header_breaks.py <doc.md> [...]
"""
from __future__ import annotations

import sys
from pathlib import Path


def fix(md: Path) -> bool:
    lines = md.read_text(encoding="utf-8").split("\n")
    changed = False
    in_header = False
    for i, line in enumerate(lines):
        if line.startswith("# "):
            in_header = True
            continue
        if not in_header:
            continue
        if line.startswith("**") and not line.endswith("  "):
            lines[i] = line.rstrip() + "  "
            changed = True
        elif line.strip() and not line.startswith("**"):
            break                                  # past the metadata block
    if changed:
        md.write_text("\n".join(lines), encoding="utf-8")
    return changed


def main() -> None:
    n = 0
    for arg in sys.argv[1:]:
        p = Path(arg)
        if fix(p):
            n += 1
            print(f"  fixed {p.name}")
    print(f"{n} file(s) updated")


if __name__ == "__main__":
    main()
