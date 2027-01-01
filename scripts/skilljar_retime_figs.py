#!/usr/bin/env python3
"""Correct figure placement times in module_frames_manifest.json, then renumber and
rename the materialized figures to match the new document order.

Why this exists
---------------
`skilljar_frames.py sheets` gives each *lesson-page* figure a synthetic `module_t` by
spreading it evenly across its lesson. That assumption fails in any lesson that opens
with slides and closes with a screen-recorded demo: every slide then lands minutes
after the narration that discusses it. Video frames have the opposite problem when the
frame is a held slide - `dedup` keeps the LAST frame of a static run, so a slide held
for 60 s is stamped 60 s after it appeared.

Both are fixed the same way: give the figure the time the narration actually reaches
it. Times are measured from the contact sheets (run start = `module_t - (run_len-1)/fps`
for a video candidate flagged `DUP pf_...`) and sanity-checked against
`module_RAW_TRANSCRIPT.txt`.

    python scripts/skilljar_retime_figs.py <module_dir> <spec.json> [--dry-run]

spec.json: {"<ref>": "M:SS" | "H:MM:SS", ...}. Refs not listed keep their time.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def parse_t(s: str) -> float:
    parts = [int(p) for p in str(s).split(":")]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    raise ValueError(f"bad timestamp {s!r}")


def mmss(sec: float) -> str:
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def suggest(mod: Path, out: Path, fps: float | None) -> int:
    """Derive each page figure's real on-screen time from the video candidates.

    `dedup` keeps the LAST frame of a static run, so a candidate's `module_t` is the
    moment the slide LEFT the screen. The moment it went UP is
    `module_t - (run_len - 1) / fps`, and the earliest such value across every video
    candidate flagged `dup_of_page: <ref>` is when that slide first appeared.
    """
    if not fps:
        print("FAIL: --fps is required with --suggest", file=sys.stderr)
        return 2
    cand = json.loads((mod / "candidates.json").read_text(encoding="utf-8"))
    man = json.loads((mod / "module_frames_manifest.json").read_text(encoding="utf-8"))
    kept = {f["ref"]: f for f in man}

    starts: dict[str, float] = {}
    for c in cand["video"]:
        ref = c.get("dup_of_page")
        if not ref:
            continue
        start = c["module_t"] - (c.get("run_len", 1) - 1) / fps
        if ref not in starts or start < starts[ref]:
            starts[ref] = start

    spec: dict[str, str] = {
        "_note": "AUTO-DERIVED by skilljar_retime_figs.py --suggest: each page figure's "
                 "time is the run START of the earliest video candidate flagged DUP for "
                 "it. REVIEW against module_RAW_TRANSCRIPT.txt before applying - a slide "
                 "can appear before the instructor reaches it, and near-identical slides "
                 "merge into one pHash run.",
    }
    unmatched = []
    for ref, f in kept.items():
        if f["source"] != "page":
            continue
        if ref in starts:
            spec[ref] = mmss(starts[ref])
        else:
            unmatched.append(ref)

    out.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")
    n = len(spec) - 1
    print(f"{n} page figures timed from video runs -> {out}")
    if unmatched:
        print(f"{len(unmatched)} with no DUP match (kept their synthetic time, time by "
              f"hand if they matter): {', '.join(unmatched)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--suggest", metavar="OUT", default=None,
                    help="Derive a figtimes spec for the PAGE figures from candidates.json "
                         "and write it to OUT instead of retiming. Review it before use.")
    ap.add_argument("--fps", type=float, default=None,
                    help="Frame sampling rate used for this module (required with --suggest).")
    a = ap.parse_args()

    mod = Path(a.module_dir)
    if a.suggest:
        return suggest(mod, Path(a.suggest), a.fps)
    if not a.spec:
        ap.error("spec is required unless --suggest is given")
    man_path = mod / "module_frames_manifest.json"
    figs_dir = mod / "module_figs_filtered"
    figs = json.loads(man_path.read_text(encoding="utf-8"))
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    # keys starting with "_" are commentary, not refs
    spec = {k: v for k, v in spec.items() if not k.startswith("_")}

    by_ref = {f["ref"]: f for f in figs}
    unknown = [r for r in spec if r not in by_ref]
    if unknown:
        print(f"FAIL: refs not in manifest: {unknown}", file=sys.stderr)
        return 2

    moved = 0
    for ref, when in spec.items():
        f = by_ref[ref]
        new_t = parse_t(when)
        if abs(new_t - f["module_t"]) < 0.5:
            continue
        print(f"  {ref:16} {mmss(f['module_t']):>8} -> {mmss(new_t):>8}"
              f"   ({new_t - f['module_t']:+.0f}s)  {f['caption'][:52]}")
        f["module_t"] = float(new_t)
        if f["source"] == "video":          # keep the stamp honest
            f["timestamp"] = mmss(new_t)
            f["attribution"] = mmss(new_t)
        moved += 1

    # Must match how skilljar_build_doc.py emits figures: it walks the module lesson by
    # lesson and, within a lesson, in module_t order. Sorting globally on module_t alone
    # mis-numbers any figure whose retimed stamp crosses a lesson boundary.
    figs.sort(key=lambda f: (f["lesson_ordinal"], f["module_t"], f["ref"]))

    renames: list[tuple[Path, Path]] = []
    for i, f in enumerate(figs, 1):
        old_name = f["filename"]
        suffix = old_name.split("_", 2)[2]          # fig_041_<suffix>
        new_name = f"fig_{i:03d}_{suffix}"
        f["figure_num"] = i
        if new_name != old_name:
            renames.append((figs_dir / old_name, figs_dir / new_name))
            f["filename"] = new_name

    print(f"\n{moved} figures retimed, {len(renames)} files renamed")
    if a.dry_run:
        print("(dry run - nothing written)")
        return 0

    # Two-phase rename so a swap cannot clobber.
    tmp = []
    for src, dst in renames:
        t = src.with_name("__tmp__" + src.name)
        src.rename(t)
        tmp.append((t, dst))
    for t, dst in tmp:
        t.rename(dst)

    man_path.write_text(json.dumps(figs, indent=1, ensure_ascii=False), encoding="utf-8")
    missing = [f["filename"] for f in figs if not (figs_dir / f["filename"]).exists()]
    if missing:
        print(f"FAIL: manifest references missing files: {missing[:5]}", file=sys.stderr)
        return 1
    print(f"manifest rewritten, all {len(figs)} figure files present")
    return 0


if __name__ == "__main__":
    sys.exit(main())
