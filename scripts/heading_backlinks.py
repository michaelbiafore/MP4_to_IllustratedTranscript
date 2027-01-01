#!/usr/bin/env python3
"""
Make every section/subsection heading of a built formatted-transcript HTML a link back
to the Table of Contents.

The heading keeps its own `id`, so inbound TOC links still resolve; only its text is
wrapped:

    <h2 id="the-exam">The Exam</h2>
    <h2 id="the-exam"><a class="toclink" href="#table-of-contents" …>The Exam</a></h2>

Headings deliberately do NOT look like links — that would turn a 20-section document
into a wall of emerald. The affordance is on hover: a small up-arrow appears and the
text shifts to the accent colour. The theme already sets `scroll-behavior: smooth`, so
the jump back is animated rather than instant.

This is a standard step for **every** formatted transcript, themed or not (see
`Notes/FormattedTranscript_Style.md` §5) — it needs no per-document input, so every
command that builds a `*_FORMATTED_*.html` runs it straight after pandoc (and after
`summary_boxes apply`, where that step exists).

Idempotent: existing wrappers and the injected CSS are stripped first, so a document can
be processed any number of times.

Usage:
    python scripts/heading_backlinks.py <html> [<html> ...] [--out <path>]
    python scripts/heading_backlinks.py --strip <html> [<html> ...]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

TOC_ID = "table-of-contents"

CSS_OPEN = "/* --- heading -> TOC backlinks (heading_backlinks.py) --- */"
CSS_CLOSE = "/* --- end heading -> TOC backlinks --- */"

# The block owns its own trailing newline and the pattern matches exactly that, so strip
# is the precise inverse of inject. Do NOT add a leading \n* here: it would also swallow
# the newline that belongs to the document, and strip would not round-trip.
CSS_RE = re.compile(re.escape(CSS_OPEN) + r".*?" + re.escape(CSS_CLOSE) + r"\n",
                    re.DOTALL)

BACKLINK_CSS = f"""{CSS_OPEN}
/* The emerald theme already sets this; repeated here so documents built by plain
   `pandoc -s` also animate the jump back instead of teleporting. */
html {{ scroll-behavior: smooth; }}
/* Inherit the heading's own colour: h2 is near-black, h3 is emerald. Without this the
   theme's `a {{ color: var(--accent) }}` would repaint every h2. */
.toclink {{
  color: inherit;
  text-decoration: none;
}}
.toclink:hover {{
  /* Fallback literal for documents built by plain `pandoc -s` without the emerald
     theme file: there is no --accent there, and a bare var() would drop the colour. */
  color: var(--accent, #059669);
  text-decoration: none;          /* the theme underlines a:hover; too heavy on a heading */
}}
/* The affordance. Reserve the arrow's width always so hovering never reflows the text. */
.toclink::after {{
  content: "\\2191";
  font-size: 0.7em;
  font-weight: 400;
  margin-left: 0.4em;
  opacity: 0;
  transition: opacity 0.15s ease-in-out;
}}
.toclink:hover::after {{ opacity: 0.6; }}
.toclink:focus-visible {{ outline: 2px solid var(--accent, #059669); outline-offset: 3px; }}
@media print {{ .toclink::after {{ content: none; }} }}
{CSS_CLOSE}
"""

# `id` is not always the first attribute: pandoc emits `class` first whenever the
# heading carries one (`## Part I {#part-1 .part}`), so match it anywhere in the tag.
HEADING_RE = re.compile(
    r'(<(h[23])(?=[^>]*\bid="([^"]+)")[^>]*>)(.*?)(</\2>)', re.DOTALL)
WRAP_RE = re.compile(
    r'<a class="toclink" href="#' + TOC_ID + r'"[^>]*>(.*?)</a>', re.DOTALL)
FETCHED_RE = re.compile(r'(?:src|srcset|@import|<link[^>]*href)="https?://')


def strip(doc: str) -> str:
    """Remove the wrappers and the CSS — the exact inverse of apply()."""
    return CSS_RE.sub("", WRAP_RE.sub(r"\1", doc))


def apply(doc: str) -> tuple[str, int, list[str]]:
    doc = strip(doc)
    skipped: list[str] = []

    def repl(m: re.Match) -> str:
        open_tag, _lvl, anchor, inner, close_tag = m.groups()
        if anchor == TOC_ID:
            return m.group(0)          # the TOC must not link to itself
        if "<a " in inner:
            skipped.append(anchor)     # nesting anchors is invalid HTML
            return m.group(0)
        link = (f'<a class="toclink" href="#{TOC_ID}"'
                f' title="Back to Table of Contents">{inner}</a>')
        return open_tag + link + close_tag

    doc = HEADING_RE.sub(repl, doc)
    n = len(WRAP_RE.findall(doc))

    idx = doc.rindex("</style>")       # the theme block, last in <head>
    doc = doc[:idx] + BACKLINK_CSS + doc[idx:]
    return doc, n, skipped


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html", nargs="+")
    ap.add_argument("--out", help="write here instead of in place (one input only)")
    ap.add_argument("--strip", action="store_true", help="remove the backlinks again")
    a = ap.parse_args()

    if a.out and len(a.html) > 1:
        sys.exit("--out takes a single input file")

    rc = 0
    for p in map(Path, a.html):
        doc = p.read_text(encoding="utf-8", errors="replace")
        if f'id="{TOC_ID}"' not in doc:
            print(f"{p.name}: !! no id=\"{TOC_ID}\" heading - skipped")
            rc = 1
            continue

        if a.strip:
            out_doc, msg = strip(doc), "backlinks removed"
        else:
            out_doc, n, skipped = apply(doc)
            msg = f"{n} heading(s) link back to the TOC"
            if skipped:
                msg += f" · skipped (already contain a link): {', '.join(skipped)}"

        if FETCHED_RE.search(out_doc):
            sys.exit(f"ABORT: {p.name} would have a fetched external subresource")

        dest = Path(a.out) if a.out else p
        dest.write_text(out_doc, encoding="utf-8")
        print(f"{dest.name}: {msg}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
