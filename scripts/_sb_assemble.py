#!/usr/bin/env python3
"""Assemble a formatted transcript from a RAW article plus a structure spec.

For long essays, retyping the body risks introducing errors and costs a great deal of
effort for no gain. This takes the RAW markdown's paragraphs verbatim and interleaves a
header block, a generated Table of Contents, `##` section headings at chosen paragraph
indices, and trailing sections, writing the house-style document.

The spec is a JSON file:

    {
      "out":      "Output/Formatted/<Name>_FORMATTED_SUBSTACK.md",
      "header":   "<everything above the first --- , written by hand>",
      "sections": [[5, "Why Radicals Speak in the Conditional", "anchor-slug"], ...],
      "pullquotes": [18, 37],          # paragraphs to render as blockquotes
      "drop":     [7],                 # paragraphs to omit (subscription CTAs etc.)
      "replace":  {"3": "![Figure 1: ...](../../Input/..._figs/fig_01.png)"},
      "tail":     "<Key Takeaways + Glossary, written by hand>",
      "extra_toc":["Key Takeaways", "Glossary"]
    }

Paragraph indices are those printed by `--list`.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def paragraphs(raw: Path) -> list[str]:
    return [p.strip() for p in raw.read_text(encoding="utf-8").split("\n\n") if p.strip()]


FIG_RE = re.compile(
    r"\[?!\[Figure (\d+):[^\]]*\]\(([A-Za-z0-9._-]+_figs/[^)]+)\)(?:\]\([^)]*\))?"
)


def rewrite_figures(text: str, captions: dict[str, str]) -> str:
    """Point every figure at ../../Input/ and give it its real caption.

    The RAW markdown references figures relative to Input/ and wraps each in a link to
    the Substack CDN with `TODO` alt text. Rewriting them in place — rather than only via
    whole-paragraph `replace` entries — catches the ones nested inside blockquotes.
    """
    def one(m: re.Match) -> str:
        n, path = m.group(1), m.group(2)
        cap = captions.get(n, "")
        return f"![Figure {n}: {cap}](../../Input/{path})"

    return FIG_RE.sub(one, text)


def slug(text: str) -> str:
    s = text.lower()
    s = re.sub(r"[^\w\s-]", "", s)
    return re.sub(r"\s+", "-", s).strip("-")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("raw", type=Path)
    ap.add_argument("--spec", type=Path)
    ap.add_argument("--list", action="store_true", help="print indexed paragraph openings")
    a = ap.parse_args()

    paras = paragraphs(a.raw)
    if a.list or not a.spec:
        for i, p in enumerate(paras):
            print(f"{i:3} [{len(p.split()):4}w] {p.splitlines()[0][:110]}")
        return

    spec = json.loads(a.spec.read_text(encoding="utf-8"))
    starts = {int(i): (title, anchor or slug(title))
              for i, title, *rest in ((s[0], s[1], *(s[2:] or [None]))
                                      for s in spec["sections"])
              for anchor in [rest[0] if rest else None]}
    pull = set(spec.get("pullquotes", []))
    drop = set(spec.get("drop", []))
    repl = {int(k): v for k, v in spec.get("replace", {}).items()}
    figcaps = {str(k): v for k, v in spec.get("figcaptions", {}).items()}
    body_from = min(starts) if starts else 0

    out: list[str] = [spec["header"].rstrip(), "", "---", "", "## Table of Contents", ""]
    for i, title, *_ in spec["sections"]:
        out.append(f"- [{title}](#{starts[int(i)][1]})")
    for extra in spec.get("extra_toc", []):
        # Either "Title" (anchor derived) or ["Title", "explicit-anchor"].
        title, anchor = (extra, slug(extra)) if isinstance(extra, str) else extra
        out.append(f"- [{title}](#{anchor})")
    out += ["", "---", ""]

    for i, p in enumerate(paras):
        if i < body_from:
            continue
        # The heading goes in before the drop check, so a spec can replace the article's
        # own `## Heading` paragraph with an anchored one by listing it in both.
        if i in starts:
            title, anchor = starts[i]
            if out[-1] != "":
                out.append("")
            out += [f"## {title} {{#{anchor}}}", ""]
        if i in drop:
            continue
        text = repl.get(i, p)
        if figcaps:
            text = rewrite_figures(text, figcaps)
        if i in pull:
            text = "> " + text.replace("\n", "\n> ")
        out += [text, ""]

    out += ["---", "", spec["tail"].strip(), ""]
    dest = Path(spec["out"])
    dest.write_text("\n".join(out), encoding="utf-8")
    kept = len([i for i in range(body_from, len(paras)) if i not in drop])
    print(f"{dest}  {kept} paragraphs, {len(spec['sections'])} sections, "
          f"{len(' '.join(out).split())} words")


if __name__ == "__main__":
    main()
