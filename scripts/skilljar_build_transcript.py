#!/usr/bin/env python3
"""
Assemble a module transcript from per-lesson SRT caption tracks.

SRT cues are display-timed, not sentence-timed -- they break mid-clause:

    1  00:00:00,031 --> 00:00:02,533   In this module, we're going to understand how to access
    2  00:00:02,653 --> 00:00:05,176   Claude models through AWS Bedrock and use

so cue text is concatenated and re-split on sentence boundaries, each sentence
carrying the start time of the cue that opened it.

Timestamps are placed on a single monotonic module ladder: lesson n's offset is the
cumulative sum of the real durations of lessons 1..n-1 (from ffprobe, not the
manifest). `--timestamps lesson` restarts the clock at every lesson instead.

Outputs (in the module directory):
    module_RAW_TRANSCRIPT.txt   [M:SS] text, one segment per line, ## LESSON markers
    module_timeline.json        per-lesson offset/duration + the segment list

Usage:
    python scripts/skilljar_build_transcript.py <module_dir> [--timestamps module|lesson]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CUE_RE = re.compile(
    r"(?P<idx>\d+)[ \t]*\n"
    r"(?P<h1>\d\d):(?P<m1>\d\d):(?P<s1>\d\d)[,.](?P<ms1>\d{1,3})\s*-->\s*"
    r"(?P<h2>\d\d):(?P<m2>\d\d):(?P<s2>\d\d)[,.](?P<ms2>\d{1,3})[^\n]*\n"
    # Text runs until a blank line OR the next cue header -- deliberately not just
    # the blank line. A publisher SRT in this course omitted the separator between
    # two cues, and a text group that only stopped on a blank line swallowed the
    # following cue's number and timestamps into the prose ("...extra data 35
    # 00:01:31,000 --> 00:01:34,510 and it's going to...") and dropped that cue.
    r"(?P<text>(?:(?!\s*$)(?!\d+[ \t]*\n\d\d:\d\d:\d\d[,.])[^\n]*\n?)*)",
    re.M,
)

TAG_RE = re.compile(r"<[^>]+>")
SENT_END_RE = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=[A-Z0-9\"'(\[])")


# A caption file can end mid-cue (the publisher's own track sometimes does), leaving
# a dangling "201\n00" that the text group would otherwise swallow as narration.
ORPHAN_TAIL_RE = re.compile(r"\s*\d+\s*(?:\d{1,2}(?::\d{1,2}){0,2}[,.]?\d*)?\s*$")


def parse_srt(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8-sig")
    # Drop a trailing partial cue block so it cannot leak into the last cue's text.
    tail = text.rstrip()
    last_ts = tail.rfind("-->")
    if last_ts >= 0:
        after = tail[last_ts:]
        if "\n\n" in after:
            head, _, remainder = tail[last_ts:].partition("\n\n")
            if remainder.strip() and not re.search(r"-->", remainder):
                text = tail[:last_ts] + head + "\n"
    cues = []
    for m in CUE_RE.finditer(text):
        start = (int(m["h1"]) * 3600 + int(m["m1"]) * 60 + int(m["s1"])
                 + int(m["ms1"].ljust(3, "0")) / 1000)
        end = (int(m["h2"]) * 3600 + int(m["m2"]) * 60 + int(m["s2"])
               + int(m["ms2"].ljust(3, "0")) / 1000)
        body = TAG_RE.sub("", m["text"]).replace("\n", " ")
        body = re.sub(r"\s{2,}", " ", body).strip()
        if body:
            cues.append({"start": start, "end": end, "text": body})
    return cues


PUNCT_PER_100_FLOOR = 1.5   # below this a track is treated as unpunctuated
UNPUNCT_TARGET_WORDS = 26   # fallback segment length when there is nothing to split on
LONG_SENTENCE_WORDS = 60    # above this, a "sentence" is a stretch that lost its full stops


def punctuation_density(cues: list[dict]) -> float:
    """Sentence-ending marks per 100 words. The house norm is 4-7."""
    text = " ".join(c["text"] for c in cues)
    words = len(text.split())
    return (len(re.findall(r"[.!?]", text)) / words * 100) if words else 0.0


def _segment_unpunctuated(cues: list[dict]) -> list[dict]:
    """Group cues into readable spans when the track carries no sentence punctuation.

    One lesson in twenty-four shipped captions with no full stops at all, which
    collapsed a five-minute lesson into six enormous "sentences". With nothing to
    split on, fall back to cue boundaries: accumulate cues to a target word count
    and break early on a pause, so the result still tracks how the speaker talks.
    """
    out: list[dict] = []
    buf: list[str] = []
    start = end = None
    words = 0
    prev_end = None
    for c in cues:
        gap = (c["start"] - prev_end) if prev_end is not None else 0.0
        if buf and (words >= UNPUNCT_TARGET_WORDS or gap >= 0.75):
            out.append({"start": start, "end": end, "text": " ".join(buf)})
            buf, words, start = [], 0, None
        if start is None:
            start = c["start"]
        buf.append(c["text"].strip())
        words += len(c["text"].split())
        end = prev_end = c["end"]
    if buf:
        out.append({"start": start, "end": end, "text": " ".join(buf)})
    return out


def _slice_cues(cues: list[dict], owners: list[int], joined: str,
                at: int, length: int) -> list[dict]:
    """The cues covering joined[at:at+length], each trimmed to the covered part.

    Every cue keeps its own start/end -- the timing is still the cue's -- but the text
    is only what falls inside the requested span, so nothing is emitted twice.
    """
    out: list[dict] = []
    i, end = at, min(at + length, len(joined))
    while i < end:
        ci = owners[min(i, len(owners) - 1)]
        j = i
        while j < end and owners[min(j, len(owners) - 1)] == ci:
            j += 1
        text = joined[i:j].strip()
        if text:
            out.append({"start": cues[ci]["start"], "end": cues[ci]["end"], "text": text})
        i = j
    return out


def cues_to_sentences(cues: list[dict]) -> list[dict]:
    """Join cue text and re-split on sentence boundaries, keeping real start times."""
    if not cues:
        return []
    if punctuation_density(cues) < PUNCT_PER_100_FLOOR:
        return _segment_unpunctuated(cues)

    # Character-indexed map back to the cue (and therefore the time) each char came from.
    pieces, owners = [], []
    for i, c in enumerate(cues):
        if pieces:
            pieces.append(" ")
            owners.append(i)
        pieces.append(c["text"])
        owners.extend([i] * len(c["text"]))
    joined = "".join(pieces)

    out, pos = [], 0
    for part in SENT_END_RE.split(joined):
        part = part.strip()
        if not part:
            continue
        at = joined.find(part, pos)
        if at < 0:
            at = pos
        cue_i = owners[min(at, len(owners) - 1)]
        end_i = owners[min(at + len(part) - 1, len(owners) - 1)]
        out.append({"start": cues[cue_i]["start"], "end": cues[end_i]["end"], "text": part,
                    "_cues": (cue_i, end_i), "_at": at})
        pos = at + len(part)

    # A track can be punctuated overall and still lose its full stops for a stretch
    # -- a machine-transcribed span did exactly that for four minutes, yielding one
    # 448-word "sentence" that no downstream paragraph break could split, because
    # the hard word cap only applies between segments. Re-segment any such run on
    # its own cue boundaries, the same fallback an entirely unpunctuated track gets.
    #
    # Re-segment the SENTENCE'S OWN SPAN, not the cues it touches. A long sentence
    # usually starts partway through its first cue and ends partway through its last,
    # so handing whole cues to the fallback re-emitted the neighbouring sentences'
    # text as well -- the tail of the previous sentence reappeared verbatim at the
    # head of the next segment. Slice each overlapping cue to the part that actually
    # belongs to this sentence instead.
    repaired: list[dict] = []
    for s in out:
        a, b = s.pop("_cues")
        at = s.pop("_at")
        if len(s["text"].split()) > LONG_SENTENCE_WORDS and b > a:
            repaired.extend(_segment_unpunctuated(
                _slice_cues(cues, owners, joined, at, len(s["text"]))))
        else:
            repaired.append(s)
    return repaired


def mmss(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def load_lessons(module_dir: Path) -> list[dict]:
    lessons = []
    for d in sorted(module_dir.glob("L[0-9][0-9]_*")):
        lj = d / "lesson.json"
        if lj.exists():
            rec = json.loads(lj.read_text(encoding="utf-8"))
            rec["_dir"] = d
            lessons.append(rec)
    return sorted(lessons, key=lambda r: r["ordinal"])


def build(module_dir: Path, mode: str = "module") -> dict:
    module_dir = Path(module_dir)
    lessons = load_lessons(module_dir)
    if not lessons:
        raise SystemExit(f"No lesson directories found under {module_dir}")

    timeline, lines = [], []
    offset = 0.0
    total_segments = 0
    total_words = 0

    for les in lessons:
        d: Path = les["_dir"]
        probe_path = d / "ffprobe.json"
        srt_path = d / "lesson.srt"
        meta = json.loads(probe_path.read_text(encoding="utf-8")) if probe_path.exists() else {}
        duration = float(meta.get("duration") or 0.0)

        cues = parse_srt(srt_path) if srt_path.exists() else []
        density = punctuation_density(cues) if cues else 0.0
        sents = cues_to_sentences(cues) if cues else []
        for s in sents:
            s["src"] = "captions"
        last_caption_end = max((s["end"] for s in sents), default=0.0)

        # The publisher's track can be missing outright or stop short of its own
        # video. scripts/skilljar_gapfill.py machine-transcribes the uncovered tail
        # into lesson_gapfill.srt; segment it on its own, because its punctuation
        # and cue rhythm are Whisper's rather than the publisher's, then merge in
        # time order. Every segment carries `src` so the document can attribute it.
        gap_path = d / "lesson_gapfill.srt"
        gap_cues = parse_srt(gap_path) if gap_path.exists() else []
        gap_sents = cues_to_sentences(gap_cues) if gap_cues else []
        for s in gap_sents:
            s["src"] = "whisper"
        if gap_sents:
            sents = sorted(sents + gap_sents, key=lambda s: s["start"])

        base = offset if mode == "module" else 0.0

        covered_end = max((s["end"] for s in sents), default=0.0)
        tail_gap = duration - covered_end
        entry = {
            "ordinal": les["ordinal"],
            "id": les["id"],
            "title": les["title"],
            "dir": d.name,
            "offset_s": round(offset, 3),
            "duration_s": round(duration, 3),
            "has_video": bool(les.get("jw_media_id")),
            "has_captions": srt_path.exists(),
            "caption_end_s": round(last_caption_end, 2),
            # A publisher's caption track can stop short of its own video -- one did in
            # the pilot module. More than 20s of uncaptioned tail is narration the
            # document would otherwise lose in silence, so record it; the document
            # header has to declare it.
            "caption_gap_s": round(tail_gap, 2) if sents and tail_gap > 20 else 0.0,
            "punct_per_100w": round(density, 2),
            # Machine-transcribed recovery of what the publisher's track did not
            # cover. Non-zero here means the document must declare the span.
            "gapfill_s": round(max((s["end"] for s in gap_sents), default=0.0)
                               - min((s["start"] for s in gap_sents), default=0.0), 2),
            "gapfill_from_s": round(min((s["start"] for s in gap_sents), default=0.0), 2)
            if gap_sents else 0.0,
            "gapfill_words": sum(len(s["text"].split()) for s in gap_sents),
            # A track with no sentence punctuation needs it restored editorially; the
            # segmentation here is a fallback on cue boundaries, not real sentences.
            "unpunctuated": bool(cues) and density < PUNCT_PER_100_FLOOR,
            "segments": [
                {"t": round(base + s["start"], 3), "end": round(base + s["end"], 3),
                 "text": s["text"], "src": s.get("src", "captions")}
                for s in sents
            ],
        }
        timeline.append(entry)

        lines.append(f"## LESSON {les['ordinal']} — {les['title']}  "
                     f"[{mmss(offset)}–{mmss(offset + duration)}]")
        if not sents:
            lines.append(f"[{mmss(base)}] (no caption track for this lesson)")
        for s in entry["segments"]:
            lines.append(f"[{mmss(s['t'])}] {s['text']}")
        lines.append("")

        total_segments += len(sents)
        total_words += sum(len(s["text"].split()) for s in sents)
        offset += duration

    out_txt = module_dir / "module_RAW_TRANSCRIPT.txt"
    out_txt.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    result = {
        "mode": mode,
        "lessons": len(lessons),
        "total_duration_s": round(offset, 3),
        "segments": total_segments,
        "words": total_words,
        "timeline": timeline,
    }
    (module_dir / "module_timeline.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description="Build a module transcript from lesson SRTs.")
    ap.add_argument("module_dir")
    ap.add_argument("--timestamps", choices=["module", "lesson"], default="module")
    a = ap.parse_args()
    res = build(Path(a.module_dir), a.timestamps)
    print(f"{res['lessons']} lessons, {mmss(res['total_duration_s'])} total, "
          f"{res['segments']:,} segments, {res['words']:,} words ({res['mode']} timestamps)")
    for t in res["timeline"]:
        flag = "" if t["has_captions"] else "   ** no captions **"
        if t.get("unpunctuated"):
            flag += (f"   ** caption track carries no sentence punctuation "
                     f"({t['punct_per_100w']}/100 words) **")
        if t.get("caption_gap_s"):
            flag = (f"   ** captions stop at {mmss(t['caption_end_s'])} of "
                    f"{mmss(t['duration_s'])}: {mmss(t['caption_gap_s'])} uncaptioned **")
        if t.get("gapfill_s"):
            flag += (f"   [gap-filled {mmss(t['gapfill_from_s'])}-"
                     f"{mmss(t['duration_s'])}, {t['gapfill_words']:,} words whisper]")
        print(f"  L{t['ordinal']:02d} @{mmss(t['offset_s'])} +{mmss(t['duration_s'])}  "
              f"{len(t['segments']):4d} seg  {t['title']}{flag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
