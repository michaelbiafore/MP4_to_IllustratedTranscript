#!/usr/bin/env python3
"""Collapse progressive slide build-ups to their final state and drop empty frames.

A build-up ("YOUR SECURITY" -> + "BETTER AND BETTER" -> + "SECURE INTERNET ANYWAY") shows
up as a short chain of neighbouring runs whose binarized ink maps are nested. Keep only the
last, fullest member of each chain. Also drops picks whose content region is effectively
blank (cross-fades, black transitions) and any trailing outro card.

Usage:
  _sb_collapse.py <frames_dir> <runs.json> --out <picks.json> [--region 0.38,1.0]
                  [--contain 0.82] [--window 3] [--min-ink 0.012] [--drop-last N]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def signature(path: Path, x0: float, x1: float, grid: int = 64) -> np.ndarray:
    g = np.asarray(Image.open(path).convert("L"), dtype=np.uint8)
    h, w = g.shape
    crop = g[:, int(w * x0):int(w * x1)]
    small = np.asarray(Image.fromarray(crop).resize((grid, grid), Image.BILINEAR),
                       dtype=np.float32)
    thr = small.min() + 0.45 * (small.max() - small.min() + 1e-6)
    return small > thr


def contained(a: np.ndarray, b: np.ndarray) -> float:
    """Fraction of A's ink that also appears in B."""
    s = a.sum()
    return float((a & b).sum() / s) if s else 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("frames_dir", type=Path)
    ap.add_argument("runs", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--region", default="0.0,1.0")
    ap.add_argument("--contain", type=float, default=0.82)
    ap.add_argument("--window", type=int, default=3)
    ap.add_argument("--min-ink", type=float, default=0.012)
    ap.add_argument("--max-gap", type=float, default=20.0,
                    help="seconds between runs beyond which they are different slides, "
                         "not stages of one build-up (two white cards of different "
                         "articles nest trivially, so time is what separates them)")
    ap.add_argument("--drop-last", type=int, default=0)
    a = ap.parse_args()

    x0, x1 = (float(v) for v in a.region.split(","))
    runs = json.loads(a.runs.read_text(encoding="utf-8"))
    if a.drop_last:
        runs = runs[:-a.drop_last]

    sigs = [signature(a.frames_dir / r["pick"], x0, x1) for r in runs]
    density = [float(s.mean()) for s in sigs]

    drop = set()
    for i, d in enumerate(density):
        if d < a.min_ink:
            drop.add(i)
    for i in range(len(runs)):
        if i in drop:
            continue
        for j in range(i + 1, min(i + 1 + a.window, len(runs))):
            if j in drop:
                continue
            if runs[j]["t_start"] - runs[i]["t_end"] > a.max_gap:
                break
            # i is an earlier stage of j: i's ink is (nearly) a subset of j's, j has more.
            if density[j] > density[i] * 1.04 and contained(sigs[i], sigs[j]) >= a.contain:
                drop.add(i)
                break

    kept = [r | {"density": round(density[i], 4)} for i, r in enumerate(runs) if i not in drop]
    for n, r in enumerate(kept, 1):
        r["fig"] = n
    a.out.write_text(json.dumps(kept, indent=1), encoding="utf-8")
    print(f"{a.runs.stem}: {len(runs)} runs -> {len(kept)} kept ({len(drop)} dropped)")
    for r in kept:
        t = int(r["t_pick"])
        print(f"   {r['fig']:>3}  {t//60:02d}:{t%60:02d}  dens={r['density']:.3f}  {r['pick']}")


if __name__ == "__main__":
    main()
