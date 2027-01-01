#!/usr/bin/env python3
"""
Render a Skilljar SCORM module (`module.json`) into the project's two Markdown
deliverables, in the formatted-transcript house style (Notes/FormattedTranscript_Style.md):

  --doc transcript   the module's teaching content: prose, tables, callouts, worked
                     failure cases, glossary and key takeaways, with the CSS-drawn
                     diagrams replaced by inline SVG figures. Checkpoint screens keep
                     their brief and their material but not their answers.

  --doc study        the checkpoints and exercises as answerable questions, each
                     followed by the module's own answer key and rationale prose.

Every heading carries an explicit `{#anchor}`, because pandoc drops leading digits from
generated ids ("16 GB" -> `#gb`) and doubles hyphens around em dashes; the TOC is built
from the same slugs, so the two cannot drift.

Inline SVG is emitted inside a ```{=html} fence. Without it pandoc smart-quotes the
attributes and silently drops every <text> element.

Usage:
    python scripts/skilljar_scorm_build_doc.py <module-dir> --doc transcript \
        --figures _cpsd_m1_figs --title "..." --out Output/Formatted/<name>.md
"""
from __future__ import annotations

import argparse
import importlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# Screens whose generated figure replaces a block of the source markup.
# screen id -> (figure key, block predicate)
FIGURE_SLOTS = {
    "S03": ("layers", lambda b: b["t"] == "cards" and b["kind"] == "layer"),
    "S05": ("primitives", lambda b: b["t"] == "cards" and b["kind"] == "flip"),
    "S11": ("quadrant", lambda b: b["t"] == "diagram" and b["kind"] == "quadrant"),
    "S15": ("orchestration", lambda b: b["t"] == "diagram" and b["kind"] == "flow"),
    "S18": ("routing", lambda b: b["t"] == "diagram" and b["kind"] == "flow"),
    "S29": ("bank", lambda b: b["t"] == "diagram" and b["kind"] == "flow"),
}

OWNER_LABELS = {"claude": "Claude", "sys": "Existing systems", "human": "Humans"}


# ---------------------------------------------------------------------------
# Anchors
# ---------------------------------------------------------------------------

def slug(text: str, used: set[str]) -> str:
    s = re.sub(r"[*_`\[\]()]", "", text.lower())
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    s = re.sub(r"-{2,}", "-", s) or "section"
    if s[0].isdigit():
        s = "s-" + s
    base, n = s, 2
    while s in used:
        s, n = f"{base}-{n}", n + 1
    used.add(s)
    return s


# ---------------------------------------------------------------------------
# Block -> Markdown
# ---------------------------------------------------------------------------

def md_table(head: list[str], rows: list[list[str]]) -> str:
    width = max([len(head)] + [len(r) for r in rows]) if (head or rows) else 0
    if not width:
        return ""

    def cell(c: str) -> str:
        return c.replace("|", "\\|").replace("\n", " ").strip() or " "

    def pad(r: list[str]) -> list[str]:
        return [cell(x) for x in r] + [" "] * (width - len(r))

    out = ["| " + " | ".join(pad(head or [""] * width)) + " |",
           "|" + "|".join(["---"] * width) + "|"]
    out += ["| " + " | ".join(pad(r)) + " |" for r in rows]
    return "\n".join(out)


def quote(text: str) -> str:
    return "\n".join("> " + ln if ln.strip() else ">" for ln in text.split("\n"))


def subordinate(label: str, body: str, hlevel: int) -> str:
    """A labelled sub-block: the label as a real heading, the body indented under it.

    The source expresses this three different ways -- a tab strip, a `div.sub-h`
    panel, and a `details`/`summary` click-down -- and all three used to flatten to a
    bold paragraph followed by body text at the same level, which hid the hierarchy.
    The fenced div is what `Refs/scorm_module_style.html` indents and de-emphasises.
    """
    head = f"{'#' * min(6, hlevel)} {label}" if label else ""
    if not body:
        return head
    return "\n\n".join(x for x in (head, "::: subbody", body, ":::") if x)


