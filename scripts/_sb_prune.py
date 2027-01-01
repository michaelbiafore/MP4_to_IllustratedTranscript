#!/usr/bin/env python3
"""Keep (or drop) chosen figure numbers from a picks file, renumbering what survives.

Automatic curation gets the candidate set; a human eye picks the milestones. This applies
that decision — `--keep 3,4,5` to whitelist, `--drop 6,7` to remove a few talking heads.

Usage: _sb_prune.py <picks.json> --out <picks2.json> (--keep LIST | --drop LIST)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def parse_list(s: str) -> set[int]:
    out: set[int] = set()
    for part in s.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-")
            out.update(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("picks", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--keep")
    ap.add_argument("--drop")
    a = ap.parse_args()
    if bool(a.keep) == bool(a.drop):
        raise SystemExit("pass exactly one of --keep / --drop")

    picks = json.loads(a.picks.read_text(encoding="utf-8"))
    sel = parse_list(a.keep or a.drop)
    kept = [r for r in picks if (r["fig"] in sel) == bool(a.keep)]
    missing = sel - {r["fig"] for r in picks}
    if missing:
        print(f"  warning: no such figure numbers: {sorted(missing)}")
    for n, r in enumerate(kept, 1):
        r["fig"] = n
    a.out.write_text(json.dumps(kept, indent=1), encoding="utf-8")
    print(f"{a.picks.name}: {len(picks)} -> {len(kept)} figures")


if __name__ == "__main__":
    main()
