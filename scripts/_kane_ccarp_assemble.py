#!/usr/bin/env python3
"""
Splice the inline SVGs into Output/Formatted/Kane_CCAR-P_Coverage.md.

Each `<!--SVG:name-->` marker, which the Markdown keeps inside a ```{=html}
fence, is replaced by the contents of scratch/<name>.svg. Pandoc needs the raw
HTML fence or it smart-quotes the SVG attributes and drops every <text> element.

Re-runnable: the marker is restored on each run before splicing, so the file can
be assembled repeatedly without drift. Fails loudly on an unreplaced marker, a
missing SVG, or a `---` rule with no blank line after it.
"""
from __future__ import annotations

import pathlib
import re
import sys

DOC = pathlib.Path("Output/Formatted/Kane_CCAR-P_Coverage.md")
SVG_DIR = pathlib.Path("scratch")
MARKER = re.compile(r"^<!--SVG:([a-z0-9_]+)-->$", re.M)
# An already-spliced block, so the script is idempotent.
SPLICED = re.compile(
    r"^<!--SVG:([a-z0-9_]+):begin-->.*?<!--SVG:\1:end-->$", re.S | re.M)


def fail(msg: str) -> None:
    sys.stderr.write("ERROR: %s\n" % msg)
    raise SystemExit(1)


def main() -> None:
    if not DOC.exists():
        fail("%s does not exist" % DOC)
    text = DOC.read_text(encoding="utf-8")

    # 1. collapse any previous splice back to a bare marker
    text, undone = SPLICED.subn(lambda m: "<!--SVG:%s-->" % m.group(1), text)

    names = MARKER.findall(text)
    if not names:
        fail("no <!--SVG:name--> markers found in %s" % DOC)

    # 2. splice
    def repl(m: re.Match) -> str:
        name = m.group(1)
        p = SVG_DIR / ("%s.svg" % name)
        if not p.exists():
            fail("marker %s has no %s - run scripts/_kane_ccarp_svg.py first"
                 % (m.group(0), p))
        svg = p.read_text(encoding="utf-8").strip()
        if "<svg" not in svg:
            fail("%s does not look like an SVG" % p)
        return "<!--SVG:%s:begin-->\n%s\n<!--SVG:%s:end-->" % (name, svg, name)

    text = MARKER.sub(repl, text)

    # 3. guards
    if MARKER.search(text):
        fail("an SVG marker survived splicing: %r" % MARKER.search(text).group(0))

    bad = [i + 1 for i, ln in enumerate(text.split("\n")[:-1])
           if ln.strip() == "---" and i > 0
           and text.split("\n")[i + 1].strip() != ""]
    if bad:
        fail("`---` rule with no blank line after it at line(s) %s - pandoc will "
             "silently eat the next section as a simple table" % bad)

    # every fenced block must be closed
    opens = len(re.findall(r"^```(\{=html\}|bash)$", text, re.M))
    closes = len(re.findall(r"^```$", text, re.M))
    if opens != closes:
        fail("unbalanced fenced blocks: %d opened, %d closed" % (opens, closes))

    DOC.write_text(text, encoding="utf-8")
    print("spliced %d figures into %s (%s bytes)%s"
          % (len(names), DOC, format(len(text), ","),
             "; %d prior splice(s) refreshed" % undone if undone else ""))
    for n in names:
        print("  - %s" % n)


if __name__ == "__main__":
    main()
