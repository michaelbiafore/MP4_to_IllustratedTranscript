"""Inline SVG figures for Output/Comparisons/StellaLiu_vs_Mohan.md

Three figures:
  venn      - the two frameworks as two circles; the intersection carries only
              headings and counts (the lens is ~100px wide at best), and the
              eleven contested questions sit in a band below with room
  timeline  - both frameworks on one delivery timeline, aligned at release
  shapes    - Mohan's test pyramid against Liu's metric counts, and the
              compounding arithmetic that explains why they differ

Palette follows Refs/ccarp_strategy_boxes.html (emerald, indigo, amber, red).
Fonts are system stacks only, per the portability mandate.

Run:  PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_liu_mohan_svg.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "scratch", "liu_mohan")
os.makedirs(OUT, exist_ok=True)

FONT = "-apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"

HEAD = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%"
 role="img" aria-label="{alt}" style="max-width:{w}px;display:block;margin:1.6rem auto 0.6rem;">
<title>{alt}</title>
<style>
.f{{font-family:{font};}}
.t{{font-weight:700;fill:#0f172a;}}
.s{{fill:#52606d;}}
</style>
<rect x="0" y="0" width="{w}" height="{h}" fill="#ffffff"/>
"""


def txt(x, y, s, size=11, anchor="start", cls="f t", weight=None, style=None, fill=None):
    bits = [f"font-size:{size}px"]
    if weight:
        bits.append(f"font-weight:{weight}")
    if style:
        bits.append(f"font-style:{style}")
    if fill:
        bits.append(f"fill:{fill}")
    return (f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}" '
            f'style="{";".join(bits)}">{s}</text>\n')


def box(x, y, w, h, fill, stroke, sw=1.2, rx=6):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>\n')


# ----------------------------------------------------------------- figure 1
def venn():
    w, h = 880, 676
    alt = ("Two overlapping circles, Stella Liu's evals framework and Gayathri "
           "Mohan's full stack testing. The intersection splits into eleven "
           "shared commitments and eleven contested questions, which are listed "
           "in a band below the diagram.")
    s = HEAD.format(w=w, h=h, alt=alt, font=FONT)
    s += txt(440, 34, "The two frameworks as two sets", 19, "middle", weight=700)
    s += txt(440, 57, "The fourth region — what neither discusses — lies outside both circles and is not examined here",
             12.5, "middle", cls="f s", style="italic")

    cx1, cx2, cy, r = 320, 560, 252, 172
    s += (f'<circle cx="{cx1}" cy="{cy}" r="{r}" fill="#eef2ff" fill-opacity="0.75" '
          f'stroke="#4338ca" stroke-width="2.2"/>\n')
    s += (f'<circle cx="{cx2}" cy="{cy}" r="{r}" fill="#ecfdf5" fill-opacity="0.70" '
          f'stroke="#059669" stroke-width="2.2"/>\n')

    s += txt(42, 150, "STELLA LIU", 13, "start", weight=800, fill="#4338ca")
    s += txt(42, 167, "a non-deterministic", 10.4, "start", cls="f s")
    s += txt(42, 182, "AI product", 10.4, "start", cls="f s")
    s += txt(838, 150, "GAYATHRI MOHAN", 13, "end", weight=800, fill="#059669")
    s += txt(838, 167, "a deterministic", 10.4, "end", cls="f s")
    s += txt(838, 182, "web or mobile app", 10.4, "end", cls="f s")

    s += txt(224, 206, "1 · ONLY LIU", 12, "middle", weight=800, fill="#4338ca")
    s += txt(224, 240, "16", 30, "middle", weight=800, fill="#4338ca")
    for i, line in enumerate(["monitoring and analytics",
                              "test-set sizing arithmetic",
                              "the judge, and calibration",
                              "safety of its own output"]):
        s += txt(224, 264 + i * 15, line, 10, "middle", cls="f s")

    s += txt(656, 206, "2 · ONLY MOHAN", 12, "middle", weight=800, fill="#059669")
    s += txt(656, 240, "18", 30, "middle", weight=800, fill="#059669")
    for i, line in enumerate(["the test pyramid",
                              "CI/CD as machinery",
                              "STRIDE threat modelling",
                              "visual, a11y, mobile, chaos"]):
        s += txt(656, 264 + i * 15, line, 10, "middle", cls="f s")

    # The lens is about 100 px wide, so it carries headings and counts only.
    s += ('<line x1="402" y1="252" x2="478" y2="252" stroke="#94a3b8" '
          'stroke-width="1" stroke-dasharray="3,3"/>\n')
    s += txt(440, 182, "3 · BOTH", 11, "middle", weight=800, fill="#334155")
    s += txt(440, 214, "11", 26, "middle", weight=800, fill="#334155")
    s += txt(440, 233, "agree", 10.4, "middle", cls="f s")
    s += txt(440, 288, "11", 26, "middle", weight=800, fill="#dc2626")
    s += txt(440, 307, "differ", 10.4, "middle", weight=700, fill="#b91c1c")

    s += ('<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" '
          'markerWidth="6" markerHeight="6" orient="auto">'
          '<path d="M 0 0 L 10 5 L 0 10 z" fill="#dc2626"/></marker></defs>\n')
    s += ('<path d="M 440 334 L 440 420" stroke="#dc2626" stroke-width="1.8" '
          'marker-end="url(#ar)" fill="none"/>\n')

    s += box(40, 430, 800, 222, "#fef2f2", "#dc2626", 1.8, 10)
    s += txt(440, 454, "THE ELEVEN THEY BOTH ANSWER, DIFFERENTLY — SECTION 6",
             12, "middle", weight=800, fill="#b91c1c")
    left = ["X1   non-determinism: instrument fault, or subject",
            "X2   flakiness against variance",
            "X3   the shape of the portfolio",
            "X4   where the failure list comes from",
            "X5   how many test cases is enough",
            "X6   what coverage is taken over"]
    right = ["X7   which model should judge",
             "X8   ratchet against moving target",
             "X9   why some things stay manual",
             "X10  before the code, or after launch",
             "X11  whether safety is a category"]
    for i, line in enumerate(left):
        s += txt(62, 482 + i * 21, line, 10.8, "start")
    for i, line in enumerate(right):
        s += txt(456, 482 + i * 21, line, 10.8, "start")
    s += txt(440, 638,
             "Section 7 sorts these into genuine conflicts, artefacts of the different subject matter, and one plain omission.",
             10.2, "middle", cls="f s", style="italic")
    s += "</svg>\n"
    return "venn", s


