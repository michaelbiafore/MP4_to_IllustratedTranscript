#!/usr/bin/env python3
"""Label every extracted frame by what kind of screen it is, and group the labels
into runs.

The point is to know, from the video itself, exactly when a code editor was on
screen -- so "the instructor was in the notebook here and the document shows no
picture of it" becomes a measurable defect rather than something a human has to
notice on a contact sheet.

Calibration (Claude with Amazon Bedrock, "Working with the API", 2 fps, 8,318 frames)
-------------------------------------------------------------------------------------
Mean luma over the frame is sharply bimodal and needs no cleverness:

    dark VS Code / terminal      mean luma  27 - 35
    Anthropic slide (cream)      mean luma 220 - 240,  R ~ G > B
    browser (AWS docs/console)   mean luma 200 - 215,  R ~ G ~ B

So ``--dark-max 90`` separates editor from everything light with a margin of more
than a hundred levels, and the cream tint (``g - b``) separates a slide from a
browser page inside the light group.  Re-measure both on a course that does not use
a dark editor theme.

    python scripts/skilljar_screentype.py <module_dir> [--dark-max 90] [--frame-fps 2]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

CODE, SLIDE, BROWSER = "code", "slide", "browser"


def frame_stats(path: Path) -> tuple[float, float, float]:
    """(mean luma, green-blue tint, detail) from a 1/8-scale JPEG decode."""
    with Image.open(path) as im:
        im.draft("RGB", (im.width // 8, im.height // 8))   # fast partial decode
        a = np.asarray(im.convert("RGB"), dtype=np.float32)
    lum = float(a.mean())
    tint = float(a[..., 1].mean() - a[..., 2].mean())
    g = a.mean(axis=2)
    detail = float(np.abs(np.diff(g, axis=1)).mean())
    return lum, tint, detail


def classify(lum: float, tint: float, dark_max: float) -> str:
    if lum <= dark_max:
        return CODE
    return SLIDE if tint >= 2.0 else BROWSER


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("--dark-max", type=float, default=90.0)
    ap.add_argument("--frame-fps", type=float, default=2.0)
    ap.add_argument("--min-run", type=float, default=3.0,
                    help="drop runs shorter than this many seconds (transitions)")
    a = ap.parse_args()

    mod = Path(a.module_dir)
    timeline = json.loads((mod / "module_timeline.json").read_text(encoding="utf-8"))
    off_by_dir = {L["dir"]: L["offset_s"] for L in timeline["timeline"]}
    ord_by_dir = {L["dir"]: L["ordinal"] for L in timeline["timeline"]}
    title_by_dir = {L["dir"]: L["title"] for L in timeline["timeline"]}

    per_frame: dict[str, list] = {}
    runs: list[dict] = []
    counts = {CODE: 0, SLIDE: 0, BROWSER: 0}

    for d in sorted(p for p in mod.iterdir() if p.is_dir() and p.name.startswith("L")):
        figs = d / "figs"
        frames = sorted(figs.glob("frame_*.jpg"))
        if not frames:
            continue
        off = off_by_dir.get(d.name, 0.0)
        labels = []
        for f in frames:
            idx = int(f.stem.split("_")[1])
            lum, tint, detail = frame_stats(f)
            kind = classify(lum, tint, a.dark_max)
            counts[kind] += 1
            labels.append({"i": idx, "t": off + (idx - 1) / a.frame_fps,
                           "k": kind, "lum": round(lum, 1), "tint": round(tint, 1),
                           "detail": round(detail, 2)})
        per_frame[d.name] = labels

        # Group consecutive same-label frames into runs.
        cur = None
        for L in labels:
            if cur and L["k"] == cur["kind"] and L["i"] == cur["_last"] + 1:
                cur["t1"] = L["t"]
                cur["_last"] = L["i"]
                cur["i1"] = L["i"]
            else:
                if cur:
                    runs.append(cur)
                cur = {"lesson_dir": d.name, "lesson": ord_by_dir.get(d.name),
                       "lesson_title": title_by_dir.get(d.name), "kind": L["k"],
                       "t0": L["t"], "t1": L["t"], "i0": L["i"], "i1": L["i"],
                       "_last": L["i"]}
        if cur:
            runs.append(cur)

    for r in runs:
        r.pop("_last", None)
        r["t1"] = r["t1"] + 1.0 / a.frame_fps      # a run covers its last frame too
        r["dur"] = round(r["t1"] - r["t0"], 2)
        r["t0"] = round(r["t0"], 2)
        r["t1"] = round(r["t1"], 2)

    long_runs = [r for r in runs if r["dur"] >= a.min_run]

    (mod / "screentype_frames.json").write_text(
        json.dumps(per_frame), encoding="utf-8")
    (mod / "screentype_runs.json").write_text(
        json.dumps(long_runs, indent=1), encoding="utf-8")

    total = sum(counts.values())
    print(f"{total} frames classified")
    for k in (CODE, SLIDE, BROWSER):
        print(f"  {k:<8} {counts[k]:>5}  {100*counts[k]/total:5.1f}%")
    print(f"{len(runs)} runs -> {len(long_runs)} runs >= {a.min_run}s")

    code_runs = [r for r in long_runs if r["kind"] == CODE]
    code_s = sum(r["dur"] for r in code_runs)
    print(f"\n{len(code_runs)} code-screen runs, {code_s/60:.1f} min total "
          f"({100*code_s/timeline['total_duration_s']:.0f}% of the module)")
    for r in code_runs:
        print(f"  L{r['lesson']:02d} {r['t0']/60:6.2f}-{r['t1']/60:6.2f}min  {r['dur']:6.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