def render(blocks: list[dict], ctx: dict, *, hlevel: int = 4) -> str:
    """Render a block list to Markdown. `ctx` carries figure state and options.

    A `subhead` introduces the siblings that follow it, so it absorbs them up to the
    next heading of any kind rather than sitting above them as a loose label.
    """
    out: list[str] = []
    blocks = list(blocks)
    i = 0
    while i < len(blocks):
        b = blocks[i]
        t = b["t"]
        i += 1

        if t == "subhead":
            run = []
            while i < len(blocks) and blocks[i]["t"] not in ("h", "subhead"):
                run.append(blocks[i])
                i += 1
            out.append(subordinate(b["text"], render(run, ctx, hlevel=hlevel + 1),
                                   hlevel + 1))
            continue

        if t == "h":
            lvl = min(6, hlevel + max(0, b["level"] - 3))
            out.append(f"{'#' * lvl} {b['text']}")

        elif t == "p":
            if b["md"].strip():
                out.append(b["md"])

        elif t in ("ul", "ol"):
            mark = (lambda i: f"{i + 1}.") if t == "ol" else (lambda i: "-")
            out.append("\n".join(
                f"{mark(i)} " + item.replace("\n", " ") for i, item in enumerate(b["items"])))

        elif t == "table":
            out.append(md_table(b["head"], b["rows"]))

        elif t == "quote":
            inner = render(b["blocks"], ctx, hlevel=hlevel)
            lead = f"**{b['label']}.** " if b.get("label") else ""
            if lead and inner:
                first, _, rest = inner.partition("\n")
                inner = (lead + first + ("\n" + rest if rest else "")) if not first.startswith("#") \
                    else lead + "\n\n" + inner
            out.append(quote(inner))

        elif t == "reveal":
            inner = render(b["blocks"], ctx, hlevel=hlevel + 1)
            out.append(subordinate(b.get("summary") or "", inner, hlevel + 1))

        elif t == "tabs":
            for p in b["panels"]:
                inner = render(p["blocks"], ctx, hlevel=hlevel + 1)
                out.append(subordinate(p["label"], inner, hlevel + 1))

        elif t == "cards":
            out.append(render_cards(b, ctx, hlevel))

        elif t == "recap":
            inner = render(b["blocks"], ctx, hlevel=hlevel)
            out.append((f"**{b['n']}.** " if b.get("n") else "") + inner.lstrip("#").strip()
                       if inner and not inner.startswith("#") else inner)

        elif t == "prompt":
            out.append(f"*{b['md']}*")

        elif t == "diagram":
            out.append(render_diagram(b, ctx))

        elif t == "exercise":
            out.append(render_exercise(b, ctx))

        elif t == "svg":
            out.append("```{=html}\n" + b["raw"] + "\n```")

    return "\n\n".join(x for x in out if x and x.strip())


def render_cards(b: dict, ctx: dict, hlevel: int) -> str:
    if b["kind"] == "decision":
        items = []
        for it in b["items"]:
            body = render(it["blocks"], ctx, hlevel=hlevel).replace("\n", " ")
            items.append(f"{it['n'] or ''}. **{it['title']}** — {body}".lstrip(". "))
        return "\n".join(f"{i + 1}. " + re.sub(r"^\d+\.\s*", "", x)
                         for i, x in enumerate(items))
    if b["kind"] == "layer":
        rows = [[it["title"] or "", render(it["blocks"], ctx, hlevel=hlevel).replace("\n", " ")]
                for it in b["items"]]
        return md_table(["Layer", "What it is"], rows)
    rows = [[it.get("front") or "", it.get("eyebrow") or "",
             render(it.get("back") or [], ctx, hlevel=hlevel).replace("\n", " ")]
            for it in b["items"]]
    return md_table(["Primitive", "Job", "What it is"], rows)


def figure(key: str, ctx: dict) -> str:
    """Emit a numbered inline-SVG figure with its caption."""
    figs = ctx.get("figures")
    if not figs or key not in figs.FIGURES:
        return ""
    caption, markup = figs.render(key)
    ctx["fig_n"] += 1
    return ("```{=html}\n" + markup + "\n```\n\n"
            f"*Figure {ctx['fig_n']}: {caption}*")


