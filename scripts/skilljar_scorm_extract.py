#!/usr/bin/env python3
"""
Parse a Skilljar SCORM module (the HTML `skilljar_scorm_fetch.py` saves) into
structured blocks, with the interactive exercises' answer keys recovered.

The module is a single-page app: one `<section id="Snn">` per screen, shown and hidden
by its own JS. Everything a reader needs is already in the DOM -- the accordions, the
"flip card" reveals, the tab panels, the per-option rationales -- plus the answer keys,
which live partly in `data-*` attributes and partly in JS constants. Both are read here.

Output: `module.json` beside the input, holding

    meta       title, module number, screen/section counts, word count
    sections   the module's own section list (id, label, screen ids)
    screens    one record per screen: id, kind (teaching/checkpoint/exercise/failure),
               minutes, title, and an ordered list of typed content blocks
    glossary   term -> definition, merged from the glossary screen and every
               `span.term[data-tip]` tooltip in the body
    answers    per-exercise answer key + the module's own feedback/rationale prose

Block types: h, p, ul, ol, table, quote, cards, reveal, tabs, diagram, exercise, svg.

Usage:
    python scripts/skilljar_scorm_extract.py <module-dir-or-html> [--out module.json]
    python scripts/skilljar_scorm_extract.py <module-dir> --outline   # report, write nothing
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

# ---------------------------------------------------------------------------
# Inline conversion: HTML phrasing content -> Markdown
# ---------------------------------------------------------------------------

_MD_SPECIAL = re.compile(r"([*_`\[\]])")


def _esc(text: str) -> str:
    return _MD_SPECIAL.sub(r"\\\1", text)


def inline(node, *, terms: dict | None = None, in_bold: bool = False) -> str:
    """Render phrasing content as Markdown. Collects span.term tooltips into `terms`.

    `in_bold` tracks whether an ancestor is already emphasised. A glossary term inside
    a <strong> would otherwise emit `**term**` inside `**...**`, and the four adjacent
    asterisks that produces render literally instead of bolding anything.
    """
    if isinstance(node, NavigableString):
        return _esc(re.sub(r"\s+", " ", str(node)))
    if not isinstance(node, Tag):
        return ""

    classes = node.get("class") or []
    bold_here = in_bold or node.name in ("strong", "b")
    kids = "".join(inline(c, terms=terms, in_bold=bold_here) for c in node.children)

    if node.name in ("strong", "b"):
        if in_bold:                       # already inside bold: do not nest markers
            return kids
        return f"**{kids.strip()}**" if kids.strip() else ""
    if node.name in ("em", "i"):
        return f"*{kids.strip()}*" if kids.strip() else ""
    if node.name == "code":
        return f"`{kids.strip().replace('\\', '')}`" if kids.strip() else ""
    if node.name == "br":
        return "\n"
    if node.name == "a" and node.get("href"):
        return f"[{kids.strip()}]({node['href']})"
    if node.name == "span" and "term" in classes:
        tip = (node.get("data-tip") or "").strip()
        if tip and terms is not None:
            terms.setdefault(kids.strip(), tip)
        if in_bold or not kids.strip():
            return kids
        return f"**{kids.strip()}**"
    if node.name in ("sup", "sub"):
        return kids
    return kids


def itext(node, *, terms=None) -> str:
    """Inline Markdown for a container's children, whitespace-normalised."""
    s = "".join(inline(c, terms=terms) for c in getattr(node, "children", []))
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r" *\n *", "\n", s)
    return s.strip()


# ---------------------------------------------------------------------------
# Block conversion
# ---------------------------------------------------------------------------

CARD_KINDS = {
    "decision-grid": ("decision", "decision-card", "dc-title", "dc-num"),
    "layer-cards": ("layer", "layer-card", "layer-card-h", None),
    "flip-grid": ("flip", "flip-card", None, None),
}

REVEAL_CLASSES = ("gloss-item", "exrow", "clickdown", "table-reveal")

# Widget chrome: never content. These are read by `answer_keys` instead, where the
# `data-*` attributes that make them answerable are still intact.
SKIP_CLASSES = {
    "btn-row", "feedback-box", "mcq-rationale", "s25-exemplar", "check-item",
    "match-row", "bucket-pool", "bucket", "bucket-cols3", "honor-input",
    "screen-meta", "tab-strip", "splash", "sidebar", "progress",
}
INTERACTIVE = ("button", "select", "textarea", "input")

# Elements the module's JS writes into at runtime are live readouts, not content: in a
# static document they are an empty box and a stray label. The ids are read out of the
# module's own source rather than guessed, so a new widget is handled automatically.
LIVE_IDS: set[str] = set()


