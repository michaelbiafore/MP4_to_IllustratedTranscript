"""Generate the two inline SVG diagrams for the CCAR-P "conceptual frameworks" section
of Claude_Architect_Foundations_versus_Professional_03.md.

Diagram 1: the enterprise Claude deployment drawn as a STAMP hierarchical control
           structure, with a right-hand gutter mapping each boundary to the CCAR-P
           domain that examines it.
Diagram 2: the STPA-Sec cascade (losses -> hazards -> UCAs -> loss scenarios ->
           constraints), with what the exam asks at each step.

Emerald theme, system font stack, no external references.  Writes two .svg fragments
to scratch/ for inspection and prints both so they can be pasted into the document.
"""
import os

ACCENT = "#059669"
TEXT = "#1f2933"
DARK = "#0f172a"
DIM = "#52606d"
SOFT = "#f5f7fa"
BORDER = "#e2e8f0"
FONT = ('-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, '
        'sans-serif')
MONO = '"SF Mono", "Fira Code", Consolas, monospace'

W = 860
BOX_W = 568          # main control-structure column
GUT_X = 600          # gutter (domain badges) starts here
GUT_W = W - GUT_X


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def txt(x, y, s, size=12, fill=TEXT, weight="normal", anchor="start",
        family=FONT, style="normal", spacing=None):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    w = f' font-weight="{weight}"' if weight != "normal" else ""
    st = f' font-style="{style}"' if style != "normal" else ""
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
            f'fill="{fill}"{w}{a}{st}{ls}>{esc(s)}</text>')


