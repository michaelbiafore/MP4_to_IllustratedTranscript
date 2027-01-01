#!/usr/bin/env python3
"""
Skilljar course catalog: one GET of any lesson or course page yields the whole
ordered curriculum, because every lesson page carries the full sidebar.

Sidebar shape (verified on claude-in-amazon-bedrock and claude-with-the-anthropic-api):
    <h3 class="section-title">Working with the API</h3>
    <a class="lesson lesson-video lesson-complete" href="/<course>/276719">Making a request</a>
    <a class="lesson lesson-quiz  lesson-incomplete" href="/<course>/289293">Quiz on ...</a>

The *current* lesson has no anchor -- it is the page being fetched -- so it is
reinserted from <title> plus a.prev-lesson-button's aria-label.

Usage:
    python scripts/skilljar_catalog.py <url> [--module ID|"Title"|N] [--out catalog.json]
    python scripts/skilljar_catalog.py <url> --list
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skilljar_auth import AuthError, check_session, get, load_session  # noqa: E402

KINDS = {"lesson-video": "video", "lesson-quiz": "quiz", "lesson-modular": "modular"}


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return re.sub(r"-{2,}", "-", s) or "untitled"


def course_slug_of(url: str) -> str:
    parts = [p for p in urlsplit(url).path.split("/") if p]
    if not parts:
        raise ValueError(f"Cannot find a course slug in {url}")
    return parts[0]


def course_root(url: str) -> str:
    sp = urlsplit(url)
    return urlunsplit((sp.scheme, sp.netloc, "/" + course_slug_of(url), "", ""))


def _lesson_kind(classes: list[str]) -> str:
    for c in classes:
        if c in KINDS:
            return KINDS[c]
    return "unknown"


def parse_catalog(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "lxml")
    slug = course_slug_of(url)
    base = f"{urlsplit(url).scheme}://{urlsplit(url).netloc}"
    href_re = re.compile(rf"^/{re.escape(slug)}/(\d+)$")

    sections: list[dict] = []
    current_section: dict | None = None
    seen: set[str] = set()

    for el in soup.find_all(["h3", "a"]):
        classes = el.get("class") or []
        if el.name == "h3" and "section-title" in classes:
            current_section = {
                "index": len(sections) + 1,
                "title": el.get_text(" ", strip=True),
                "slug": slugify(el.get_text(" ", strip=True)),
                "lessons": [],
            }
            sections.append(current_section)
        elif el.name == "a" and "lesson" in classes:
            m = href_re.match(el.get("href", ""))
            if not m or current_section is None:
                continue
            lid = m.group(1)
            if lid in seen:
                continue
            seen.add(lid)
            current_section["lessons"].append(
                {
                    "id": lid,
                    "title": el.get_text(" ", strip=True),
                    "kind": _lesson_kind(classes),
                    "complete": "lesson-complete" in classes,
                    "url": f"{base}/{slug}/{lid}",
                }
            )

    # The lesson we are standing on is rendered without an anchor. Recover it and
    # insert it immediately after the lesson named by the "Previous" button.
    cur_id = (urlsplit(url).path.rstrip("/").split("/") or [""])[-1]
    if cur_id.isdigit() and cur_id not in seen:
        title_el = soup.find("title")
        cur_title = title_el.get_text(strip=True) if title_el else f"Lesson {cur_id}"
        prev = soup.select_one("a.prev-lesson-button")
        prev_title = None
        if prev:
            m = re.match(r"Previous\s*-\s*(.+)$", prev.get("aria-label") or "")
            prev_title = (m.group(1).strip() if m else None)

        entry = {
            "id": cur_id,
            "title": cur_title,
            "kind": "video" if "assetJWPlayerUrl" in html else "modular",
            "complete": None,
            "url": f"{base}/{slug}/{cur_id}",
            "current": True,
        }
        placed = False
        if prev_title:
            for sec in sections:
                for i, les in enumerate(sec["lessons"]):
                    if les["title"].strip().lower() == prev_title.lower():
                        sec["lessons"].insert(i + 1, entry)
                        placed = True
                        break
                if placed:
                    break
        if not placed and sections:
            # No Previous button => first lesson of the first non-empty section.
            sections[0]["lessons"].insert(0, entry)

    for sec in sections:
        for i, les in enumerate(sec["lessons"], 1):
            les["ordinal"] = i

    # The course name is the page's <h1>; <title> is the *lesson* name.
    h1 = soup.find("h1")
    course_title = h1.get_text(" ", strip=True) if h1 else slug.replace("-", " ").title()

    return {
        "course_slug": slug,
        "course_title": course_title,
        "course_url": course_root(url),
        "fetched_from": url,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sections": sections,
    }


def resolve_module(catalog: dict, spec: str | None, from_url: str | None = None) -> dict:
    """Resolve --module (lesson id | section title | 1-based index) to one section."""
    secs = catalog["sections"]
    if spec is None and from_url:
        tail = urlsplit(from_url).path.rstrip("/").split("/")[-1]
        if tail.isdigit():
            spec = tail
    if spec is None:
        raise SystemExit(
            "No --module given and the URL names no lesson. Sections available:\n"
            + format_sections(catalog)
        )

    spec = str(spec).strip()
    if spec.isdigit():
        for sec in secs:                                   # lesson id first
            if any(l["id"] == spec for l in sec["lessons"]):
                return sec
        idx = int(spec)                                    # then 1-based index
        if 1 <= idx <= len(secs):
            return secs[idx - 1]
    matches = [s for s in secs if s["title"].strip().lower() == spec.lower()]
    if not matches:
        matches = [s for s in secs if spec.lower() in s["title"].lower()]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise SystemExit(
            f"--module {spec!r} is ambiguous: "
            + ", ".join(repr(s["title"]) for s in matches)
        )
    raise SystemExit(f"--module {spec!r} matched nothing. Sections:\n" + format_sections(catalog))


def module_lessons(section: dict, include_quiz: bool = False) -> list[dict]:
    return [l for l in section["lessons"] if include_quiz or l["kind"] != "quiz"]


def format_sections(catalog: dict) -> str:
    out = []
    for sec in catalog["sections"]:
        kinds = {}
        for l in sec["lessons"]:
            kinds[l["kind"]] = kinds.get(l["kind"], 0) + 1
        desc = ", ".join(f"{v} {k}" for k, v in sorted(kinds.items()))
        out.append(f"  {sec['index']:2d}. {sec['title']}  ({desc})")
        for l in sec["lessons"]:
            flag = " *" if l.get("current") else "  "
            out.append(f"       {flag} {l['ordinal']:2d}. {l['id']}  [{l['kind']:7s}] {l['title']}")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch and parse a Skilljar course catalog.")
    ap.add_argument("url")
    ap.add_argument("--module", default=None)
    ap.add_argument("--out", default=None, help="Write catalog.json here.")
    ap.add_argument("--list", action="store_true", help="Print the section tree and exit.")
    ap.add_argument("--include-quiz", action="store_true")
    ap.add_argument("--cookies", default=None)
    a = ap.parse_args()

    try:
        session = load_session(a.url, a.cookies)
        check_session(session, course_root(a.url))
    except AuthError as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1

    r = get(session, a.url)
    if r.status_code != 200:
        print(f"FAIL: GET {a.url} -> {r.status_code}", file=sys.stderr)
        return 1
    catalog = parse_catalog(r.text, a.url)

    n_les = sum(len(s["lessons"]) for s in catalog["sections"])
    print(f"{catalog['course_title']}  ({catalog['course_slug']})")
    print(f"{len(catalog['sections'])} sections, {n_les} lessons")

    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"wrote {a.out}")

    if a.list or not a.module:
        print(format_sections(catalog))
        if not a.module:
            return 0

    sec = resolve_module(catalog, a.module, a.url)
    lessons = module_lessons(sec, a.include_quiz)
    print(f"\n--module {a.module!r} -> section {sec['index']}: {sec['title']}")
    print(f"  {len(lessons)} lessons (quiz {'kept' if a.include_quiz else 'skipped'}):")
    for l in lessons:
        print(f"    {l['ordinal']:2d}. {l['id']}  [{l['kind']}]  {l['title']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
