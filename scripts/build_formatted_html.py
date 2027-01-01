#!/usr/bin/env python3
"""Build one formatted-transcript HTML from its Markdown, then verify it.

Runs the house-style pipeline of `Notes/FormattedTranscript_Style.md` §5-§5.1 in one
step, so every document in a batch is built identically:

    pandoc (emerald theme, --embed-resources)  ->  heading_backlinks  ->  verify

Verification (all of it, every run):
  * figures embedded as data: URIs == the Markdown's image count
  * no surviving relative src=".." and no fetched external subresource
  * emerald theme present
  * every href="#..." resolves against ALL ids (pandoc emits cbN-M ids in code blocks,
    so comparing against heading ids alone gives false positives)
  * one TOC backlink per section heading: toclink count == H2+H3 count - 1

Usage:
    python scripts/build_formatted_html.py Output/Formatted/<stem>.md [...] [--no-verify]
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME = ROOT / "Refs" / "formatted_transcript_style.html"
PY = ROOT / ".venv" / "Scripts" / "python.exe"
BACKLINKS = ROOT / "scripts" / "heading_backlinks.py"

IMG_MD_RE = re.compile(r"^!\[", re.MULTILINE)
TITLE_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)


def build(md: Path) -> Path:
    html = md.with_suffix(".html")
    title = (TITLE_RE.search(md.read_text(encoding="utf-8")) or [None, md.stem])[1]
    cmd = ["pandoc", "-f", "markdown-implicit_figures", md.name, "-s",
           "--embed-resources", "-H", str(THEME), "--metadata", f"title={title}",
           "-o", html.name]
    r = subprocess.run(cmd, cwd=md.parent, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"pandoc failed for {md.name}:\n{r.stderr.strip()[:1500]}")
    if r.stderr.strip():
        for line in r.stderr.strip().splitlines()[:6]:
            print(f"    pandoc: {line}")
    r = subprocess.run([str(PY), str(BACKLINKS), str(html)],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"heading_backlinks failed for {html.name}: {r.stdout}{r.stderr}")
    print("    " + r.stdout.strip())
    return html


def verify(md: Path, html: Path) -> list[str]:
    doc = html.read_text(encoding="utf-8", errors="replace")
    fails: list[str] = []

    n_md_imgs = len(IMG_MD_RE.findall(md.read_text(encoding="utf-8")))
    n_embedded = doc.count("data:image")
    if n_embedded < n_md_imgs:
        fails.append(f"figures: {n_embedded} data:image for {n_md_imgs} markdown images")

    if re.search(r'src="\.\.', doc):
        fails.append("portability: a relative src=\"..\" survived (image not embedded)")
    if re.search(r'(?:src|srcset|@import|<link[^>]*href)="https?://', doc):
        fails.append("portability: a fetched external subresource is present")
    if "059669" not in doc:
        fails.append("theme: emerald #059669 not found")

    ids = set(re.findall(r'id="([^"]+)"', doc))
    hrefs = {h for h in re.findall(r'href="#([^"]+)"', doc)}
    missing = sorted(hrefs - ids)
    if missing:
        fails.append(f"anchors: {len(missing)} unresolved -> {', '.join(missing[:6])}")

    n_links = doc.count('class="toclink"')
    heads = re.findall(r'<h([23]) id="[^"]*"[^>]*>(.*?)</h\1>', doc, re.DOTALL)
    # A heading that is itself a link cannot be wrapped (nested <a> is invalid HTML), so
    # heading_backlinks skips it by design; exclude those from the expected count.
    n_heads = len(heads)
    n_linked_heads = sum(1 for _lvl, inner in heads if "<a " in inner and "toclink" not in inner)
    want = n_heads - 1 - n_linked_heads
    if n_links != want:
        fails.append(f"backlinks: {n_links} toclinks for {n_heads} H2/H3 "
                     f"({n_linked_heads} skipped as link-headings) - want {want}")
    return fails


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("md", nargs="+", type=Path)
    ap.add_argument("--no-verify", action="store_true")
    a = ap.parse_args()

    rc = 0
    for md in a.md:
        print(f"\n== {md.name}")
        html = build(md)
        size = html.stat().st_size / 1e6
        if a.no_verify:
            print(f"    {html.name}  {size:.1f} MB  (verification skipped)")
            continue
        fails = verify(md, html)
        status = "PASS" if not fails else "FAIL"
        print(f"    {html.name}  {size:.1f} MB  {status}")
        for f in fails:
            print(f"      !! {f}")
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
