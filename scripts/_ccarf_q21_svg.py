#!/usr/bin/env python3
"""Generate the Q21 UML sequence diagram as inline SVG, sized to the 880px content column.

No library, no script tag, no external reference — see the repo's portability mandate.
"""
from html import escape as esc
from pathlib import Path

W = 880
MONO = '"SF Mono","Fira Code",Consolas,monospace'
SANS = '-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif'

EMERALD, TEXT, DIM, BORDER, SOFT = "#059669", "#1f2933", "#52606d", "#cbd5e1", "#f5f7fa"
RED, REDSOFT, EMSOFT = "#dc2626", "#fef2f2", "#ecfdf5"

# lifeline: key -> (centre x, head width, title, stereotype)
LL = {
    "s": (95, 150, "extract.py", "your script"),
    "a": (330, 180, "Anthropic API", "POST /v1/messages"),
    "c": (545, 150, "Claude", "the model"),
    "f": (775, 190, "changelog_entry()", "the missing function"),
}
HEAD_H, HEAD_Y = 48, 10

out = []
A = out.append
y = HEAD_Y + HEAD_H + 16          # cursor below the lifeline heads
frags = []                        # (x0,x1,y0,y1,op,cond) drawn last


def left(k):
    cx, w, _, _ = LL[k]
    return cx - w / 2


def right(k):
    cx, w, _, _ = LL[k]
    return cx + w / 2


def msg(a, b, label, style="sync", colour=EMERALD, pad=30):
    """Horizontal message arrow between two lifelines."""
    global y
    y += 18
    x1, x2 = LL[a][0], LL[b][0]
    dash = ' stroke-dasharray="6 4"' if style == "return" else ""
    mk = "arwE" if colour == EMERALD else ("arwR" if colour == RED else "arwG")
    A(f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{colour}" stroke-width="1.6"'
      f'{dash} marker-end="url(#{mk})"/>')
    mx, anchor = (x1 + x2) / 2, "middle"
    A(f'<text x="{mx}" y="{y - 7}" font-family="{SANS}" font-size="11.5" fill="{TEXT}" '
      f'text-anchor="{anchor}" font-weight="600">{esc(label)}</text>')
    y += pad


def selfmsg(k, label, note=None):
    global y
    y += 16
    x = LL[k][0]
    A(f'<path d="M {x} {y} h 40 v 26 h -40" fill="none" stroke="{EMERALD}" '
      f'stroke-width="1.6" marker-end="url(#arwE)"/>')
    A(f'<text x="{x + 50}" y="{y + 12}" font-family="{MONO}" font-size="11" '
      f'fill="{TEXT}" font-weight="700">{esc(label)}</text>')
    if note:
        A(f'<text x="{x + 50}" y="{y + 27}" font-family="{SANS}" font-size="11" '
          f'fill="{DIM}">{esc(note)}</text>')
    y += 44


