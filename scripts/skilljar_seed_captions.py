#!/usr/bin/env python3
"""Carry captions forward from a previous build of the same module.

A rebuild re-samples the video, so a frame that shows the same screen as last time
has a different index and cannot be matched by reference.  Page figures can: their
``pf_<lesson>_<n>`` refs are stable across builds.

For video frames the match is made the way a human would: the same lesson, within a
few seconds, and perceptually the same picture.  Everything that does not match is
left with an empty caption, which is the list the editorial pass has to work
through by eye.

    python scripts/skilljar_seed_captions.py <module_dir> <picks.json> <old_manifest.json>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import imagehash
from PIL import Image


def phash(path: str | Path):
    try:
        return imagehash.phash(Image.open(path), hash_size=16)
    except Exception:                                              # noqa: BLE001
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("picks")
    ap.add_argument("old_manifest")
    ap.add_argument("--old-figs", default=None,
                    help="directory holding the old materialized figures")
    ap.add_argument("--max-dt", type=float, default=4.0)
    ap.add_argument("--max-dist", type=int, default=24)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    mod = Path(a.module_dir)
    picks = json.loads(Path(a.picks).read_text(encoding="utf-8"))
    old = json.loads(Path(a.old_manifest).read_text(encoding="utf-8"))
    old_figs = Path(a.old_figs) if a.old_figs else mod / "module_figs_filtered_01_OLD"

    page_cap = {r["ref"]: r["caption"] for r in old if r.get("source") == "page"}
    old_video = [r for r in old if r.get("source") == "video"]
    for r in old_video:
        r["_h"] = phash(old_figs / r["filename"])

    n_page = n_video = 0
    for p in picks:
        if p["src"] == "page" and p["ref"] in page_cap:
            p["caption"] = page_cap[p["ref"]]
            p["caption_src"] = "inherited:ref"
            n_page += 1
            continue
        if p["src"] != "video":
            continue
        near = [r for r in old_video if abs(r["module_t"] - p["module_t"]) <= a.max_dt]
        if not near:
            continue
        h = phash(p["path"])
        if h is None:
            continue
        best, bd = None, None
        for r in near:
            if r["_h"] is None:
                continue
            d = int(h - r["_h"])
            if d <= a.max_dist and (bd is None or d < bd):
                best, bd = r, d
        if best:
            p["caption"] = best["caption"]
            p["caption_src"] = f"inherited:phash d{bd}"
            n_video += 1

    todo = [p for p in picks if p.get("caption", "TODO") in ("TODO", "")]
    out = Path(a.out) if a.out else Path(a.picks).with_name("picks_seeded.json")
    out.write_text(json.dumps(picks, indent=1), encoding="utf-8")
    print(f"inherited {n_page} page + {n_video} video captions")
    print(f"{len(todo)} of {len(picks)} figures still need a caption")
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
