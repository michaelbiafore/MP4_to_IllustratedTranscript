"""Inline SVG figures for Output/Formatted/CCAR-P_Strategy_3PassesOver7Domains_01.md

Writes six self-contained SVGs into scratch/ :

    ccarp_passes_venn.svg   three passes as a Venn, with the overlaps named
    ccarp_grid_3x7.svg      the 21 sections as a 3 x 7 map
    ccarp_marks.svg         where the 60 scored items sit, and the error budget
    ccarp_routine.svg       the exam's five-step decision routine
    ccarp_layers.svg        lowers the rate / guarantees / eliminates
    ccarp_calendar.svg      the six-week calendar

Palette matches Refs/formatted_transcript_style.html (emerald #059669).
Run:  .venv/Scripts/python.exe scripts/_ccarp_strategy_svg.py
"""

import os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scratch")
os.makedirs(OUT, exist_ok=True)

FONT = "-apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
ACCENT = "#059669"
ACCENT2 = "#34d399"
INK = "#0f172a"
DIM = "#52606d"
SOFT = "#f5f7fa"
BORDER = "#e2e8f0"
AMBER = "#d97706"
AMBER_BG = "#fffbeb"
RED = "#dc2626"
RED_BG = "#fef2f2"
INDIGO = "#4338ca"
INDIGO_BG = "#eef2ff"
CYAN = "#0891b2"
CYAN_BG = "#ecfeff"
EM_BG = "#ecfdf5"


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def head(w, h, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="100%" role="img" aria-label="{esc(title)}" '
        f'style="max-width:{w}px;display:block;margin:1.6rem auto 0.6rem;">\n'
        f'<title>{esc(title)}</title>\n'
        f'<style>\n'
        f'.f{{font-family:{FONT};}}\n'
        f'.t{{font-weight:700;fill:{INK};}}\n'
        f'.s{{fill:{DIM};}}\n'
        f'.w{{fill:#ffffff;font-weight:700;}}\n'
        f'</style>\n'
        f'<rect x="0" y="0" width="{w}" height="{h}" fill="#ffffff"/>\n'
    )


def txt(x, y, s, size=13, cls="t", anchor="middle", weight=None, fill=None, italic=False):
    st = f'font-size:{size}px'
    if weight:
        st += f';font-weight:{weight}'
    if fill:
        st += f';fill:{fill}'
    if italic:
        st += ';font-style:italic'
    return (f'<text class="f {cls}" x="{x}" y="{y}" text-anchor="{anchor}" '
            f'style="{st}">{esc(s)}</text>\n')


def box(x, y, w, h, fill, stroke, rx=8, sw=1.5):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>\n')


# ---------------------------------------------------------------- 1. Venn
def venn():
    W, H = 880, 620
    s = head(W, H, "The three passes as a Venn diagram, with each overlap named")
    s += txt(W / 2, 34, "Three passes, and what each overlap buys you", 19, weight=700)
    s += txt(W / 2, 56, "A pass you skip is not time saved — it is an overlap you never enter", 13,
             cls="s", italic=True)

    cx1, cy1, r = 322, 268, 172           # Pass 1  (left)
    cx2, cy2 = 558, 268                   # Pass 2  (right)
    cx3, cy3 = 440, 420                   # Pass 3  (bottom)

    s += f'<circle cx="{cx1}" cy="{cy1}" r="{r}" fill="{EM_BG}" fill-opacity="0.72" stroke="{ACCENT}" stroke-width="2"/>\n'
    s += f'<circle cx="{cx2}" cy="{cy2}" r="{r}" fill="{INDIGO_BG}" fill-opacity="0.66" stroke="{INDIGO}" stroke-width="2"/>\n'
    s += f'<circle cx="{cx3}" cy="{cy3}" r="{r}" fill="{AMBER_BG}" fill-opacity="0.66" stroke="{AMBER}" stroke-width="2"/>\n'

    # circle labels, outside the lens regions
    s += txt(176, 168, "PASS 1", 15, weight=800, fill=ACCENT)
    s += txt(176, 187, "Concepts", 13, cls="s")
    s += txt(176, 204, "what the domain IS", 11, cls="s", italic=True)

    s += txt(706, 168, "PASS 2", 15, weight=800, fill=INDIGO)
    s += txt(706, 187, "Decisions", 13, cls="s")
    s += txt(706, 204, "what CCAR-P ASKS", 11, cls="s", italic=True)

    s += txt(440, 566, "PASS 3", 15, weight=800, fill=AMBER)
    s += txt(440, 585, "Discrimination", 13, cls="s")
    s += txt(440, 602, "which look-alike WINS", 11, cls="s", italic=True)

    # pairwise overlaps
    s += txt(440, 196, "vocabulary that", 11.5, weight=700)
    s += txt(440, 211, "carries weight", 11.5, weight=700)

    s += txt(300, 392, "mental", 11.5, weight=700)
    s += txt(300, 407, "models", 11.5, weight=700)

    s += txt(582, 392, "worked", 11.5, weight=700)
    s += txt(582, 407, "items", 11.5, weight=700)

    # centre
    s += txt(440, 300, "An answer you can", 12.5, weight=800, fill=ACCENT)
    s += txt(440, 317, "defend in 100 seconds", 12.5, weight=800, fill=ACCENT)

    # outside-the-circles note
    s += txt(W / 2, H - 4, "", 10)
    return s + "</svg>\n"


