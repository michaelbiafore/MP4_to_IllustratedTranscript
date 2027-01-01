#!/usr/bin/env python3
"""Render a video's transcript as a markdown section, illustrated by its own figures.

Joins `[MM:SS] text` cues into readable paragraphs and drops each figure in at the point
the speaker reaches its timestamp, so a slide appears next to the words it accompanies
rather than in a gallery at the end.

Usage:
  _sb_video_section.py <transcript.txt> <figs_dir> --out <section.md>
                       [--captions captions.json] [--para-seconds 45]
                       [--stamp-every 300] [--start-fig 1]

`captions.json` maps figure number (as a string) to its caption. Figures without one get
a placeholder that is obvious in review — never a silent blank.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CUE = re.compile(r"^\[(\d+):(\d\d)\]\s*(.*)$")


def read_cues(path: Path) -> list[tuple[int, str]]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = CUE.match(line.strip())
        if m:
            out.append((int(m.group(1)) * 60 + int(m.group(2)), m.group(3).strip()))
    return out


def read_figs(d: Path) -> list[tuple[int, str, str]]:
    """(seconds, filename, kind) for files named <prefix>_NN_MMmSSs.jpg."""
    pat = re.compile(r"^([a-z]+)_(\d+)_(\d+)m(\d+)s\.(?:jpg|png)$")
    out = []
    for p in sorted(d.iterdir()):
        m = pat.match(p.name)
        if m:
            out.append((int(m.group(3)) * 60 + int(m.group(4)), p.name, m.group(1)))
    return sorted(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("transcript", type=Path)
    ap.add_argument("figs_dir", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--captions", type=Path)
    ap.add_argument("--para-seconds", type=int, default=45)
    ap.add_argument("--stamp-every", type=int, default=300)
    ap.add_argument("--start-fig", type=int, default=1)
    a = ap.parse_args()

    cues = read_cues(a.transcript)
    figs = read_figs(a.figs_dir)
    caps = json.loads(a.captions.read_text(encoding="utf-8")) if a.captions else {}
    rel = f"../../Input/{a.figs_dir.name}"

    lines: list[str] = []
    buf: list[str] = []
    para_start = cues[0][0] if cues else 0
    next_fig = 0
    next_stamp = 0

    def flush() -> None:
        if buf:
            lines.append(" ".join(buf).strip())
            lines.append("")
            buf.clear()

    for t, text in cues:
        while next_stamp * a.stamp_every <= t:
            flush()
            s = next_stamp * a.stamp_every
            lines += [f"*[~{s // 60}:{s % 60:02d}]*", ""]
            next_stamp += 1
        # A figure belongs before the sentence the speaker is saying as it appears.
        while next_fig < len(figs) and figs[next_fig][0] <= t:
            flush()
            secs, name, _kind = figs[next_fig]
            n = a.start_fig + next_fig
            # Captions are keyed by position within the video (1-based), so --start-fig
            # can renumber the figures in the document without rewriting the caption file.
            cap = (caps.get(str(next_fig + 1))
                   or f"TODO caption — video slide at {secs // 60}:{secs % 60:02d}")
            lines += [f"![Figure {n}: {cap}]({rel}/{name})", ""]
            next_fig += 1
        if t - para_start >= a.para_seconds and buf:
            flush()
            para_start = t
        buf.append(text)
    flush()
    while next_fig < len(figs):          # any figure past the last cue
        secs, name, _kind = figs[next_fig]
        n = a.start_fig + next_fig
        cap = (caps.get(str(next_fig + 1))
               or f"TODO caption — video slide at {secs // 60}:{secs % 60:02d}")
        lines += [f"![Figure {n}: {cap}]({rel}/{name})", ""]
        next_fig += 1

    a.out.write_text("\n".join(lines), encoding="utf-8")
    missing = [a.start_fig + i for i in range(len(figs)) if str(i + 1) not in caps]
    print(f"{a.out}: {len(cues)} cues -> {sum(1 for l in lines if l and not l.startswith(('!', '*[')))} "
          f"paragraphs, {len(figs)} figures")
    if missing:
        print(f"  !! {len(missing)} figures still need captions: {missing}")


if __name__ == "__main__":
    main()