def _is_live(el: Tag) -> bool:
    """True for a live readout, or the small label+value box immediately wrapping one.

    Deliberately narrow: an ancestor that merely *contains* a readout somewhere may
    also carry real prose (the S23 pricing caveat sits beside the two readouts), and
    skipping it would silently drop that text.
    """
    if not LIVE_IDS:
        return False
    if el.get("id") in LIVE_IDS:
        return True
    kids = el.find_all(True)
    return len(kids) <= 2 and any(d.get("id") in LIVE_IDS for d in kids)
QUOTE_CLASSES = {
    "callout": "callout-label",
    "callout-neutral": "callout-label",
    "callout-failure": "callout-label",
    "scenario": "scenario-label",
    "ccr-box": "ccr-label",
}


def _cells(row: Tag, terms) -> list[str]:
    return [itext(c, terms=terms) for c in row.find_all(["th", "td"], recursive=False)]


def table_block(tbl: Tag, terms) -> dict:
    head: list[str] = []
    rows: list[list[str]] = []
    thead = tbl.find("thead")
    if thead and thead.find("tr"):
        head = _cells(thead.find("tr"), terms)
    body_rows = (tbl.find("tbody") or tbl).find_all("tr", recursive=False)
    for tr in body_rows:
        if thead and tr.find_parent("thead"):
            continue
        cells = _cells(tr, terms)
        if not head and tr.find("th") and not tr.find("td"):
            head = cells
            continue
        if cells:
            rows.append(cells)
    if not head and rows:
        head = [""] * len(rows[0])
    return {"t": "table", "head": head, "rows": rows}


def list_block(ul: Tag, terms) -> dict:
    items = []
    for li in ul.find_all("li", recursive=False):
        # objective-list prefixes a number span; it is ordinal, not content
        for num in li.select("span.lo-num, span.rn"):
            num.decompose()
        items.append(itext(li, terms=terms))
    return {"t": "ol" if ul.name == "ol" or "objective-list" in (ul.get("class") or []) else "ul",
            "items": [i for i in items if i]}


def blocks_in(container: Tag, terms: dict, *, depth: int = 0) -> list[dict]:
    """`blocks_of`, but a container holding only bare text still yields a paragraph.

    `blocks_of` walks *element* children, so a wrapper whose content is loose text
    (`<div class="cd-body">Retrieval is the right mechanism...</div>` -- every
    click-down body in this module) came back empty and the text vanished, leaving a
    heading with nothing under it.
    """
    inner = blocks_of(container, terms, depth=depth)
    if inner:
        return inner
    txt = itext(container, terms=terms)
    return [{"t": "p", "md": txt, "lede": False}] if txt else []


