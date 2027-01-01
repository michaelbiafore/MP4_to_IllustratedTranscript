#!/usr/bin/env python3
"""
Figures for Output/Formatted/Kane_CCAR-P_Coverage.html.

Three inline SVGs, written to scratch/ for _kane_ccarp_assemble.py to splice:
  kane_weights.svg  - Kane's item distribution against the published blueprint
  kane_lessons.svg  - Anthropic's own prep-course teaching minutes per lesson
  kane_gapgrid.svg  - verified coverage grid: Kane topic x our three corpus parts

Edit the data tables below and re-run. House palette matches
Refs/ccarp_strategy_boxes.html.
"""
from __future__ import annotations
import pathlib

OUT = pathlib.Path("scratch")
OUT.mkdir(exist_ok=True)

ACCENT = "#059669"
INDIGO = "#4338ca"
RED = "#dc2626"
AMBER = "#d97706"
SLATE = "#64748b"
TEXT = "#0f172a"
DIM = "#475569"
BORDER = "#cbd5e1"
SOFT = "#f8fafc"
FONT = ('font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,'
        'Helvetica Neue,Arial,sans-serif"')
APOS = "&#8217;"

# ---------------------------------------------------------------- figure 1
# domain, short label, blueprint weight %, Kane items (of 210)
WEIGHTS = [
    (1, "Solution Design", 17, 39),
    (2, "Models / Prompting", 13, 27),
    (3, "Integration", 19, 45),
    (4, "Evaluation", 16, 36),
    (5, "Governance", 14, 33),
    (6, "Stakeholder", 14, 15),
    (7, "Dev Productivity", 7, 15),
]


def fig_weights() -> str:
    W, H = 1000, 488
    x0, y0 = 232, 96
    rowh = 50
    scale = 7.3
    s = []
    s.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
             'role="img" aria-label="Kane item distribution against the CCAR-P blueprint" %s>'
             % (W, H, FONT))
    s.append('<rect width="%d" height="%d" fill="#ffffff"/>' % (W, H))
    s.append('<text x="24" y="32" font-size="17" font-weight="700" fill="%s">'
             'Where the practice pack puts its items, against the published blueprint</text>' % TEXT)
    s.append('<text x="24" y="54" font-size="12.5" fill="%s">'
             'Upper bar: Exam Guide v1.0 weight. Lower bar: share of the 210 pack items. '
             'All three tests have an identical distribution.</text>' % DIM)
    for pp in range(0, 25, 5):
        gx = x0 + pp * scale
        s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="%s" stroke-width="1" '
                 'stroke-dasharray="2 3"/>'
                 % (gx, y0 - 10, gx, y0 + len(WEIGHTS) * rowh - 12, BORDER))
        s.append('<text x="%.1f" y="%d" font-size="10.5" fill="%s" text-anchor="middle">%d%%</text>'
                 % (gx, y0 - 16, SLATE, pp))
    for i, (d, lab, bp, n) in enumerate(WEIGHTS):
        y = y0 + i * rowh
        kp = n / 210 * 100
        ratio = kp / bp
        off = ratio < 0.7 or ratio > 1.3
        col = RED if off else ACCENT
        s.append('<text x="%d" y="%d" font-size="13" font-weight="600" fill="%s" '
                 'text-anchor="end">D%d &#183; %s</text>' % (x0 - 14, y + 13, TEXT, d, lab))
        s.append('<rect x="%d" y="%d" width="%.1f" height="13" rx="2.5" fill="%s" opacity="0.85"/>'
                 % (x0, y - 2, bp * scale, INDIGO))
        s.append('<text x="%.1f" y="%d" font-size="11" fill="%s">%d%%</text>'
                 % (x0 + bp * scale + 7, y + 9, INDIGO, bp))
        s.append('<rect x="%d" y="%d" width="%.1f" height="13" rx="2.5" fill="%s" opacity="0.9"/>'
                 % (x0, y + 14, kp * scale, col))
        s.append('<text x="%.1f" y="%d" font-size="11" fill="%s">%.1f%% &#183; %d items</text>'
                 % (x0 + kp * scale + 7, y + 25, col, kp, n))
        if off:
            s.append('<text x="%d" y="%d" font-size="12.5" font-weight="700" fill="%s">'
                     '%.2f&#215; the published weight</text>' % (x0 + 320, y + 19, RED, ratio))
    ly = y0 + len(WEIGHTS) * rowh + 16
    s.append('<rect x="%d" y="%d" width="13" height="13" rx="2.5" fill="%s" opacity="0.85"/>'
             % (x0, ly, INDIGO))
    s.append('<text x="%d" y="%d" font-size="12" fill="%s">Exam Guide v1.0 weight</text>'
             % (x0 + 20, ly + 11, DIM))
    s.append('<rect x="%d" y="%d" width="13" height="13" rx="2.5" fill="%s" opacity="0.9"/>'
             % (x0 + 190, ly, ACCENT))
    s.append('<text x="%d" y="%d" font-size="12" fill="%s">Share of the 210 pack items</text>'
             % (x0 + 210, ly + 11, DIM))
    s.append('</svg>')
    return "\n".join(s)