# ---------------------------------------------------------------- 2. 3x7 grid
DOMAINS = [
    ("1", "Solution Design\n& Architecture", "17%",
     "Three layers; split the task; one pillar, one number",
     "Which stage keeps the promise? Pattern by control flow",
     "Augmented vs workflow vs agent; pillar vs metric"),
    ("2", "Models, Prompting\n& Context Engineering", "13%",
     "Four model roles; effort; the window is a budget",
     "Cheapest fix that the measured failure needs",
     "Cache or cut; examples, effort or a new model"),
    ("3", "Integration", "19%",
     "Protocols, authority, RAG pipeline, reliability",
     "Count clients; owner check in code; fix the cut",
     "429 vs 529; recall vs precision; remove vs guard"),
    ("4", "Evaluation, Testing\n& Optimization", "16%",
     "Scorecard, dataset, graders, A/B, trace",
     "Which score moved, and what changed?",
     "Hit rate vs answer score; judge drift vs criteria drift"),
    ("5", "Governance, Safety\n& Risk Management", "14%",
     "Risk register, layers, HITL, the four regimes",
     "Where the harm happens is where the check goes",
     "Prompt vs code; approval vs escalation; BAA vs minimum"),
    ("6", "Stakeholder Comms\n& Lifecycle", "14%",
     "Discovery, SLAs, decisions, documents, gates",
     "Who decides, who reads, who can answer",
     "Miss vs wrong target vs drift; ceiling vs promise"),
    ("7", "Developer Productivity\n& Operational Enablement", "7%",
     "CLAUDE.md, scopes, hooks, plugins, modes",
     "Must it hold when nobody is watching?",
     "Values resolve, denies accumulate; test from requirement"),
]


def wrap(s, n):
    out, line = [], ""
    for w in s.split():
        if len(line) + len(w) + 1 > n:
            out.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    if line:
        out.append(line)
    return out


def grid():
    W = 880
    rowh = 74
    top = 104
    H = top + rowh * 7 + 34
    s = head(W, H, "The twenty-one sections as a three-by-seven map")
    s += txt(W / 2, 32, "Twenty-one sections: three passes over seven domains", 19, weight=700)
    s += txt(W / 2, 54, "Read down a column, not across a row — finish a whole pass before starting the next", 12.5,
             cls="s", italic=True)

    xd, wd = 10, 186
    cols = [(206, 218), (430, 218), (654, 216)]
    headers = [("PASS 1 · Concepts", ACCENT, EM_BG),
               ("PASS 2 · Decisions", INDIGO, INDIGO_BG),
               ("PASS 3 · Fine points", AMBER, AMBER_BG)]
    s += box(xd, top - 30, wd, 26, SOFT, BORDER, rx=6, sw=1)
    s += txt(xd + wd / 2, top - 12, "DOMAIN  ·  WEIGHT", 11, weight=800, fill=DIM)
    for (cx, cw), (lbl, col, bg) in zip(cols, headers):
        s += box(cx, top - 30, cw, 26, col, col, rx=6, sw=1)
        s += txt(cx + cw / 2, top - 12, lbl, 11.5, cls="w")

    for i, (num, name, wt, p1, p2, p3) in enumerate(DOMAINS):
        y = top + i * rowh
        bg = "#ffffff" if i % 2 else SOFT
        s += box(xd, y, wd, rowh - 6, bg, BORDER, rx=6, sw=1)
        s += f'<rect x="{xd}" y="{y}" width="5" height="{rowh-6}" rx="2.5" fill="{ACCENT}"/>\n'
        lines = name.split("\n")
        s += txt(xd + 16, y + 22, f"{num}  —  {lines[0]}", 12, anchor="start", weight=700)
        if len(lines) > 1:
            s += txt(xd + 16, y + 38, lines[1], 12, anchor="start", weight=700)
        s += txt(xd + 16, y + (56 if len(lines) > 1 else 42), wt + " of the paper", 11.5,
                 anchor="start", cls="s", weight=700)

        for (cx, cw), body, col, bg2 in zip(cols, (p1, p2, p3),
                                            (ACCENT, INDIGO, AMBER),
                                            (EM_BG, INDIGO_BG, AMBER_BG)):
            s += box(cx, y, cw, rowh - 6, bg2 if i % 2 == 0 else "#ffffff", BORDER, rx=6, sw=1)
            ls = wrap(body, 30)[:3]
            y0 = y + (rowh - 6) / 2 - (len(ls) - 1) * 7.5
            for k, ln in enumerate(ls):
                s += txt(cx + cw / 2, y0 + k * 15 + 4, ln, 10.8, cls="t", weight=500)
    return s + "</svg>\n"