def blocks_of(container: Tag, terms: dict, *, depth: int = 0) -> list[dict]:
    """Walk a container's element children into typed blocks, in document order."""
    out: list[dict] = []
    for el in container.find_all(True, recursive=False):
        classes = el.get("class") or []

        if el.name in ("script", "style") or el.name in INTERACTIVE:
            continue
        if set(classes) & SKIP_CLASSES or _is_live(el):
            continue

        # -- headings -------------------------------------------------------
        if el.name in ("h1", "h2", "h3", "h4", "h5"):
            txt = itext(el, terms=terms)
            if not txt:
                continue
            if "screen-title" in classes:
                continue                      # carried on the screen record itself
            level = {"h1": 2, "h2": 3, "h3": 4, "h4": 4, "h5": 5}[el.name]
            out.append({"t": "h", "level": level, "text": txt})
            continue

        # -- paragraphs / lists / tables ------------------------------------
        if el.name == "p":
            txt = itext(el, terms=terms)
            if txt:
                out.append({"t": "p", "md": txt, "lede": "lede" in classes})
            continue
        if el.name in ("ul", "ol"):
            b = list_block(el, terms)
            if b["items"]:
                out.append(b)
            continue
        if el.name == "table":
            if "assign-table" in classes:
                out.append(assign_block(el, terms))
            else:
                out.append(table_block(el, terms))
            continue

        # -- a titled panel (`div.panel` opening with a `div.sub-h`) ---------------
        # Emitted as one labelled unit so its body stays bounded. Flattened into a
        # heading plus loose siblings, the paragraph that follows the *last* panel
        # gets read as part of it.
        if "panel" in classes and el.find(class_="sub-h", recursive=True):
            head = el.find(class_="sub-h")
            label = itext(head, terms=terms)
            head.extract()
            out.append({"t": "reveal", "summary": label, "flavor": "panel",
                        "blocks": blocks_in(el, terms, depth=depth + 1)})
            continue

        # -- a bare styled sub-heading (`<div class="sub-h">`) --------------------
        # It introduces the paragraphs that follow it, so it has to stay a heading;
        # as a plain paragraph it reads as a sentence fragment.
        if "sub-h" in classes:
            txt = itext(el, terms=terms)
            if txt:
                out.append({"t": "subhead", "text": txt})
            continue

        # -- quote-ish callouts ---------------------------------------------
        qcls = next((c for c in classes if c in QUOTE_CLASSES), None)
        if qcls:
            label_sel = QUOTE_CLASSES[qcls]
            lab = el.find(class_=label_sel)
            label = itext(lab, terms=terms) if lab else None
            if lab:
                lab.extract()
            out.append({"t": "quote", "label": label, "flavor": qcls,
                        "blocks": blocks_in(el, terms, depth=depth + 1)})
            continue

        # -- a hidden model answer (`<div id="S20-answer" style="display:none">`) ----
        # It is prose with no marker of its own, so without this it reads as ordinary
        # teaching text and quietly gives away the exercise.
        if re.fullmatch(r"S\d+-answer", el.get("id") or ""):
            out.append({"t": "reveal", "summary": "The module's model answer",
                        "flavor": "model-answer",
                        "blocks": blocks_in(el, terms, depth=depth + 1)})
            continue

        # -- accordions (details/summary) ------------------------------------
        if el.name == "details":
            summary = el.find("summary")
            label = itext(summary, terms=terms) if summary else ""
            if summary:
                summary.extract()
            body = el.find(class_=["ex-body", "cd-body"]) or el
            out.append({"t": "reveal", "summary": label,
                        "flavor": next((c for c in classes if c in REVEAL_CLASSES), "details"),
                        "blocks": blocks_in(body, terms, depth=depth + 1)})
            continue

        # -- tabs -------------------------------------------------------------
        if el.name == "div" and "tabs" in classes:
            labels = [itext(b, terms=terms) for b in el.select(".tab-strip .tab-btn")]
            panels = el.select(".tab-panel")
            out.append({"t": "tabs", "panels": [
                {"label": labels[i] if i < len(labels) else f"Panel {i + 1}",
                 "blocks": blocks_in(p, terms, depth=depth + 1)}
                for i, p in enumerate(panels)]})
            continue

        # -- card grids --------------------------------------------------------
        ck = next((c for c in classes if c in CARD_KINDS), None)
        if ck:
            out.append(cards_block(el, ck, terms))
            continue
        if "flip-card" in classes:
            out.append(cards_block(el.parent if "flip-grid" in (el.parent.get("class") or [])
                                   else el, "flip-card", terms))
            continue

        # -- diagrams -----------------------------------------------------------
        if {"arch-diagram", "diagram-flow", "diagram-quadrant"} & set(classes):
            out.append(diagram_block(el, terms))
            continue

        # -- recap items ---------------------------------------------------------
        if "recap-item" in classes:
            num = el.find(class_="rn")
            n = itext(num, terms=terms) if num else None
            if num:
                num.extract()
            out.append({"t": "recap", "n": n, "blocks": blocks_in(el, terms, depth=depth + 1)})
            continue

        # -- exercise widgets -----------------------------------------------------
        if "mcq-group" in classes:
            out.append(mcq_block(el, terms))
            continue
        if "honor-block" in classes:
            q = el.find(class_="honor-q")
            out.append({"t": "prompt", "md": itext(q, terms=terms) if q else ""})
            continue
        if el.name == "svg":
            out.append({"t": "svg", "raw": str(el)})
            continue

        # -- anything else: recurse ------------------------------------------------
        inner = blocks_of(el, terms, depth=depth + 1)
        if inner:
            out.extend(inner)
        elif not (el.find(INTERACTIVE) or
                  el.find(class_=lambda c: c and set(c.split()) & SKIP_CLASSES) or
                  any(d.get("id") in LIVE_IDS for d in el.find_all(True))):
            # Falling back to the raw text of a container whose children were all
            # skipped is how "Submit Skip for now" and whole answer keys leaked into
            # the prose. A container of widgets contributes nothing.
            txt = itext(el, terms=terms)
            if txt:
                out.append({"t": "p", "md": txt, "lede": False})
    return out


