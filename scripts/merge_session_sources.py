#!/usr/bin/env python3
"""Merge a session's VTT, chat log and slide-alignment map into one annotated worksheet.

A live-class transcript has three clocks: the Zoom caption file (starts when recording
starts), the chat export (starts when the meeting *opens*, typically minutes earlier),
and a screen capture (often played back at 2x). This puts all three on the caption clock
and interleaves them, so the writing pass can see what was said, what was on screen and
what attendees were typing at any moment.

Usage:
    python scripts/merge_session_sources.py --vtt <Transcript.vtt> --out <worksheet.txt>
        [--chat <Chat.txt> --chat-offset -975]
        [--slide-map <map.json>] [--slide-titles <index.tsv>]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def hhmmss(t: float) -> str:
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}"


def parse_vtt(path: Path):
    out = []
    for block in path.read_text(encoding="utf-8").split("\n\n"):
        if "-->" not in block:
            continue
        lines = [l for l in block.strip().split("\n") if l.strip()]
        tl = next(l for l in lines if "-->" in l)
        a, b = tl.split("-->")

        def ts(s):
            h, m, rest = s.strip().split(":")
            return int(h) * 3600 + int(m) * 60 + float(rest.split()[0])

        text = " ".join(lines[lines.index(tl) + 1:]).strip()
        speaker, sep, rest = text.partition(":")
        if sep and len(speaker) < 32 and speaker.count(" ") <= 3:
            speaker, text = speaker.strip(), rest.strip()
        else:
            speaker = ""
        out.append({"t": ts(a), "end": ts(b), "speaker": speaker, "text": text})
    return out


def parse_chat(path: Path, offset: float):
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) >= 3 and parts[0].count(":") == 2:
            h, m, s = parts[0].split(":")
            t = int(h) * 3600 + int(m) * 60 + int(s) + offset
            out.append({"t": t, "speaker": parts[1].rstrip(":"), "text": parts[2].strip()})
        elif out:                      # continuation line of the previous message
            out[-1]["text"] += " " + line.strip()
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vtt", type=Path, required=True)
    ap.add_argument("--chat", type=Path)
    ap.add_argument("--chat-offset", type=float, default=0.0,
                    help="seconds to ADD to chat timestamps to reach caption time "
                         "(negative when the meeting opened before recording began)")
    ap.add_argument("--slide-map", type=Path)
    ap.add_argument("--slide-titles", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()

    events = []
    cues = parse_vtt(a.vtt)
    for c in cues:
        events.append((c["t"], 1, f"{c['speaker'] or '?'}: {c['text']}"))

    n_chat = 0
    if a.chat and a.chat.exists():
        for m in parse_chat(a.chat, a.chat_offset):
            if m["text"].startswith("Reacted to"):
                continue
            events.append((m["t"], 2, f"[CHAT] {m['speaker']}: {m['text']}"))
            n_chat += 1

    titles = {}
    if a.slide_titles and a.slide_titles.exists():
        for line in a.slide_titles.read_text(encoding="utf-8").splitlines()[1:]:
            parts = line.split("\t")
            if len(parts) >= 3:
                titles[int(parts[0])] = parts[2]

    n_slides = 0
    if a.slide_map and a.slide_map.exists():
        shown = json.loads(a.slide_map.read_text(encoding="utf-8"))["shown_session_s"]
        for page, t in shown.items():
            events.append((float(t), 0,
                           f"===== SLIDE {int(page):02d} ===== {titles.get(int(page), '')}"))
            n_slides += 1

    events.sort(key=lambda e: (e[0], e[1]))
    lines, last_mark = [], -1
    for t, kind, text in events:
        mark = int(t // 300)
        if mark != last_mark:
            lines.append(f"\n----- ~{mark * 5} min -----")
            last_mark = mark
        lines.append(f"[{hhmmss(t)}] {text}")

    a.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    words = sum(len(c["text"].split()) for c in cues)
    print(f"{len(cues)} cues ({words} words) + {n_chat} chat messages "
          f"+ {n_slides} slide marks -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