# ---------------------------------------------------------------- 3. marks
def marks():
    W, H = 880, 560
    s = head(W, H, "Where the sixty scored items sit, and how large the error budget is")
    s += txt(W / 2, 32, "Where the marks are — and how big the error budget is", 19, weight=700)
    s += txt(W / 2, 54, "60 scored items of 70 asked; one percentage point of blueprint weight ≈ 0.6 items", 12.5,
             cls="s", italic=True)

    x0, bw = 300, 430
    top, rh = 104, 44
    maxit = 11.4
    short = {"1": "Solution Design", "2": "Models & Context", "3": "Integration",
             "4": "Evaluation & Testing", "5": "Governance & Safety",
             "6": "Stakeholder & Lifecycle", "7": "Developer Productivity"}
    items = [(d[0], short[d[0]], float(d[2].rstrip("%"))) for d in DOMAINS]
    items.sort(key=lambda r: -r[2])
    for i, (num, name, wt) in enumerate(items):
        y = top + i * rh
        n = wt * 0.6
        w = bw * n / maxit
        col = ACCENT if n >= 9.5 else ACCENT2
        s += txt(x0 - 12, y + 24, f"Domain {num} · {name}", 12.5, anchor="end", weight=600)
        s += box(x0, y + 6, bw, 26, SOFT, BORDER, rx=5, sw=1)
        s += f'<rect x="{x0}" y="{y+6}" width="{w:.1f}" height="26" rx="5" fill="{col}"/>\n'
        lab = f"{wt:.0f}%  ·  {n:.1f} items"
        inside = w > 128
        s += txt(x0 + w - 10 if inside else x0 + w + 10, y + 24, lab, 11.5,
                 cls="w" if inside else "t", anchor="end" if inside else "start", weight=700)

    ytot = top + 7 * rh + 12
    s += f'<line x1="{x0}" y1="{ytot}" x2="{x0+bw}" y2="{ytot}" stroke="{BORDER}" stroke-width="1"/>\n'

    # error budget panel
    py = ytot + 18
    s += box(10, py, W - 20, 116, RED_BG, RED, rx=10, sw=1.5)
    s += txt(28, py + 26, "THE ERROR BUDGET FOR AN 850", 12, anchor="start", weight=800, fill=RED)
    s += txt(28, py + 50,
             "Scaled scores are set against a fixed standard, not a straight percentage — treat the line below as planning arithmetic, not a promise.",
             11.5, anchor="start", cls="s")
    s += txt(28, py + 72,
             "On a linear reading of the 100–1000 scale: 720 ≈ 41 of 60 correct (≈69%); 850 ≈ 50 of 60 (≈83%). That is an error budget of ten items.",
             11.5, anchor="start", weight=600)
    s += txt(28, py + 94,
             "One domain abandoned costs 4–11 of those ten. Domain 6 alone (8.4 items) would eat 84% of the budget. There is no domain you can trade away.",
             11.5, anchor="start", weight=700, fill=RED)
    return s + "</svg>\n"


# ---------------------------------------------------------------- 4. routine
ROUTINE = [
    ("1", "Binding constraint?",
     "Read the situation before the options. Name the one detail that decides: always, never, only, a promise, a data rule.",
     "the most impressive option"),
    ("2", "What fails, or what changed?",
     "Name the symptom, the first broken step, and what Claude was actually given.",
     "blaming the model for a search failure"),
    ("3", "Where must it hold?",
     "Pick the layer: code, prompt, search and index, model, a person, the agreement, a shared file.",
     "a prompt rule for a money rule"),
    ("4", "Guarantee or first step?",
     "Guarantee: code, a tool that is not there, a person. First step: a prompt change, examples.",
     "a compensating control sold as a fix"),
    ("5", "Smallest fix you can prove",
     "Fix the cause with the cheapest change, proven on real labelled cases.",
     "a bigger model, more of everything"),
]