def cards_block(el: Tag, kind: str, terms: dict) -> dict:
    items = []
    if kind == "decision-grid":
        for card in el.select(".decision-card"):
            num = card.find(class_="dc-num")
            title = card.find(class_="dc-title")
            for x in (num, title):
                if x:
                    x.extract()
            items.append({"n": itext(num, terms=terms) if num else None,
                          "title": itext(title, terms=terms) if title else None,
                          "blocks": blocks_in(card, terms)})
        return {"t": "cards", "kind": "decision", "items": items}

    if kind == "layer-cards":
        for card in el.select(".layer-card"):
            h = card.find(class_="layer-card-h")
            if h:
                h.extract()
            items.append({"title": itext(h, terms=terms) if h else None,
                          "blocks": blocks_in(card, terms)})
        return {"t": "cards", "kind": "layer", "items": items}

    for card in el.select(".flip-card") or [el]:
        front = card.find(class_="flip-front")
        back = card.find(class_="flip-back")
        eyebrow = card.find(class_="flip-eyebrow")
        hint = card.find(class_="flip-hint")
        for x in (eyebrow, hint):
            if x:
                x.extract()
        items.append({
            "eyebrow": itext(eyebrow, terms=terms) if eyebrow else None,
            "front": itext(front, terms=terms) if front else None,
            "back": blocks_in(back, terms) if back else [],
        })
    return {"t": "cards", "kind": "flip", "items": items}


def diagram_block(el: Tag, terms: dict) -> dict:
    """A CSS box-and-arrow diagram, or a quadrant plot with real inline SVG."""
    if "diagram-quadrant" in (el.get("class") or []):
        svg = el.find("svg")
        cards = [{"title": itext(c.find(class_="qc-title"), terms=terms)
                            if c.find(class_="qc-title") else None,
                  "style": c.get("style", ""),
                  "md": itext(c, terms=terms)}
                 for c in el.select(".diagram-quadrant-card")]
        for c in cards:
            if c["title"]:
                c["md"] = re.sub(r"^" + re.escape(c["title"]) + r"\s*", "", c["md"])
        return {"t": "diagram", "kind": "quadrant",
                "svg": str(svg) if svg else None, "cards": cards}

    nodes, side, annots = [], [], []
    for row in el.select(".diagram-row"):
        for n in row.select(".diagram-node"):
            num = n.find(class_="diagram-node-num")
            if num:
                num.extract()
            nodes.append({"text": itext(n, terms=terms),
                          "defect": n.get("data-correct") == "true"})
    for n in el.select(".diagram-side .diagram-node"):
        num = n.find(class_="diagram-node-num")
        if num:
            num.extract()
        side.append({"text": itext(n, terms=terms),
                     "defect": n.get("data-correct") == "true"})
    for a in el.select(".diagram-annot"):
        sub = a.find("div")
        detail = itext(sub, terms=terms) if sub else None
        if sub:
            sub.extract()
        annots.append({"head": itext(a, terms=terms), "detail": detail})
    return {"t": "diagram", "kind": "flow", "nodes": nodes, "side": side, "annots": annots}


def mcq_block(el: Tag, terms: dict) -> dict:
    q = el.find(class_="mcq-q")
    qmd = itext(q, terms=terms) if q else None
    opts = []
    for lab in el.select("label.mcq-opt"):
        inp = lab.find("input")
        val = inp.get("value") if inp else None
        name = inp.get("name") if inp else None
        if inp:
            inp.extract()
        opts.append({"value": val, "name": name, "md": itext(lab, terms=terms)})
    return {"t": "exercise", "kind": "mcq", "q": qmd, "options": opts,
            "group": next((o["name"] for o in opts if o["name"]), None)}


def assign_block(tbl: Tag, terms: dict) -> dict:
    rows = []
    for tr in tbl.select("tr.assign-row"):
        tds = tr.find_all("td")
        owners = [{"owner": b.get("data-owner"), "label": itext(b, terms=terms)}
                  for b in tr.select("button.assign-opt")]
        for b in tr.select("button.assign-opt"):
            b.extract()
        step = itext(tds[0], terms=terms) if tds else itext(tr, terms=terms)
        rows.append({"step": step, "answer": tr.get("data-answer"), "options": owners})
    return {"t": "exercise", "kind": "assign", "rows": rows}


# ---------------------------------------------------------------------------
# Answer keys: data attributes + JS constants
# ---------------------------------------------------------------------------

def js_object(js: str, name: str) -> str | None:
    """Return the source text of `const <name> = {...};` (brace-matched)."""
    m = re.search(rf"const\s+{re.escape(name)}\s*=\s*\{{", js)
    if not m:
        return None
    i = m.end() - 1
    depth, in_str, quote, esc = 0, False, "", False
    for j in range(i, len(js)):
        ch = js[j]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                in_str = False
            continue
        if ch in "'\"`":
            in_str, quote = True, ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return js[i:j + 1]
    return None


