#!/usr/bin/env python3
"""Group a video's slide frames into runs and pick the settled frame of each run.

Selection is by the metrics CSV from `_sb_frame_metrics.py`; grouping is by a binarized
text signature over a region of the frame (the content side), broken when the
intersection-over-union between consecutive signatures drops below --iou.

The pick is the **last** frame of a run by default — an animation has settled by then,
which is what [[video-figures-as-settled-state-storyboards]] calls for and what keeps
count-up number cards off a mid-tick value.

Usage:
  _sb_curate.py <frames_dir> <metrics.csv> --out <runs.json> [--sheet <sheet_dir>]
                [--select edgedark>0.9] [--region 0.38,1.0] [--iou 0.55]
                [--min-run 2] [--fps 1.0] [--settle-back 0]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

OPS = {">": lambda a, b: a > b, "<": lambda a, b: a < b,
       ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b}


def parse_select(expr: str):
    m = re.fullmatch(r"\s*(\w+)\s*(>=|<=|>|<)\s*([\d.]+)\s*", expr)
    if not m:
        raise SystemExit(f"bad --select {expr!r}; want e.g. 'edgedark>0.9'")
    col, op, val = m.group(1), m.group(2), float(m.group(3))
    return lambda row: OPS[op](float(row[col]), val)


def signature(path: Path, x0: float, x1: float, grid: int = 48) -> np.ndarray:
    """Binarized ink map of the content region — stable under cursor/compression noise."""
    g = np.asarray(Image.open(path).convert("L"), dtype=np.uint8)
    h, w = g.shape
    crop = g[:, int(w * x0):int(w * x1)]
    small = np.asarray(Image.fromarray(crop).resize((grid, grid), Image.BILINEAR),
                       dtype=np.float32)
    # Card text is bright on a dark ground; a mid threshold off the region's own range
    # tracks both white cards and dim diagram strokes.
    thr = small.min() + 0.45 * (small.max() - small.min() + 1e-6)
    return small > thr


def iou(a: np.ndarray, b: np.ndarray) -> float:
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 1.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("frames_dir", type=Path)
    ap.add_argument("metrics", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--sheet", type=Path)
    ap.add_argument("--select", default=None, help="e.g. 'edgedark>0.9'; omit to take all")
    ap.add_argument("--region", default="0.0,1.0", help="x0,x1 fractions of the signature region")
    ap.add_argument("--iou", type=float, default=0.55)
    ap.add_argument("--min-run", type=int, default=2)
    ap.add_argument("--fps", type=float, default=1.0, help="sampling fps, for timestamps")
    ap.add_argument("--settle-back", type=int, default=0,
                    help="pick N frames before the run end (avoids an outgoing cross-fade)")
    a = ap.parse_args()

    rows = list(csv.DictReader(a.metrics.open(encoding="utf-8")))
    keep = parse_select(a.select) if a.select else (lambda r: True)
    x0, x1 = (float(v) for v in a.region.split(","))

    idx = {r["frame"]: i for i, r in enumerate(rows)}
    sel = [r for r in rows if keep(r)]
    print(f"{a.frames_dir.name}: {len(sel)}/{len(rows)} frames selected")
    if not sel:
        raise SystemExit("nothing selected")

    runs, cur, prev_sig, prev_i = [], [], None, None
    for r in sel:
        i = idx[r["frame"]]
        sig = signature(a.frames_dir / r["frame"], x0, x1)
        contiguous = prev_i is not None and i - prev_i <= 2
        if cur and contiguous and iou(sig, prev_sig) >= a.iou:
            cur.append(r)
        else:
            if len(cur) >= a.min_run:
                runs.append(cur)
            cur = [r]
        prev_sig, prev_i = sig, i
    if len(cur) >= a.min_run:
        runs.append(cur)

    out = []
    for n, run in enumerate(runs, 1):
        j = max(0, len(run) - 1 - a.settle_back)
        pick = run[j]
        t0 = idx[run[0]["frame"]] / a.fps
        out.append({
            "n": n,
            "pick": pick["frame"],
            "t_pick": round(idx[pick["frame"]] / a.fps, 1),
            "t_start": round(t0, 1),
            "t_end": round(idx[run[-1]["frame"]] / a.fps, 1),
            "len": len(run),
            "ink": float(pick["ink"]),
            "mean": float(pick["mean"]),
        })
    a.out.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"  {len(out)} runs -> {a.out}")
    for r in out:
        print(f"   {r['n']:>3}  {int(r['t_start'])//60:02d}:{int(r['t_start'])%60:02d}"
              f"-{int(r['t_end'])//60:02d}:{int(r['t_end'])%60:02d}  len={r['len']:>3}"
              f"  ink={r['ink']:.3f}  {r['pick']}")

    if a.sheet:
        a.sheet.mkdir(parents=True, exist_ok=True)
        for r in out:
            Image.open(a.frames_dir / r["pick"]).save(a.sheet / f"pick_{r['n']:03d}.jpg", quality=88)
        tiles = sorted(a.sheet.glob("pick_*.jpg"))
        cols = 4
        rows_n = (len(tiles) + cols - 1) // cols
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-pattern_type", "glob",
                        "-i", str(a.sheet / "pick_*.jpg"),
                        "-vf", f"scale=560:-2,tile={cols}x{rows_n}", "-frames:v", "1",
                        "-y", str(a.sheet / "_sheet.jpg")], check=False)
        print(f"  contact sheet -> {a.sheet / '_sheet.jpg'}")


if __name__ == "__main__":
    main()
