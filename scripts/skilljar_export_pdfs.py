#!/usr/bin/env python3
"""Export each Skilljar lesson page of a module to a self-contained PDF, and copy the
module's attachments alongside them.

The PDF is built from the extracted lesson prose + its page figures (embedded as data
URIs by pandoc), not from a print of the live Skilljar page -- so it carries no nav
chrome, no cookie banner, and no network dependency.

    python scripts/skilljar_export_pdfs.py <module_dir> <out_dir> [--prefix "GCP - "]
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

CSS = """
<style>
  @page { size: A4; margin: 18mm 16mm; }
  body { font-family: "Segoe UI", -apple-system, Roboto, Helvetica, Arial, sans-serif;
         font-size: 11pt; line-height: 1.55; color: #1f2933; }
  h1 { font-size: 20pt; color: #065f46; border-bottom: 2px solid #059669;
       padding-bottom: 6px; }
  h2 { font-size: 14pt; color: #047857; margin-top: 1.4em; }
  h3, h4 { font-size: 12pt; color: #047857; }
  img { max-width: 100%; height: auto; display: block; margin: 12px auto;
        border: 1px solid #d1d5db; border-radius: 4px; }
  pre { background: #f3f4f6; border-left: 3px solid #059669; padding: 10px 12px;
        overflow-x: auto; font-size: 9.5pt; }
  code { background: #f3f4f6; padding: 1px 4px; border-radius: 3px; font-size: 9.5pt; }
  pre code { background: none; padding: 0; }
  blockquote { border-left: 3px solid #a7f3d0; margin-left: 0; padding-left: 12px;
               color: #374151; }
  a { color: #047857; }
  em.src { color: #6b7280; font-size: 9pt; }
</style>
"""


def find_edge() -> str:
    for c in EDGE_CANDIDATES:
        if Path(c).exists():
            return c
    raise SystemExit("Microsoft Edge not found; cannot render PDFs.")


def safe_name(s: str) -> str:
    bad = '<>:"/\\|?*'
    out = "".join(("-" if ch in bad else ch) for ch in s).strip(" .")
    return out or "untitled"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--prefix", default="")
    a = ap.parse_args()

    mod = Path(a.module_dir)
    # Edge's --print-to-pdf silently fails ("Access is denied") on a relative path.
    out = Path(a.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    edge = find_edge()

    module = json.loads((mod / "module.json").read_text(encoding="utf-8"))
    lessons = module.get("lessons", [])

    made, empty = [], []
    for les in lessons:
        ldir = mod / les["dir"]
        page_md = ldir / "page.md"
        if not page_md.exists():
            continue
        md = page_md.read_text(encoding="utf-8")
        # pandoc -s renders the title itself; drop page.md's leading "# <title>" so the
        # heading does not appear twice.
        if md.startswith("# "):
            md = md.split("\n", 1)[1].lstrip("\n")
        body = md.split("*\n\n", 1)[-1].strip()
        has_text = len(body) > 0
        if not has_text:
            empty.append(les["title"])
            md = md.rstrip() + (
                "\n\n*This lesson page carries no written content beyond its video; "
                "the narration is in the formatted transcript.*\n"
            )

        with tempfile.TemporaryDirectory() as td:
            tmp_md = Path(td) / "page.md"
            tmp_md.write_text(md, encoding="utf-8")
            html = Path(td) / "page.html"
            css = Path(td) / "style.html"
            css.write_text(CSS, encoding="utf-8")
            r = subprocess.run(
                ["pandoc", str(tmp_md), "-s", "--embed-resources",
                 "-H", str(css), "--resource-path", str(ldir),
                 "--metadata", f"title={les['title']}", "-o", str(html)],
                capture_output=True, text=True,
            )
            if r.returncode != 0:
                print(f"  ! pandoc failed for {les['title']}: {r.stderr.strip()[:160]}")
                continue

            pdf = out / f"{a.prefix}{safe_name(les['title'])}.pdf"
            subprocess.run(
                [edge, "--headless=new", "--disable-gpu", "--no-sandbox",
                 "--virtual-time-budget=20000",
                 f"--user-data-dir={Path(td) / 'ud'}",
                 f"--print-to-pdf={pdf.resolve()}", "--no-pdf-header-footer",
                 html.resolve().as_uri()],
                capture_output=True, text=True,
            )
            if pdf.exists():
                made.append(pdf)
                kb = pdf.stat().st_size // 1024
                mark = "" if has_text else "   (no page text)"
                print(f"  + {pdf.name}  {kb} KB{mark}")
            else:
                print(f"  ! no PDF produced for {les['title']}")

    # Attachments
    dl = mod / "downloads"
    copied = []
    if dl.exists():
        for f in sorted(dl.iterdir()):
            if f.is_file() and f.name != "index.json":
                shutil.copy2(f, out / f.name)
                copied.append(f.name)
                print(f"  + {f.name}  {f.stat().st_size // 1024} KB  (attachment)")

    print(f"\n{len(made)} PDFs, {len(copied)} attachments -> {out}")
    if empty:
        print(f"lesson pages with no written content ({len(empty)}): {', '.join(empty)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