def strip_html(s: str) -> str:
    """JS feedback strings carry <strong> markup; keep it as Markdown."""
    s = re.sub(r"<strong>(.*?)</strong>", r"**\1**", s, flags=re.S)
    s = re.sub(r"<em>(.*?)</em>", r"*\1*", s, flags=re.S)
    s = re.sub(r"<code>(.*?)</code>", r"`\1`", s, flags=re.S)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("\\'", "'").replace('\\"', '"').replace("\\n", "\n")
    return re.sub(r"[ \t]+", " ", s).strip()


def js_strings(src: str) -> dict:
    """Pull `key:'value'` pairs out of a (possibly nested) JS object literal."""
    out = {}
    for m in re.finditer(r"(\w+)\s*:\s*'((?:[^'\\]|\\.)*)'", src):
        out[m.group(1)] = strip_html(m.group(2))
    return out


def mcq_correct(js: str, sid: str) -> str | None:
    """The correct option letter, read out of this screen's own submit function."""
    fn = re.search(rf"function submit{sid}\(\)\{{(.*?)\n\}}", js, re.S)
    if not fn:
        return None
    m = re.search(r"const pass\s*=\s*sel\.value===\s*'(\w+)'", fn.group(1))
    return m.group(1) if m else None


def model_answer_blocks(screen: Tag, sid: str, terms: dict) -> list[dict] | None:
    """A written exercise's model answer: either `#<sid>-answer` or a reveal details."""
    el = screen.find(id=f"{sid}-answer")
    if el is not None:
        return blocks_in(el, terms)
    for d in screen.find_all("details"):
        summ = d.find("summary")
        if summ and re.search(r"model answer", summ.get_text(" ", strip=True), re.I):
            summ.extract()
            return blocks_in(d, terms)
    return None


