#!/usr/bin/env python3
"""Re-encode photographic figures that Substack shipped as PNG into JPEG, fixing refs.

A photograph stored as PNG survives `_sb_downscale.py` at ten times the size it needs —
two such files pushed one 7-figure document to 5.1 MB of base64. This converts any
photographic PNG to JPEG, renames it, and rewrites every Markdown file that referenced the
old name, so nothing is left dangling.

Renaming matters rather than just re-encoding in place: pandoc's `--embed-resources`
stamps the data: URI's MIME type from the file extension, so JPEG bytes behind a .png name
would be served as image/png.

Usage: _sb_repack.py <figs_dir> [...] --md-dir Input --md-dir Output/Formatted
                     [--max-width 1280] [--quality 84] [--colors-threshold 3000]
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from PIL import Image


def distinct_colors(im: Image.Image) -> int:
    small = im.convert("RGB").resize((160, 160), Image.BILINEAR)
    return len(small.getcolors(maxcolors=100_000) or [])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+", type=Path)
    ap.add_argument("--md-dir", action="append", type=Path, default=[])
    ap.add_argument("--max-width", type=int, default=1280)
    ap.add_argument("--quality", type=int, default=84)
    ap.add_argument("--colors-threshold", type=int, default=3000)
    ap.add_argument("--min-bytes", type=int, default=400_000,
                    help="leave small PNGs alone; only the heavy ones are worth churning")
    a = ap.parse_args()

    renames: dict[str, str] = {}
    saved = 0
    for d in a.dirs:
        for p in sorted(d.glob("*.png")):
            n0 = p.stat().st_size
            if n0 < a.min_bytes:
                continue
            try:
                im = Image.open(p)
                im.load()
            except Exception as e:                         # noqa: BLE001
                print(f"  ! {p.name}: {type(e).__name__}")
                continue
            if distinct_colors(im) < a.colors_threshold:
                continue                                    # flat art: PNG is right for it
            if im.width > a.max_width:
                im = im.resize((a.max_width, round(im.height * a.max_width / im.width)),
                               Image.LANCZOS)
            new = p.with_suffix(".jpg")
            im.convert("RGB").save(new, quality=a.quality, optimize=True)
            n1 = new.stat().st_size
            p.unlink()
            saved += n0 - n1
            renames[f"{d.name}/{p.name}"] = f"{d.name}/{new.name}"
            print(f"  {d.name}/{p.name}  {n0/1e6:.2f} -> {n1/1e6:.2f} MB")

    if not renames:
        print("nothing to repack")
        return

    touched = 0
    for md_dir in a.md_dir:
        for md in md_dir.rglob("*.md"):
            txt = old = md.read_text(encoding="utf-8")
            for a_, b_ in renames.items():
                txt = txt.replace(a_, b_)
            if txt != old:
                md.write_text(txt, encoding="utf-8")
                touched += 1
                print(f"  ref-fixed {md.name}")
    print(f"{len(renames)} figures repacked, {saved/1e6:.1f} MB saved, "
          f"{touched} markdown file(s) updated")


if __name__ == "__main__":
    main()