def routine():
    W = 880
    rh = 92
    top = 96
    H = top + rh * 5 + 92
    s = head(W, H, "The five-step decision routine the exam rewards")
    s += txt(W / 2, 32, "The decision routine — five questions, in this order", 19, weight=700)
    s += txt(W / 2, 54, "About 100 seconds an item. The order is the whole technique: steps 1 and 2 are read, 3 to 5 are choose.", 12.5,
             cls="s", italic=True)

    for i, (n, q, do, catches) in enumerate(ROUTINE):
        y = top + i * rh
        s += box(10, y, W - 20, rh - 12, SOFT if i % 2 == 0 else "#ffffff", BORDER, rx=9, sw=1)
        s += f'<circle cx="46" cy="{y+40}" r="19" fill="{ACCENT}"/>\n'
        s += txt(46, y + 46, n, 17, cls="w")
        s += txt(80, y + 26, q, 14, anchor="start", weight=800)
        for k, ln in enumerate(wrap(do, 92)):
            s += txt(80, y + 46 + k * 16, ln, 11.8, anchor="start", cls="s")
        s += txt(W - 26, y + 70, "catches: " + catches, 11, anchor="end",
                 cls="t", weight=600, fill=RED, italic=True)
        if i < 4:
            yy = y + rh - 12
            s += (f'<path d="M {W/2} {yy} l 0 5 m -7 -5 l 7 7 l 7 -7" fill="none" '
                  f'stroke="{ACCENT}" stroke-width="2" stroke-linecap="round"/>\n')

    py = top + rh * 5 + 4
    s += box(10, py, W - 20, 70, EM_BG, ACCENT, rx=10, sw=1.5)
    s += txt(28, py + 26, "THEN SAY WHY EACH OTHER OPTION LOSES", 12, anchor="start", weight=800, fill=ACCENT)
    s += txt(28, py + 48,
             "1 changes the product, not the design  ·  2 asks the model to try harder  ·  3 only watches the problem  ·  4 sends more  ·  5 picks a technology first",
             11.5, anchor="start", cls="s")
    return s + "</svg>\n"


# ---------------------------------------------------------------- 5. layers
LOWERS = ["A rule in the system prompt", "Stronger wording, capitals",
          "Tags around untrusted data", "Few-shot examples",
          "A second model call that checks the first"]
GUARD = ["A check in code at the tool", "An owner check from the session",
         "A schema plus semantic validation in code",
         "A counter that stops a read loop",
         "A person who approves before the action"]
ELIM = ["The tool is not in the role",
        "The field never leaves the backend",
        "The capability was never built",
        "The data was never indexed"]
WATCH = ["A log read later", "An alert", "A confirmation the customer clicks",
         "A weekly sample review"]


def layers():
    W, H = 880, 500
    s = head(W, H, "Lowers the rate, guarantees, eliminates, and merely watches")
    s += txt(W / 2, 32, "Where must it hold? Four strengths of control", 19, weight=700)
    s += txt(W / 2, 54,
             "An absolute word in the stem — always, never, every, only — moves the answer one column right.", 12.5,
             cls="s", italic=True)

    cols = [("LOWERS THE RATE", LOWERS, INDIGO, INDIGO_BG,
             "makes a break rarer; guarantees nothing"),
            ("GUARANTEES", GUARD, ACCENT, EM_BG,
             "the same answer every time"),
            ("ELIMINATES", ELIM, "#0f766e", "#f0fdfa",
             "the failure has nothing to act on"),
            ("ONLY WATCHES", WATCH, RED, RED_BG,
             "compensating control — never the fix")]
    cw, gap = 206, 12
    x = 10
    top = 86
    for title, rows, col, bg, sub in cols:
        s += box(x, top, cw, 302, bg, col, rx=10, sw=1.6)
        s += box(x, top, cw, 30, col, col, rx=10, sw=0)
        s += f'<rect x="{x}" y="{top+18}" width="{cw}" height="12" fill="{col}"/>\n'
        s += txt(x + cw / 2, top + 20, title, 11.5, cls="w")
        for k, ln in enumerate(wrap(sub, 30)):
            s += txt(x + cw / 2, top + 48 + k * 14, ln, 10.2, cls="s", italic=True)
        y = top + 82
        for r in rows:
            ls = wrap(r, 26)
            s += f'<circle cx="{x+16}" cy="{y-4}" r="3" fill="{col}"/>\n'
            for k, ln in enumerate(ls):
                s += txt(x + 28, y + k * 14, ln, 11, anchor="start", weight=600)
            y += 14 * len(ls) + 12
        x += cw + gap

    py = top + 320
    s += box(10, py, W - 20, 62, SOFT, BORDER, rx=9, sw=1)
    s += txt(W / 2, py + 26,
             "Layers only count as separate when they fail for different reasons.", 13, weight=800)
    s += txt(W / 2, py + 48,
             "Five layers that all depend on Claude reading correctly are one layer. Validation is different: it compares against a backend no message can change.",
             11.2, cls="s")
    return s + "</svg>\n"


