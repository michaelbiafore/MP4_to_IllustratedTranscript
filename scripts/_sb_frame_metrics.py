#!/usr/bin/env python3
"""Per-frame metrics for classifying Substack video frames into slide vs talking head.

Emits one CSV row per frame with the handful of statistics this repo's detectors use:
  mean      - whole-frame mean grey (talking-head rooms are bright, slide grounds dark)
  edgedark  - fraction of the extreme 2.5% left/right columns below grey 40
  rightdark - mean grey of the right 38% (Cobus-style overlay cards sit there)
  ink       - fraction of near-white pixels (text / card bodies)
  phash     - 64-bit perceptual hash, for grouping consecutive duplicates

Usage: _sb_frame_metrics.py <frames_dir> <out.csv>
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def phash(img: Image.Image) -> int:
    """DCT-less 8x8 average hash — enough to spot consecutive identical slides."""
    a = np.asarray(img.convert("L").resize((8, 8), Image.BILINEAR), dtype=np.float64)
    bits = (a > a.mean()).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def main() -> None:
    frames_dir, out_csv = Path(sys.argv[1]), Path(sys.argv[2])
    rows = []
    for p in sorted(frames_dir.glob("*.jpg")):
        g = np.asarray(Image.open(p).convert("L"), dtype=np.uint8)
        h, w = g.shape
        edge_w = max(1, int(w * 0.025))
        edge = np.concatenate([g[:, :edge_w], g[:, -edge_w:]], axis=1)
        rows.append({
            "frame": p.name,
            "mean": round(float(g.mean()), 2),
            "edgedark": round(float((edge < 40).mean()), 4),
            "rightdark": round(float(g[:, int(w * 0.62):].mean()), 2),
            # The overlay-card rect used by talking-head videos that park a slide card in
            # the upper right; far more discriminating there than whole-frame brightness.
            "cardrect": round(float(g[int(h * 0.05):int(h * 0.52),
                                      int(w * 0.66):int(w * 0.95)].mean()), 2),
            "ink": round(float((g > 200).mean()), 4),
            "std": round(float(g.std()), 2),
            "phash": phash(Image.open(p)),
        })
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        wri = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wri.writeheader()
        wri.writerows(rows)

    m = np.array([r["mean"] for r in rows])
    e = np.array([r["edgedark"] for r in rows])
    print(f"{frames_dir.name}: {len(rows)} frames")
    print(f"  mean     p10={np.percentile(m,10):6.1f} med={np.median(m):6.1f} p90={np.percentile(m,90):6.1f}")
    print(f"  edgedark p10={np.percentile(e,10):6.3f} med={np.median(e):6.3f} p90={np.percentile(e,90):6.3f}"
          f"  (>0.9: {(e>0.9).sum()}, <0.1: {(e<0.1).sum()})")


if __name__ == "__main__":
    main()
