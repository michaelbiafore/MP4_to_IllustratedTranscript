#!/usr/bin/env python3
"""
Inline-SVG figures for *Claude Platform & Solution Design: Architect* (Module 1).

The source module draws its diagrams in CSS -- absolutely positioned boxes, flex rows,
`var(--c-*)` colours, and one `<svg>` that holds only the axes while HTML cards float
on top. None of that survives extraction into a document, so the structural diagrams are
rebuilt here as self-contained inline SVG in the transcript's own emerald palette.

Data in, SVG out: every figure is generated from the node/label data the module actually
carries (see `module.json`), so a wording change upstream is a one-line edit here.

Inline SVG must reach pandoc inside a ```{=html} fence or it is smart-quoted and every
<text> element is dropped -- `skilljar_scorm_build_doc.py` does that wrapping.

    from _cpsd_m1_figs import FIGURES
    FIGURES["layers"]   # -> (caption, svg_markup)
"""
from __future__ import annotations

import html as _html

# --- palette: the formatted-transcript emerald theme ------------------------
INK = "#1f2933"
INK_DIM = "#52606d"
INK_DARK = "#0f172a"
ACCENT = "#059669"
BORDER = "#e2e8f0"
SOFT = "#f5f7fa"
BAD = "#b91c1c"
BAD_SOFT = "#fef2f2"
FONT = '-apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif'

# Mean advance width as a fraction of font-size for this stack. Measured by eye
# against a headless render; 0.53 at weight 400, a touch wider when bolded.
_W400 = 0.525
_W600 = 0.555


def _adv(size: float, weight: int) -> float:
    return size * (_W600 if weight >= 600 else _W400)


def wrap(text: str, width_px: float, size: float, weight: int = 400) -> list[str]:
    """Greedy word wrap to a pixel width."""
    per = _adv(size, weight)
    limit = max(1, int(width_px / per))
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if len(trial) <= limit or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def esc(s: str) -> str:
    return _html.escape(s, quote=True)


def text(x, y, s, *, size=13, weight=400, fill=INK, anchor="start",
         spacing=None, upper=False):
    sp = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x}" y="{y}" font-family=\'{FONT}\' font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{sp}>'
            f'{esc(s.upper() if upper else s)}</text>')


def lines(x, y, rows, *, size=13, weight=400, fill=INK, lh=1.38, anchor="start"):
    step = size * lh
    return "".join(text(x, y + i * step, r, size=size, weight=weight, fill=fill,
                        anchor=anchor) for i, r in enumerate(rows))


def rect(x, y, w, h, *, fill=SOFT, stroke=BORDER, rx=8, sw=1, extra=""):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{extra}/>')


def svg(w, h, body, *, label="") -> str:
    aria = f' role="img" aria-label="{esc(label)}"' if label else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'width="100%" style="max-width:{w}px;height:auto;display:block;'
            f'margin:1.4rem auto 0.4rem"{aria}>{body}</svg>')


def arrow_down(x, y1, y2, *, color=BORDER):
    return (f'<path d="M{x} {y1} L{x} {y2 - 7}" stroke="{color}" stroke-width="1.5"/>'
            f'<path d="M{x - 4.5} {y2 - 8} L{x} {y2} L{x + 4.5} {y2 - 8} Z" fill="{color}"/>')


# ---------------------------------------------------------------------------
# Figure 1 -- the three platform layers
# ---------------------------------------------------------------------------

LAYERS = [
    ("Entry points", "Who reaches Claude",
     "What a person or system interacts with directly — the wrappers that "
     "decide who can talk to Claude and how.",
     "claude.ai (web, mobile, desktop) · Claude Code · a custom application on the API"),
    ("Build-time interfaces", "How code reaches Claude",
     "How an engineer programs against Claude — the layer the partner's code "
     "is written to.",
     "The direct API · the SDKs · MCP · the Agent SDK"),
    ("Delivery routes", "Where the request runs",
     "Where API traffic terminates — whose infrastructure the request runs on.",
     "Anthropic directly · AWS Bedrock · GCP Vertex AI · Microsoft Foundry"),
]


