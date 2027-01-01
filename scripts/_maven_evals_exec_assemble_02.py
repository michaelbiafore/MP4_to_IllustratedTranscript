"""Assemble Output/Maven_Evals_Course_STELLA_LIU/00_Executive_Summary_AI_Evals_And_Analytics_02.md

Revision 02 of the executive summary, answering
Output/Maven_Evals_Course_STELLA_LIU/COMMENTS_SecondPass.md.

Concatenates scratch/maven_evals_exec_02/part{1..5}.md and substitutes every
`@@SVG:<name>@@` token with the matching scratch/maven_evals_exec_02/<name>.svg,
wrapped in a pandoc raw-HTML fence so the markup survives verbatim.

Edit the part files, never the assembled .md — this script overwrites it.

Run:  PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_maven_evals_exec_svg_02.py
      PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_maven_evals_exec_assemble_02.py

Then build, from Output/Maven_Evals_Course_STELLA_LIU/ :

      pandoc -f markdown-implicit_figures-tex_math_dollars \\
             00_Executive_Summary_AI_Evals_And_Analytics_02.md -s --embed-resources \\
             -H ../../Refs/formatted_transcript_style.html \\
             -H ../../Refs/ccarp_strategy_boxes.html \\
             --metadata "title=AI Evals and Analytics - An Executive Summary" \\
             -o 00_Executive_Summary_AI_Evals_And_Analytics_02.html
      ../../.venv/Scripts/python.exe ../../scripts/heading_backlinks.py \\
             00_Executive_Summary_AI_Evals_And_Analytics_02.html

Both `-H` headers are needed: the first carries the emerald theme, the second the coloured
callout boxes the fenced divs depend on. Dropping the second leaves every `::: {.box …}`
rendered as an unstyled div.
"""

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "scratch", "maven_evals_exec_02")
DST = os.path.join(ROOT, "Output", "Maven_Evals_Course_STELLA_LIU",
                   "00_Executive_Summary_AI_Evals_And_Analytics_02.md")

parts = [os.path.join(SRC, f"part{i}.md") for i in range(1, 6)]
body = "\n".join(open(p, encoding="utf-8").read().rstrip() + "\n" for p in parts)


def splice(m):
    name = m.group(1)
    svg = open(os.path.join(SRC, name + ".svg"), encoding="utf-8").read().strip()
    return "```{=html}\n" + svg + "\n```"


body, n = re.subn(r"@@SVG:([a-z_]+)@@", splice, body)

with open(DST, "w", encoding="utf-8") as fh:
    fh.write(body)

print(f"{DST}  {len(body):,} chars, {n} SVGs spliced")
