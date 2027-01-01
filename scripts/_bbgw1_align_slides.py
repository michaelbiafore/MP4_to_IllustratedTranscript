"""Map each extracted MP4 frame to a page of the official Week 1 slide PDF.

The recording is a 2x playback of the Zoom session, so session_time = 2 * mp4_time.
Each frame shows one slide plus a webcam picture-in-picture in the top-right corner;
the PiP region is masked out before matching.
"""
import glob
import json
import os
import re
import sys

import fitz
import numpy as np
from PIL import Image

ROOT = r"A:\Packages\_WashRoom\MP4_to_IllustratedTranscript"
FIGS = os.path.join(ROOT, "Input", "BBG_AI_Prod_Week_01_20261119_131325_figs")
PDF = r"A:\Courses\2026\BBG_Build_Prod_Grade_AI\Week_01\Week 1_slide.pdf"
INTERVAL = 5          # seconds between extracted frames
SPEEDUP = 2.0         # mp4 plays the session at 2x

SLIDE_RECT = (60, 34, 1860, 1047)   # left, top, right, bottom of the slide area in a frame
TW, TH = 160, 90                    # thumbnail size used for matching
# PiP occupies the top-right of the slide area; blank it in the thumbnail
PIP_X0 = int(TW * (1560 / 1800))
PIP_Y1 = int(TH * (190 / 1013)) + 1


def thumb(img):
    t = np.asarray(img.convert("L").resize((TW, TH), Image.BILINEAR), dtype=np.float32)
    t[:PIP_Y1, PIP_X0:] = 0.0
    t -= t.mean()
    n = np.linalg.norm(t)
    return t / n if n > 1e-6 else t


def main():
    doc = fitz.open(PDF)
    pages = []
    for i in range(doc.page_count):
        pix = doc[i].get_pixmap(matrix=fitz.Matrix(2, 2))
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        pages.append(thumb(img))
    P = np.stack([p.ravel() for p in pages])          # (76, TW*TH)

    frames = sorted(glob.glob(os.path.join(FIGS, "frame_*.jpg")))
    rows = []
    for f in frames:
        idx = int(re.search(r"frame_(\d+)", f).group(1))
        img = Image.open(f).crop(SLIDE_RECT)
        v = thumb(img).ravel()
        sims = P @ v
        best = int(sims.argmax())
        mp4_s = (idx - 1) * INTERVAL
        rows.append({
            "frame": idx,
            "mp4_s": mp4_s,
            "session_s": mp4_s * SPEEDUP,
            "page": best + 1,
            "score": round(float(sims[best]), 4),
            "runner_up": int(sims.argsort()[-2]) + 1,
            "runner_score": round(float(np.sort(sims)[-2]), 4),
        })
    out = os.path.join(ROOT, "Input", "bbgw1_frame_page_map.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=1)
    print("frames:", len(rows), "->", out)


if __name__ == "__main__":
    main()
