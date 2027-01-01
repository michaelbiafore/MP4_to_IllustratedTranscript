#!/usr/bin/env python3
"""
Add a shaded per-section summary box under every section heading of a built
formatted-transcript HTML.

Platform-agnostic: it reads the built HTML, not a course directory, so it works for
/fetch-udemy, /skilljar-course and the MP4 commands alike.

Two subcommands:

    anchors <html>                      list the heading anchors (and write a JSON
                                        skeleton with --skeleton) so the summaries are
                                        keyed to the ids pandoc ACTUALLY produced
    apply <html> <summaries.json>       inject the boxes, in place by default

Why `anchors` exists: pandoc 3.6 keeps the dot in "vs.", so
`### CLAUDE.md vs. Skill vs. Hook` becomes `claude.md-vs.-skill-vs.-hook` — a dot after
*each* "vs.". Deriving an id by hand gets this wrong. Always list, never guess.

`apply` is idempotent: existing boxes and the injected CSS are stripped first, so a
document can be rebuilt any number of times.

Usage:
    python scripts/summary_boxes.py anchors Output/Formatted/X.html [--skeleton out.json]
    python scripts/summary_boxes.py apply   Output/Formatted/X.html summaries.json
    python scripts/summary_boxes.py apply   Output/Formatted/X.html s.json --out Sum_X.html
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import re
import sys
from pathlib import Path

# Sections that never get a box: the TOC has nothing to summarise, and Key Takeaways
# already IS the document's summary.
SKIP = {"table-of-contents", "key-takeaways"}

CSS_OPEN = "/* --- per-section summary boxes (summary_boxes.py) --- */"
CSS_CLOSE = "/* --- end per-section summary boxes --- */"

BOX_CSS = f"""{CSS_OPEN}
.sum-box {{
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-left: 4px solid var(--accent);
  border-radius: 0 10px 10px 0;
  margin: 1.1rem 0 1.6rem;
  padding: 0.85rem 1.2rem 0.85rem 0;
}}
.sum-box > .sum-label {{
  display: block;
  margin: 0 0 0.45rem 2.2rem;
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 1.2px;
  text-transform: uppercase;
  color: var(--accent);
}}
.sum-box > ul {{ margin: 0; padding-left: 2.2rem; }}
.sum-box > ul > li {{
  margin: 0.3rem 0;
  font-size: 0.94rem;
  line-height: 1.5;
  color: #0f172a;
}}
@media print {{ .sum-box {{ break-inside: avoid; }} }}
{CSS_CLOSE}
"""

HEADING_RE = re.compile(r'<(h[23]) id="([^"]+)"[^>]*>(.*?)</\1>', re.DOTALL)
BOX_RE = re.compile(r'\n<div class="sum-box">.*?\n</div>', re.DOTALL)
# The block owns its own trailing newline and the pattern matches exactly that, so strip
# is the precise inverse of inject. Do NOT add a leading \n* here: it would also swallow
# the newline that belongs to the document, and strip would not round-trip.
CSS_RE = re.compile(re.escape(CSS_OPEN) + r".*?" + re.escape(CSS_CLOSE) + r"\n",
                    re.DOTALL)
# Only a *fetched* subresource breaks offline rendering. An <a href="https://…"> in a
# Resources table is a hyperlink the reader clicks — the Portability Mandate allows it.
FETCHED_RE = re.compile(r'(?:src|srcset|@import|<link[^>]*href)="https?://')


def sections(doc: str) -> list[tuple[str, str, str]]:
    """(level, anchor id, heading text) for every section heading, skips excluded."""
    out = []
    for m in HEADING_RE.finditer(doc):
        anchor = m.group(2)
        if anchor in SKIP:
            continue
        text = htmllib.unescape(re.sub(r"<[^>]+>", "", m.group(3))).strip()
        out.append((m.group(1), anchor, text))
    return out


INLINE_MD = (
    (re.compile(r"\*\*(.+?)\*\*", re.S), r"<strong>\1</strong>"),
    (re.compile(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", re.S), r"<em>\1</em>"),
    (re.compile(r"`([^`]+)`"), r"<code>\1</code>"),
)


def inline_md(text: str) -> str:
    """Bullets are injected as raw HTML, so **bold** would otherwise ship verbatim.

    Authors write these summaries alongside Markdown documents and reach for Markdown
    emphasis by reflex. Anything already written as HTML passes through untouched.
    """
    for pattern, repl in INLINE_MD:
        text = pattern.sub(repl, text)
    return text


def build_box(bullets: list[str]) -> str:
    items = "\n".join("    <li>%s</li>" % inline_md(b.strip()) for b in bullets)
    return ('\n<div class="sum-box">\n'
            '  <span class="sum-label">Summary</span>\n'
            "  <ul>\n%s\n  </ul>\n"
            "</div>" % items)


def cmd_anchors(args) -> int:
    src = Path(args.html)
    doc = src.read_text(encoding="utf-8", errors="replace")
    secs = sections(doc)
    for level, anchor, text in secs:
        indent = "  " if level == "h3" else ""
        print(f"{indent}{level}  {anchor:<58} {text}")
    print(f"\n{len(secs)} section(s) needing a summary "
          f"(skipped: {', '.join(sorted(SKIP))})")
    if args.skeleton:
        skel = {a: ["TODO(summary)"] for _, a, _ in secs}
        Path(args.skeleton).write_text(
            json.dumps(skel, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"skeleton -> {args.skeleton}")
    return 0


def cmd_apply(args) -> int:
    src = Path(args.html)
    summaries = json.loads(Path(args.summaries).read_text(encoding="utf-8"))
    out = Path(args.out) if args.out else src

    doc = src.read_text(encoding="utf-8", errors="replace")

    # Idempotence: remove any previous injection before adding this one.
    doc = BOX_RE.sub("", doc)
    doc = CSS_RE.sub("", doc)

    idx = doc.rindex("</style>")          # the theme block, last in <head>
    doc = doc[:idx] + BOX_CSS + doc[idx:]

    used: set[str] = set()

    def repl(m: re.Match) -> str:
        anchor = m.group(2)
        bullets = summaries.get(anchor)
        if not bullets or anchor in SKIP:
            return m.group(0)
        used.add(anchor)
        return m.group(0) + build_box(bullets)

    doc = HEADING_RE.sub(repl, doc)
    out.write_text(doc, encoding="utf-8")

    # A document whose h3s are fine-grained (Maven uses the publisher's own chapter
    # markers, ~6 per lecture) wants boxes on the major sections only. Without this
    # the "no summary supplied" line lists every chapter and drowns the real warning.
    levels = set((getattr(args, "levels", None) or "h2,h3").split(","))
    expected = {a for lvl, a, _ in sections(doc) if lvl in levels}
    missing_anchor = sorted(set(summaries) - used)       # key matched no heading
    uncovered = sorted(expected - used)                  # heading got no box
    todo = sum(1 for v in summaries.values()
               for b in v if "TODO(summary)" in b)

    print(f"{out.name}: {len(used)} box(es) over {len(expected)} section(s)"
          + (f" · {todo} TODO(summary)" if todo else ""))
    if missing_anchor:
        # ASCII only: this prints through cp1252 consoles, which mangle an em dash.
        print("  !! key matches no heading (run `anchors`; pandoc keeps dots): "
              + ", ".join(missing_anchor))
    if uncovered:
        print("  -- no summary supplied for: " + ", ".join(uncovered))
    if FETCHED_RE.search(doc):
        sys.exit("ABORT: output has a fetched external subresource")
    return 1 if missing_anchor else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("anchors", help="list heading anchors / write a JSON skeleton")
    a.add_argument("html")
    a.add_argument("--skeleton", help="write a {anchor: [\"TODO(summary)\"]} stub here")
    a.set_defaults(fn=cmd_anchors)

    b = sub.add_parser("apply", help="inject the summary boxes")
    b.add_argument("html")
    b.add_argument("summaries", help="JSON map {anchor id: [bullet, ...]}")
    b.add_argument("--out", help="write here instead of editing the HTML in place")
    b.add_argument("--levels", default="h2,h3",
                   help="heading levels that are expected to carry a box "
                        "(e.g. h2 when h3 is a fine-grained chapter marker)")
    b.set_defaults(fn=cmd_apply)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
