"""Generate the coverage grid for Filling_CCAR-P_Gaps_02.

Seven rows: Domain 3's five concerns, plus the evaluation-method and
adversarial-safety gaps. Seven columns: one per book. Edit GRID and re-run.

Output: scratch/ccarp_gapfill_grid.svg  (inline-embeddable, no external refs)
"""
import os

BOOKS = [
    "Practical\nMCP Security",
    "Authorization\nin Action",
    "Building Reliable\nAI Systems",
    "Hacking AI",
    "Securing\nNHI for AI",
    "Autonomous\nSupply Chain",
    "The AI Cost\nPlaybook",
]

ROWS = [
    ("D3 · 1", "Getting evidence in — retrieval"),
    ("D3 · 2", "Letting the model act — tools, MCP"),
    ("D3 · 3", "Authority at the boundary"),
    ("D3 · 4", "The economics of the path"),
    ("D3 · 5", "Knowing what happened"),
    ("D4", "Evaluation method"),
    ("D5", "Adversarial safety"),
]

# 0 = nothing, 1 = some, 2 = strong, 3 = full
GRID = [
    [1, 3, 3, 1, 2, 1, 2],
    [3, 2, 2, 2, 1, 2, 2],
    [3, 3, 0, 1, 2, 2, 0],
    [1, 1, 2, 0, 1, 0, 3],
    [3, 1, 2, 1, 2, 1, 2],
    [1, 1, 2, 2, 3, 2, 1],
    [3, 1, 0, 3, 2, 2, 0],
]

FILL = {0: "#f5f7fa", 1: "#a7f3d0", 2: "#34d399", 3: "#059669"}
INK = {0: "#94a3b8", 1: "#065f46", 2: "#064e3b", 3: "#ffffff"}
WORD = {0: "—", 1: "some", 2: "strong", 3: "full"}

LBL_W = 272          # left label gutter
COL_W = 96
ROW_H = 44
HEAD_H = 56
PAD = 16
LEGEND_H = 46

W = LBL_W + COL_W * len(BOOKS) + PAD * 2
H = PAD + HEAD_H + ROW_H * len(ROWS) + LEGEND_H + PAD

FONT = ('-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, '
        'Helvetica, Arial, sans-serif')


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def build():
    o = []
    o.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'width="100%" role="img" '
        f'aria-label="Coverage grid: Domain 3 concerns and two further gaps '
        f'against seven books">'
    )
    o.append(f'<style>text{{font-family:{FONT}}}</style>')
    o.append(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')

    x0 = PAD + LBL_W
    y0 = PAD + HEAD_H

    # column headers
    for c, name in enumerate(BOOKS):
        cx = x0 + c * COL_W + COL_W / 2
        lines = name.split("\n")
        base = PAD + HEAD_H - 10 - (len(lines) - 1) * 13
        for i, ln in enumerate(lines):
            o.append(
                f'<text x="{cx:.1f}" y="{base + i * 13}" font-size="11.5" '
                f'font-weight="600" fill="#0f172a" text-anchor="middle">'
                f'{esc(ln)}</text>'
            )

    # rows
    for r, (tag, label) in enumerate(ROWS):
        ry = y0 + r * ROW_H
        band = "#ffffff" if r % 2 == 0 else "#fbfdfc"
        o.append(f'<rect x="{PAD}" y="{ry}" width="{W - PAD * 2}" '
                 f'height="{ROW_H}" fill="{band}"/>')
        o.append(
            f'<text x="{PAD + 4}" y="{ry + ROW_H / 2 + 4.5:.1f}" '
            f'font-size="12" font-weight="700" fill="#059669">{esc(tag)}</text>'
        )
        o.append(
            f'<text x="{PAD + 66}" y="{ry + ROW_H / 2 + 4.5:.1f}" '
            f'font-size="12.5" fill="#1f2933">{esc(label)}</text>'
        )
        for c in range(len(BOOKS)):
            v = GRID[r][c]
            cx = x0 + c * COL_W
            o.append(
                f'<rect x="{cx + 5}" y="{ry + 5}" width="{COL_W - 10}" '
                f'height="{ROW_H - 10}" rx="5" fill="{FILL[v]}" '
                f'stroke="#e2e8f0" stroke-width="1"/>'
            )
            o.append(
                f'<text x="{cx + COL_W / 2:.1f}" '
                f'y="{ry + ROW_H / 2 + 4:.1f}" font-size="11" '
                f'font-weight="600" fill="{INK[v]}" text-anchor="middle">'
                f'{esc(WORD[v])}</text>'
            )

    # grid rules
    gy1 = y0
    gy2 = y0 + ROW_H * len(ROWS)
    o.append(f'<line x1="{PAD}" y1="{gy1}" x2="{W - PAD}" y2="{gy1}" '
             f'stroke="#059669" stroke-width="2"/>')
    o.append(f'<line x1="{PAD}" y1="{gy2}" x2="{W - PAD}" y2="{gy2}" '
             f'stroke="#e2e8f0" stroke-width="1"/>')

    # legend
    ly = gy2 + 28
    o.append(f'<text x="{PAD + 4}" y="{ly + 4}" font-size="11.5" '
             f'fill="#52606d">Depth of treatment:</text>')
    lx = PAD + 140
    for v in (0, 1, 2, 3):
        o.append(f'<rect x="{lx}" y="{ly - 10}" width="16" height="14" rx="3" '
                 f'fill="{FILL[v]}" stroke="#e2e8f0"/>')
        txt = {0: "nothing", 1: "some", 2: "strong", 3: "full mechanism"}[v]
        o.append(f'<text x="{lx + 22}" y="{ly + 2}" font-size="11.5" '
                 f'fill="#52606d">{esc(txt)}</text>')
        lx += 26 + len(txt) * 6.6 + 18

    o.append('</svg>')
    return "\n".join(o)


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(here, "scratch", "ccarp_gapfill_grid.svg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(build())
    print("wrote", out)
