#!/usr/bin/env python3
"""Propose a `figtimes.json` for `skilljar_retime_figs.py`, derived from the dedup data.

Two placement errors are fixed by the same number -- the moment the narration actually
reaches the figure:

  * A *lesson-page* figure gets a synthetic `module_t` spread evenly across its lesson,
    which is wrong in any lesson that opens with slides and closes with a demo.
    Where the contact sheet matched it to a video candidate (`dup_of_page`), that
    candidate's run START is the real time the slide went up.

  * A *video* candidate is stamped at the END of its static run, because dedup keeps the
    last frame. For a slide held 60 s that is a minute late. Its run start is the fix.

Run start = `module_t - (run_len - 1) / fps`.

    python scripts/skilljar_figtimes_from_dups.py <module_dir> --fps 2 [--refs L06#293,...]

Writes `<module_dir>/figtimes_auto.json`. **Review it against the transcript before
using it** -- a page figure the publisher re-exported from a slide the instructor shows
much later will be matched to that later moment, which is exactly the case a human
catches and this script cannot.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def mmss(sec: float) -> str:
    sec = max(0, int(round(sec)))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("--fps", type=float, required=True)
    ap.add_argument("--refs", default="",
                    help="Comma-separated video refs to also retime to their run start. "
                         "Default: every kept video ref is listed for review.")
    a = ap.parse_args()

    mod = Path(a.module_dir)
    cand = json.loads((mod / "candidates.json").read_text(encoding="utf-8"))
    by_ref = {c["ref"]: c for c in cand["video"]}

    out: dict[str, str] = {"_note": (
        "Auto-derived run-start times. Page figures take the run start of the video "
        f"candidate the pHash matched (fps={a.fps:g}); video refs take their own run "
        "start, because dedup keeps the LAST frame of a static run. Reviewed by hand "
        "against module_RAW_TRANSCRIPT.txt.")}

    def run_start(c: dict) -> float:
        return c["module_t"] - (c.get("run_len", 1) - 1) / a.fps

    # page figures, via their video duplicate
    dup_for: dict[str, dict] = {}
    for c in cand["video"]:
        pf = c.get("dup_of_page")
        if pf and (pf not in dup_for or c["module_t"] < dup_for[pf]["module_t"]):
            dup_for[pf] = c
    for p in cand["page"]:
        c = dup_for.get(p["ref"])
        if c is not None:
            out[p["ref"]] = mmss(run_start(c))

    wanted = [r.strip() for r in a.refs.split(",") if r.strip()]
    for r in wanted:
        c = by_ref.get(r)
        if c is None:
            print(f"  ! unknown video ref {r}")
            continue
        out[r] = mmss(run_start(c))

    dest = mod / "figtimes_auto.json"
    dest.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(out)-1} time(s) proposed -> {dest}")
    for k, v in out.items():
        if k != "_note":
            print(f"  {k:<22} {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