def fig_layers() -> str:
    W, PAD, GAP = 820, 18, 14
    body, y = [], 10
    for name, role, desc, examples in LAYERS:
        dl = wrap(desc, W - 2 * PAD - 150, 13)
        el = wrap("Examples: " + examples, W - 2 * PAD - 150, 12)
        h = max(78, 34 + len(dl) * 18 + 6 + len(el) * 17)
        body.append(rect(1, y, W - 2, h, fill=SOFT))
        body.append(f'<rect x="1" y="{y}" width="5" height="{h}" rx="2.5" fill="{ACCENT}"/>')
        body.append(text(PAD + 4, y + 25, name, size=15, weight=600, fill=INK_DARK))
        body.append(text(W - PAD, y + 25, role, size=11, weight=600, fill=ACCENT,
                         anchor="end", spacing="0.04em", upper=True))
        body.append(lines(PAD + 4, y + 47, dl, size=13, fill=INK))
        body.append(lines(PAD + 4, y + 47 + len(dl) * 18 + 6, el, size=12, fill=INK_DIM))
        y += h + GAP
    return svg(W, y - GAP + 10, "".join(body),
               label="The three platform layers: entry points, build-time interfaces, "
                     "delivery routes")


# ---------------------------------------------------------------------------
# Figure 2 -- the seven primitives
# ---------------------------------------------------------------------------

PRIMITIVES = [
    ("Tools", "Act",
     "A function the model can call to take an action or fetch a result from your code."),
    ("MCP", "Connect",
     "A protocol for exposing a set of tools so multiple Claude clients reach the same entry points."),
    ("Subagents", "Isolate / parallelize",
     "Hand a scoped sub-task to a separate context, so work runs in isolation or in parallel."),
    ("Hooks", "Guarantee",
     "Deterministic code that fires on defined events to enforce a rule the model cannot skip."),
    ("Skills", "Package a procedure",
     "A versioned, reusable unit — instructions plus optional scripts — for a repeatable procedure."),
    ("Agent Teams", "Coordinate peers",
     "Multiple agents working as coordinated peers, each owning part of a larger goal."),
    ("Dynamic Workflows", "Compose at runtime",
     "Assemble the steps of a workflow at runtime rather than fixing them in advance."),
]


def fig_primitives() -> str:
    W, COLS, GAP, PAD = 820, 2, 14, 16
    cw = (W - GAP * (COLS - 1)) // COLS
    groups = [PRIMITIVES[i:i + COLS] for i in range(0, len(PRIMITIVES), COLS)]
    body, y = [], 8
    for group in groups:
        # A lone cell on the last row spans the full width, so its text has to be
        # wrapped to that width too -- wrapping to the column width first is what
        # made the odd one out read as a half-empty box.
        width = (cw - 2) if len(group) > 1 else (W - 2)
        row = [(name, job, wrap(desc, width - 2 * PAD, 12.5))
               for name, job, desc in group]
        h = max(30 + 16 + len(dl) * 17 + PAD for _, _, dl in row)
        for i, (name, job, dl) in enumerate(row):
            x = i * (cw + GAP) + 1
            w = width
            body.append(rect(x, y, w, h, fill="#ffffff"))
            body.append(text(x + PAD, y + 22, job, size=10.5, weight=600, fill=ACCENT,
                             spacing="0.06em", upper=True))
            body.append(text(x + PAD, y + 44, name, size=15, weight=600, fill=INK_DARK))
            body.append(lines(x + PAD, y + 64, dl, size=12.5, fill=INK_DIM))
        y += h + GAP
    return svg(W, y - GAP + 8, "".join(body),
               label="Seven AI primitives and the job each one does")


def _is_absent(label: str) -> bool:
    return label.lstrip().lower().startswith("(missing)")


# ---------------------------------------------------------------------------
# Figure 3 -- predictability x autonomy
# ---------------------------------------------------------------------------

QUADRANT = [
    ("Agent", "High autonomy, low predictability. The model owns the trajectory.", 0.07, 0.10),
    ("Workflow", "Predictable shape; bounded model judgment inside each step.", 0.33, 0.40),
    ("Augmented LLM", "High predictability, low autonomy. One bounded model call.", 0.58, 0.70),
]