def answer_keys(soup: BeautifulSoup, js: str, terms: dict) -> dict:
    ans: dict = {}

    # Bucket sorts (S04, S09): the answer is on each chip.
    for pool in soup.select(".bucket-pool"):
        sid = (pool.get("id") or "").replace("-pool", "")
        screen = pool.find_parent("section")
        sid = sid or (screen.get("id") if screen else "?")
        buckets = {}
        for b in (screen.select(".bucket") if screen else []):
            h = b.find(class_="bucket-h")
            key = (b.get("id") or "").replace(f"{sid}-placed-", "")
            if h:
                buckets[key] = itext(h, terms=terms)
        chips = [{"id": c.get("data-id"), "label": itext(c, terms=terms),
                  "answer": c.get("data-answer")}
                 for c in pool.select(".bucket-chip")]
        ans[sid] = {"kind": "bucket", "buckets": buckets, "chips": chips}

    # S06_ANSWERS / S06_RATIONALE are dead code in this build: `submitS06` reads
    # `input[name="S06g1"]` radios that the shipped DOM does not contain (S06 is a
    # dropdown-matching screen). Only honour them if the inputs are really there,
    # so a stale constant never becomes a published answer key.
    s06 = js_object(js, "S06_ANSWERS")
    if s06 and soup.select_one('input[name="S06g1"]'):
        key = {m.group(1): m.group(2) for m in re.finditer(r"(\w+)\s*:\s*'(\w+)'", s06)}
        rat = js_object(js, "S06_RATIONALE") or ""
        per = {}
        for g in key:
            blk = re.search(rf"{g}\s*:\s*\{{(.*?)\n  \}}", rat, re.S)
            per[g] = js_strings(blk.group(1)) if blk else {}
        ans.setdefault("S06", {}).update({"kind": "mcq-group", "key": key, "rationale": per})

    s30 = js_object(js, "S30_DATA")
    if s30:
        per = {}
        for m in re.finditer(r"(S30q\d+)\s*:\s*\{\s*ans:\s*'(\w+)'\s*,\s*fb:\s*\{(.*?)\}\}", s30, re.S):
            per[m.group(1)] = {"answer": m.group(2), "feedback": js_strings(m.group(3))}
        ans["S30"] = {"kind": "mcq-set", "questions": per}

    # S23 and S31 each hold one MCQ whose correct option is hard-coded in their own
    # submit function, with the per-option prose in a sibling constant.
    for sid, const in (("S23", "S23_WRONG_FB"), ("S31", "S31_FB")):
        key = mcq_correct(js, sid)
        if not key:
            continue
        fn = re.search(rf"function submit{sid}\(\)\{{(.*?)\n\}}", js, re.S).group(1)
        rat = re.search(r"rat\.innerHTML\s*=\s*'(.+?)';", fn, re.S)
        entry = ans.setdefault(sid, {})
        entry.update({
            "mcq_key": key,
            "mcq_rationale": strip_html(rat.group(1)) if rat else None,
            "mcq_options": js_strings(js_object(js, const) or ""),
        })
        entry.setdefault("kind", "mcq")

    # Checklists (S15, S18): data-correct on each item.
    for lst in soup.select('[id$="-list"]'):
        sid = (lst.get("id") or "").replace("-list", "")
        items = lst.select(".check-item")
        if not items:
            continue
        rows = []
        for it in items:
            num = it.find(class_="diagram-node-num")
            if num:
                num.extract()
            rows.append({"label": itext(it, terms=terms),
                         "correct": it.get("data-correct") == "true"})
        req = re.search(rf"submitChecklist\('{sid}',\s*(\d+)\)", js)
        ans[sid] = {"kind": "checklist", "items": rows,
                    "required": int(req.group(1)) if req else
                                sum(1 for r in rows if r["correct"])}

    # Dropdown matching (S06 sets, S25): data-answer on each <select>.
    for sel_sid in {s.find_parent("section").get("id")
                    for s in soup.select("select.match-select") if s.find_parent("section")}:
        screen = soup.find("section", id=sel_sid)
        rows = []
        for row in screen.select(".match-row"):
            sel = row.find("select")
            if not sel:
                continue
            # S25 hides the author's own exemplar reason next to each row; it is the
            # most useful part of the key, so lift it out before reading the prompt.
            ex = row.find(class_="s25-exemplar")
            exemplar = itext(ex, terms=terms) if ex else None
            if ex:
                ex.extract()
            opts = [o.get_text(strip=True) for o in sel.find_all("option") if o.get_text(strip=True)
                    and o.get_text(strip=True) != "Choose..."]
            sel_copy = sel.extract()
            rows.append({"item": itext(row, terms=terms), "set": sel_copy.get("data-set", "1"),
                         "answer": sel_copy.get("data-answer"), "options": opts,
                         "exemplar": exemplar})
        fb = js_object(js, "MATCH_FB") or ""
        blk = re.search(rf"{sel_sid}\s*:\s*\{{(.*?)\n  \}}", fb, re.S)
        entry = ans.setdefault(sel_sid, {})
        entry.update({"kind": "match" if entry.get("kind") is None else entry["kind"],
                      "match_rows": rows,
                      "match_feedback": js_strings(blk.group(1)) if blk else {}})

    # Assign table (S10): data-answer per row.
    for tbl in soup.select("table.assign-table"):
        screen = tbl.find_parent("section")
        sid = screen.get("id") if screen else "?"
        ans.setdefault(sid, {}).update(
            {"kind": "assign", **{k: v for k, v in assign_block(tbl, terms).items() if k != "t"}})

    # Written exercises: the module's own model answer is already in the DOM, either
    # as `#<sid>-answer` (S20) or behind a "Reveal the model answer" details (S27, S31).
    for screen in soup.find_all("section"):
        sid = screen.get("id")
        if not sid or not screen.select_one(".honor-input, [id$='-answer']"):
            continue
        entry = ans.setdefault(sid, {})
        entry.setdefault("kind", "written")
        model = model_answer_blocks(screen, sid, terms)
        if model:
            entry["model_answer"] = model
        prompts = [itext(q, terms=terms) for q in screen.select(".honor-q")]
        if prompts:
            entry["prompts"] = prompts
        fb = js_object(js, f"{sid}_FB")
        if fb and sid != "S31":          # S31_FB is its MCQ's per-option prose
            entry["bands"] = js_strings(fb)

    # The calculator's own pricing model (S23) -- worth stating rather than hiding.
    pm = re.search(r"const price=(\{.*?\});\s*const base=(\{.*?\});", js, re.S)
    if pm:
        ans.setdefault("S23", {})["calculator"] = {"price": pm.group(1), "base": pm.group(2)}

    # Bucket pass-feedback and assign/checklist prose, keyed by screen.
    for sid, pat in (("S04", r"if\(sid==='S04'\) fb\.innerHTML='(.*?)';"),
                     ("S09", r"if\(sid==='S09'\) fb\.innerHTML='(.*?)';")):
        m = re.search(pat, js, re.S)
        if m and sid in ans:
            ans[sid]["pass_feedback"] = strip_html(m.group(1))
    m = re.search(r"fb\.innerHTML='<strong>Cleanly decomposed\.(.*?)';", js, re.S)
    if m and "S10" in ans:
        ans["S10"]["pass_feedback"] = strip_html("<strong>Cleanly decomposed." + m.group(1))
    cl = js_object(js, "CL_FB") or re.search(r"const CL_FB = \{(.*?)\n  \};", js, re.S)
    cl_src = cl if isinstance(cl, str) else (cl.group(1) if cl else "")
    for sid in ("S15", "S18"):
        blk = re.search(rf"{sid}\s*:\s*\{{(.*?)\}}", cl_src, re.S)
        if blk and sid in ans:
            ans[sid]["pass_feedback"] = js_strings(blk.group(1)).get("c")
    return ans