def render_diagram(b: dict, ctx: dict) -> str:
    """Fallback for a diagram with no generated figure: render it as a list."""
    parts = []
    nodes = b.get("nodes") or []
    if nodes:
        parts.append("\n".join(f"{i + 1}. {n['text']}" for i, n in enumerate(nodes)))
    for n in b.get("side") or []:
        parts.append(f"- {n['text']}")
    for a in b.get("annots") or []:
        parts.append(quote(f"**{a['head']}** — {a['detail']}" if a.get("detail") else
                           f"**{a['head']}**"))
    for c in b.get("cards") or []:
        parts.append(f"- **{c['title']}** — {c['md']}")
    return "\n\n".join(parts)


def option_text(o: dict) -> str:
    """Option prose, with the module's own 'A.' prefix removed so it is not doubled."""
    md = o["md"]
    if o.get("value"):
        md = re.sub(rf"^\*\*{re.escape(o['value'])}\.?\*\*\s*", "", md)
        md = re.sub(rf"^{re.escape(o['value'])}[.)]\s*", "", md)
    return md.strip()


def render_exercise(b: dict, ctx: dict) -> str:
    if b["kind"] == "mcq":
        parts = [b["q"]] if b.get("q") else []
        parts.append("\n".join(f"- **{o['value']}.** {option_text(o)}" if o.get("value")
                               else f"- {option_text(o)}" for o in b["options"]))
        return "\n\n".join(parts)
    if b["kind"] == "assign":
        owners = [o["label"] for o in (b["rows"][0]["options"] if b["rows"] else [])]
        head = ["Step"] + (owners or ["Owner"])
        return md_table(head, [[r["step"]] + [""] * max(1, len(owners)) for r in b["rows"]])
    return ""


# ---------------------------------------------------------------------------
# Transcript
# ---------------------------------------------------------------------------

def strip_answers(blocks: list[dict]) -> list[dict]:
    """Drop revealed model answers. The transcript promises in its header that answer
    keys live in the study guide, and one of these (S20's) is a plain hidden div that
    would otherwise read as ordinary teaching prose."""
    return [b for b in blocks
            if not (b["t"] == "reveal"
                    and (b.get("flavor") == "model-answer"
                         or re.search(r"model answer", b.get("summary") or "", re.I)))]


def minutes_of(screen: dict) -> int:
    m = re.match(r"(\d+)", screen.get("minutes") or "")
    return int(m.group(1)) if m else 0