def fig_quadrant() -> str:
    W, H = 820, 470
    L, R, T, B = 110, W - 30, 34, H - 54
    body = [
        f'<line x1="{L}" y1="{T}" x2="{L}" y2="{B}" stroke="{INK_DIM}" stroke-width="1.5"/>',
        f'<line x1="{L}" y1="{B}" x2="{R}" y2="{B}" stroke="{INK_DIM}" stroke-width="1.5"/>',
        f'<line x1="{(L + R) / 2}" y1="{T}" x2="{(L + R) / 2}" y2="{B}" stroke="{BORDER}" '
        f'stroke-width="1" stroke-dasharray="4 4"/>',
        f'<line x1="{L}" y1="{(T + B) / 2}" x2="{R}" y2="{(T + B) / 2}" stroke="{BORDER}" '
        f'stroke-width="1" stroke-dasharray="4 4"/>',
        text(L - 12, T + 10, "High", size=11, weight=600, fill=INK_DIM, anchor="end",
             spacing="0.04em", upper=True),
        text(L - 12, B - 2, "Low", size=11, weight=600, fill=INK_DIM, anchor="end",
             spacing="0.04em", upper=True),
        text(L, T - 14, "Model autonomy", size=11, weight=600, fill=ACCENT,
             spacing="0.06em", upper=True),
        text(L, B + 28, "Low predictability", size=11, weight=600, fill=INK_DIM,
             spacing="0.06em", upper=True),
        text(R, B + 28, "High predictability", size=11, weight=600, fill=INK_DIM,
             anchor="end", spacing="0.06em", upper=True),
    ]
    cw = 250
    for name, desc, fx, fy in QUADRANT:
        x = L + (R - L - cw) * fx / 0.58 * 0.58 + (R - L) * fx * 0.35
        x = min(L + 14 + (R - L - cw - 28) * (fx / 0.58), R - cw - 14)
        y = T + (B - T - 86) * fy
        dl = wrap(desc, cw - 28, 12.5)
        h = 32 + len(dl) * 17 + 12
        body.append(rect(x, y, cw, h, fill="#ffffff", sw=1.5))
        body.append(text(x + 14, y + 23, name, size=14.5, weight=600, fill=ACCENT))
        body.append(lines(x + 14, y + 42, dl, size=12.5, fill=INK))
    return svg(W, H, "".join(body),
               label="Augmented LLM, workflow and agent plotted against predictability "
                     "and model autonomy")


# ---------------------------------------------------------------------------
# Figure 4 -- the regional-bank proposal, annotated
# ---------------------------------------------------------------------------

BANK = [
    ("Claude Code on branch laptops (per-branch CLAUDE.md)",
     "Engineering entry point for an operational workflow",
     "Branch staff do not run terminals; the entry point is mismatched with the user"),
    ("MCP servers: customer database, appointment system, policy corpus",
     "MCP earns its place only when reused across clients",
     "No other Claude clients existed in this bank"),
    ("Subagents run compliance checks on every interaction",
     "Compliance assigned to the weakest deterministic guarantee",
     "High-consequence path should not run on subagents"),
]


def fig_bank() -> str:
    W, NODE_W, PAD = 820, 430, 16
    body, y = [], 10
    for i, (node, head, detail) in enumerate(BANK):
        nl = wrap(node, NODE_W - 2 * PAD, 13, 600)
        hl = wrap(head, W - NODE_W - 46, 12.5, 600)
        dl = wrap(detail, W - NODE_W - 46, 12)
        nh = 18 + len(nl) * 18 + 14
        ah = 4 + len(hl) * 17 + len(dl) * 16
        h = max(nh, ah + 8)
        body.append(rect(1, y, NODE_W, h, fill=SOFT))
        body.append(lines(PAD + 4, y + 26, nl, size=13, weight=600, fill=INK_DARK))
        ax = NODE_W + 30
        body.append(f'<path d="M{NODE_W + 8} {y + h / 2} L{ax - 6} {y + h / 2}" '
                    f'stroke="{BAD}" stroke-width="1.5" stroke-dasharray="3 3"/>')
        body.append(f'<circle cx="{NODE_W + 8}" cy="{y + h / 2}" r="3" fill="{BAD}"/>')
        body.append(lines(ax, y + 20, hl, size=12.5, weight=600, fill=BAD))
        body.append(lines(ax, y + 20 + len(hl) * 17 + 2, dl, size=12, fill=INK_DIM))
        if i < len(BANK) - 1:
            body.append(arrow_down(NODE_W / 2, y + h + 2, y + h + 26))
        y += h + 28
    return svg(W, y - 10, "".join(body),
               label="The proposed regional-bank architecture with the three design "
                     "mistakes annotated")


# ---------------------------------------------------------------------------
# Figures 5 & 6 -- the two critique diagrams (numbered, unmarked)
# ---------------------------------------------------------------------------

