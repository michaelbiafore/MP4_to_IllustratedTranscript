#!/usr/bin/env python3
"""Assemble a house-style formatted transcript from a fetched John Robb Substack post.

Reads `Input/<slug>_RAW_SUBSTACK.md` (written by `_sb_to_md.py`) plus a per-article spec,
and writes `Output/Formatted/<Name>_ROBB.md` carrying everything
`Notes/FormattedTranscript_Style.md` mandates:

  * a bolded metadata header block (two trailing spaces per line, or pandoc folds it),
  * a provenance blockquote,
  * a generated Table of Contents whose anchors match pandoc 3.6's own id rules,
  * the article body **verbatim**, with its headings normalised to H2/H3 and a `---`
    rule between top-level sections,
  * real figure captions in place of the RAW `TODO` placeholders,
  * a Key Takeaways table and a mandatory Glossary.

The body text itself is never rewritten: this script moves heading levels, inserts rules
and swaps caption text, and touches nothing else.

Usage:  _jr_assemble.py <spec.json> [slug ...]      # default: every slug in the spec
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "Input"
OUT = ROOT / "Output" / "Formatted"

# `[ \t]`, never `\s`: `\s*` before `$` happily eats the newline AND the blank line that
# follows a heading, so the substitution silently welds the heading onto its first
# paragraph and pandoc then renders the text inside the heading.
HEADING_RE = re.compile(r"^(#{2,6})[ \t]+(.*?)[ \t]*#*[ \t]*$", re.MULTILINE)
FIG_RE = re.compile(r"!\[Figure (\d+):[^\]]*\]\(([^)]+)\)")
# A figure the RAW markdown wrapped in a link out to the Substack CDN.
LINKED_FIG_RE = re.compile(r"\[(!\[Figure \d+:[^\]]*\]\([^)]+\))\]\(https?://[^)]+\)")


def anchor(text: str) -> str:
    """Reproduce pandoc 3.6's `auto_identifiers` for a heading string.

    Lowercase, strip every character that is not a letter, digit, `_`, `-`, `.` or a
    space, then map runs of whitespace to single hyphens. Pandoc KEEPS the dot, so
    "Opus 4.6" becomes `opus-4.6` - see Notes/FormattedTranscript_Style.md 2.2.
    """
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)          # drop images
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)          # unwrap links
    t = re.sub(r"[*_`]", "", t)                             # drop emphasis marks
    t = t.lower().replace("’", "").replace("'", "")
    t = re.sub(r"[^\w\s.-]", "", t, flags=re.UNICODE)
    t = re.sub(r"\s+", "-", t.strip())
    t = re.sub(r"-{2,}", "-", t).strip("-")
    return t or "section"


def split_header(raw: str) -> tuple[dict, str]:
    """Separate `_sb_to_md.py`'s metadata header from the article body."""
    meta: dict[str, str] = {}
    head, _, body = raw.partition("\n---\n")
    for m in re.finditer(r"^\*\*(.+?):\*\*\s*(.*?)\s*$", head, re.MULTILINE):
        meta[m.group(1).strip()] = m.group(2).strip()
    m = re.search(r"^#\s+(.+?)\s*$", head, re.MULTILINE)
    meta["_title"] = m.group(1).strip() if m else ""
    return meta, body.strip("\n")


def normalise_headings(body: str, promote: dict[int, int]) -> str:
    """Move the article's own heading levels onto the house H2/H3 scheme."""
    def sub(m: re.Match) -> str:
        level = len(m.group(1))
        return "#" * promote.get(level, min(level, 3)) + " " + m.group(2)
    return HEADING_RE.sub(sub, body)


def apply_captions(body: str, captions: dict[str, str], slug: str) -> tuple[str, int]:
    """Replace the RAW `Figure N: TODO` placeholders with written captions."""
    body = LINKED_FIG_RE.sub(r"\1", body)                   # unwrap CDN links
    missing = []

    def sub(m: re.Match) -> str:
        n, path = m.group(1), m.group(2)
        cap = captions.get(n) or captions.get(int(n)) if captions else None
        if not cap:
            missing.append(n)
            cap = "TODO"
        return f"![Figure {n}: {cap}](../../Input/{path})"

    body = FIG_RE.sub(sub, body)
    if missing:
        print(f"    !! {slug}: no caption for figure(s) {', '.join(missing)}")
    return body, len(FIG_RE.findall(body))


def insert_headings(body: str, marks: list) -> str:
    """Give an article with no headings of its own a set of authored `##` sections.

    Each entry is [prefix, heading]: the heading goes in ahead of the first line that
    starts with `prefix`. A prefix that matches nothing is reported rather than ignored,
    since a silently dropped heading leaves a gap in the Table of Contents.
    """
    for prefix, heading in marks:
        lines = body.split("\n")
        for i, line in enumerate(lines):
            if line.startswith(prefix):
                lines[i:i] = [f"## {heading}", ""]
                body = "\n".join(lines)
                break
        else:
            print(f"    !! no line starts with {prefix!r} - heading {heading!r} dropped")
    return body


