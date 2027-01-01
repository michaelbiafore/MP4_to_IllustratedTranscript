#!/usr/bin/env python3
"""
The mechanical half of the editorial pass for a Maven document.

Everything here is derivable from module.json and slide_times.json, so it replays
identically on every rebuild. The judgement calls -- Key Takeaways, the per-section
summary boxes -- stay stubs for a human (or Claude) to write.

Three jobs:

1. **Heading tidy.** Maven lecture titles are already subject-named, so unlike the
   Udemy course there is no Intro:/prefix hierarchy to rebuild. Only the bucket
   prefixes go: "Topic: Linguistic Metrics" -> "Linguistic Metrics". The `###`
   subsections come from the publisher's chapter markers (maven_chapters.py), not
   from here.

2. **The intro blockquote.** Replaces the draft's TODO with what this document
   actually needs to declare: that the narration is the publisher's own caption track
   rather than machine transcription, that the timestamps are one continuous ladder,
   that the figures are deck pages placed by matching them against the lecture video
   (with the measured coverage), and what was corrected.

3. **The Resources table.** Lessons that are a link rather than a lecture -- the
   Playbook Template, the Glossary, the office-hours booking page -- plus anything
   downloads/index.json captured.

Usage:
    python scripts/maven_editorial.py <module_dir> <document.md>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PREFIX_RE = re.compile(r"^\s*(?:\U0001F4A1\s*)?(?:Topic|Module)\s*\d*\s*[:.\-]\s*", re.I)
TODO_RE = re.compile(r"^> TODO\(editorial\): one-paragraph intro blockquote.*$", re.M)
# Non-greedy to the closing marker: the comment body itself contains "->" arrows, so
# a [^>]* body never reaches the end and the comment shipped into the document.
CORR_INLINE = 8        # declared corrections listed inline before the rest are summarised
CORR_RE = re.compile(r"^<!-- CORRECTIONS applied.*?-->\s*\n?", re.M | re.S)


def tidy_heading(line: str) -> str:
    if not line.startswith("## ") or line.startswith("## Table of Contents"):
        return line
    title = PREFIX_RE.sub("", line[3:]).strip()
    return f"## {title}" if title else line


def declared_corrections(module_dir: Path) -> str:
    for p in (module_dir / "corrections.json",
              module_dir.parent / "corrections.json"):
        if p.exists():
            rules = json.loads(p.read_text(encoding="utf-8"))
            shown = [r for r in rules if r.get("declare")]
            # corrections.json is course-wide, so most of its rules are about terms
            # this document never uses. Declaring the first eight of the whole file
            # tells the reader about BERTScore in a document on qualitative evals and
            # buries the rules that did fire in "plus N further" -- and it gets worse
            # with every document added to the course. Keep only the rules whose
            # pattern actually matches this document's own uncorrected captions.
            raw_p = module_dir / "module_RAW_TRANSCRIPT.txt"
            if raw_p.exists():
                raw = raw_p.read_text(encoding="utf-8", errors="replace")
                fired = [r for r in shown if re.search(
                    r["find"] if r.get("regex") else re.escape(r["find"]),
                    raw, 0 if r.get("case") else re.I)]
                # An empty result means the oracle is wrong, not that nothing was
                # corrected; fall back rather than silently claiming a clean track.
                if fired:
                    shown = fired
            if not shown:
                return ""
            bits = [f"{r.get('says') or r['find']} → {r.get('shows') or r['replace']}"
                    for r in shown]
            # Declaring every rule inline turns the blockquote into a glossary. List
            # the first few and point at the file for the rest, so the reader still
            # knows the full set exists and where to check it.
            head, rest = bits[:CORR_INLINE], bits[CORR_INLINE:]
            s = ("The caption track mis-hears a number of terms; these were corrected "
                 "throughout: " + "; ".join(head))
            if rest:
                s += (f"; plus {len(rest)} further term fix"
                      f"{'' if len(rest) == 1 else 'es'} of the same kind, all "
                      f"recorded in `corrections.json`")
            return s + "."
    return ""


def figure_sentence(module_dir: Path) -> str:
    st_p = module_dir / "slide_times.json"
    man_p = module_dir / "module_frames_manifest.json"
    if not (st_p.exists() and man_p.exists()):
        return ""
    st = json.loads(st_p.read_text(encoding="utf-8"))
    man = json.loads(man_p.read_text(encoding="utf-8"))
    if not man:
        return ""
    lects = st.get("lectures") or []
    covs = [L["coverage"] for L in lects if L.get("kind") == "slides"]
    demos = [L for L in lects if L.get("kind") == "demo"]
    s = (f"The {len(man)} figures are pages of the instructor's own slide decks, "
         f"rendered from the PDF rather than captured from the screen, and each one "
         f"is placed at the second it actually goes up in the lecture video — matched "
         f"page-to-frame, not spread evenly")
    if covs:
        lo = min(covs)
        s += (f" (slide coverage {lo*100:.0f}–100% of lecture runtime)"
              if lo < 0.999 else " (the decks account for every second of these lectures)")
    s += "."
    if demos:
        names = ", ".join(f"*{d['title']}*" for d in demos)
        s += (f" {names} {'is' if len(demos) == 1 else 'are'} screen demonstration"
              f"{'' if len(demos) == 1 else 's'} the deck does not cover; "
              f"figures there come from the video itself.")
    return s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("md")
    ap.add_argument("--keep-prefixes", action="store_true")
    a = ap.parse_args()

    module_dir, md_path = Path(a.module_dir), Path(a.md)
    mod = json.loads((module_dir / "module.json").read_text(encoding="utf-8"))
    lines = md_path.read_text(encoding="utf-8").split("\n")

    if not a.keep_prefixes:
        lines = [tidy_heading(l) for l in lines]

    text = "\n".join(lines)

    # --- intro blockquote -------------------------------------------------
    who = ", ".join(mod.get("instructors") or []) or "the instructors"
    n_lect = len(mod["lessons"])
    bits = [
        f"This is a lightly cleaned, near-verbatim transcript of {n_lect} "
        f"lecture{'s' if n_lect != 1 else ''} from *{mod['course_name']}* "
        f"({who}), {mod['cohort']}.",
        "The words are the publisher's own English caption track for each lecture — "
        "not machine transcription — with filler and false starts removed.",
        "Timestamps (`*[~MM:SS]*`) mark roughly five-minute intervals on a single "
        "continuous ladder running across the whole document, not per lecture.",
        "The `###` subsections are the instructors' own chapter markers.",
    ]
    fig = figure_sentence(module_dir)
    if fig:
        bits.append(fig)
    corr = declared_corrections(module_dir)
    if corr:
        bits.append(corr)
    blockquote = "> " + " ".join(bits)
    text, n = TODO_RE.subn(lambda _m: blockquote, text, count=1)
    if not n:
        print("  ! no intro TODO found — blockquote not inserted", file=sys.stderr)
    text = CORR_RE.sub("", text)

    # --- resources --------------------------------------------------------
    rows = []
    for dl in (mod.get("downloads") or []):
        rows.append((dl["title"], f"`downloads/{dl['path']}`",
                     f"{dl['bytes']/1e3:.0f} KB PDF"))
    links: list[tuple[str, str, str]] = []
    for dk in (mod.get("decks") or []):
        links.append((dk.get("lesson_title") or dk.get("filename") or "Slides",
                      f"`decks/{dk['path']}`",
                      f"{dk.get('pages') or '?'}-page PDF"))
    rows = links + rows
    if rows and "## Course Downloads" not in text:
        tbl = ["", "---", "", "## Course Downloads", "",
               "| Item | File | Form |", "|---|---|---|"]
        tbl += [f"| {t} | {p} | {k} |" for t, p, k in rows]
        tbl.append("")
        marker = "\n## Key Takeaways"
        if marker in text:
            text = text.replace(marker, "\n".join(tbl) + "\n---\n" + marker, 1)
        else:
            text += "\n" + "\n".join(tbl)

    md_path.write_text(text, encoding="utf-8")
    print(f"editorial: intro blockquote, {len(rows)} resource row(s)"
          + ("" if a.keep_prefixes else ", heading prefixes stripped"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