def build_transcript(data: dict, ctx: dict, title: str, source_note: str) -> str:
    by_id = {s["id"]: s for s in data["screens"]}
    used: set[str] = set()
    total = sum(minutes_of(s) for s in data["screens"])
    checkpoints = set(data["meta"]["checkpoints"])

    body: list[str] = []
    toc: list[tuple[int, str, str]] = []

    for sec in data["sections"]:
        screens = [by_id[sid] for sid in sec["screens"] if sid in by_id]
        # CERT is the completion splash; S32 becomes the Key Takeaways table below.
        screens = [s for s in screens if s["id"] not in ("CERT", "S32")]
        if not screens:
            continue
        sec_anchor = slug(sec["label"], used)
        toc.append((2, sec["label"], sec_anchor))
        mins = sum(minutes_of(s) for s in screens)
        body.append("---\n")
        body.append(f"## {sec['label']} {{#{sec_anchor}}}")
        body.append(f"*[{mins} min]*")

        for s in screens:
            heading = s["title"] or s.get("nav_title") or s["id"]
            a = slug(heading, used)
            toc.append((3, heading, a))
            body.append(f"### {heading} {{#{a}}}")
            # The module's own tag wording ("Watch Out", "Recap", "Reference"), not
            # the CSS class name behind it -- "Failure" meant nothing to a reader.
            meta = [x for x in (s.get("minutes"),
                                s.get("kind_label")
                                or (s.get("kind") or "").capitalize() or None) if x]
            if meta:
                body.append(f"*{' · '.join(reversed(meta))}*")

            blocks = strip_answers(s["blocks"])
            if s["id"] in FIGURE_SLOTS:
                key, pred = FIGURE_SLOTS[s["id"]]
                blocks = swap_figure(blocks, pred, key, ctx)
            rendered = render(blocks, ctx, hlevel=4)
            if rendered:
                body.append(rendered)
            if s["id"] in checkpoints:
                body.append("> **Worked answer.** This checkpoint's answer key and the "
                            "module's own rationale are in the companion study guide.")

    # House style closes every formatted transcript with a two-column Key Takeaways
    # table. The module already ends with a recap screen, so the table is built from
    # its own five takeaways rather than invented.
    recap = next((s for s in data["screens"] if s["id"] == "S32"), None)
    if recap:
        rows = []
        for b in recap["blocks"]:
            if b["t"] != "recap":
                continue
            heads = [x["text"] for x in b["blocks"] if x["t"] == "h"]
            texts = [x["md"] for x in b["blocks"] if x["t"] == "p"]
            if heads:
                rows.append([f"**{heads[0].rstrip('.')}**",
                             " ".join(texts).replace("\n", " ")])
        if rows:
            kt_anchor = slug("Key Takeaways", used)
            toc.append((2, "Key Takeaways", kt_anchor))
            body.append("---\n")
            body.append(f"## Key Takeaways {{#{kt_anchor}}}")
            body.append(md_table(["Concept", "Summary"], rows))

    toc_md = "\n".join(("  " * (lvl - 2)) + f"- [{txt}](#{a})" for lvl, txt, a in toc)
    header = "\n".join([
        f"# {title}",
        "",
        "**Source:** " + source_note + "  ",
        "**Format:** self-paced interactive module (SCORM), no audio or video  ",
        f"**Budget:** ~{total // 60}h {total % 60:02d}m across "
        f"{len([s for s in data['screens'] if s['id'] != 'CERT'])} screens "
        f"in {len(data['sections']) - 1} sections  ",
        f"**Figures:** {ctx['fig_n_planned']} inline-SVG diagrams rebuilt from the "
        "module's CSS-drawn originals",
        "",
        "> This is the module's own written content, reorganised into a linear "
        "document. Nothing was transcribed or paraphrased: the module is text and "
        "interactive widgets, with no narration track, so the prose here is the "
        "publisher's, lightly restructured. Click-to-reveal panels, flip cards and "
        "tab strips are **expanded in place**, so nothing stays hidden behind an "
        "interaction. The `[N min]` markers are the module's own per-screen time "
        "budget, not elapsed time. The six diagrams were redrawn as inline SVG "
        "because the originals are CSS box-and-arrow layouts that do not survive "
        "extraction. Checkpoint screens keep their brief and their exhibits; their "
        "answer keys live in the companion study guide so this document can be read "
        "straight through.",
        "",
        "## Table of Contents",
        "",
        toc_md,
        "",
    ])
    return header + "\n" + "\n\n".join(body) + "\n"


def swap_figure(blocks: list[dict], pred, key: str, ctx: dict) -> list[dict]:
    out, done = [], False
    for b in blocks:
        if not done and pred(b):
            out.append({"t": "p", "md": figure(key, ctx)})
            done = True
        else:
            out.append(b)
    return out


# ---------------------------------------------------------------------------
# Study guide
# ---------------------------------------------------------------------------

MODEL_ANSWER_RE = re.compile(r"model answer", re.I)


SET_HEADING_RE = re.compile(r"^#### Set (\d+) of \d+", re.M)


def blank_match_table(rows: list[dict]) -> str:
    out = [md_table(["Item", "Your match"],
                    [[r["item"].replace("\n", " "), ""] for r in rows])]
    opts = rows[0].get("options") if rows else None
    if opts:
        out.append("*Choose from: " + " · ".join(f"**{o}**" for o in opts) + "*")
    return "\n\n".join(out)


