#!/usr/bin/env python3
"""
Udemy course catalog: one `subscriber-curriculum-items` call yields the whole ordered
curriculum, so nothing ever has to click "Next".

Adds three things on top of the raw API shape:

  * **global segment numbers** -- the course is discussed by segment ("split at
    segment 46"), which is a 1-based index over LECTURES across the whole course,
    ignoring chapters and quizzes.
  * **lecture kind** -- intro / regular / lab / article. The kind drives both the slide
    mapping (only intro+regular lectures have slides) and what gets omitted.
  * **documents** -- the unit of output. A document is a contiguous segment range. Most
    are a whole Section; two Sections are split because they are long and carry two
    independent topics (see DOCUMENTS below).

Usage:
    python scripts/udemy_catalog.py <course_url> [--out Input/udemy/<slug>/catalog.json]
    python scripts/udemy_catalog.py <course_url> --list
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import udemy_auth                                                    # noqa: E402
from udemy_api import API_ROOT, slug_from_course_url, _get           # noqa: E402


# ---------------------------------------------------------------------------
# The document split.
#
# DEFAULT: one document per Section, titles and segment ranges read straight off the
# curriculum. That is what a course gets unless it is listed below.
#
# OVERRIDE: a course whose sections are long and carry two independent topics gets an
# explicit split, keyed by course slug. Segment ranges are global 1-based lecture
# indices. See plans/PLAN_Update_FetchUdemy_02.md section 4 for the CCAR-F evidence:
# its S02 splits into Tools / MCP at segment 22 (Intro: Model Context Protocol) and
# its S03 splits at segment 46 (Intro: Enforcement and Handoff).
# ---------------------------------------------------------------------------

COURSE_DOCUMENTS: dict[str, list[dict]] = {
    "ultimate-anthropic-claude-certified-architect-foundations-ccar-f": [
        {"n": "01", "title": "Introduction and Claude Fundamentals",     "first": 1,   "last": 11},
        {"n": "02", "title": "Tools",                                    "first": 12,  "last": 21},
        {"n": "03", "title": "MCP",                                      "first": 22,  "last": 28},
        {"n": "04", "title": "Agents Part 1 of 2",                       "first": 29,  "last": 45},
        {"n": "05", "title": "Agents Part 2 of 2",                       "first": 46,  "last": 56},
        {"n": "06", "title": "Claude Code in a Team",                    "first": 57,  "last": 75},
        {"n": "07", "title": "Prompt Engineering and Structured Output", "first": 76,  "last": 95},
        {"n": "08", "title": "Context and Reliability",                  "first": 96,  "last": 107},
        {"n": "09", "title": "Exam Readiness",                           "first": 108, "last": 112},
    ],
}

# Filename tag per course, so stems read `Udemy_<TAG>_<NN>_<Title>`. Unlisted courses
# get an abbreviation derived from the slug.
COURSE_TAGS: dict[str, str] = {
    "ultimate-anthropic-claude-certified-architect-foundations-ccar-f": "CCAR_F",
    # Same instructor, a second, separate CCAR-F course (id 7334569) with its own
    # curriculum. It needs a distinct tag or its documents would overwrite the first
    # course's `Udemy_CCAR_F_*` output.
    "ccar-f-claude-certified-architect-foundations": "CCARF_Training",
    "the-agentic-ai-security-masterclass": "AgenticAISec",
    # The Professional tier (id 7365947). The derived tag would be the whole slug
    # title-cased; the exam's own name for itself is CCAR-P.
    "claude-certified-architect-professional-complete-course": "CCARP",
}


def course_tag(slug: str) -> str:
    """'the-agentic-ai-security-masterclass' -> 'AgenticAiSecurityMasterclass'."""
    if slug in COURSE_TAGS:
        return COURSE_TAGS[slug]
    stop = {"the", "a", "an", "of", "and", "for", "to", "in", "on", "with"}
    words = [w for w in re.split(r"[^A-Za-z0-9]+", slug) if w and w.lower() not in stop]
    return "".join(w.capitalize() for w in words[:5]) or "Course"


def documents_for(slug: str, sections: list[dict]) -> list[dict]:
    """The explicit split if this course has one, else one document per Section."""
    if slug in COURSE_DOCUMENTS:
        return COURSE_DOCUMENTS[slug]
    docs = []
    for s in sections:
        # A section holding only quizzes has no segments and cannot be a document.
        if s["first_seg"] is None:
            continue
        docs.append({"n": f"{len(docs) + 1:02d}", "title": s["title"],
                     "first": s["first_seg"], "last": s["last_seg"]})
    return docs

CURRICULUM_FIELDS = {
    "page_size": "200",
    "fields[chapter]": "title,object_index,description",
    "fields[lecture]": "title,object_index,asset,supplementary_assets,description",
    "fields[quiz]": "title,object_index,type",
    "fields[asset]": "asset_type,length,title,filename,time_estimation",
}


def slugify(s: str, maxlen: int = 60) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()
    return s[:maxlen].strip("-") or "untitled"


def title_case_us(s: str, maxwords: int = 8) -> str:
    """'Agents Part 1 of 2' -> 'Agents_Part_1_Of_2' (filename form)."""
    words = re.sub(r"[^A-Za-z0-9 ]+", " ", s).split()[:maxwords]
    return "_".join(w.capitalize() if not w.isupper() else w for w in words)


def classify(lecture_title: str, asset_type: str) -> str:
    """intro / lab / article / regular. 'Inro:' is a real typo in this course."""
    if asset_type == "Article":
        return "article"
    if re.match(r"^\s*(intro|inro)\s*:", lecture_title, re.I):
        return "intro"
    if re.match(r"^\s*lab\b", lecture_title, re.I):
        return "lab"
    return "regular"


def fetch_catalog(sess, course_url: str) -> dict:
    slug = slug_from_course_url(course_url)
    course = _get(sess, f"{API_ROOT}/courses/{slug}/",
                  params={"fields[course]": "id,title,url,num_lectures,content_info"})
    cid = int(course["id"])

    items: list[dict] = []
    url: str | None = f"{API_ROOT}/courses/{cid}/subscriber-curriculum-items/"
    params: dict | None = dict(CURRICULUM_FIELDS)
    pages = 0
    while url:
        body = _get(sess, url, params=params)
        items.extend(body.get("results", []))
        url, params = body.get("next") or None, None
        pages += 1
        if pages > 50:
            raise SystemExit("Curriculum pagination exceeded 50 pages.")

    sections: list[dict] = []
    lectures: list[dict] = []
    seg = 0
    sec_i = 0
    cur: dict | None = None

    for it in items:
        cls = it.get("_class")
        if cls == "chapter":
            sec_i += 1
            cur = {"index": sec_i, "id": int(it["id"]), "title": it.get("title") or f"Section {sec_i}",
                   "description": it.get("description") or "", "first_seg": None, "last_seg": None}
            sections.append(cur)
        elif cls == "lecture":
            seg += 1
            a = it.get("asset") or {}
            kind = classify(it.get("title") or "", a.get("asset_type") or "")
            rec = {
                "seg": seg,
                "section": sec_i,
                "id": int(it["id"]),
                "title": (it.get("title") or f"Lecture {seg}").strip(),
                "asset_type": a.get("asset_type") or "Unknown",
                "length_s": int(a.get("length") or 0),
                "kind": kind,
                "n_supplementary": len(it.get("supplementary_assets") or []),
            }
            lectures.append(rec)
            if cur:
                cur["first_seg"] = cur["first_seg"] or seg
                cur["last_seg"] = seg
        # quizzes are deliberately dropped -- the user takes them on the platform.

    tag = course_tag(slug)
    docs = []
    for d in documents_for(slug, sections):
        members = [l for l in lectures if d["first"] <= l["seg"] <= d["last"]]
        if not members:
            continue
        docs.append({
            **d,
            "slug": slugify(d["title"]),
            "file_stem": f"Udemy_{tag}_{d['n']}_{title_case_us(d['title'])}",
            "section_index": members[0]["section"],
            "segments": [l["seg"] for l in members],
            "lectures": len(members),
            "duration_s": sum(l["length_s"] for l in members),
        })

    return {
        "course_id": cid,
        "course_slug": slug,
        "course_title": course.get("title") or slug,
        "course_url": course_url,
        "content_info": course.get("content_info"),
        "sections": sections,
        "lectures": lectures,
        "documents": docs,
    }


def mmss(s: int) -> str:
    return f"{s // 60}m{s % 60:02d}s"


def print_tree(cat: dict, omit_kinds: set[str]) -> None:
    by_seg = {l["seg"]: l for l in cat["lectures"]}
    print(f"{cat['course_title']}  (id {cat['course_id']}, {cat['content_info']})")
    print(f"{len(cat['lectures'])} lectures in {len(cat['sections'])} sections "
          f"-> {len(cat['documents'])} documents\n")
    for d in cat["documents"]:
        kept = [by_seg[s] for s in d["segments"] if by_seg[s]["kind"] not in omit_kinds]
        dropped = len(d["segments"]) - len(kept)
        kept_s = sum(l["length_s"] for l in kept)
        print(f"Doc {d['n']}  {d['title']}   segs {d['first']}-{d['last']}  "
              f"{len(kept)} lectures  {mmss(kept_s)}"
              + (f"   ({dropped} omitted)" if dropped else ""))
        for l in (by_seg[s] for s in d["segments"]):
            mark = "  " if l["kind"] not in omit_kinds else " x"
            print(f"  {mark} seg{l['seg']:>4} {l['kind']:<8} {mmss(l['length_s']):>7}  {l['title'][:64]}")
        print()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("course_url")
    ap.add_argument("--cookies")
    ap.add_argument("--out")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--omit", default="article",
                    help="comma-separated lecture kinds to exclude (default: article)")
    a = ap.parse_args()

    cp = udemy_auth.resolve_cookie_path(Path(a.cookies) if a.cookies else None)
    sess = udemy_auth.make_session(cp)
    if not udemy_auth.session_is_authenticated(sess):
        print(f"Not authenticated with {cp}. Re-export cookies or use --login.", file=sys.stderr)
        return 2
    print(f"[auth] {cp}", file=sys.stderr)

    cat = fetch_catalog(sess, a.course_url)
    cat["omit_kinds"] = sorted({k for k in a.omit.split(",") if k})

    # --list is inspection only: show the tree and stop, writing nothing.
    if a.list:
        print_tree(cat, set(cat["omit_kinds"]))
        print("(--list: nothing written; re-run without it to write catalog.json)")
        return 0

    out = Path(a.out) if a.out else Path("Input/udemy") / cat["course_slug"] / "catalog.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(cat, indent=1, ensure_ascii=False), encoding="utf-8")

    print_tree(cat, set(cat["omit_kinds"]))
    print(f"catalog -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
