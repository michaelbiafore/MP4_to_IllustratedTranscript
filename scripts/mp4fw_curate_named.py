"""Materialize curated frames + manifest from an explicit (filename, seconds, caption) picks list.

Usage:
    python mp4fw_curate_named.py <figs_dir> <out_dir> <manifest_path> <picks_json> [max_width]

Unlike mp4wizwhisp_curate.py, the picks list carries the real timestamp per frame,
so frames grabbed off the sampling grid (targeted `ffmpeg -ss` pulls for slides whose
reveal landed between samples) keep their true time. Frames are downscaled to
<max_width> (default 1280) so the base64-inlined HTML stays email-portable.

<picks_json> is a JSON list of [source_filename, total_seconds, caption].
"""
import os, sys, json
from PIL import Image

figs, out, manifest_path, picks_json = sys.argv[1:5]
max_width = int(sys.argv[5]) if len(sys.argv) > 5 else 1280

os.makedirs(out, exist_ok=True)
picks = json.load(open(picks_json, encoding="utf-8"))

manifest = []
for i, (src_name, sec, cap) in enumerate(picks, start=1):
    sec = int(sec)
    mins, secs = sec // 60, sec % 60
    name = f"frame_{mins:03d}m{secs:02d}s_screen_{i:03d}.jpg"
    img = Image.open(os.path.join(figs, src_name))
    if img.width > max_width:
        h = round(img.height * max_width / img.width)
        img = img.resize((max_width, h), Image.LANCZOS)
    img.save(os.path.join(out, name), quality=88, optimize=True)
    manifest.append({
        "figure_num": i, "filename": name, "timestamp": f"{mins}:{secs:02d}",
        "total_seconds": sec, "original_frame": src_name, "caption_hint": cap,
    })
    print(f"{name}  <- {src_name}  ({mins}:{secs:02d})")

with open(manifest_path, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)
print(f"\nManifest: {manifest_path}  ({len(manifest)} figures)")