def place_under_set_headings(body: list[str], chunks: list[str]) -> tuple[bool, list[str]]:
    """Slot each set's answer table under its own 'Set N of M' heading.

    The brief is already rendered as one Markdown string, so this splits on the set
    headings and reassembles. Falls back to appending when the counts disagree.
    """
    if not body:
        return False, chunks
    text = body[-1]
    heads = list(SET_HEADING_RE.finditer(text))
    if len(heads) != len(chunks):
        return False, chunks
    pieces, prev = [], 0
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        pieces.append(text[prev:m.start()])
        pieces.append(text[m.start():end].rstrip() + "\n\n" + chunks[i] + "\n\n")
        prev = end
    body[-1] = "".join(pieces)
    return True, []


def match_sets(key: dict) -> dict:
    """Matching rows grouped by their set. S06 runs three sets with three different
    option lists, so one merged table and one option list would misstate the task."""
    sets: dict = {}
    for r in key.get("match_rows") or []:
        sets.setdefault(r.get("set") or "1", []).append(r)
    return sets


def brief_blocks(screen: dict) -> list[dict]:
    """A question's setup: everything that is neither the widget nor its answer.

    Two screens need trimming beyond that. A checkpoint that lives at the end of a
    teaching screen (S25) would otherwise drag the whole lesson in front of the
    question, so the brief starts at its "Checkpoint:" heading. And a revealed model
    answer belongs under Answer, not in the question.
    """
    blocks = screen["blocks"]
    if (screen.get("kind") or "") == "teaching":
        starts = [i for i, b in enumerate(blocks)
                  if b["t"] == "h" and b["text"].lower().startswith("checkpoint")]
        if starts:
            blocks = blocks[starts[0]:]
    keep = []
    for b in blocks:
        if b["t"] == "exercise":
            continue
        if b["t"] == "reveal" and MODEL_ANSWER_RE.search(b.get("summary") or ""):
            continue
        keep.append(b)
    return keep


def calculator_md(calc: dict) -> str:
    """The widget's own cost/latency model, so the exercise can be worked on paper.

    The live calculator is a readout this document cannot reproduce, but the constants
    behind it are in the module's source and are the part worth keeping.
    """
    price = {m[0]: (m[1], m[2])
             for m in re.findall(r"(\w+):\{i:([\d.]+),o:([\d.]+)\}", calc["price"])}
    base = {m[0]: m[1] for m in re.findall(r"(\w+):(\d+)", calc["base"])}
    rows = [[f"**{k.capitalize()}**", f"${v[0]} / Mtok", f"${v[1]} / Mtok",
             f"{int(base.get(k, 0))} ms"] for k, v in price.items()]
    return "\n\n".join([
        "**How the calculator computes it** — the widget is live on the page and cannot "
        "be reproduced here, but its model is in the module's source:",
        md_table(["Tier", "Input price", "Output price", "Base latency"], rows),
        "- Input tokens per call: **8,000** monolithic context, **2,500** progressive.\n"
        "- Output tokens per call: **600**, plus **2,000** when extended thinking is on.\n"
        "- Monthly cost: cost per call × calls per day × 30.\n"
        "- Latency: base for the tier, **+300 ms** monolithic, **+1,500 ms** thinking.",
    ])