# ---------------------------------------------------------------- figure 2
# lesson title, minutes, domains served, their combined blueprint weight
LESSONS = [
    ("Claude Platform &amp; Solution Design", 238, "D1 + D2", "30%"),
    ("Stakeholder Engagement, Lifecycle &amp; GTM", 178, "D6", "14%"),
    ("Enterprise Integration &amp; Production", 158, "D3", "19%"),
    ("Responsible AI, Safety &amp; Risk", 114, "D5", "14%"),
    ("Team Enablement &amp; Operational Productivity", 45, "D7", "7%"),
]


def fig_lessons() -> str:
    W, H = 1000, 352
    x0, y0 = 352, 96
    rowh = 42
    scale = 1.30
    total = sum(m for _, m, _, _ in LESSONS)
    s = []
    s.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
             'role="img" aria-label="Anthropic prep-course teaching minutes per lesson" %s>'
             % (W, H, FONT))
    s.append('<rect width="%d" height="%d" fill="#ffffff"/>' % (W, H))
    s.append('<text x="24" y="32" font-size="17" font-weight="700" fill="%s">'
             'Anthropic%ss own preparation course: teaching minutes per lesson</text>'
             % (TEXT, APOS))
    s.append('<text x="24" y="54" font-size="12.5" fill="%s">'
             'Five lessons, %d minutes. The blueprint weight of the domain each lesson serves '
             'is shown on the right.</text>' % (DIM, total))
    s.append('<text x="24" y="76" font-size="12.5" font-weight="600" fill="%s">'
             'No lesson is dedicated to Domain 4 (Evaluation, Testing &amp; Optimization) '
             '&#8212; 16%% of the paper.</text>' % RED)
    for i, (lab, mins, dom, bp) in enumerate(LESSONS):
        y = y0 + i * rowh
        share = mins / total * 100
        col = AMBER if dom == "D6" else ACCENT
        s.append('<text x="%d" y="%d" font-size="12.5" fill="%s" text-anchor="end">%s</text>'
                 % (x0 - 14, y + 15, TEXT, lab))
        s.append('<rect x="%d" y="%d" width="%.1f" height="18" rx="3" fill="%s" opacity="0.88"/>'
                 % (x0, y + 2, mins * scale, col))
        s.append('<text x="%d" y="%d" font-size="12" font-weight="700" fill="#ffffff">%d min</text>'
                 % (x0 + 9, y + 16, mins))
        s.append('<text x="%.1f" y="%d" font-size="11.5" fill="%s">%.0f%% of teaching time</text>'
                 % (x0 + mins * scale + 9, y + 16, SLATE, share))
        s.append('<text x="%d" y="%d" font-size="12" font-weight="600" fill="%s" '
                 'text-anchor="end">%s &#183; %s of the paper</text>'
                 % (W - 24, y + 16, INDIGO, dom, bp))
    s.append('<text x="24" y="%d" font-size="12.5" fill="%s">'
             'The Stakeholder lesson is the second longest at 24%% of teaching time. '
             'The practice pack gives that domain 7.1%% of its items.</text>'
             % (y0 + len(LESSONS) * rowh + 24, DIM))
    s.append('</svg>')
    return "\n".join(s)


