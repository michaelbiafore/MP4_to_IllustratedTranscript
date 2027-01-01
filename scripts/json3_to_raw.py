#!/usr/bin/env python3
"""
Convert YouTube json3 captions to RAW_TRANSCRIPT.md format.

json3 is the format `yt-dlp --sub-format json3` writes. Unlike VTT it carries no
rolling-window duplication, so it needs no de-overlap pass — each event is a clean
caption cue, optionally with per-word `tOffsetMs` segments.

Takes the json3 file and produces the `M:SS text` lines expected by the
/format-* commands.

Usage:
  python scripts/json3_to_raw.py <input.en.json3> [output.md] [--chunk 30]

If output path is omitted, prints to stdout.
"""

import argparse
import json
import sys
from pathlib import Path


def parse_json3(data: dict) -> list[tuple[float, str]]:
    """Parse json3 events into a list of (start_seconds, text)."""
    entries = []
    for event in data.get("events", []):
        segs = event.get("segs")
        if not segs:
            continue
        text = "".join(seg.get("utf8", "") for seg in segs)
        text = " ".join(text.split())
        if not text:
            continue
        entries.append((event.get("tStartMs", 0) / 1000.0, text))
    return entries


def entries_to_raw_transcript(entries: list[tuple[float, str]], chunk_seconds: float) -> str:
    """Group caption entries into ~chunk_seconds blocks in MM:SS format."""
    if not entries:
        return ""

    lines = []
    chunk_start = entries[0][0]
    chunk_texts: list[str] = []

    for start, text in entries:
        if start - chunk_start > chunk_seconds and chunk_texts:
            m, s = divmod(int(chunk_start), 60)
            lines.append(f"{m}:{s:02d} {' '.join(chunk_texts)}")
            chunk_texts = []
            chunk_start = start
        chunk_texts.append(text)

    if chunk_texts:
        m, s = divmod(int(chunk_start), 60)
        lines.append(f"{m}:{s:02d} {' '.join(chunk_texts)}")

    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("output", type=Path, nargs="?")
    ap.add_argument("--chunk", type=float, default=30.0,
                    help="approximate seconds of speech per output line (default 30)")
    args = ap.parse_args()

    data = json.loads(args.input.read_text(encoding="utf-8"))
    entries = parse_json3(data)
    if not entries:
        print(f"No caption events found in {args.input}", file=sys.stderr)
        return 1

    raw = entries_to_raw_transcript(entries, args.chunk)

    if args.output:
        args.output.write_text(raw + "\n", encoding="utf-8")
        print(f"Wrote {args.output} ({len(raw.splitlines())} lines, "
              f"{len(entries)} caption cues, "
              f"{entries[-1][0] / 60:.1f} min of timed text)")
    else:
        sys.stdout.write(raw + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