# ---------------------------------------------------------------------------
# Screens
# ---------------------------------------------------------------------------

TAG_KINDS = {"tag-teaching": "teaching", "tag-checkpoint": "checkpoint",
             "tag-exercise": "exercise", "tag-failure": "failure"}


def screen_record(sec: Tag, terms: dict) -> dict:
    meta = sec.find(class_="screen-meta")
    kind, kind_label, minutes, label = None, None, None, None
    if meta:
        tag = meta.find(class_="tag")
        if tag:
            kind = next((TAG_KINDS[c] for c in (tag.get("class") or []) if c in TAG_KINDS),
                        tag.get_text(strip=True).lower())
            # Keep the module's own wording. `tag-failure` reads "Watch Out" on the
            # page; rendering the class name instead produced a bare, cryptic
            # "Failure" in the document.
            kind_label = tag.get_text(" ", strip=True) or None
        spans = [s.get_text(" ", strip=True) for s in meta.find_all("span")]
        spans = [s for s in spans if s and s != "·"]
        mins = [s for s in spans if re.fullmatch(r"\d+\s*min", s)]
        minutes = mins[0] if mins else None
        rest = [s for s in spans[1:] if s not in mins]
        label = rest[-1] if rest else None
    title_el = sec.find(class_="screen-title")
    return {
        "id": sec.get("id"),
        "kind": kind,
        "kind_label": kind_label,
        "minutes": minutes,
        "section_label": label,
        "title": itext(title_el, terms=terms) if title_el else None,
        "blocks": blocks_of(sec, terms),
    }


