"""Assemble Output/Full_Stack_Testing_MOHAN/00_Hierarchical_Summary_Full_Stack_Testing.md

Concatenates scratch/fst_summary/part{1..5}.md.

Edit the part files, never the assembled .md — this script overwrites it.

Run:  PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_fst_figs.py          # figures
      PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_fst_summary_assemble.py

Then build, from Output/Full_Stack_Testing_MOHAN/ :

      pandoc -f markdown-implicit_figures-tex_math_dollars \\
             00_Hierarchical_Summary_Full_Stack_Testing.md -s --embed-resources \\
             -H ../../Refs/formatted_transcript_style.html \\
             -H ../../Refs/ccarp_strategy_boxes.html \\
             --metadata "title=Full Stack Testing - A Hierarchical Summary" \\
             -o 00_Hierarchical_Summary_Full_Stack_Testing.html
      ../../.venv/Scripts/python.exe ../../scripts/heading_backlinks.py \\
             00_Hierarchical_Summary_Full_Stack_Testing.html

Both `-H` headers are needed: the first carries the emerald theme, the second the coloured
callout boxes the fenced divs depend on. Dropping the second leaves every `::: {.box …}`
rendered as an unstyled div.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "scratch", "fst_summary")
DST = os.path.join(ROOT, "Output", "Full_Stack_Testing_MOHAN",
                   "00_Hierarchical_Summary_Full_Stack_Testing.md")

parts = [os.path.join(SRC, f"part{i}.md") for i in range(1, 6)]
body = "\n".join(open(p, encoding="utf-8").read().rstrip() + "\n" for p in parts)

with open(DST, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(body)

print(f"{DST}  {len(body):,} chars, {len(body.split()):,} words")
