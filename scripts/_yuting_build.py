# -*- coding: utf-8 -*-
"""Inject the English figure reconstructions into the formatted transcript.

Replaces each <!--FIG:key--> placeholder in the Markdown with the matching inline
SVG from _yuting_figs, wrapped in <figure>/<figcaption>. Raw HTML passes straight
through pandoc, so both the .md and the .html stay self-contained.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _yuting_figs import FIGS  # noqa: E402

MD = "Output/Formatted/Building_A_Self_Learning_Research_AI_FORMATTED_TRANSCRIPT.md"

CAPTIONS = {
    "masthead": (1, "The overview deck Yuting opens with, rebuilt in English (on screen at 0:55). "
                    "Where the system stands as of 2026-10-14: 47 stocks with a knowledge file, "
                    "14 coverage sectors, a 15,415-node relationship graph, seven panels online, "
                    "~35 repos and 15+ self-built research skills."),
    "loop": (2, "The four-step loop the system is built around (on screen at 2:00). "
                "Absorb, evolve, output, feed back - with the honest status of each step marked "
                "at the bottom of its card."),
    "questions": (3, "The three questions each step has to answer (same screen, lower half). "
                     "These are the acceptance criteria Yuting is designing against."),
    "arch": (4, "The architecture map, rebuilt in English (on screen 2:10-2:25). Five layers "
                "bottom-up, with the runtime, the shared memory, the enforcement hooks and the "
                "security boundary running through all of them."),
    "sources": (5, "The data sources and the rule for how each is collected (on screen 3:20-3:25)."),
    "pipeline": (6, "The research-skill pipeline (on screen 3:40-3:45) - the skills strung around "
                    "the life cycle of a single stock, and the output standard every one of them shares."),
    "stockkb": (7, "The per-stock knowledge base (on screen 3:50): three layers, a write-back "
                   "guarantee enforced by hooks, and the honest build status of each piece."),
    "ksections": (8, "The fixed K0-K15 section structure of a knowledge file (same screen). "
                     "Figures 21-24 show these sections filled in for Johnson & Johnson."),
    "panels": (9, "The seven local panels and what each is for (on screen at 4:20). "
                  "Figures 10-18 are these panels in use."),
    "scenario": (27, "The scenario table from the Morgan Stanley earnings review, rebuilt in English "
                     "(on screen at 21:10). The Bull / Base / Bear bars were written before the print; "
                     "the last column is simply where each actual number landed."),
    "limits": (30, "The four constraints, rebuilt in English (on screen 24:15-30:35). Yuting's own "
                   "framing: one, two and four are resource and data problems that money and an "
                   "interface relieve; three decides how well the system can actually learn."),
}


def main():
    md = open(MD, encoding="utf-8").read()
    missing = []
    for key, svg in FIGS.items():
        num, cap = CAPTIONS[key]
        ph = f"<!--FIG:{key}-->"
        if ph not in md:
            missing.append(key)
            continue
        block = (f'<figure class="svgfig">\n{svg}\n'
                 f'<figcaption>Figure {num}: {cap}</figcaption>\n</figure>')
        md = md.replace(ph, block)
    if missing:
        raise SystemExit(f"placeholders not found for: {missing}")
    left = re.findall(r"<!--FIG:[a-z]+-->", md)
    if left:
        raise SystemExit(f"unreplaced placeholders: {left}")
    open(MD, "w", encoding="utf-8").write(md)
    print(f"injected {len(FIGS)} SVG figures into {MD}")


if __name__ == "__main__":
    main()
