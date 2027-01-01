#!/usr/bin/env python3
"""
Fold a course's practice REPOSITORY into the hands-on lectures of a document.

The repo-shaped sibling of `udemy_demo_code.py`. That one unpacks a zip Udemy attaches
to one lecture; this one reads a single GitHub repository that serves the whole course,
and gives each hands-on lecture the files that lecture is recorded against.

Why a document needs this
-------------------------
CCAR-P is Widevine-locked on every one of its 102 lectures, and its 18 `Practice:`
lectures are screen recordings of an editor -- no slides in the course deck, no frame
capturable from the video. Left alone they are the only sections of the course that
render as prose with nothing to look at, and the prose is a narration of someone typing
("we change max tokens from three hundred to twenty"), which is exactly the text that
needs the code beside it.

The repo IS what is on screen: its own README says so -- "this repository holds the
project you see on screen". So the file the lecture edits is the closest thing to the
screenshot that cannot be taken, the same argument `udemy_demo_code` makes for a zip.

The mapping is the repo's own table, not a guess
------------------------------------------------
`README.md` carries a `| Lesson | File(s) | What you run |` table listing every practice
lesson in course order with the files it uses. That table is parsed and matched to the
document's lectures by title; nothing is inferred from file names. The repo serves three
courses, so rows that match no lecture here are normal and are reported, not fatal --
but a hands-on lecture that matches NO row is fatal, because silently shipping it bare
is the failure this script exists to prevent.

Per-document override: `<module_dir>/practice_code.json`, keyed by segment:

    {"5":  {"files": ["first_request.py"], "run": "python first_request.py",
            "exclude": ["handbook.txt"], "max_bytes": 6000},
     "92": {"skip": true}}

Usage:
    python scripts/udemy_practice_repo.py <module_dir> <document.md> <repo_dir>
        [--max-bytes 4500] [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

LANG = {".py": "python", ".json": "json", ".md": "markdown", ".sh": "bash",
        ".txt": "text", ".html": "html", ".css": "css", ".js": "javascript",
        ".yaml": "yaml", ".yml": "yaml", ".toml": "toml", ".ipynb": "json"}

# A lecture the course records in an editor. Everything else is a slide lecture and
# already has figures.
HANDS_ON = re.compile(r"^\s*(practice|hands-on|lab)\b[:\s]", re.I)


def norm(s: str) -> str:
    s = re.sub(r"^\s*(practice|hands-on|lab)\s*:\s*", "", s, flags=re.I)
    s = s.replace("–", "-").replace("—", "-").replace("’", "'")
    s = re.sub(r"[^a-z0-9]+", " ", s.lower())
    return " ".join(s.split())


def similarity(a: str, b: str) -> float:
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return 0.0
    r = SequenceMatcher(None, na, nb).ratio()
    if na.startswith(nb) or nb.startswith(na):
        r = max(r, 0.90)
    return r


# ---------------------------------------------------------------------------
# the repo's own lesson table
# ---------------------------------------------------------------------------

_CODE = re.compile(r"`([^`]+)`")
_ROW = re.compile(r"^\|(?P<lesson>[^|]+)\|(?P<files>[^|]+)\|(?P<run>.*)\|\s*$")


def parse_lessons(readme: Path) -> list[dict]:
    """Rows of the `| Lesson | File(s) | What you run |` table, in course order."""
    rows, in_table = [], False
    for line in readme.read_text(encoding="utf-8").splitlines():
        m = _ROW.match(line.strip())
        if not m:
            continue
        lesson = m.group("lesson").strip()
        if lesson.lower() == "lesson":
            in_table = True
            continue
        if set(lesson) <= set("- :"):
            continue
        if not in_table:
            continue
        files = _CODE.findall(m.group("files"))
        # "(start: `starting-points/p04_rules.start.py`)" is the BEFORE file; the
        # lecture ends on the finished one, so the start file is noted, not inlined.
        starts = {f for f in files if f.startswith("starting-points/")}
        run = _CODE.findall(m.group("run"))
        rows.append({"lesson": lesson,
                     "files": [f for f in files if f not in starts],
                     "starts": sorted(starts),
                     "run": run[0] if run else "",
                     "note": m.group("run").strip()})
    return rows


def lang_for(p: str) -> str:
    return LANG.get(Path(p).suffix.lower(), "")


def render(row: dict, repo: Path, base: Path, max_bytes: int,
           exclude: set[str]) -> tuple[str, list[str]]:
    """The markdown block for one lecture, and the files it actually inlined."""
    out: list[str] = []
    out.append("<div class=\"practice-code\">\n")
    out.append("> **The code on screen.** This lecture is a screen recording, and the "
               "course's video is DRM-locked, so no frame of the editor can be "
               "captured. These are the files the lecture is recorded against, from "
               "the course's own practice repository "
               "([`CCAR-P-practice`](https://github.com/termidy/CCAR-P-practice)).\n")
    if row["run"]:
        out.append(f"\nRun it with `{row['run']}`.\n")
    if row["starts"]:
        s = ", ".join(f"`{x}`" for x in row["starts"])
        out.append(f"\nThe lecture starts from {s} and edits it into the file below.\n")

    shown: list[str] = []
    for rel in row["files"]:
        if rel in exclude:
            continue
        fp = base / rel
        if not fp.exists():
            fp = repo / rel
        if not fp.exists():
            out.append(f"\n*`{rel}` — not in the repository at this revision.*\n")
            continue
        raw = fp.read_bytes()
        if len(raw) > max_bytes:
            out.append(f"\n*`{rel}` — {len(raw):,} bytes, too long to inline; "
                       f"it is in the repository.*\n")
            continue
        text = raw.decode("utf-8", "replace").rstrip()
        if not text:
            continue
        out.append(f"\n**`{rel}`**\n")
        out.append(f"\n```{lang_for(rel)}\n{text}\n```\n")
        shown.append(rel)
    out.append("\n</div>\n")
    return "".join(out), shown


# ---------------------------------------------------------------------------
# insertion
# ---------------------------------------------------------------------------

def heading_index(lines: list[str], title: str) -> int | None:
    """The `##`/`###` whose text best matches this lecture title."""
    best, best_i = 0.0, None
    for i, ln in enumerate(lines):
        m = re.match(r"^(#{2,3})\s+(.*)$", ln)
        if not m:
            continue
        r = similarity(m.group(2), title)
        if r > best:
            best, best_i = r, i
    return best_i if best >= 0.75 else None


def section_end(lines: list[str], start: int) -> int:
    """Index just past the last content line of the section opened at `start`."""
    j = start + 1
    while j < len(lines) and not re.match(r"^#{2,3}\s+", lines[j]):
        j += 1
    # back off the trailing rule and blank lines that separate sections
    k = j
    while k > start + 1 and (not lines[k - 1].strip() or lines[k - 1].strip() == "---"):
        k -= 1
    return k


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("doc")
    ap.add_argument("repo")
    ap.add_argument("--max-bytes", type=int, default=4500)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    mod, doc, repo = Path(a.module_dir), Path(a.doc), Path(a.repo)
    base = repo / "shopassist" if (repo / "shopassist").is_dir() else repo
    rows = parse_lessons(repo / "README.md")
    if not rows:
        print("FATAL: no lesson table in the repository README", file=sys.stderr)
        return 2

    cfg_p = mod / "practice_code.json"
    cfg = json.loads(cfg_p.read_text(encoding="utf-8")) if cfg_p.exists() else {}

    lectures = []
    for d in sorted(mod.glob("L[0-9][0-9]_*")):
        lj = d / "lesson.json"
        if lj.exists():
            lectures.append(json.loads(lj.read_text(encoding="utf-8")))
    hands_on = [l for l in lectures if HANDS_ON.match(l["title"] or "")]
    if not hands_on:
        print("  = no hands-on lectures in this document")
        return 0

    text = doc.read_text(encoding="utf-8")
    if "<div class=\"practice-code\">" in text:
        # idempotent: strip previous blocks before re-inserting
        text = re.sub(r"\n<div class=\"practice-code\">\n.*?\n</div>\n", "\n", text,
                      flags=re.S)
    lines = text.splitlines()

    used, failed, inserted = set(), [], 0
    # insert from the bottom up so earlier line numbers stay valid
    plan = []
    for lec in hands_on:
        over = cfg.get(str(lec.get("seg")), {})
        if over.get("skip"):
            continue
        if over.get("files"):
            row = {"lesson": lec["title"], "files": over["files"], "starts": [],
                   "run": over.get("run", ""), "note": ""}
            sim = 1.0
        else:
            cands = [(similarity(lec["title"], r["lesson"]), r) for r in rows
                     if id(r) not in used]
            sim, row = max(cands, key=lambda t: t[0]) if cands else (0.0, None)
            if sim < 0.70:
                failed.append((lec, sim, row["lesson"] if row else ""))
                continue
            used.add(id(row))
        i = heading_index(lines, lec["title"])
        if i is None:
            failed.append((lec, sim, "no heading matched in the document"))
            continue
        plan.append((i, lec, row, sim, over))

    for i, lec, row, sim, over in sorted(plan, key=lambda t: -t[0]):
        block, shown = render(row, repo, base,
                              over.get("max_bytes", a.max_bytes),
                              set(over.get("exclude", [])))
        at = section_end(lines, i)
        lines[at:at] = ["", *block.splitlines()]
        inserted += 1
        print(f"  + {lec['title'][:46]:<48} <- {row['lesson'][:34]:<36} "
              f"sim {sim:.2f}  {len(shown)} file(s)")

    if failed:
        print(f"\nFATAL: {len(failed)} hands-on lecture(s) got no code:", file=sys.stderr)
        for lec, sim, why in failed:
            print(f"  seg {lec.get('seg')} {lec['title'][:52]!r} "
                  f"(best {sim:.2f}: {why})", file=sys.stderr)
        print("  Add it to the repository README's lesson table, or give it an entry "
              "in practice_code.json (files/run, or skip).", file=sys.stderr)
        return 2

    # Declare it in the header, not only at each insertion point. The intro
    # blockquote is where this repo states where every part of a document came from,
    # and folded-in source is a second provenance alongside the captions and the
    # slides. udemy_editorial writes that blockquote two steps earlier and cannot
    # know yet whether any code was folded in, so the sentence is appended here.
    if inserted:
        note = (f" {inserted} of this document's lectures are screen recordings with "
                f"no slides in the course deck; under each one are the files it is "
                f"recorded against, taken from the course's own practice repository "
                f"and marked as such, in place of the frames the DRM withholds.")
        for i, ln in enumerate(lines):
            if ln.startswith("> This is a lightly cleaned transcript"):
                lines[i] = ln.rstrip() + note
                break

    if not a.dry_run:
        doc.write_text("\n".join(lines) + "\n", encoding="utf-8")
    unused = [r["lesson"] for r in rows if id(r) not in used]
    print(f"  practice code folded into {inserted} lecture(s); "
          f"{len(unused)} repo lesson(s) belong to other courses")
    return 0


if __name__ == "__main__":
    sys.exit(main())