def note(k0, k1, lines, mono=True, fill=SOFT, stroke=BORDER, label=None, bold_last=False):
    """UML note (folded corner) spanning from lifeline k0's left to k1's right."""
    global y
    y += 6
    x0, x1 = left(k0) - 12, right(k1) + 12
    fs, lh = (11, 15) if mono else (11.5, 16)
    pad_top = 22 if label else 12
    h = pad_top + lh * len(lines) + 10
    fold = 12
    A(f'<path d="M {x0} {y} H {x1 - fold} L {x1} {y + fold} V {y + h} H {x0} Z" '
      f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
    A(f'<path d="M {x1 - fold} {y} V {y + fold} H {x1}" fill="none" '
      f'stroke="{stroke}" stroke-width="1"/>')
    if label:
        A(f'<text x="{x0 + 12}" y="{y + 15}" font-family="{SANS}" font-size="9.5" '
          f'fill="{DIM}" font-weight="700" letter-spacing="0.08em">{esc(label)}</text>')
    fam = MONO if mono else SANS
    for i, ln in enumerate(lines):
        ty = y + pad_top + lh * (i + 1) - 4
        weight = "700" if (bold_last and i == len(lines) - 1) else "400"
        col = TEXT if not ln.startswith("#") else DIM
        A(f'<text x="{x0 + 12}" y="{ty}" font-family="{fam}" font-size="{fs}" '
          f'fill="{col}" font-weight="{weight}" xml:space="preserve">{esc(ln)}</text>')
    y += h + 6


def frag_start(k0, k1, op, cond):
    return (max(left(k0) - 20, 4), min(right(k1) + 20, W - 6), y + 10, op, cond)


# ---------------------------------------------------------------- the sequence
note("s", "c",
     ["The teammate's objection: “no code implements changelog_entry, so this cannot work.”",
      "Follow the data and see where an implementation would even be reached."],
     mono=False, fill="#fff", stroke=BORDER, label="THE QUESTION")

msg("s", "a", "①  POST /v1/messages")
note("s", "c", [
    '{  "model": "claude-opus-5",',
    '   "messages": [ { "role": "user", "content": "<the refactoring diff>" } ],',
    '   "tools": [ {                                      <-- just an array of JSON',
    '       "name":        "changelog_entry",',
    '       "description": "Record one changelog entry for this diff.",',
    '       "input_schema": {                             <-- plain JSON Schema',
    '         "type": "object",',
    '         "properties": {',
    '           "change_type": {"type":"string","enum":["added","changed","fixed"]},',
    '           "summary":     {"type":"string"},',
    '           "breaking":    {"type":"boolean"} },',
    '         "required": ["change_type","summary","breaking"] } } ],',
    '   "tool_choice": { "type": "tool", "name": "changelog_entry" } }',
], label="REQUEST BODY — three fields per tool: name, description, input_schema",
   fill=SOFT)

msg("a", "c", "②  schema rendered into the prompt", colour=DIM)
note("a", "c", [
    "input_schema is data, not an address. It is serialised into what",
    "the model reads, as a description of a shape to produce. Nothing",
    "is compiled, imported, resolved or checked against your codebase.",
], mono=False, fill=SOFT)

msg("c", "a", "③  content blocks", style="return", colour=DIM)
msg("a", "s", "④  200 OK", style="return")
note("s", "c", [
    '{  "stop_reason": "tool_use",            <-- "I would like this call made"',
    '   "content": [ {',
    '       "type": "tool_use",',
    '       "id":   "toolu_01A09q90qw",       <-- only needed if you reply',
    '       "name": "changelog_entry",',
    '       "input": {                        <-- AN INSTANCE OF input_schema',
    '         "change_type": "changed",',
    '         "summary":     "Replaced the retry loop with exponential backoff",',
    '         "breaking":    false } } ] }',
], label="RESPONSE BODY — the model produced an object of the shape you described",
   fill=EMSOFT, stroke="#a7f3d0")

selfmsg("s", "record = resp.content[0].input",
        "⑤  This object is the deliverable. The script writes it out and exits.")

note("s", "c", [
    "Steps ①–⑤ are one HTTP request and one HTTP response. Anthropic received a",
    "JSON array describing a function; it holds no callback URL, no RPC handle and",
    "no way to reach your process. An implementation could not have been invoked",
    "even if one existed — so its absence changes nothing.",
], mono=False, fill=REDSOFT, stroke="#fecaca",
   label="WHY EXECUTION CANNOT MATTER HERE")

# --- the optional continuation ------------------------------------------------
fr = frag_start("s", "f", "opt",
                "only if you want Claude to keep going — NOT an extraction")
y += 34
msg("s", "f", "⑥  you choose to call it", colour=DIM)
msg("f", "s", "return value", style="return", colour=DIM)
msg("s", "a", "⑦  POST again, history + tool_result", colour=DIM)
note("s", "c", [
    'messages += [ {"role":"assistant", "content":[ <the tool_use block> ]},',
    '              {"role":"user",      "content":[ {',
    '                  "type":        "tool_result",',
    '                  "tool_use_id": "toolu_01A09q90qw",   <-- matches ④',
    '                  "content":     "<whatever your function returned>" } ]} ]',
], fill=SOFT)
note("s", "c", [
    "tool_result exists only to carry an answer back for a further turn.",
    "Q21's script never reaches this fragment, so it never needs one.",
], mono=False, fill=SOFT)
y += 6
frags.append((fr[0], fr[1], fr[2], y, fr[3], fr[4]))

BOTTOM = y + 14
FRAG_TOP = frags[0][2]

# ------------------------------------------------------------------- assemble
head = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {BOTTOM}" '
    f'width="{W}" height="{BOTTOM}" role="img" '
    f'style="width:100%;max-width:{W}px;height:auto;display:block" '
    f'aria-label="UML sequence diagram of the Claude tool-use extraction pattern">',
    '<title>Extraction with a tool definition: what is exchanged, and why no '
    'implementation is reached</title>',
    '<defs>',
]
for name, col in [("arwE", EMERALD), ("arwG", DIM), ("arwR", RED)]:
    head.append(f'<marker id="{name}" viewBox="0 0 10 10" refX="9" refY="5" '
                f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{col}"/></marker>')
head.append('</defs>')
head.append(f'<rect width="{W}" height="{BOTTOM}" fill="#ffffff"/>')

# lifelines behind everything
for k, (cx, w, title, stereo) in LL.items():
    missing = k == "f"
    col = RED if missing else EMERALD
    fill = REDSOFT if missing else "#ffffff"
    dash = ' stroke-dasharray="5 5"' if missing else ' stroke-dasharray="4 5"'
    head.append(f'<rect x="{cx - w/2}" y="{HEAD_Y}" width="{w}" height="{HEAD_H}" rx="6" '
                f'fill="{fill}" stroke="{col}" stroke-width="1.4"'
                + (' stroke-dasharray="5 4"' if missing else '') + '/>')
    head.append(f'<text x="{cx}" y="{HEAD_Y + 20}" font-family="{MONO}" font-size="12.5" '
                f'font-weight="700" fill="{TEXT}" text-anchor="middle">{esc(title)}</text>')
    head.append(f'<text x="{cx}" y="{HEAD_Y + 36}" font-family="{SANS}" font-size="10.5" '
                f'fill="{RED if missing else DIM}" text-anchor="middle">{esc(stereo)}</text>')
    if missing:
        head.append(f'<line x1="{cx}" y1="{HEAD_Y + HEAD_H}" x2="{cx}" y2="{FRAG_TOP}" '
                    f'stroke="{RED}" stroke-width="1.2" stroke-dasharray="5 5"/>')
        head.append(f'<line x1="{cx}" y1="{FRAG_TOP}" x2="{cx}" y2="{BOTTOM - 8}" '
                    f'stroke="{DIM}" stroke-width="1.2" stroke-dasharray="5 5"/>')
    else:
        head.append(f'<line x1="{cx}" y1="{HEAD_Y + HEAD_H}" x2="{cx}" y2="{BOTTOM - 8}" '
                    f'stroke="{BORDER}" stroke-width="1.2"{dash}/>')

# callout in the empty band beside the idle lifeline
head.append(f'<path d="M 648 150 h 206 l 10 10 v 74 H 648 Z" fill="{REDSOFT}" '
            f'stroke="{RED}" stroke-width="1.1" stroke-dasharray="5 4"/>')
for i, ln in enumerate(["No call arrives here during",
                        "steps 1-5. The lifeline stays",
                        "idle, so an implementation"]):
    head.append(f'<text x="658" y="{170 + 16 * i}" font-family="{SANS}" font-size="10.5" '
                f'fill="{TEXT}">{esc(ln)}</text>')
head.append(f'<text x="658" y="{170 + 48}" font-family="{SANS}" font-size="10.5" '
            f'font-weight="700" fill="{RED}">would have nothing to do.</text>')
head.append(f'<text x="775" y="138" font-family="{SANS}" font-size="20" font-weight="700" '
            f'fill="{RED}" text-anchor="middle">&#10007;</text>')

tail = []
for x0, x1, y0, y1, op, cond in frags:
    tail.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="none" '
                f'stroke="{DIM}" stroke-width="1.2" stroke-dasharray="7 4" rx="3"/>')
    tail.append(f'<path d="M {x0} {y0} h 54 l 12 12 v 8 H {x0} Z" fill="{SOFT}" '
                f'stroke="{DIM}" stroke-width="1.1"/>')
    tail.append(f'<text x="{x0 + 9}" y="{y0 + 15}" font-family="{SANS}" font-size="11" '
                f'font-weight="700" fill="{TEXT}">{esc(op)}</text>')
    tail.append(f'<text x="{x0 + 80}" y="{y0 + 15}" font-family="{SANS}" font-size="11" '
                f'fill="{DIM}">[{esc(cond)}]</text>')
tail.append('</svg>')

svg = "".join(head + out + tail)
assert "\n\n" not in svg, "blank line would break pandoc's raw-HTML block"
Path(__file__).with_name("q21_sequence.svg").write_text(svg, encoding="utf-8")
print(f"svg: {len(svg)} bytes, {W}x{BOTTOM}")
