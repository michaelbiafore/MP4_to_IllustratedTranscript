#!/usr/bin/env python3
"""Contact sheet of an article's downloaded figures, each labelled with its number.

The RAW markdown ships `![Figure N: TODO]` placeholders whenever Substack supplied no
caption; this sheet is what makes writing the real captions possible without opening
nineteen images one at a time.

Usage: _sb_figsheet.py <figs_dir> [...] [--out-dir scratch/sb/figsheets] [--cols 3]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+", type=Path)
    ap.add_argument("--out-dir", type=Path, default=Path("scratch/sb/figsheets"))
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--tile-width", type=int, default=620)
    ap.add_argument("--max-per-sheet", type=int, default=18)
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)

    for d in a.dirs:
        files = sorted(p for p in d.iterdir() if p.suffix.lower() in EXTS)
        if not files:
            print(f"{d.name}: no figures")
            continue
        slug = d.name.replace("_figs", "")
        for part, start in enumerate(range(0, len(files), a.max_per_sheet), 1):
            chunk = files[start:start + a.max_per_sheet]
            W = a.tile_width
            tiles = []
            for i, p in enumerate(chunk, start + 1):
                im = Image.open(p).convert("RGB")
                im = im.resize((W, max(1, round(im.height * W / im.width))), Image.LANCZOS)
                dr = ImageDraw.Draw(im)
                dr.rectangle([0, 0, 92, 24], fill=(200, 20, 20))
                dr.text((7, 7), f"fig {i:02d}", fill=(255, 255, 255))
                tiles.append(im)
            cols = min(a.cols, len(tiles))
            rows = (len(tiles) + cols - 1) // cols
            rh = max(t.height for t in tiles)
            sheet = Image.new("RGB", (cols * W, rows * rh), (18, 18, 22))
            for i, t in enumerate(tiles):
                sheet.paste(t, ((i % cols) * W, (i // cols) * rh))
            suffix = "" if len(files) <= a.max_per_sheet else f"_{part}"
            out = a.out_dir / f"{slug}{suffix}.jpg"
            sheet.save(out, quality=78)
            print(f"{out}  ({len(chunk)} figs, {sheet.size[0]}x{sheet.size[1]})")


if __name__ == "__main__":
    main()