# ---------------------------------------------------------------- figure 3
# topic, Kane questions, strategy-doc hits, course hits, book hits
GAPS = [
    ("Secrets manager / credential vault", 3, 0, 0, 0),
    ("Compliance Activity Feed", 4, 0, 0, 0),
    ("Service tiers / best-effort capacity", 7, 0, 0, 1),
    ("Tool search tool / deferred tool loading", 7, 0, 0, 2),
    ("Subagent context isolation", 8, 0, 1, 1),
    ("Cross-session messaging", 3, 1, 0, 1),
    ("OpenTelemetry spans / trace export", 13, 0, 1, 2),
    ("MCP connector (managed, server-side)", 9, 0, 0, 3),
    ("Approval-gate failure taxonomy", 11, 0, 0, 2),
]


def fig_gapgrid() -> str:
    cols = ["Strategy document", "Course transcripts", "Book documents"]
    W, H = 1000, 428
    x0, y0 = 392, 122
    cw, rh = 150, 30
    s = []
    s.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
             'role="img" aria-label="Coverage grid of pack topics against our corpus" %s>'
             % (W, H, FONT))
    s.append('<rect width="%d" height="%d" fill="#ffffff"/>' % (W, H))
    s.append('<text x="24" y="32" font-size="17" font-weight="700" fill="%s">'
             'Nine topics the pack tests that our corpus barely holds</text>' % TEXT)
    s.append('<text x="24" y="54" font-size="12.5" fill="%s">'
             'Cell value: matches for a deliberately generous, neutrally worded probe. '
             'Red = none at all; amber = three or fewer.</text>' % DIM)
    s.append('<text x="24" y="74" font-size="12.5" fill="%s">'
             'The left column counts how many of the 210 pack questions turn on the topic.</text>'
             % DIM)
    s.append('<text x="%d" y="%d" font-size="11.5" font-weight="700" fill="%s" '
             'text-anchor="end">pack questions</text>' % (x0 - 50, y0 - 22, INDIGO))
    for j, c in enumerate(cols):
        cx = x0 + j * cw + cw / 2
        s.append('<text x="%.1f" y="%d" font-size="11.5" font-weight="700" fill="%s" '
                 'text-anchor="middle">%s</text>' % (cx, y0 - 22, SLATE, c))
    for i, (lab, nq, a, b, c) in enumerate(GAPS):
        y = y0 + i * rh
        s.append('<text x="%d" y="%d" font-size="12.5" fill="%s" text-anchor="end">%s</text>'
                 % (x0 - 92, y + 15, TEXT, lab))
        s.append('<rect x="%d" y="%d" width="34" height="20" rx="4" fill="%s" opacity="0.12"/>'
                 % (x0 - 84, y + 1, INDIGO))
        s.append('<text x="%d" y="%d" font-size="12" font-weight="700" fill="%s" '
                 'text-anchor="middle">%d</text>' % (x0 - 67, y + 15, INDIGO, nq))
        for j, v in enumerate((a, b, c)):
            cx = x0 + j * cw
            if v == 0:
                fill, fg, op = RED, "#ffffff", "0.88"
            elif v <= 3:
                fill, fg, op = AMBER, "#ffffff", "0.88"
            else:
                fill, fg, op = SOFT, DIM, "1"
            s.append('<rect x="%d" y="%d" width="%d" height="20" rx="4" fill="%s" '
                     'opacity="%s" stroke="%s" stroke-width="0.8"/>'
                     % (cx + 6, y + 1, cw - 12, fill, op, BORDER))
            txt = "none" if v == 0 else str(v)
            s.append('<text x="%.1f" y="%d" font-size="11.5" font-weight="600" fill="%s" '
                     'text-anchor="middle">%s</text>' % (cx + cw / 2, y + 15, fg, txt))
    s.append('<text x="24" y="%d" font-size="12.5" fill="%s">'
             'Every zero in the Strategy-document column is a topic absent from the one '
             'artefact the candidate studies from daily.</text>'
             % (y0 + len(GAPS) * rh + 24, DIM))
    s.append('</svg>')
    return "\n".join(s)


def main() -> None:
    for name, fn in (("kane_weights", fig_weights),
                     ("kane_lessons", fig_lessons),
                     ("kane_gapgrid", fig_gapgrid)):
        p = OUT / ("%s.svg" % name)
        p.write_text(fn(), encoding="utf-8")
        print("wrote %s  (%s bytes)" % (p, format(p.stat().st_size, ",")))


if __name__ == "__main__":
    main()
