#!/usr/bin/env python3
"""
Turn Maven's publisher-authored chapter markers into `###` subsections.

Every Maven video asset ships `playback.chapters` -- {title, start_seconds} -- written
by the instructor, 263 of them across this course at a mean of 6.3 per lecture. That is
the author's own outline of their own lecture, which is strictly better than anything
inferred from the prose, and it is the structural layer the Udemy documents had to get
from a hand-written editorial.py.

Placement reproduces skilljar_build_doc's own paragraph split (it imports the same
`paragraphs`), finds the first paragraph at or after each chapter's module-ladder time,
and inserts the heading above it -- above a preceding `*[~M:SS]*` marker too, so the
five-minute ladder reads underneath its subsection rather than orphaned above it.

A chapter whose title merely restates the lecture title is dropped: "What is AI Evals?"
inside the lecture *What is AI Evals?* is a heading that tells the reader nothing.

Usage:
    python scripts/maven_chapters.py <module_dir> <doc.md>
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# Both of these, not just `paragraphs`: the paragraph text here has to come out
# byte-identical to the draft's, and a correction applied there but not here (the
# course-root corrections.json, which load_corrections finds and a module-local read
# does not) silently stops every heading from matching its anchor paragraph.
from skilljar_build_doc import paragraphs, load_corrections          # noqa: E402

TS_RE = re.compile(r"^\*\[~\d+:\d\d\]\*$")
SIMILAR = 0.82          # above this a chapter title is just the lecture title again


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", "", (s or "").lower()).strip()


def too_similar(a: str, b: str) -> bool:
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return False
    return na == nb or difflib.SequenceMatcher(None, na, nb).ratio() >= SIMILAR


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("md")
    ap.add_argument("--min-gap", type=float, default=20.0,
                    help="drop a chapter closer than this to the previous one")
    a = ap.parse_args()

    module_dir, md_path = Path(a.module_dir), Path(a.md)
    tl = json.loads((module_dir / "module_timeline.json").read_text(encoding="utf-8"))
    corrections = load_corrections(module_dir)

    lines = md_path.read_text(encoding="utf-8").split("\n")
    # Paragraph text -> the line it occupies. Paragraph bodies are long and distinct,
    # so an exact match is unambiguous; a duplicate is skipped rather than guessed at.
    seen: dict[str, int | None] = {}
    for i, l in enumerate(lines):
        if len(l) > 60 and not l.startswith(("#", "!", ">", "*", "|", "-")):
            seen[l] = None if l in seen else i

    inserts: list[tuple[int, str]] = []
    total = kept = 0
    for les in tl["timeline"]:
        d = module_dir / les["dir"]
        lj = d / "lesson.json"
        if not lj.exists():
            continue
        rec = json.loads(lj.read_text(encoding="utf-8"))
        chapters = sorted(rec.get("chapters") or [],
                          key=lambda c: c.get("start_seconds", 0))
        if not chapters:
            continue
        total += len(chapters)
        paras = paragraphs(les["segments"], corrections)
        if not paras:
            continue
        offset = les["offset_s"]
        last_t = -1e9
        used: set[int] = set()
        for ch in chapters:
            title = (ch.get("title") or "").strip()
            # A chapter title is publisher text too, so the same term corrections
            # apply -- otherwise the heading says "LLM as a Judge" above prose that
            # says "LLM-as-a-judge".
            for c in corrections:
                title = c["_re"].sub(c["replace"], title)
            start = float(ch.get("start_seconds") or 0)
            if not title or too_similar(title, les["title"]):
                continue
            if start - last_t < a.min_gap:
                continue
            target = offset + start
            idx = next((k for k, p in enumerate(paras) if p["t"] >= target - 1.0), None)
            if idx is None or idx in used:
                continue
            line_no = seen.get(paras[idx]["text"])
            if line_no is None:
                continue
            # Lift the heading above an immediately preceding timestamp marker.
            at = line_no
            j = line_no - 1
            while j >= 0 and (lines[j].strip() == "" or TS_RE.match(lines[j].strip())):
                if TS_RE.match(lines[j].strip()):
                    at = j
                j -= 1
            used.add(idx)
            last_t = start
            inserts.append((at, f"### {title}"))
            kept += 1

    for at, heading in sorted(inserts, reverse=True):
        lines[at:at] = [heading, ""]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"chapters: {kept} subsections inserted from {total} publisher markers")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
