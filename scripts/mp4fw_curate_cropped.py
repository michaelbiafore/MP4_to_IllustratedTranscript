#!/usr/bin/env python3
"""Materialize curated frames with an OPTIONAL per-pick crop box + a figure manifest.

Same contract as scripts/mp4wizwhisp_curate.py (house naming, manifest shape), but each
pick may carry its own crop rectangle, so slide frames can have the player's slide-number
strip / control bar trimmed while full-bleed app frames stay untouched.

Usage:
    python mp4fw_curate_cropped.py <figs_dir> <out_dir> <manifest_json> <interval> <picks_json> [--width W]

picks_json: [[frame_index, caption, [l, t, r, b] | null], ...] in document order.
The timestamp is (index - 1) * interval seconds, so pass the interval in CONTENT seconds
(for a 2x screen capture sampled at fps=2 that is 1).

--width downscales anything wider than W (default 1280). Figures are base64-inlined into
the deliverable HTML, so full 1920px frames blow past what is sensible to email.
"""
import json
import sys
from pathlib import Path

from PIL import Image

argv = sys.argv[1:]
width = 1280
if "--width" in argv:
    i = argv.index("--width")
    width = int(argv[i + 1])
    del argv[i:i + 2]
figs_dir, out_dir, manifest_path, interval, picks_path = (
    argv[0], argv[1], argv[2], int(argv[3]), argv[4]
)

figs = Path(figs_dir)
out = Path(out_dir)
out.mkdir(parents=True, exist_ok=True)
picks = json.loads(Path(picks_path).read_text(encoding="utf-8"))

manifest = []
for i, pick in enumerate(picks, start=1):
    idx, caption = int(pick[0]), pick[1]
    box = pick[2] if len(pick) > 2 else None
    sec = (idx - 1) * interval
    mins, secs = sec // 60, sec % 60
    name = f"frame_{mins:03d}m{secs:02d}s_screen_{i:03d}.jpg"
    im = Image.open(figs / f"frame_{idx:04d}.jpg").convert("RGB")
    if box:
        im = im.crop(tuple(box))
    if im.width > width:
        im = im.resize((width, round(width * im.height / im.width)), Image.LANCZOS)
    im.save(out / name, quality=88)
    manifest.append({
        "figure_num": i,
        "filename": name,
        "timestamp": f"{mins}:{secs:02d}",
        "total_seconds": sec,
        "original_frame": f"frame_{idx:04d}.jpg",
        "crop": box,
        "caption_hint": caption,
    })
    print(f"{name}  <- frame_{idx:04d}.jpg  ({mins}:{secs:02d}){'  cropped' if box else ''}")

Path(manifest_path).write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
)
print(f"\nManifest: {manifest_path}  ({len(manifest)} figures)")