def extract(html: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    scripts = soup.find_all("script")
    js = "\n".join(s.get_text() for s in scripts)

    LIVE_IDS.clear()
    for pat in (r"getElementById\('([^']+)'\)\.(?:textContent|innerHTML)",
                r"getElementById\(`([^`$]+)`\)\.(?:textContent|innerHTML)"):
        LIVE_IDS.update(re.findall(pat, js))

    terms: dict = {}
    # Both passes consume their soup -- `blocks_of` extracts labels and option buttons
    # out of the tree as it goes -- so the answer pass gets its own parse. Sharing one
    # soup silently emptied every assign row's option list.
    screens = [screen_record(s, terms) for s in soup.find_all("section")]
    ans = answer_keys(BeautifulSoup(html, "lxml"), js, terms)

    sections = []
    src = js_object(js, "SECTIONS") or ""
    for m in re.finditer(r"\{id:'(\w+)',\s*label:'([^']*)',\s*screens:\[([^\]]*)\]\}",
                         re.search(r"const SECTIONS = \[(.*?)\n\];", js, re.S).group(1)
                         if re.search(r"const SECTIONS = \[", js) else src):
        sections.append({"id": m.group(1), "label": m.group(2).replace("\\'", "'"),
                         "screens": re.findall(r"'([^']+)'", m.group(3))})

    titles = {}
    for m in re.finditer(r"\{id:'(\w+)',section:(\d+),title:'((?:[^'\\]|\\.)*)'\}", js):
        titles[m.group(1)] = {"section": int(m.group(2)),
                              "title": m.group(3).replace("\\'", "'")}
    for s in screens:
        if s["id"] in titles:
            s["nav_title"] = titles[s["id"]]["title"]
            s["section_index"] = titles[s["id"]]["section"]

    # Glossary screen: definition list of details.gloss-item
    glossary = dict(terms)
    gl = soup.find("section", id="GLOSSARY")
    if gl:
        for d in gl.select("details.gloss-item"):
            summ = d.find("summary")
            if not summ:
                continue
            term = itext(summ, terms=None)
            body = " ".join(itext(p, terms=None) for p in d.find_all("p"))
            if term:
                glossary[term] = body or glossary.get(term, "")

    body = BeautifulSoup(html, "lxml")
    for t in body(["script", "style"]):
        t.decompose()
    words = len(body.get_text(" ", strip=True).split())

    title_el = soup.find("title")
    mn = re.search(r"const MODULE_N\s*=\s*(\d+)", js)
    return {
        "meta": {
            "title": title_el.get_text(strip=True) if title_el else None,
            "module_n": int(mn.group(1)) if mn else None,
            "store_key": (re.search(r"const STORE_KEY = '([^']+)'", js) or [None, None])[1],
            "next_module_url": (re.search(r"const NEXT_MODULE_URL = '([^']*)'", js) or [None, ""])[1],
            "screens": len(screens),
            "sections": len(sections),
            "checkpoints": re.findall(r"'(\w+)'",
                                      (re.search(r"const CHECKPOINTS = \[(.*?)\];", js) or
                                       ["", ""])[1]),
            "words": words,
        },
        "sections": sections,
        "screens": screens,
        "glossary": glossary,
        "answers": ans,
    }


def coverage(html: str, data: dict) -> dict:
    """How much of the module's visible text made it into the blocks.

    A container whose children are all skipped, or one holding only loose text, can
    come back empty and take its paragraph with it -- silently, because the document
    still looks plausible. Comparing word multisets catches that; widget chrome and
    answer keys are expected to be missing, so this is a tripwire, not an assertion.
    """
    def words(s: str) -> list[str]:
        return re.findall(r"[a-z0-9]+", s.lower())

    soup = BeautifulSoup(html, "lxml")
    for t in soup(["script", "style"]):
        t.decompose()
    src = words(soup.get_text(" ", strip=True))

    got: list[str] = []

    def walk(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in ("md", "text", "title", "summary", "label", "item", "step",
                         "front", "eyebrow", "caption"):
                    if isinstance(v, str):
                        got.extend(words(v))
                elif k in ("items", "rows", "head", "blocks", "panels", "back",
                           "options", "chips", "match_rows", "model_answer",
                           "cards", "nodes", "side", "annots"):
                    walk(v)
                elif isinstance(v, (dict, list)):
                    walk(v)
        elif isinstance(obj, list):
            for v in obj:
                if isinstance(v, str):
                    got.extend(words(v))
                else:
                    walk(v)

    walk(data["screens"])
    walk(data["answers"])
    got.extend(w for term, defn in data["glossary"].items()
               for w in words(term) + words(defn))

    import collections
    missing = collections.Counter(src) - collections.Counter(got)
    return {"source_words": len(src), "kept_words": len(got),
            "missing_words": sum(missing.values()),
            "top_missing": missing.most_common(12)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Parse a Skilljar SCORM module into module.json.")
    ap.add_argument("target", help="module directory (holding module.html) or the HTML file")
    ap.add_argument("--out", default=None)
    ap.add_argument("--outline", action="store_true", help="print the outline; write nothing")
    ap.add_argument("--coverage", action="store_true",
                    help="also report which source words no block kept")
    a = ap.parse_args()

    p = Path(a.target)
    src = p / "module.html" if p.is_dir() else p
    raw = src.read_text(encoding="utf-8")
    data = extract(raw)

    m = data["meta"]
    print(f"{m['title']}")
    print(f"  {m['sections']} sections, {m['screens']} screens, "
          f"{len(m['checkpoints'])} checkpoints, {m['words']:,} words")
    print(f"  glossary: {len(data['glossary'])} terms · answer keys: {len(data['answers'])}")
    cov = coverage(raw, data)
    pct = 100 * (1 - cov["missing_words"] / max(1, cov["source_words"]))
    print(f"  text coverage: {pct:.1f}% ({cov['missing_words']:,} of "
          f"{cov['source_words']:,} source words unaccounted for)")
    if a.coverage:
        for w, n in cov["top_missing"]:
            print(f"      {n:4d}  {w}")
    if a.outline:
        by_id = {s["id"]: s for s in data["screens"]}
        for sec in data["sections"]:
            print(f"\n{sec['label']}")
            for sid in sec["screens"]:
                s = by_id.get(sid, {})
                nb = len(s.get("blocks", []))
                print(f"   {sid:9s} {str(s.get('kind')):11s} {str(s.get('minutes') or ''):6s} "
                      f"{nb:3d} blocks  {s.get('nav_title') or s.get('title') or ''}")
        return 0

    out = Path(a.out) if a.out else (src.parent / "module.json")
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\nwrote {out}  ({out.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
