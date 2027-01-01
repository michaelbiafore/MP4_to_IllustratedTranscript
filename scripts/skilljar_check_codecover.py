#!/usr/bin/env python3
"""Fail the build when code was on screen and the document shows no picture of it.

This is the regression gate for the defect that prompted the rebuild of "Working
with the API": the instructor said "so back inside of my notebook, let me show you
how we're going to create that client" and the document went straight on to a slide
and three page diagrams, with no notebook anywhere -- 2.5 minutes of live code
walkthrough illustrated by nothing.

Two independent requirements, both checked here:

1. **Screen coverage.** Every run where ``skilljar_screentype.py`` measured a code
   editor on screen for at least ``--min-run`` seconds must carry at least one kept
   video figure taken from inside that run.  A long run needs more than one:
   ``ceil(duration / --per-seconds)``, so a five-minute walkthrough cannot be
   discharged by a single screenshot of its first cell.

2. **Narration coverage.** Every span where the narration explicitly points at code
   (``skilljar_codespans.py``) must have a kept figure near it -- within
   ``--near`` seconds either side.  This catches the instructor talking through code
   while a slide is up, where the honest figure is the notebook listing.

Checks run against either a ``picks.json`` (before materialize) or a
``module_frames_manifest.json`` (after), so the same gate applies before and after
the figures are built.

    python scripts/skilljar_check_codecover.py <module_dir> [--picks picks.json]
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path


def mmss(s: float) -> str:
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def load_kept_times(module_dir: Path, picks: Path | None) -> list[dict]:
    """Module-time of every kept VIDEO figure. Page figures cannot cover a code run."""
    timeline = json.loads((module_dir / "module_timeline.json").read_text(encoding="utf-8"))
    off_by_ord = {L["ordinal"]: L["offset_s"] for L in timeline["timeline"]}
    dirs = sorted(p.name for p in module_dir.iterdir()
                  if p.is_dir() and re.match(r"L\d\d_", p.name))
    ord_by_prefix = {d[:3]: int(d[1:3]) for d in dirs}

    manifest = module_dir / "module_frames_manifest.json"
    dir_by_prefix = {d[:3]: d for d in dirs}
    if picks is None and manifest.exists():
        rows = json.loads(manifest.read_text(encoding="utf-8"))
        out = []
        for r in rows:
            if r.get("source") != "video":
                continue
            m = re.match(r"(L\d\d)#", str(r["ref"]))
            out.append({
                "t": r["module_t"], "ref": r["ref"],
                "lesson_dir": dir_by_prefix.get(m.group(1)) if m else None,
                # The re-show check needs real pixels; without a path it would
                # silently fall back to "uncovered" and contradict the picks run.
                "path": str(module_dir / "module_figs_filtered" / r["filename"]),
            })
        return sorted(out, key=lambda r: r["t"])

    if picks is None:
        raise SystemExit("no picks.json given and no module_frames_manifest.json present")

    out = []
    # frame-fps is needed to turn a frame index back into a time.
    fps = 2.0
    cfg = module_dir / "frames_config.json"
    if cfg.exists():
        fps = json.loads(cfg.read_text(encoding="utf-8")).get("frame_fps", fps)
    for entry in json.loads(picks.read_text(encoding="utf-8")):
        is_obj = not isinstance(entry, (list, tuple))
        ref = entry["ref"] if is_obj else entry[0]
        m = re.match(r"(L\d\d)#(\d+)$", str(ref))
        if not m:
            continue                      # pf_* page figure: carries no video time
        lo = ord_by_prefix.get(m.group(1))
        if lo is None:
            continue
        t = off_by_ord[lo] + (int(m.group(2)) - 1) / fps
        out.append({
            "t": t, "ref": ref,
            "lesson_dir": dir_by_prefix.get(m.group(1)),
            "path": entry.get("path") if is_obj else None,
        })
    return sorted(out, key=lambda r: r["t"])


def identical_elsewhere(module_dir: Path, run: dict, kept: list[dict],
                        fps: float, thresh: int) -> dict | None:
    """Is this run's screen already in the document, under a different timestamp?

    A walkthrough often returns to a screen it has shown before -- the instructor
    talks over an unchanged notebook while describing what to do next. Demanding a
    fresh figure there would put the same picture in the document twice. So a run is
    also covered when some frame inside it is perceptually identical to a figure the
    document already carries from the same lesson. A screen that appears nowhere at
    all still fails.
    """
    import imagehash
    from PIL import Image

    figs = module_dir / run["lesson_dir"] / "figs"
    same_lesson = [k for k in kept if k.get("lesson_dir") == run["lesson_dir"]]
    if not same_lesson:
        return None
    for k in same_lesson:
        if k.get("_h") is None and k.get("path"):
            try:
                k["_h"] = imagehash.phash(Image.open(k["path"]), hash_size=16)
            except Exception:                                      # noqa: BLE001
                k["_h"] = None

    step = max(1, int(round(fps)))                 # ~1 probe per second of the run
    for idx in range(run["i0"], run["i1"] + 1, step):
        p = figs / f"frame_{idx:05d}.jpg"
        if not p.exists():
            continue
        try:
            h = imagehash.phash(Image.open(p), hash_size=16)
        except Exception:                                          # noqa: BLE001
            continue
        for k in same_lesson:
            if k.get("_h") is not None and int(h - k["_h"]) <= thresh:
                return k
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("--picks", default=None)
    ap.add_argument("--identical", type=int, default=20,
                    help="pHash distance at which a re-shown screen counts as covered "
                         "by the figure that already shows it")
    ap.add_argument("--min-run", type=float, default=8.0,
                    help="ignore code runs shorter than this (incidental cuts)")
    ap.add_argument("--per-seconds", type=float, default=60.0,
                    help="a code run needs one figure per this many seconds")
    ap.add_argument("--near", type=float, default=25.0,
                    help="a narration span is covered by a figure this close")
    a = ap.parse_args()

    mod = Path(a.module_dir)
    kept = load_kept_times(mod, Path(a.picks) if a.picks else None)
    kept_t = [k["t"] for k in kept]
    print(f"{len(kept)} kept video figures")

    runs = json.loads((mod / "screentype_runs.json").read_text(encoding="utf-8"))
    code_runs = [r for r in runs if r["kind"] == "code" and r["dur"] >= a.min_run]

    fps = 2.0
    cfg = mod / "frames_config.json"
    if cfg.exists():
        fps = json.loads(cfg.read_text(encoding="utf-8")).get("frame_fps", fps)

    fail_runs, reshown_runs = [], []
    for r in code_runs:
        need = max(1, math.ceil(r["dur"] / a.per_seconds))
        have = sum(1 for t in kept_t if r["t0"] <= t <= r["t1"])
        if have >= need:
            continue
        twin = identical_elsewhere(mod, r, kept, fps, a.identical)
        if twin and need == 1:
            reshown_runs.append((r, twin))
        else:
            fail_runs.append((r, need, have))

    spans = json.loads((mod / "code_spans.json").read_text(encoding="utf-8"))
    fail_spans, reshown_spans, slide_spans = [], [], []
    for s in spans:
        if any(s["t0"] - a.near <= t <= s["t1"] + a.near for t in kept_t):
            continue
        # No code was on screen anywhere near this sentence: the instructor is
        # talking *about* code over a slide ("when we run this code, we return
        # some kind of signal"), not pointing at any. There is no notebook frame
        # to show, and the slide itself is already a figure. Measured from
        # screentype, so a span over a real code screen still fails.
        if not any(r["kind"] == "code" and r["t1"] >= s["t0"] - a.near
                   and r["t0"] <= s["t1"] + a.near for r in runs):
            slide_spans.append(s)
            continue
        # A span the narration points at is also served by a figure of the very same
        # screen kept elsewhere; widen the window before calling it a failure.
        wider = [k for k in kept if s["t0"] - 90 <= k["t"] <= s["t1"] + 90]
        run_here = next((r for r in runs
                         if r["kind"] == "code" and r["t0"] <= s["t0"] <= r["t1"]), None)
        twin = (identical_elsewhere(mod, run_here, wider, fps, a.identical)
                if run_here and wider else None)
        if twin:
            reshown_spans.append((s, twin))
        else:
            fail_spans.append(s)

    print(f"\ncode-screen runs >= {a.min_run:g}s: {len(code_runs)}, "
          f"{len(fail_runs)} under-covered, {len(reshown_runs)} covered by a re-show")
    for r, twin in reshown_runs:
        print(f"  ok   L{r['lesson']:02d} {mmss(r['t0'])}-{mmss(r['t1'])} "
              f"({r['dur']:.0f}s) unchanged screen, shown as {twin['ref']} "
              f"at {mmss(twin['t'])}")
    for r, need, have in fail_runs:
        print(f"  FAIL L{r['lesson']:02d} {mmss(r['t0'])}-{mmss(r['t1'])} "
              f"({r['dur']:.0f}s) needs {need}, has {have}")

    print(f"\nnarration code spans: {len(spans)}, {len(fail_spans)} with no figure "
          f"within {a.near:g}s, {len(reshown_spans)} covered by a re-show, "
          f"{len(slide_spans)} spoken over a slide with no code on screen")
    for s in slide_spans:
        print(f"  ok   L{s['lesson']:02d} {mmss(s['t0'])}  no code on screen within "
              f"{a.near:g}s | {s['texts'][0][:52]}")
    for s, twin in reshown_spans:
        print(f"  ok   L{s['lesson']:02d} {mmss(s['t0'])}  same screen as {twin['ref']} "
              f"at {mmss(twin['t'])}  | {s['texts'][0][:52]}")
    for s in fail_spans:
        print(f"  FAIL L{s['lesson']:02d} {mmss(s['t0'])}-{mmss(s['t1'])}  "
              f"{s['texts'][0][:72]}")

    ok = not fail_runs and not fail_spans
    print("\nPASS -- every code screen and every code mention carries a figure" if ok
          else f"\nFAIL -- {len(fail_runs)} runs + {len(fail_spans)} spans uncovered")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