# ----------------------------------------------------------------- figure 2
def timeline():
    w, h = 900, 430
    alt = ("Mohan's activities and Liu's six stages placed on one delivery "
           "timeline aligned at release. Mohan's distinctive content sits left "
           "of release; Liu's sits on and right of it.")
    s = HEAD.format(w=w, h=h, alt=alt, font=FONT)
    s += txt(450, 32, "Both frameworks on one timeline, aligned at release", 18, "middle", weight=700)
    s += txt(450, 54, "Left to right runs earlier to later. The dashed line is the moment real users arrive.",
             12, "middle", cls="f s", style="italic")

    rel = 610
    s += (f'<line x1="{rel}" y1="80" x2="{rel}" y2="392" stroke="#dc2626" '
          f'stroke-width="2" stroke-dasharray="6,4"/>\n')
    s += txt(rel, 72, "RELEASE", 11, "middle", weight=800, fill="#dc2626")

    s += box(40, 96, 820, 122, "#ecfdf5", "#059669", 1.6, 10)
    s += txt(52, 118, "MOHAN — ten skills, shifted left", 12.5, "start", weight=800, fill="#059669")
    for x, label, lines in [
            (58, "analysis", ["three amigos", "threat model"]),
            (170, "design", ["a11y design", "UX validate"]),
            (282, "development", ["unit, integration", "contract tests"]),
            (394, "CI", ["service, UI, e2e", "SAST, SCA, perf"]),
            (506, "story test", ["exploratory", "visual, a11y"]),
            (644, "production", ["monitoring", "RASP, chaos"])]:
        s += box(x, 132, 96, 72, "#ffffff" if x < rel else "#f0fdf4", "#059669")
        s += txt(x + 48, 150, label, 10.5, "middle", weight=700, fill="#047857")
        for i, ln in enumerate(lines):
            s += txt(x + 48, 168 + i * 14, ln, 9.4, "middle", cls="f s")

    s += box(40, 238, 820, 122, "#eef2ff", "#4338ca", 1.6, 10)
    s += txt(52, 260, "LIU — six stages, centred on release", 12.5, "start", weight=800, fill="#4338ca")
    for x, wbox, label, lines in [
            (58, 96, "scope", ["capabilities +", "constraints"]),
            (170, 96, "qualitative", ["open coding", "error taxonomy"]),
            (282, 96, "quantitative", ["metrics, rubrics", "test sets"]),
            (394, 96, "experiment", ["pilot vs", "the baseline"]),
            (514, 96, "deploy", ["go / iterate", "/ no-go"]),
            (644, 196, "monitor + analytics", ["3 metric layers", "leading → lagging"])]:
        s += box(x, 274, wbox, 72, "#ffffff" if x + wbox <= rel else "#eef2ff", "#4338ca")
        s += txt(x + wbox / 2, 292, label, 10.5, "middle", weight=700, fill="#3730a3")
        for i, ln in enumerate(lines):
            s += txt(x + wbox / 2, 310 + i * 14, ln, 9.4, "middle", cls="f s")

    s += box(40, 376, 820, 40, "#fffbeb", "#d97706", 1.4, 8)
    s += txt(450, 394,
             "Mohan's distinctive content sits left of the line; Liu's sits on and right of it.",
             11.3, "middle", weight=700, fill="#b45309")
    s += txt(450, 409,
             "Liu's qualitative stage needs traces, so it cannot begin until something runs — the structural reason her centre of gravity sits later.",
             9.8, "middle", cls="f s")
    s += "</svg>\n"
    return "timeline", s


