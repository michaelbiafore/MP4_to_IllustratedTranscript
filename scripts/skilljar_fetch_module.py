#!/usr/bin/env python3
"""
Fetch one Skilljar module end to end: catalog -> lesson pages -> videos + captions
-> module transcript. Everything a /skilljar-course run needs before curation.

    python scripts/skilljar_fetch_module.py <url> [--module ID|"Title"|N] [flags]

Politeness: lessons are fetched sequentially with jitter; page HTML is cached so
--resume costs nothing. Attachment signatures expire in ~1h, so a resumed run
re-fetches any lesson page whose downloads did not complete.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skilljar_auth import AuthError, check_session, get, load_session  # noqa: E402
from skilljar_build_transcript import build as build_transcript, mmss  # noqa: E402
from skilljar_catalog import (  # noqa: E402
    course_root, format_sections, module_lessons, parse_catalog, resolve_module, slugify,
)
from skilljar_fetch_lesson import extract_chatdata, fetch_lesson, save_json  # noqa: E402
from skilljar_fetch_video import VideoError, fetch_lesson_video  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch a whole Skilljar module.")
    ap.add_argument("url")
    ap.add_argument("--module", default=None)
    ap.add_argument("--include-quiz", action="store_true")
    ap.add_argument("--quality", type=int, default=1080)
    ap.add_argument("--no-video", action="store_true", help="Pages and downloads only.")
    ap.add_argument("--timestamps", choices=["module", "lesson"], default="module")
    ap.add_argument("--root", default="Input/skilljar")
    ap.add_argument("--no-resume", action="store_true")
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
    course_dir = Path(a.root) / catalog["course_slug"]
    save_json(course_dir / "catalog.json", catalog)

    if not a.module and "/" not in a.url.rstrip("/").split(catalog["course_slug"])[-1].strip("/"):
        pass  # fall through: resolve_module handles the lesson-id-in-URL case

    try:
        section = resolve_module(catalog, a.module, a.url)
    except SystemExit as e:
        print(e, file=sys.stderr)
        return 2

    lessons = module_lessons(section, a.include_quiz)
    module_dir = course_dir / slugify(section["title"])
    module_dir.mkdir(parents=True, exist_ok=True)

    print(f"{catalog['course_title']} — section {section['index']}: {section['title']}")
    print(f"{len(lessons)} lessons -> {module_dir}")

    # chatData is academy-wide, so extract it once per course from the first page.
    chat_path = course_dir / "chatdata.json"
    if not chat_path.exists() or a.no_resume:
        chat = extract_chatdata(r.text)
        if chat:
            save_json(chat_path, chat)
            print(f"chatData: {len(chat)} note/transcript records -> {chat_path}")

    print("\n-- lesson pages --")
    records = []
    for les in lessons:
        try:
            rec = fetch_lesson(les["url"], module_dir, les, session, resume=not a.no_resume)
        except Exception as e:                                    # noqa: BLE001
            print(f"  ! L{les['ordinal']:02d} {les['title']}: {e}", file=sys.stderr)
            continue
        records.append(rec)
        time.sleep(0.5 + random.random() * 0.5)

    if not a.no_video:
        print("\n-- videos + captions --")
        for rec in records:
            if not rec.get("jw_media_id"):
                print(f"  - L{rec['ordinal']:02d} {rec['title']}: no video (kind={rec['kind']})")
                continue
            out_dir = module_dir / rec["dir"]
            try:
                meta = fetch_lesson_video(rec["jw_media_id"], out_dir, quality=a.quality,
                                          resume=not a.no_resume)
            except VideoError as e:
                print(f"  ! L{rec['ordinal']:02d} {rec['title']}: {e}", file=sys.stderr)
                continue
            tag = " [cached]" if meta.get("cached") else ""
            print(f"  + L{rec['ordinal']:02d} {rec['title']}: {meta['width']}x{meta['height']} "
                  f"{mmss(meta['duration'])} {meta['size_bytes']/1e6:.1f}MB "
                  f"{meta['srt_cues']} cues{tag}")

    print("\n-- transcript --")
    res = build_transcript(module_dir, a.timestamps)
    print(f"{res['lessons']} lessons, {mmss(res['total_duration_s'])} total, "
          f"{res['segments']:,} segments, {res['words']:,} words")

    n_figs = sum(len(r_["page_figs"]) for r_ in records)
    n_dl = len(json.loads((module_dir / "downloads" / "index.json").read_text(encoding="utf-8")))\
        if (module_dir / "downloads" / "index.json").exists() else 0
    save_json(module_dir / "module.json", {
        "course_slug": catalog["course_slug"],
        "course_title": catalog["course_title"],
        "section_index": section["index"],
        "section_title": section["title"],
        "module_slug": slugify(section["title"]),
        "lessons": [{k: v for k, v in r_.items() if k != "skipped_links"} for r_ in records],
        "page_figs_total": n_figs,
        "downloads_total": n_dl,
        "duration_s": res["total_duration_s"],
        "quality": a.quality,
        "timestamps": a.timestamps,
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    print(f"\npage figures: {n_figs} · downloads: {n_dl} · module.json written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
