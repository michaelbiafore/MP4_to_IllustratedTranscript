#!/usr/bin/env python3
"""Contact sheets for captioning -- a few frames per sheet, big enough to READ.

The ordinary ``skilljar_frames.py sheets`` output packs 30 thumbnails at 384 px for
triage: enough to decide keep-or-drop, nowhere near enough to write "defines
``stream_response``, printing each ``content_block_delta``" instead of "a streaming
function".  Captioning code screenshots needs the actual text legible, so these
sheets carry 2-4 frames at up to 960 px with a label bar naming the ref, the module
timestamp, the screen type and the notebook cell hint.

    python scripts/skilljar_review_sheets.py <picks.json> <out_dir> [--per 4] [--only-todo]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BAR = 34
PAD = 6


def font(size: int = 19):
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:                                          # noqa: BLE001
            continue
    return ImageFont.load_default()


def mmss(s: float) -> str:
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("picks")
    ap.add_argument("out_dir")
    ap.add_argument("--per", type=int, default=4, choices=(1, 2, 4))
    ap.add_argument("--cell-w", type=int, default=960)
    ap.add_argument("--only-todo", action="store_true")
    ap.add_argument("--screen", default=None, help="restrict to one screen type")
    a = ap.parse_args()

    rows = json.loads(Path(a.picks).read_text(encoding="utf-8"))
    if a.only_todo:
        rows = [r for r in rows if r.get("caption", "TODO") in ("TODO", "")]
    if a.screen:
        rows = [r for r in rows if r.get("screen") == a.screen]
    rows.sort(key=lambda r: r["module_t"])

    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("review_*.jpg"):
        old.unlink()

    f = font()
    cols = 2 if a.per == 4 else 1
    rows_n = 2 if a.per >= 2 else 1

    made = 0
    for start in range(0, len(rows), a.per):
        chunk = rows[start:start + a.per]
        tiles = []
        for r in chunk:
            im = Image.open(r["path"]).convert("RGB")
            im.thumbnail((a.cell_w, a.cell_w))
            tile = Image.new("RGB", (im.width, im.height + BAR), "#101418")
            tile.paste(im, (0, BAR))
            d = ImageDraw.Draw(tile)
            hint = f"  ~cell {r['cell_hint']}" if r.get("cell_hint") is not None else ""
            d.text((PAD, 7),
                   f"{r['ref']}   {mmss(r['module_t'])}   [{r.get('screen','?')}]{hint}",
                   fill="#7dd3fc", font=f)
            tiles.append(tile)

        cw = max(t.width for t in tiles)
        ch = max(t.height for t in tiles)
        sheet = Image.new("RGB",
                          (cols * cw + (cols + 1) * PAD, rows_n * ch + (rows_n + 1) * PAD),
                          "#000000")
        for i, t in enumerate(tiles):
            cx, cy = i % cols, i // cols
            sheet.paste(t, (PAD + cx * (cw + PAD), PAD + cy * (ch + PAD)))

        made += 1
        p = out / f"review_{made:03d}.jpg"
        sheet.save(p, "JPEG", quality=88, optimize=True)

    print(f"{len(rows)} frames -> {made} sheets in {out}")
    for i in range(0, len(rows), a.per):
        refs = " ".join(r["ref"] for r in rows[i:i + a.per])
        print(f"  review_{i // a.per + 1:03d}.jpg  {refs}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