# ----------------------------------------------------------------- figure 3
def shapes():
    w, h = 880, 448
    alt = ("Mohan's test pyramid, where the broad micro-level base supplies most "
           "answers, beside Liu's two metric tiers, where the narrow "
           "application-level tier carries the release decision.")
    s = HEAD.format(w=w, h=h, alt=alt, font=FONT)
    s += txt(440, 32, "The two portfolio shapes, and where authority sits in each", 18, "middle", weight=700)
    s += txt(440, 54, "Same question — how many checks at which altitude — and the two answers put the weight in opposite places.",
             12, "middle", cls="f s", style="italic")

    s += txt(210, 92, "MOHAN · the test pyramid", 12.5, "middle", weight=800, fill="#059669")
    for y, label, tw, col in [(112, "x   UI / end-to-end", 92, "#a7f3d0"),
                              (154, "5x   service", 154, "#6ee7b7"),
                              (196, "10x   unit, integration, contract", 238, "#34d399")]:
        s += box(210 - tw / 2, y, tw, 38, col, "#047857", 1.2, 4)
        s += txt(210, y + 24, label, 10, "middle", weight=700, fill="#064e3b")
    s += ('<path d="M 80 215 L 80 250 L 210 250" stroke="#047857" stroke-width="1.6" '
          'fill="none" marker-end="url(#ag)"/>\n')
    s += ('<defs><marker id="ag" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" '
          'markerHeight="6" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="#047857"/>'
          '</marker></defs>\n')
    s += txt(210, 272, "Most of the answers come from the base,", 10.4, "middle", cls="f s")
    s += txt(210, 286, "because that is where they are cheapest.", 10.4, "middle", cls="f s")

    s += txt(670, 92, "LIU · the metric counts", 12.5, "middle", weight=800, fill="#4338ca")
    s += box(592, 112, 156, 38, "#c7d2fe", "#3730a3", 1.2, 4)
    s += txt(670, 136, "2–4   application-level", 10, "middle", weight=700, fill="#312e81")
    s += box(562, 154, 216, 38, "#a5b4fc", "#3730a3", 1.2, 4)
    s += txt(670, 178, "5–7   component-level", 10, "middle", weight=700, fill="#312e81")
    s += ('<path d="M 810 131 L 862 131 L 862 250 L 670 250" stroke="#3730a3" '
          'stroke-width="1.6" fill="none" marker-end="url(#ai)"/>\n')
    s += ('<defs><marker id="ai" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" '
          'markerHeight="6" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="#3730a3"/>'
          '</marker></defs>\n')
    s += txt(670, 272, "The release decision is read off the TOP tier.", 10.4, "middle", cls="f s")
    s += txt(670, 286, "Ratio about 1:2 — a far flatter portfolio.", 10.4, "middle", cls="f s")

    s += box(40, 306, 800, 126, "#fef2f2", "#dc2626", 1.8, 9)
    s += txt(60, 330, "WHY LIU CANNOT BORROW THE PYRAMID'S REASONING", 11.5, "start", weight=800, fill="#b91c1c")
    s += txt(60, 356, "Ten agents, each failing 1% of the time:    1 − 0.99¹⁰  ≈  0.0956",
             12.5, "start", weight=700)
    s += txt(60, 380, "Every component metric reads 0.99 and passes. The application metric reads 0.90 and fails.",
             11, "start")
    s += txt(60, 403, "No part misbehaves and the product is still unacceptable, so the composition is not inspectable from the parts —",
             10.2, "start", cls="f s")
    s += txt(60, 419, "and a per-part score carries no term for the length of the chain.",
             10.2, "start", cls="f s")
    s += "</svg>\n"
    return "shapes", s


for name, svg in (venn(), timeline(), shapes()):
    path = os.path.join(OUT, f"{name}.svg")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(svg)
    print(f"{path}  {len(svg):,} chars")
