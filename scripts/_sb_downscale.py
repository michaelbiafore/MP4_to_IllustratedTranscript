#!/usr/bin/env python3
"""Downscale a run's article figures so the base64-embedded HTML stays emailable.

Substack serves originals at up to 3000 px; at 17px body text nothing past ~1280 px is
visible, and base64 inflates every byte by a third. Resizes in place, keeping PNG for
flat-colour diagrams (where JPEG rings around text) and JPEG for photographs.

Usage: _sb_downscale.py <figs_dir> [...] [--max-width 1280] [--quality 85]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


def is_flat_art(im: Image.Image) -> bool:
    """Diagrams and screenshots have few distinct colours; photographs have thousands."""
    small = im.convert("RGB").resize((160, 160), Image.BILINEAR)
    return len(small.getcolors(maxcolors=100_000) or []) < 3_000


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+", type=Path)
    ap.add_argument("--max-width", type=int, default=1280)
    ap.add_argument("--quality", type=int, default=85)
    a = ap.parse_args()

    before = after = 0
    for d in a.dirs:
        for p in sorted(d.iterdir()):
            if p.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
                continue
            n0 = p.stat().st_size
            before += n0
            try:
                im = Image.open(p)
                if getattr(im, "n_frames", 1) > 1:        # leave animations alone
                    after += n0
                    continue
                im.load()
            except Exception as e:                         # noqa: BLE001
                print(f"  ! {p.name}: {type(e).__name__}")
                after += n0
                continue
            if im.width > a.max_width:
                im = im.resize((a.max_width, round(im.height * a.max_width / im.width)),
                               Image.LANCZOS)
            # Keep the extension: the RAW markdown already references this exact path.
            if p.suffix.lower() == ".png":
                out = (im.convert("RGB").quantize(colors=256, method=Image.MEDIANCUT,
                                                  dither=Image.FLOYDSTEINBERG)
                       if is_flat_art(im) else im.convert("RGB"))
                out.save(p, optimize=True)
            else:
                im.convert("RGB").save(p, quality=a.quality, optimize=True)
            after += p.stat().st_size
    print(f"{before/1e6:.1f} MB -> {after/1e6:.1f} MB "
          f"({100 * (1 - after / max(before, 1)):.0f}% smaller)")


if __name__ == "__main__":
    main()