def rect(x, y, w, h, fill=SOFT, stroke=BORDER, rx=6, sw=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


# ---------------------------------------------------------------- diagram 1

#   (band title, [body lines], note)   note = emphasised third line or None
BANDS = [
    ("L1  GOVERNANCE",
     ["regulator · compliance · security review · sponsor",
      "process model: risk appetite, obligations, budget"],
     None),
    ("L2  ARCHITECT / OWNING TEAM",
     ["process model: what the system does, what it costs,",
      "what it is allowed to touch, who is on call"],
     "[human controllers — analysed with the same four conditions]"),
    ("L3  ORCHESTRATOR / PLATFORM LAYER",
     ["routing · cache policy · budgets · retries · tool mediation",
      "process model: session state, capability labels, quota"],
     "the only actuator on the context window"),
    ("L4  MODEL CALLS · SUB-AGENTS",
     ["process model = THE WINDOW. No internal seams.",
      "feedback path of its own: NONE — it senses only what L3 assembled"],
     None),
    ("L5  TOOLS · MCP SERVERS · RETRIEVAL",
     ["process model: each tool's own narrow view of its target",
      "capability labels live here, or nowhere"],
     "[leaf controllers]"),
    ("L6  SYSTEMS OF RECORD",
     ["ledger · CRM · customer data · document store · CI",
      "the controlled process: where money and records actually move"],
     None),
]

#   (control actions down, feedback up)
ARROWS = [
    (["policy · risk appetite · budget",
      "\"this capability may exist\""],
     ["audit findings · incidents",
      "spend · adoption"]),
    (["ADRs · SLOs · error budget · eval suite",
      "tool admission · allowlists · prompts"],
     ["eval scores · cost per task",
      "p95 latency · pages"]),
    (["assemble window · route to a model · cache",
      "set max_tokens · gate a call · time out · kill"],
     ["stop_reason · token counts",
      "tool results · traces"]),
    (["tool_use blocks · plans · generated text"],
     ["tool results, relayed by L3"]),
    (["writes · queries · payments · shell · HTTP"],
     ["success / failure · returned data"]),
]

#   gutter: (domain label, weight, what is examined at this boundary)
GUTTER = [
    ("D5 + D6", "14% + 14%",
     ["Governance, Safety & Risk;", "Stakeholder & Lifecycle — who",
      "is owed what, and who decides"]),
    ("D1", "17%",
     ["Solution Design — the shape of", "the path, and which constraint",
      "is tight"]),
    ("D2", "13%",
     ["Models, Prompting & Context —", "routing, caching, what goes",
      "into the window"]),
    ("D3", "19%",
     ["Integration — what crosses", "this boundary, under whose",
      "authority, over which transport"]),
    ("D4 ↑", "16%",
     ["Evaluation & Testing lives on", "the upward arrows: every one",
      "is an instrument"]),
]


def diagram1():
    pad = 14
    band_h, gap = 70, 78
    y = 34
    out = []
    bands_y = []
    for i, (title, lines, note) in enumerate(BANDS):
        h = band_h + (16 if note else 0)
        bands_y.append((y, h))
        y += h + (gap if i < len(BANDS) - 1 else 0)
    total_h = y + 56   # room for the disturbance note

    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {total_h}" '
               f'width="100%" role="img" '
               f'aria-label="The enterprise Claude deployment drawn as a hierarchical '
               f'control structure, with each boundary mapped to the CCAR-P domain '
               f'that examines it">')
    out.append('<defs>'
               f'<marker id="ca" viewBox="0 0 10 10" refX="8" refY="5" '
               f'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
               f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{ACCENT}"/></marker>'
               f'<marker id="fb" viewBox="0 0 10 10" refX="8" refY="5" '
               f'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
               f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{DIM}"/></marker>'
               '</defs>')
    out.append(f'<rect x="0" y="0" width="{W}" height="{total_h}" fill="#ffffff"/>')

    # column headings
    out.append(txt(0, 16, "CONTROL STRUCTURE", 11, DIM, "bold", spacing="0.08em"))
    out.append(txt(GUT_X, 16, "WHERE IT IS EXAMINED", 11, DIM, "bold",
                   spacing="0.08em"))

    for i, ((title, lines, note), (by, bh)) in enumerate(zip(BANDS, bands_y)):
        emphasis = i in (2, 3)     # L3 and L4 carry the load
        out.append(rect(0, by, BOX_W, bh, SOFT,
                        ACCENT if emphasis else BORDER, sw=2 if emphasis else 1))
        out.append(f'<rect x="0" y="{by}" width="4" height="{bh}" rx="2" '
                   f'fill="{ACCENT if emphasis else BORDER}"/>')
        ty = by + 20
        out.append(txt(pad, ty, title, 12.5, DARK, "bold"))
        for ln in lines:
            ty += 15
            out.append(txt(pad, ty, ln, 11.5, TEXT))
        if note:
            ty += 16
            out.append(txt(pad, ty, note, 11, ACCENT, "bold", style="italic"))

    # arrows between bands
    for i, (cas, fbs) in enumerate(ARROWS):
        y0 = bands_y[i][0] + bands_y[i][1]
        y1 = bands_y[i + 1][0]
        mid = y0 + 10
        out.append(f'<line x1="62" y1="{y0 + 4}" x2="62" y2="{y1 - 6}" '
                   f'stroke="{ACCENT}" stroke-width="2" marker-end="url(#ca)"/>')
        out.append(f'<line x1="{BOX_W - 62}" y1="{y1 - 4}" x2="{BOX_W - 62}" '
                   f'y2="{y0 + 6}" stroke="{DIM}" stroke-width="2" '
                   f'stroke-dasharray="4 3" marker-end="url(#fb)"/>')
        ly = mid + 4
        out.append(txt(74, ly, "CONTROL ACTION", 9.5, ACCENT, "bold",
                       spacing="0.06em"))
        out.append(txt(BOX_W - 74, ly, "FEEDBACK", 9.5, DIM, "bold",
                       anchor="end", spacing="0.06em"))
        for j, ln in enumerate(cas):
            out.append(txt(74, ly + 15 + j * 14, ln, 11, TEXT))
        for j, ln in enumerate(fbs):
            out.append(txt(BOX_W - 74, ly + 15 + j * 14, ln, 11, DIM,
                           anchor="end"))

    # gutter badges, centred on each boundary
    for i, (dom, wgt, lines) in enumerate(GUTTER):
        y0 = bands_y[i][0] + bands_y[i][1]
        y1 = bands_y[i + 1][0]
        bh = 66
        by = (y0 + y1) / 2 - bh / 2
        out.append(rect(GUT_X, by, GUT_W, bh, "#ffffff", BORDER, rx=5, dash="3 3"))
        out.append(txt(GUT_X + 12, by + 19, dom, 12, ACCENT, "bold"))
        out.append(txt(GUT_X + GUT_W - 12, by + 19, wgt, 11, DIM, anchor="end"))
        for j, ln in enumerate(lines):
            out.append(txt(GUT_X + 12, by + 34 + j * 13, ln, 10.5, TEXT))

    # disturbances
    dy = bands_y[-1][0] + bands_y[-1][1] + 26
    out.append(f'<line x1="62" y1="{dy + 6}" x2="62" y2="{dy - 10}" '
               f'stroke="{DIM}" stroke-width="2" stroke-dasharray="4 3" '
               f'marker-end="url(#fb)"/>')
    out.append(txt(74, dy, "DISTURBANCES  retrieved documents · a model "
                            "version change · a schema change upstream · "
                            "attacker-chosen text", 11, DIM, "bold"))
    out.append(txt(74, dy + 15, "An adversary is a disturbance that chooses its "
                                "own value. That single sentence is the whole of "
                                "STPA-Sec.", 11, TEXT, style="italic"))
    out.append('</svg>')
    return "\n".join(out)