def _numbered_flow(main: list[str], side: list[str], W=820, label="") -> str:
    NODE_W = 520 if side else W - 2
    PAD = 16
    body, y, n = [], 10, 0
    for i, t in enumerate(main):
        n += 1
        tl = wrap(t, NODE_W - 2 * PAD - 34, 13)
        h = 16 + len(tl) * 18 + 14
        # An element the design is missing is drawn as an absence: dashed, dimmed.
        absent = _is_absent(t)
        body.append(rect(1, y, NODE_W, h, fill="#ffffff",
                         extra=' stroke-dasharray="5 4"' if absent else ""))
        body.append(f'<circle cx="{PAD + 12}" cy="{y + h / 2}" r="12" fill="{SOFT}" '
                    f'stroke="{BORDER}"{" stroke-dasharray=\'4 3\'" if absent else ""}/>')
        body.append(text(PAD + 12, y + h / 2 + 4.5, str(n), size=12, weight=600,
                         fill=ACCENT, anchor="middle"))
        body.append(lines(PAD + 34, y + 24, tl, size=13,
                          fill=INK_DIM if absent else INK))
        if i < len(main) - 1:
            body.append(arrow_down(NODE_W / 2, y + h + 2, y + h + 24))
        y += h + 26
    if side:
        sx, sw_ = NODE_W + 34, W - NODE_W - 36
        sy = 10
        body.append(text(sx, sy + 2, "Also in the design", size=10.5, weight=600,
                         fill=INK_DIM, spacing="0.06em", upper=True))
        sy += 18
        for t in side:
            n += 1
            tl = wrap(t, sw_ - 2 * PAD - 30, 12.5)
            h = 14 + len(tl) * 17 + 12
            body.append(rect(sx, sy, sw_, h, fill=SOFT))
            body.append(f'<circle cx="{sx + PAD + 6}" cy="{sy + h / 2}" r="11" '
                        f'fill="#ffffff" stroke="{BORDER}"/>')
            body.append(text(sx + PAD + 6, sy + h / 2 + 4, str(n), size=11.5, weight=600,
                             fill=ACCENT, anchor="middle"))
            body.append(lines(sx + PAD + 24, sy + 22, tl, size=12.5, fill=INK))
            sy += h + 12
        y = max(y, sy + 10)
    return svg(W, y - 10, "".join(body), label=label)


def fig_orchestration() -> str:
    return _numbered_flow(
        ["Orchestrator decomposes the corpus into per-document units",
         "Subagents run in parallel, each returns a verdict",
         "Synthesis sums returned verdicts into a report",
         "Irreversible action (auto-archive) taken with no human gate"],
        ["No retry or gap-flag on a failed subagent",
         "Shared trace ID propagated to every subagent"],
        label="A six-element fan-out orchestration design, numbered for critique")


def fig_routing() -> str:
    return _numbered_flow(
        ["Intent classifier (Claude call)",
         'Retrieval over "Order Status Index"',
         'Retrieval over "Product Manual Corpus"',
         "Agent loop with tool entry point: refund, cancel, update-address",
         "(missing) Escalation path to human agent",
         "Response composer (Claude call)"],
        [],
        label="A six-element customer-service routing architecture, numbered for critique")


FIGURES = {
    "layers": ("The three platform layers. Each answers a different question, and a "
               "piece of the platform belongs to exactly one of them.", fig_layers),
    "primitives": ("The seven primitives an architect assembles solutions from, each "
                   "labelled with the job it does.", fig_primitives),
    "quadrant": ("Augmented LLM, workflow and agent are points on a spectrum, plotted "
                 "against predictability and how much of the trajectory the model owns.",
                 fig_quadrant),
    "bank": ("The regional-bank operations assistant as proposed, with the three "
             "failure mechanisms annotated against the layer each one sits in.", fig_bank),
    "orchestration": ("The fan-out orchestration design as submitted — four pipeline "
                      "steps plus two design properties, numbered for critique.",
                      fig_orchestration),
    "routing": ("The proposed customer-service routing architecture, numbered for "
                "critique. One element is drawn as absent on purpose.", fig_routing),
}


def render(name: str) -> tuple[str, str]:
    caption, fn = FIGURES[name]
    return caption, fn()


if __name__ == "__main__":
    import sys
    from pathlib import Path
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "scratch/cpsd/figs_preview.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    parts = ['<meta charset="utf-8"><style>body{font-family:' + FONT +
             ';max-width:880px;margin:0 auto;padding:2rem;font-size:17px;color:' + INK +
             '}figcaption{color:' + INK_DIM + ';font-size:.85rem;margin-bottom:2rem}</style>']
    for key in FIGURES:
        cap, markup = render(key)
        parts.append(f"<h3>{key}</h3>{markup}<figcaption>{esc(cap)}</figcaption>")
    out.write_text("\n".join(parts), encoding="utf-8")
    print(f"wrote {out}")
