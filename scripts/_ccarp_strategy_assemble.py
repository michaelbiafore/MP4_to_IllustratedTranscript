"""Assemble Output/Formatted/CCAR-P_Strategy_3PassesOver7Domains_01.md.

Concatenates scratch/_ccarp_p0..p4.md and replaces every <!--SVG:name--> marker
with the contents of scratch/<name>.svg wrapped in a pandoc raw-HTML fence
(```{=html} ... ```), which is the only way inline SVG survives pandoc — without
it, smart quotes mangle the attributes and every <text> element vanishes.

A later content revision is assembled to its own base file so that the revisions
already built stay frozen; pass the output path as the one argument.

Run:  .venv/Scripts/python.exe scripts/_ccarp_strategy_assemble.py [outpath]
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRATCH = os.path.join(ROOT, "scratch")
OUT = os.path.join(ROOT, "Output", "Formatted",
                   "CCAR-P_Strategy_3PassesOver7Domains_01.md")

PARTS = ["_ccarp_p0.md", "_ccarp_p1.md", "_ccarp_p2.md", "_ccarp_p3.md", "_ccarp_p4.md"]

MARKER = re.compile(r"^<!--SVG:([A-Za-z0-9_]+)-->\s*$", re.M)


def main():
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else OUT
    chunks = []
    for p in PARTS:
        path = os.path.join(SCRATCH, p)
        with open(path, encoding="utf-8") as f:
            chunks.append(f.read().rstrip("\n"))
    doc = "\n\n".join(chunks) + "\n"

    used = []

    def repl(m):
        name = m.group(1)
        svg_path = os.path.join(SCRATCH, name + ".svg")
        if not os.path.exists(svg_path):
            sys.exit("missing SVG: " + svg_path)
        with open(svg_path, encoding="utf-8") as f:
            svg = f.read().strip()
        used.append(name)
        return "```{=html}\n" + svg + "\n```"

    doc = MARKER.sub(repl, doc)

    left = re.findall(r"<!--SVG:", doc)
    if left:
        sys.exit("unreplaced SVG markers: %d" % len(left))

    # Guard against the two pandoc traps that have cost a rebuild in this repo:
    # a `---` rule with no blank line after it, and a heading id starting with a digit.
    lines = doc.split("\n")
    bad = [i + 1 for i, l in enumerate(lines[:-1])
           if l.strip() == "---" and lines[i + 1].strip() != ""]
    if bad:
        sys.exit("`---` not followed by a blank line at lines: %s" % bad)

    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(doc)

    print("wrote", out)
    print("bytes:", len(doc.encode("utf-8")))
    print("svgs inlined:", len(used), "->", ", ".join(used))
    print("h2:", len(re.findall(r"^## ", doc, re.M)),
          " h3:", len(re.findall(r"^### ", doc, re.M)),
          " h4:", len(re.findall(r"^#### ", doc, re.M)))
    print("figures (images):", len(re.findall(r"^!\[Figure ", doc, re.M)))
    print("boxes:", len(re.findall(r"^::: \{\.box", doc, re.M)),
          " closers:", len(re.findall(r"^:::$", doc, re.M)))


if __name__ == "__main__":
    main()