def answer_md(sid: str, key: dict, ctx: dict) -> str:
    kind = key.get("kind")
    parts: list[str] = []

    if kind == "bucket":
        buckets = key["buckets"]
        order = list(buckets)
        short = {b.split("-")[-1]: buckets[b] for b in order}
        rows = [[c["label"], short.get(c["answer"], c["answer"])] for c in key["chips"]]
        parts.append(md_table(["Item", "Belongs in"], rows))

    elif kind == "assign":
        rows = [[r["step"], OWNER_LABELS.get(r["answer"], r["answer"])] for r in key["rows"]]
        parts.append(md_table(["Step", "Owner"], rows))

    elif kind == "checklist":
        rows = [["**Yes — a defect**" if i["correct"] else "No", i["label"]]
                for i in key["items"]]
        parts.append(f"**{key['required']} of the {len(key['items'])} elements are "
                     "defects.**")
        parts.append(md_table(["Defect?", "Element"], rows))

    elif kind == "mcq-set":
        # The module's own ids start at q2; number them from 1 as a reader would.
        items = list(key["questions"].values())
        parts.append(md_table(["Question", "Answer"],
                              [[f"Q{i}", v["answer"]] for i, v in enumerate(items, 1)]))
        for i, v in enumerate(items, 1):
            parts.append(f"**Question {i} — answer {v['answer']}.** "
                         f"{v['feedback'].get(v['answer'], '')}")
            for letter, prose in v["feedback"].items():
                if letter != v["answer"]:
                    parts.append(f"- *Why not {letter}:* {prose}")

    for set_id, rows_in in match_sets(key).items():
        if len(match_sets(key)) > 1:
            parts.append(f"**Set {set_id}**")
        parts.append(md_table(["Item", "Match"],
                              [[r["item"].replace("\n", " "), r["answer"]] for r in rows_in]))
        for r in rows_in:
            if r.get("exemplar"):
                parts.append(f"- {r['exemplar']}")

    if key.get("mcq_key"):
        parts.append(f"**Correct option: {key['mcq_key']}.** "
                     f"{key.get('mcq_rationale') or ''}".strip())
        for letter, prose in (key.get("mcq_options") or {}).items():
            if letter != key["mcq_key"]:
                parts.append(f"- *Why not {letter}:* {prose}")

    if key.get("calculator"):
        parts.append(calculator_md(key["calculator"]))

    if key.get("model_answer"):
        parts.append("**The module's model answer**")
        parts.append(render(key["model_answer"], ctx, hlevel=5))

    if key.get("pass_feedback"):
        parts.append(quote(key["pass_feedback"]))
    for band in ("correct",):
        if (key.get("bands") or {}).get(band):
            parts.append(quote(key["bands"][band]))

    return "\n\n".join(p for p in parts if p and p.strip())


def build_study(data: dict, ctx: dict, title: str, source_note: str) -> str:
    by_id = {s["id"]: s for s in data["screens"]}
    sec_of = {sid: sec["label"] for sec in data["sections"] for sid in sec["screens"]}
    used: set[str] = set()
    order = [sid for sid in data["meta"]["checkpoints"] if sid in by_id]
    # S27 is tagged Exercise rather than Checkpoint but is answerable in the same way.
    for sid in ("S27",):
        if sid in by_id and sid not in order:
            order.insert([i for i, s in enumerate(order) if s > sid] [0]
                         if any(s > sid for s in order) else len(order), sid)
    order.sort(key=lambda s: [sc["id"] for sc in data["screens"]].index(s))

    toc: list[tuple[int, str, str]] = []
    body: list[str] = []
    summary_rows: list[list[str]] = []

    for n, sid in enumerate(order, 1):
        s = by_id[sid]
        key = data["answers"].get(sid, {})
        heading = f"Question {n} — {s['title'] or s.get('nav_title') or sid}"
        a = slug(heading, used)
        toc.append((2, heading, a))
        body.append("---\n")
        body.append(f"## {heading} {{#{a}}}")
        body.append(f"*{sec_of.get(sid, '')} · {s.get('minutes') or ''} · "
                    f"screen `{sid}`*".replace(" ·  ·", " ·"))

        blocks = brief_blocks(s)
        if sid in FIGURE_SLOTS:
            fkey, pred = FIGURE_SLOTS[sid]
            blocks = swap_figure(blocks, pred, fkey, ctx)
        q = render(blocks, ctx, hlevel=4)
        if q:
            body.append(q)
        for ex in [b for b in s["blocks"] if b["t"] == "exercise"]:
            body.append(render_exercise(ex, ctx))
        chunks = [blank_match_table(rows_in) for rows_in in match_sets(key).values()]
        if chunks:
            placed, rest = place_under_set_headings(body, chunks)
            if not placed:
                for i, chunk in enumerate(rest, 1):
                    if len(rest) > 1:
                        body.append(f"**Set {i}**")
                    body.append(chunk)
        if key.get("kind") == "bucket":
            body.append("*Sort each item into one of: "
                        + " · ".join(f"**{v}**" for v in key["buckets"].values()) + "*")

        ans_anchor = slug(f"answer {n}", used)
        toc.append((3, "Answer", ans_anchor))
        body.append(f"### Answer {{#{ans_anchor}}}")
        ans = answer_md(sid, key, ctx)
        body.append(ans or "*This screen is a written exercise with no single key; "
                           "compare your answer against the module's criteria above.*")
        summary_rows.append([f"[{n}](#{a})",
                             s['title'] or s.get('nav_title') or sid,
                             short_answer(key)])

    toc_md = "\n".join(("  " * (lvl - 2)) + f"- [{txt}](#{a})" for lvl, txt, a in toc)
    header = "\n".join([
        f"# {title}",
        "",
        "**Source:** " + source_note + "  ",
        "**Companion to:** the formatted transcript of the same module  ",
        f"**Questions:** {len(order)} — every checkpoint and exercise the module scores",
        "",
        "> Every question below is the module's own, reproduced with its brief and its "
        "exhibits. Every answer is the module's own too: the keys come from the "
        "`data-answer` attributes and scoring constants in the module's source, and the "
        "rationale is the author's feedback text, which the module shows only after a "
        "correct submission. Nothing here is inferred. Where a question is a written "
        "exercise the module grades on the honour system, the model answer it reveals is "
        "quoted in full. Work each question before reading its answer — the answers "
        "follow immediately, with no interaction to hide them.",
        "",
        "## Table of Contents",
        "",
        toc_md,
        "",
    ])
    tail = "\n\n".join([
        "---\n",
        "## Answer summary {#answer-summary}",
        md_table(["#", "Checkpoint", "Key"], summary_rows),
    ])
    return header + "\n" + "\n\n".join(body) + "\n\n" + tail + "\n"


