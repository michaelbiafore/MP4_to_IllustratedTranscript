"""Assemble Output/Maven_Evals_Course_STELLA_LIU/00_Executive_Summary_AI_Evals_And_Analytics.md

Concatenates scratch/maven_evals_exec/part{1..5}.md and substitutes every
`@@SVG:<name>@@` token with the matching scratch/maven_evals_exec/<name>.svg,
wrapped in a pandoc raw-HTML fence so the markup survives verbatim.

Edit the part files, never the assembled .md — this script overwrites it.

Run:  PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_maven_evals_exec_assemble.py
"""

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "scratch", "maven_evals_exec")
DST = os.path.join(ROOT, "Output", "Maven_Evals_Course_STELLA_LIU",
                   "00_Executive_Summary_AI_Evals_And_Analytics.md")

parts = [os.path.join(SRC, f"part{i}.md") for i in range(1, 6)]
body = "\n".join(open(p, encoding="utf-8").read().rstrip() + "\n" for p in parts)


def splice(m):
    name = m.group(1)
    svg = open(os.path.join(SRC, name + ".svg"), encoding="utf-8").read().strip()
    return "```{=html}\n" + svg + "\n```"


body, n = re.subn(r"@@SVG:([a-z_]+)@@", splice, body)
print(f"spliced {n} inline SVG figures")

with open(DST, "w", encoding="utf-8") as fh:
    fh.write(body)

words = len(re.sub(r"```\{=html\}.*?```", "", body, flags=re.S).split())
print(f"{DST}\n{len(body):,} bytes, ~{words:,} words of prose")
