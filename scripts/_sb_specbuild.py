#!/usr/bin/env python3
"""Shared helpers for writing `_sb_assemble.py` spec files.

Figure paths are resolved from disk rather than written by hand: `_sb_repack.py` changes
some `.png` figures to `.jpg`, so a hard-coded extension silently produces an unembedded
image and a failed portability check.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def fig_path(figs_dir: str, stem: str) -> str:
    """Relative path (from Output/Formatted/) to <figs_dir>/<stem>.<whatever it is>."""
    d = ROOT / "Input" / figs_dir
    hits = sorted(p for p in d.glob(stem + ".*") if p.suffix.lower() != ".json")
    if not hits:
        raise SystemExit(f"no figure {stem}.* in {d}")
    return f"../../Input/{figs_dir}/{hits[0].name}"


def figures(figs_dir: str, caps: dict[int, tuple[str, str]]) -> dict[str, str]:
    """{paragraph index: markdown image} for an ordered {index: (stem, caption)} map."""
    return {
        str(i): f"![Figure {n}: {cap}]({fig_path(figs_dir, stem)})"
        for n, (i, (stem, cap)) in enumerate(sorted(caps.items()), 1)
    }


def write_spec(path: str | Path, spec: dict) -> None:
    p = ROOT / path if not Path(path).is_absolute() else Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{p}  {len(spec.get('sections', []))} sections, "
          f"{len(spec.get('replace', {}))} figures")


def tail(name: str) -> str:
    return (ROOT / "scratch" / "sb" / name).read_text(encoding="utf-8")