def rules_between_sections(body: str) -> str:
    """Put a `---` rule before every H2, each followed by a blank line.

    The blank line is not cosmetic: a rule pressed against the next line makes pandoc
    read the pair as a headerless simple table and silently swallow the section.
    """
    lines, out = body.split("\n"), []
    for line in lines:
        if line.startswith("## ") and out:
            # Drop trailing blanks, and any rule the article already carried, so the
            # section opens with exactly one rule instead of two stacked ones.
            while out and (not out[-1].strip() or out[-1].strip() in {"---", "___", "____"}):
                out.pop()
            out += ["", "---", ""]
        out.append(line)
    return "\n".join(out)


def build_toc(body: str, extra: list[tuple[str, str]]) -> str:
    """Bulleted TOC, H2 flush and H3 nested, with pandoc-matching anchors."""
    rows = []
    for m in HEADING_RE.finditer(body):
        level, text = len(m.group(1)), m.group(2)
        if level > 3:
            continue
        indent = "" if level == 2 else "  "
        clean = re.sub(r"[*_`]", "", text).strip()
        rows.append(f"{indent}- [{clean}](#{anchor(text)})")
    rows += [f"- [{label}](#{a})" for label, a in extra]
    return "\n".join(rows)


def table(rows: list[list[str]], headers: list[str]) -> str:
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    out += ["| " + " | ".join(c.replace("|", "\\|") for c in r) + " |" for r in rows]
    return "\n".join(out)


def assemble(slug: str, spec: dict) -> Path:
    raw = (INPUT / f"{slug}_RAW_SUBSTACK.md").read_text(encoding="utf-8")
    meta, body = split_header(raw)

    # Substack sometimes closes a post with a bare `####` and no text. It is not a
    # heading, so normalise_headings leaves it alone and pandoc renders an empty one.
    body = re.sub(r"^#{2,6}[ \t]*$", "", body, flags=re.MULTILINE)

    body = normalise_headings(body, {int(k): v for k, v in spec.get("promote", {}).items()})

    # The lede sits above the article's first heading; give it one so it reaches the TOC.
    lede = spec.get("lede_heading")
    if lede:
        first = HEADING_RE.search(body)
        at = first.start() if first else len(body)
        body = f"## {lede}\n\n" + body[:at].strip("\n") + "\n\n" + body[at:]

    if spec.get("insert_headings"):
        body = insert_headings(body, spec["insert_headings"])

    body, n_figs = apply_captions(body, spec.get("figcaptions", {}), slug)
    body = rules_between_sections(body)

    extra = [("Key Takeaways", "key-takeaways"), ("Glossary", "glossary")]
    toc = build_toc(body, extra)

    title = spec.get("title") or meta["_title"]
    header = [
        f"# {title}",
        "",
        f"**Source:** Substack article — *{meta.get('Publication', 'johnrobb.substack.com')}*  ",
        f"**Author:** {meta.get('Author', 'John Robb')}  ",
        f"**Published:** {meta.get('Published', '')}  ",
        f"**Original:** <{meta.get('URL', '')}>  ",
        f"**Length:** ~{meta.get('Declared wordcount', '').split('/')[0].strip()} words  ",
    ]
    if n_figs:
        header.append(f"**Figures:** {n_figs} drawn from the article  ")
    header += [
        "",
        "> " + spec.get("note", "").strip().replace("\n", "\n> "),
        "",
        "---",
        "",
        "## Table of Contents",
        "",
        toc,
        "",
        "---",
        "",
        "",          # a rule pressed against the next heading parses as a table
    ]

    tail = [
        "",
        "",          # body's last line pressed against `---` is a SETEXT H2: pandoc
        "---",       # promotes that line into a heading, silently and without error.
        "",
        "## Key Takeaways",
        "",
        table([[f"**{c}**", s] for c, s in spec["takeaways"]], ["Concept", "Summary"]),
        "",
        "---",
        "",
        "## Glossary {#glossary}",
        "",
        "*Every acronym and term of art used in this document, including inside quoted "
        "material.*",
        "",
    ]
    if spec.get("acronyms"):
        tail += ["### Acronyms and Notation {#acronyms}", "",
                 table([[f"**{t}**", e, m] for t, e, m in spec["acronyms"]],
                       ["Term", "Expansion", "Meaning in this document"]), ""]
    if spec.get("terms"):
        tail += ["### Terms of Art {#terms-of-art}", "",
                 table([[f"**{t}**", m] for t, m in spec["terms"]],
                       ["Term", "What it means"]), ""]

    md = "\n".join(header) + body.strip("\n") + "\n".join(tail) + "\n"
    dest = OUT / f"{spec['stem']}_ROBB.md"
    dest.write_text(md, encoding="utf-8")
    return dest


def main() -> None:
    spec_path = Path(sys.argv[1])
    specs = json.loads(spec_path.read_text(encoding="utf-8"))
    slugs = sys.argv[2:] or list(specs)
    for slug in slugs:
        dest = assemble(slug, specs[slug])
        words = len(dest.read_text(encoding="utf-8").split())
        print(f"  {slug:<34} -> {dest.name:<46} {words:>6} words")


if __name__ == "__main__":
    main()
