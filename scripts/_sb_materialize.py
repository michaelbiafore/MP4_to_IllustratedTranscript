#!/usr/bin/env python3
"""Re-pull the chosen frames at full resolution and crop them to their content.

Takes the picks from `_sb_collapse.py`, seeks each timestamp in the source MP4 at full
resolution, then trims the slide's dark surround down to the content bounding box —
optionally ignoring a left-hand column so a speaker picture-in-picture is cropped away
rather than shipped as a figure.

Output is JPEG at --max-width (default 1280), which is what keeps a 25-figure document
inside an emailable budget (see [[downscale-figures-before-base64]]).

Usage:
  _sb_materialize.py <video.mp4> <picks.json> --outdir Input/<slug>_figs_video
                     [--skip-left 0.095] [--pad 14] [--max-width 1280] [--no-crop]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def pull(video: Path, t: float, dest: Path) -> None:
    """Two-stage seek: coarse before -i, fine after, so the landed frame is the right one."""
    coarse = max(0.0, t - 2.0)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{coarse:.3f}",
                    "-i", str(video), "-ss", f"{t - coarse:.3f}",
                    "-frames:v", "1", "-q:v", "2", "-y", str(dest)], check=True)


def pip_right_edge(g: np.ndarray, bg: int, limit: float = 0.36) -> int:
    """Right edge of a speaker picture-in-picture hugging the left side, else 0.

    The PiP is the one bright block that starts at the frame's left margin, so walk the
    column means rightwards from x=0 and stop at the first sustained return to the dark
    ground. Measured per frame because the PiP is not always present and not always the
    same width.
    """
    h, w = g.shape
    span = int(w * limit)
    # A PiP covers only the middle band of the frame height, so its column means sit well
    # below a white card's — judge it on a small delta over the ground, not on brightness.
    cols = g[:, :span].mean(axis=0)
    bright = cols > bg + 12
    lead = np.where(bright[:int(w * 0.14)])[0]
    if lead.size == 0:                             # nothing bright near the left margin
        return 0
    # Start at the PiP itself: the frame carries a black margin to its left, which would
    # otherwise end the walk before it began.
    edge, dark_run = int(lead[0]), 0
    gap = int(w * 0.03)                            # bridge the PiP's own soft edge glow
    for x in range(edge, span):
        if bright[x]:
            edge, dark_run = x, 0
        else:
            dark_run += 1
            if dark_run > gap:                     # a real gap, not a seam
                break
    if edge >= span * 0.97:        # bright all the way across: a wide slide, not a PiP
        return 0
    return edge + 1


def content_bbox(img: Image.Image, skip_left: float, thresh: int = 26,
                 find_pip: bool = True) -> tuple[int, int, int, int]:
    """Bounding box of everything that is not the flat dark ground."""
    g = np.asarray(img.convert("L"), dtype=np.int16)
    h, w = g.shape
    bg = int(np.median(g))
    x_from = int(w * skip_left)
    if find_pip:
        x_from = max(x_from, pip_right_edge(g, bg))
    region = g[:, x_from:]
    bg = int(np.median(region))
    mask = np.abs(region - bg) > thresh
    # Ignore the persistent handle watermark in the bottom strip.
    mask[int(h * 0.90):, :] = False
    cols = np.where(mask.any(axis=0))[0]
    rows = np.where(mask.any(axis=1))[0]
    if cols.size == 0 or rows.size == 0:
        return 0, 0, w, h
    return x_from + int(cols[0]), int(rows[0]), x_from + int(cols[-1]) + 1, int(rows[-1]) + 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video", type=Path)
    ap.add_argument("picks", type=Path)
    ap.add_argument("--outdir", required=True, type=Path)
    ap.add_argument("--skip-left", type=float, default=0.095,
                    help="fraction of width to exclude from the bbox (the speaker PiP)")
    ap.add_argument("--pad", type=int, default=14)
    ap.add_argument("--max-width", type=int, default=1280)
    ap.add_argument("--no-crop", action="store_true")
    ap.add_argument("--no-pip", action="store_true",
                    help="skip PiP detection (frames with no speaker inset, e.g. a pure "
                         "diagram explainer, where dim strokes would read as a PiP)")
    ap.add_argument("--crop-rect",
                    help="fixed x0,y0,x1,y1 fractions to cut before trimming — for an "
                         "overlay card at a known place in a talking-head frame")
    ap.add_argument("--prefix", default="fig")
    a = ap.parse_args()

    a.outdir.mkdir(parents=True, exist_ok=True)
    picks = json.loads(a.picks.read_text(encoding="utf-8"))
    manifest = []
    for r in picks:
        t = float(r["t_pick"])
        tmp = a.outdir / "_tmp.jpg"
        pull(a.video, t, tmp)
        img = Image.open(tmp)
        if a.crop_rect:
            cx0, cy0, cx1, cy1 = (float(v) for v in a.crop_rect.split(","))
            W, H = img.size
            img = img.crop((int(W * cx0), int(H * cy0), int(W * cx1), int(H * cy1)))
        if not a.no_crop:
            x0, y0, x1, y1 = content_bbox(img, a.skip_left, find_pip=not a.no_pip)
            W, H = img.size
            box = (max(0, x0 - a.pad), max(0, y0 - a.pad),
                   min(W, x1 + a.pad), min(H, y1 + a.pad))
            if (box[2] - box[0]) >= 200 and (box[3] - box[1]) >= 120:
                img = img.crop(box)
            else:
                print(f"  fig {r['fig']}: bbox too small, keeping full frame")
        if img.width > a.max_width:
            img = img.resize((a.max_width, round(img.height * a.max_width / img.width)),
                             Image.LANCZOS)
        name = f"{a.prefix}_{r['fig']:02d}_{int(t)//60:02d}m{int(t)%60:02d}s.jpg"
        img.convert("RGB").save(a.outdir / name, quality=86, optimize=True)
        manifest.append({"fig": r["fig"], "t": t,
                         "time": f"{int(t)//60:02d}:{int(t)%60:02d}",
                         "file": f"{a.outdir.name}/{name}",
                         "size": [img.width, img.height]})
        print(f"  fig {r['fig']:>2}  {int(t)//60:02d}:{int(t)%60:02d}  "
              f"{img.width}x{img.height}  {name}")
    tmp.unlink(missing_ok=True)
    out = a.outdir / "manifest.json"
    out.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    total = sum((a.outdir / Path(m["file"]).name).stat().st_size for m in manifest)
    print(f"{len(manifest)} figures, {total/1e6:.2f} MB -> {out}")


if __name__ == "__main__":
    main()
