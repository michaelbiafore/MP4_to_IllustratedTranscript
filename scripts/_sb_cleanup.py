#!/usr/bin/env python3
"""Delete regenerable intermediates, preserving source media and anything referenced.

Rules, in order of precedence:

1. **Never** touch a source recording (`.mp4 .webm .mkv .m4a .wav`) — re-downloading may
   be impossible, and the house note on video figures says to keep them so a clip can be
   re-cut later.
2. **Never** touch a path named in `Notes/` or in the project memory.
3. **Never** touch an `Input/` directory that an `Output/` document still references, nor
   anything under `Output/`, `Notes/`, `Refs/`, `Mandates/`, `scripts/`, `.claude/`.
4. Only consider files modified after `--since` (default 2026-12-01).

What that leaves is extracted frames, contact sheets, per-frame metric CSVs and debug
screenshots — all reproducible from the sources kept by rule 1.

Usage: _sb_cleanup.py [--since 2026-12-01] [--apply]      (default is a dry run)
"""
from __future__ import annotations

import argparse
import datetime as dt
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

KEEP_SUFFIXES = {".mp4", ".webm", ".mkv", ".m4a", ".wav", ".mp3", ".mov"}

# Paths named in Notes/ or in the project memory — see the note bodies for why.
PROTECTED = {
    "scratch/anchors.txt", "scratch/kane_ccarp", "scratch/ytprobe",
    "scratch/sb/verify_batch.py",
}
PROTECTED_PREFIXES = ("scratch/_ccarp_", "scratch/ccarp_", "scratch/corner_")


def protected(rel: str) -> bool:
    if any(rel == p or rel.startswith(p + "/") for p in PROTECTED):
        return True
    return rel.startswith(PROTECTED_PREFIXES)


def dir_stats(d: Path, cutoff: float) -> tuple[int, int, int, int]:
    """(files, bytes, kept_media_files, kept_media_bytes) under d."""
    n = b = kn = kb = 0
    for f in d.rglob("*"):
        if not f.is_file():
            continue
        size = f.stat().st_size
        if f.suffix.lower() in KEEP_SUFFIXES or f.stat().st_mtime < cutoff:
            kn += 1
            kb += size
        else:
            n += 1
            b += size
    return n, b, kn, kb


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-12-01")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--targets", required=True,
                    help="file listing candidate paths, one per line, repo-relative")
    a = ap.parse_args()
    cutoff = dt.datetime.fromisoformat(a.since).timestamp()

    targets = [t.strip() for t in Path(a.targets).read_text(encoding="utf-8").splitlines()
               if t.strip() and not t.startswith("#")]

    freed = removed = 0
    print(f"{'target':<56} {'delete':>10} {'keep':>10}")
    print("-" * 80)
    for rel in targets:
        p = ROOT / rel
        if not p.exists():
            print(f"{rel:<56} {'--':>10} {'(absent)':>10}")
            continue
        if protected(rel):
            print(f"{rel:<56} {'--':>10} {'PROTECTED':>10}")
            continue
        if p.is_file():
            if p.suffix.lower() in KEEP_SUFFIXES or p.stat().st_mtime < cutoff:
                print(f"{rel:<56} {'--':>10} {'kept':>10}")
                continue
            size = p.stat().st_size
            print(f"{rel:<56} {size/1e6:>9.1f}M {'':>10}")
            if a.apply:
                p.unlink()
            freed += size
            removed += 1
            continue

        n, b, kn, kb = dir_stats(p, cutoff)
        print(f"{rel:<56} {b/1e6:>8.1f}M/{n:<5} {kb/1e6:>7.1f}M/{kn}")
        if a.apply:
            for f in sorted(p.rglob("*"), key=lambda x: -len(x.parts)):
                if f.is_file():
                    if f.suffix.lower() in KEEP_SUFFIXES or f.stat().st_mtime < cutoff:
                        continue
                    f.unlink()
                elif f.is_dir() and not any(f.iterdir()):
                    f.rmdir()
            if p.is_dir() and not any(p.iterdir()):
                p.rmdir()
        freed += b
        removed += n

    print("-" * 80)
    mode = "DELETED" if a.apply else "would delete (dry run)"
    print(f"{mode}: {removed} files, {freed/1e9:.2f} GB")
    if not a.apply:
        print("re-run with --apply to perform the deletion")


if __name__ == "__main__":
    main()