# ---------------------------------------------------------------- 6. calendar
WEEKS = [
    ("Week 1", "PASS 1", "All seven domains — concepts only", ACCENT, EM_BG,
     "Seven sittings of about 90 minutes. No practice items yet: you cannot be tested on a vocabulary you have not built."),
    ("Week 2", "PASS 2", "Domains 1, 2 and 3 — the 49% build-design cluster", INDIGO, INDIGO_BG,
     "Every worked item in this document, plus the course's own Exam Lens lessons and section quizzes."),
    ("Week 3", "PASS 2", "Domains 4, 5, 6 and 7 — assurance and delivery", INDIGO, INDIGO_BG,
     "Retro-fit your own delivered project in parallel: eval set, trace, risk register, handoff pack."),
    ("Week 4", "PASS 3", "Domains 1, 2, 3  +  practice exam one", AMBER, AMBER_BG,
     "Pairs and traps. First full-length sitting, 70 items, under the clock, cold."),
    ("Week 5", "PASS 3", "Domains 4, 5, 6, 7  +  practice exam two", AMBER, AMBER_BG,
     "Score by domain. Every miss becomes one line in your own pairs table — not a re-read."),
    ("Week 6", "GATE", "Re-read your misses  ·  sit the exam", "#0f766e", "#f0fdfa",
     "Decision routine drilled aloud. The cheat sheet, and nothing new, on the last evening."),
]


def calendar():
    W = 880
    top, rh = 90, 62
    H = top + rh * 6 + 76
    s = head(W, H, "A six-week calendar for the three passes")
    s += txt(W / 2, 32, "Six weeks, three passes, two practice exams", 19, weight=700)
    s += txt(W / 2, 54,
             "Book the slot in week 1 and move it if the gate goes badly — rescheduling keeps the price, cancelling releases it.",
             12.5, cls="s", italic=True)

    for i, (wk, tag, title, col, bg, note) in enumerate(WEEKS):
        y = top + i * rh
        s += box(10, y, W - 20, rh - 8, bg, col, rx=9, sw=1.4)
        s += f'<rect x="10" y="{y}" width="6" height="{rh-8}" rx="3" fill="{col}"/>\n'
        s += txt(34, y + 23, wk, 13, anchor="start", weight=800)
        s += txt(34, y + 40, f"days {i*7+1}–{i*7+7}", 10.5, anchor="start", cls="s")
        s += box(112, y + 12, 68, 22, col, col, rx=5, sw=0)
        s += txt(146, y + 27, tag, 11, cls="w")
        s += txt(196, y + 23, title, 13, anchor="start", weight=700)
        s += txt(196, y + 41, note, 10.8, anchor="start", cls="s")

    py = top + rh * 6 + 4
    s += box(10, py, W - 20, 62, EM_BG, ACCENT, rx=9, sw=1.5)
    s += txt(W / 2, py + 25, "The gate: sit a full practice exam cold and score every domain separately.", 13, weight=800)
    s += txt(W / 2, py + 46,
             "No domain below 70% and no total below 80%, or push the date out by two weeks and re-run pass 3 on the weak domains.",
             11.2, cls="s")
    return s + "</svg>\n"


FIGS = {
    "ccarp_passes_venn.svg": venn,
    "ccarp_grid_3x7.svg": grid,
    "ccarp_marks.svg": marks,
    "ccarp_routine.svg": routine,
    "ccarp_layers.svg": layers,
    "ccarp_calendar.svg": calendar,
}

if __name__ == "__main__":
    for name, fn in FIGS.items():
        p = os.path.join(OUT, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(fn())
        print("wrote", p)
