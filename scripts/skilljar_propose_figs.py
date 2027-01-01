#!/usr/bin/env python3
"""Propose a figure set that satisfies the code-coverage gate, for human review.

Curating by reading contact sheets and keeping what looks interesting is what
produced a "Working with the API" document with no notebook in it.  This script
makes the first pass mechanical and auditable instead:

* every candidate is tagged with the **screen type** measured at its timestamp
  (``code`` / ``slide`` / ``browser``) from ``skilljar_screentype.py``;
* candidates are **clustered** by perceptual hash within a lesson, and only the
  LAST member of a cluster survives -- the settled, fullest state of an animated
  slide build or a half-typed cell;
* inside every code-screen run the proposal is topped up until it meets the
  density the gate demands, so a five-minute walkthrough cannot come out with one
  screenshot;
* a video frame that duplicates a lesson-page image is dropped in favour of the
  page copy, which is the publisher's PNG at native resolution -- except inside a
  code run, where no page twin is ever legitimate.

The result is a ``picks_auto.json`` with placeholder captions.  It is a proposal,
not an output: the captions still have to be written against the real frames, and
the sheets this writes exist for exactly that review.

    python scripts/skilljar_propose_figs.py <module_dir> [--per-seconds 45]
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import sys
from pathlib import Path

import imagehash
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skilljar_frames import collect_candidates  # noqa: E402


def phash(path: str):
    try:
        return imagehash.phash(Image.open(path), hash_size=16)
    except Exception:                                              # noqa: BLE001
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("--frame-fps", type=float, default=2.0)
    ap.add_argument("--min-run", type=int, default=2)
    ap.add_argument("--cluster", type=int, default=22,
                    help="pHash distance within which two candidates are the same screen")
    ap.add_argument("--cluster-gap", type=float, default=90.0,
                    help="never cluster candidates further apart than this many seconds")
    ap.add_argument("--identical", type=int, default=10,
                    help="pHash distance at or below which two screens are the same "
                         "picture, collapsed anywhere within a lesson")
    ap.add_argument("--per-seconds", type=float, default=45.0,
                    help="target one code figure per this many seconds of code screen")
    ap.add_argument("--min-spacing", type=float, default=8.0,
                    help="minimum seconds between two kept video figures")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    mod = Path(a.module_dir)
    runs = json.loads((mod / "screentype_runs.json").read_text(encoding="utf-8"))
    cands = collect_candidates(mod, min_run=a.min_run, frame_fps=a.frame_fps)
    page, video = cands["page"], cands["video"]
    print(f"candidates: {len(page)} page, {len(video)} video")

    # --- screen type at each candidate's timestamp ---------------------------
    starts = [r["t0"] for r in runs]
    def kind_at(t: float) -> str:
        i = bisect.bisect_right(starts, t) - 1
        if 0 <= i < len(runs) and runs[i]["t0"] <= t <= runs[i]["t1"]:
            return runs[i]["kind"]
        return "other"

    for v in video:
        v["screen"] = kind_at(v["module_t"])

    # --- cluster near-identical screens, keep the settled (last) one ---------
    video.sort(key=lambda v: v["module_t"])
    for v in video:
        v["_h"] = phash(v["path"])
    clusters: list[list[dict]] = []
    for v in video:
        placed = False
        for c in reversed(clusters[-6:]):          # only recent clusters can match
            head = c[-1]
            if head["ordinal"] != v["ordinal"]:
                continue
            if v["module_t"] - head["module_t"] > a.cluster_gap:
                continue
            if head["_h"] is not None and v["_h"] is not None \
                    and int(head["_h"] - v["_h"]) <= a.cluster:
                c.append(v)
                placed = True
                break
        if not placed:
            clusters.append([v])
    kept = [c[-1] for c in clusters]               # settled state of each cluster

    # A screen the instructor returns to unchanged later in the same lesson is the
    # same picture twice. The time-windowed clustering above cannot see it: L02#161
    # and L02#379 are the identical notebook state 109 s apart. Collapse anything
    # essentially identical anywhere within a lesson, keeping the FIRST showing,
    # which is where the narration introduces it.
    collapsed: list[dict] = []
    for v in sorted(kept, key=lambda v: v["module_t"]):
        twin = None
        for w in collapsed:
            if w["ordinal"] != v["ordinal"] or w["_h"] is None or v["_h"] is None:
                continue
            if int(w["_h"] - v["_h"]) <= a.identical:
                twin = w
                break
        if twin is None:
            collapsed.append(v)
    print(f"collapsed {len(kept) - len(collapsed)} repeat showings of an identical screen")
    kept = collapsed
    print(f"clustered {len(video)} video candidates -> {len(kept)} distinct screens")

    # A frame that merely re-shows a lesson-page image loses to the page PNG --
    # but never inside a code run, where a page twin cannot be legitimate.
    before = len(kept)
    kept = [v for v in kept
            if v["screen"] == "code" or not v.get("dup_of_page")]
    print(f"dropped {before - len(kept)} video frames that duplicate a page image")

    # --- enforce minimum spacing --------------------------------------------
    spaced: list[dict] = []
    for v in sorted(kept, key=lambda v: v["module_t"]):
        if spaced and v["ordinal"] == spaced[-1]["ordinal"] \
                and v["module_t"] - spaced[-1]["module_t"] < a.min_spacing:
            # keep whichever sat still longer -- the more settled screen
            if v["run_len"] > spaced[-1]["run_len"]:
                spaced[-1] = v
            continue
        spaced.append(v)
    print(f"after {a.min_spacing:g}s spacing: {len(spaced)}")

    # --- top up every code run to the density the gate requires --------------
    chosen_t = sorted(v["module_t"] for v in spaced)
    by_ref = {v["ref"]: v for v in spaced}
    added = 0
    for r in runs:
        if r["kind"] != "code" or r["dur"] < 8:
            continue
        need = max(1, math.ceil(r["dur"] / a.per_seconds))
        inside = [t for t in chosen_t if r["t0"] <= t <= r["t1"]]
        if len(inside) >= need:
            continue
        pool = sorted((v for v in video
                       if r["t0"] <= v["module_t"] <= r["t1"] and v["ref"] not in by_ref),
                      key=lambda v: -v["run_len"])
        for v in pool:
            if len(inside) >= need:
                break
            if any(abs(v["module_t"] - t) < a.min_spacing for t in inside):
                continue
            by_ref[v["ref"]] = v
            inside.append(v["module_t"])
            inside.sort()
            added += 1
    print(f"topped up {added} frames to satisfy code-run density")

    final_video = sorted(by_ref.values(), key=lambda v: v["module_t"])

    # --- merge with page figures in document order ---------------------------
    rows = []
    for p in page:
        if p.get("same_as_page"):
            continue
        rows.append({"ref": p["ref"], "module_t": p["module_t"], "src": "page",
                     "screen": "page", "lesson": p["lesson"], "path": p["path"],
                     "caption": "TODO"})
    for v in final_video:
        rows.append({"ref": v["ref"], "module_t": v["module_t"], "src": "video",
                     "screen": v["screen"], "lesson": v["lesson"], "path": v["path"],
                     "run_len": v["run_len"], "cell_hint": v.get("cell_hint"),
                     "caption": "TODO"})
    rows.sort(key=lambda r: r["module_t"])

    out = Path(a.out) if a.out else mod / "picks_auto.json"
    out.write_text(json.dumps(rows, indent=1), encoding="utf-8")

    n_code = sum(1 for r in rows if r["screen"] == "code")
    n_slide = sum(1 for r in rows if r["screen"] == "slide")
    n_brow = sum(1 for r in rows if r["screen"] == "browser")
    n_page = sum(1 for r in rows if r["src"] == "page")
    print(f"\nproposed {len(rows)} figures -> {out}")
    print(f"  page    {n_page:>4}")
    print(f"  code    {n_code:>4}")
    print(f"  slide   {n_slide:>4}")
    print(f"  browser {n_brow:>4}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
