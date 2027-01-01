#!/usr/bin/env python3
"""Pull the signed en.vtt for a Substack podcast post's video and write plain text.

Input is the `*__video.json` dump written by `_sb_video_probe.py`; output is a
`[MM:SS] text` transcript under scratch/sb/, one cue per line.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")

TIMING = re.compile(r"(\d{2}):(\d{2}):(\d{2})[.,](\d{3})\s*-->")


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def vtt_to_cues(vtt: str) -> list[tuple[int, str]]:
    cues: list[tuple[int, str]] = []
    for blk in re.split(r"\n\s*\n", vtt.replace("\r\n", "\n")):
        m = TIMING.search(blk)
        if not m:
            continue
        h, mi, s, _ms = (int(x) for x in m.groups())
        body = [l.strip() for l in blk.split("\n")[1:] if l.strip() and "-->" not in l]
        txt = re.sub(r"<[^>]+>", "", " ".join(body)).strip()
        if txt:
            cues.append((h * 3600 + mi * 60 + s, txt))
    return cues


def main() -> None:
    for jf in sys.argv[1:]:
        d = json.loads(Path(jf).read_text(encoding="utf-8"))
        tr = (d["videoUpload"].get("extractedAudio") or {}).get("transcription") or {}
        caps = tr.get("signed_captions") or []
        stem = Path(jf).stem.replace("__video", "")
        if not caps:
            print(f"{stem}: no captions on this post")
            continue
        cues = vtt_to_cues(get(caps[0]["url"]).decode("utf-8", "replace"))
        out = ROOT / "scratch" / "sb" / f"{stem}__transcript.txt"
        with out.open("w", encoding="utf-8") as f:
            for t, txt in cues:
                f.write(f"[{t // 60:02d}:{t % 60:02d}] {txt}\n")
        words = sum(len(t.split()) for _, t in cues)
        print(f"{stem}: {len(cues)} cues, {words} words, "
              f"{cues[-1][0] // 60}m{cues[-1][0] % 60:02d}s -> {out.name}")


if __name__ == "__main__":
    main()