# ---------------------------------------------------------------- diagram 2

CASCADE = [
    ("LOSSES", "what stakeholders will not accept",
     ["\"a customer is refunded twice\"  ·  \"regulated data leaves the",
      "boundary\"  ·  \"the quarter's spend doubles with no quality gain\""],
     "Domain 6 asks you to state these before designing. A stem that "
     "names no loss is a discovery question."),
    ("HAZARDS", "system states in which a loss becomes possible",
     ["an agent holds a tool whose blast radius exceeds its task  ·  the",
      "orchestrator's capability labels disagree with reality"],
     "Domain 5. Note the subject: a state of the system, not an event "
     "and not an attacker."),
    ("UNSAFE CONTROL ACTIONS", "four questions per arrow, mechanically",
     ["not provided  ·  provided  ·  wrong timing or sequence  ·",
      "wrong duration"],
     "This is the generator. Four questions × every downward arrow "
     "produces the intervention-shaped items."),
    ("LOSS SCENARIOS", "why would the controller do that?",
     ["inadequate control algorithm · inadequate process model · missing",
      "feedback · inadequate actuation · delay · disturbance · conflict"],
     "Seven causal factors, fixed list. These are the diagnosis-shaped "
     "items — \"what is the root cause?\""),
    ("CONSTRAINTS", "what must be true, written as a requirement",
     ["\"the orchestrator shall attach allowed tools, data scope and rate",
      "limit to every delegation\"  —  enforceable, testable, ownable"],
     "The output is an ADR and an SLO. Domains 1, 5 and 6 all key the "
     "constrained answer over the added one."),
]


def diagram2():
    bw, pad = 352, 14
    out = []
    y = 32
    rows = []
    for item in CASCADE:
        h = 74
        rows.append((y, h))
        y += h + 34
    total_h = y - 34 + 20

    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {total_h}" '
               f'width="100%" role="img" aria-label="The STPA-Sec cascade from losses '
               f'through hazards, unsafe control actions and loss scenarios to '
               f'constraints, with what the CCAR-P exam asks at each step">')
    out.append('<defs>'
               f'<marker id="cs" viewBox="0 0 10 10" refX="8" refY="5" '
               f'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
               f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{ACCENT}"/></marker>'
               '</defs>')
    out.append(f'<rect x="0" y="0" width="{W}" height="{total_h}" fill="#ffffff"/>')
    out.append(txt(0, 14, "THE CASCADE", 11, DIM, "bold", spacing="0.08em"))
    out.append(txt(bw + 48, 14, "WHAT THE PROFESSIONAL PAPER ASKS", 11, DIM, "bold",
                   spacing="0.08em"))

    for i, ((title, sub, lines, ask), (by, bh)) in enumerate(zip(CASCADE, rows)):
        out.append(rect(0, by, bw, bh, SOFT, ACCENT, sw=1.5))
        out.append(f'<rect x="0" y="{by}" width="4" height="{bh}" rx="2" '
                   f'fill="{ACCENT}"/>')
        out.append(txt(pad, by + 19, f"{i + 1}.  {title}", 12, DARK, "bold"))
        out.append(txt(pad, by + 34, sub, 10.5, ACCENT, style="italic"))
        for j, ln in enumerate(lines):
            out.append(txt(pad, by + 50 + j * 13, ln, 10.5, TEXT))
        if i < len(CASCADE) - 1:
            out.append(f'<line x1="{bw / 2}" y1="{by + bh + 4}" x2="{bw / 2}" '
                       f'y2="{by + bh + 26}" stroke="{ACCENT}" stroke-width="2" '
                       f'marker-end="url(#cs)"/>')
        # right column
        words, line, wrapped = ask.split(), "", []
        for wd in words:
            if len(line) + len(wd) + 1 > 58:
                wrapped.append(line)
                line = wd
            else:
                line = (line + " " + wd).strip()
        wrapped.append(line)
        for j, ln in enumerate(wrapped[:4]):
            out.append(txt(bw + 48, by + 22 + j * 14, ln, 11, TEXT))
    out.append('</svg>')
    return "\n".join(out)


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(here, "scratch")
    os.makedirs(out_dir, exist_ok=True)
    for name, svg in (("ccarp_control_structure", diagram1()),
                      ("ccarp_cascade", diagram2())):
        p = os.path.join(out_dir, name + ".svg")
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(svg + "\n")
        print(f"wrote {p}  ({len(svg)} chars)")