def short_answer(key: dict) -> str:
    k = key.get("kind")
    if key.get("mcq_key"):
        return f"Option **{key['mcq_key']}**"
    if k == "mcq-set":
        return ", ".join(f"Q{i} **{v['answer']}**"
                         for i, v in enumerate(key["questions"].values(), 1))
    if k == "checklist":
        return f"**{key['required']}** of {len(key['items'])} elements are defects"
    if k == "bucket":
        return (f"**{len(key['chips'])}** items sorted into "
                f"{len(key['buckets'])} buckets")
    if k == "assign":
        return f"**{len(key['rows'])}** steps assigned to an owner"
    if key.get("match_rows"):
        return f"**{len(key['match_rows'])}** matches"
    return "Written — model answer supplied"


# ---------------------------------------------------------------------------

def apply_rewrites(md: str, rules: list[dict]) -> tuple[str, list[dict]]:
    """Replace interaction wording ('Click each card to flip it') that is meaningless
    on a page with no interactions. Every rule is reported so the change is declared
    rather than silent, and a rule that matches nothing is an error worth seeing."""
    applied = []
    for r in rules:
        n = md.count(r["find"])
        if n:
            md = md.replace(r["find"], r["replace"])
        applied.append({**r, "hits": n})
    return md, applied


def main() -> int:
    ap = argparse.ArgumentParser(description="Render a SCORM module to Markdown.")
    ap.add_argument("module_dir")
    ap.add_argument("--doc", choices=("transcript", "study"), required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--source", default="Skilljar SCORM module")
    ap.add_argument("--figures", default=None, help="python module supplying FIGURES")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    data = json.loads((Path(a.module_dir) / "module.json").read_text(encoding="utf-8"))
    figs = importlib.import_module(a.figures) if a.figures else None
    planned = len(FIGURE_SLOTS) if a.doc == "transcript" else 2
    ctx = {"figures": figs, "fig_n": 0, "fig_n_planned": planned}

    md = (build_transcript if a.doc == "transcript" else build_study)(
        data, ctx, a.title, a.source)

    rules_path = Path(a.module_dir) / "rewrites.json"
    applied: list[dict] = []
    if rules_path.exists():
        md, applied = apply_rewrites(md, json.loads(rules_path.read_text(encoding="utf-8")))

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    print(f"wrote {out}  ({out.stat().st_size:,} bytes, "
          f"{len(md.split()):,} words, {ctx['fig_n']} figures)")
    if applied:
        hit = sum(r["hits"] for r in applied)
        print(f"rewrites: {hit} replacements from {len(applied)} rules")
        for r in applied:
            if not r["hits"]:
                print(f"  ** no match: {r['find'][:70]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
