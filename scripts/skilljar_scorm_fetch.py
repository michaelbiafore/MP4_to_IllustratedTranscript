#!/usr/bin/env python3
"""
Fetch a Skilljar **SCORM** lesson: the self-contained HTML module behind it.

Some Skilljar courses are not the video-lesson shape `/skilljar-course` assumes.
`claude-platform-solution-design` is one lesson whose body is an iframe onto a SCORM
package, and the package entry is a single large self-contained HTML file -- no video,
no captions, no attachments.

Reaching it takes three hops, and skipping the middle one fails with a CloudFront
`403 MissingKey` that looks like an auth problem but is not:

  1. GET /<course>/<lessonId>/scorm/<itemId>
         -> inline JS gives   scormFrameUrl = /view/wp/scorm/<pcId>/<itemId>
  2. GET that frame URL
         -> inline JS gives   frameSrc = /content/wp/<org>/<pkg>/<Entry>.html
         -> AND the response sets the CloudFront-Key-Pair-Id / -Policy / -Signature
            cookies that authorize /content/wp/<org>/<pkg>/*
  3. GET the content URL on the same session   -> 200, the module HTML

A 403 under the package also means "no such file", so 403 is not proof of an expired
signature: `imsmanifest.xml` beside the entry names every file the package really has.

Usage:
    python scripts/skilljar_scorm_fetch.py <lesson-url> [--out DIR] [--cookies PATH]
    python scripts/skilljar_scorm_fetch.py <lesson-url> --list     # probe only, write nothing

Default DIR is Input/skilljar/<course-slug>/<module-slug>/, holding:
    module.html        the SCORM entry document (the whole module)
    imsmanifest.xml    when the package exposes one
    lesson.html        the Skilljar lesson page, for the record
    scorm.json         ids, URLs, titles, sizes -- what the next stage reads
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skilljar_auth import AuthError, check_session, load_session  # noqa: E402


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return re.sub(r"-{2,}", "-", s) or "untitled"


def origin_of(url: str) -> str:
    sp = urlsplit(url)
    return f"{sp.scheme}://{sp.netloc}"


def course_slug_of(url: str) -> str:
    parts = [p for p in urlsplit(url).path.split("/") if p]
    # /path/<pathSlug>/<courseSlug>/... is the path-scoped spelling of a lesson URL
    if parts and parts[0] == "path" and len(parts) >= 3:
        return parts[2]
    if not parts:
        raise ValueError(f"Cannot find a course slug in {url}")
    return parts[0]


# ---------------------------------------------------------------------------
# The three hops
# ---------------------------------------------------------------------------

def scorm_props(html: str) -> dict:
    """The obfuscated ids the lesson page hands to ScormLessonApi."""
    return {
        m.group(1): m.group(2)
        for m in re.finditer(r"'(obfuscated_\w+)':\s*'(\w+)'", html)
    }


def frame_url_of(html: str) -> str:
    m = re.search(r"""scormFrameUrl:\s*["']([^"']+)["']""", html)
    if not m:
        raise RuntimeError(
            "No scormFrameUrl in the lesson page. Either this is not a SCORM lesson "
            "(try scripts/skilljar_fetch_lesson.py) or Skilljar changed the player."
        )
    return m.group(1)


def content_url_of(html: str) -> str:
    m = re.search(r"""frameSrc:\s*["']([^"']+)["']""", html)
    if not m:
        raise RuntimeError("No frameSrc in the SCORM frame -- cannot locate the package entry.")
    return m.group(1)


def page_title(html: str) -> str | None:
    m = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
    if not m:
        return None
    t = re.sub(r"\s+", " ", m.group(1)).strip()
    for ent, ch in (("&amp;", "&"), ("&#39;", "'"), ("&quot;", '"'), ("&nbsp;", " ")):
        t = t.replace(ent, ch)
    return t or None


def fetch(lesson_url: str, cookies: str | None = None) -> dict:
    """Walk the three hops. Returns a dict of everything found, including the bodies."""
    session = load_session(lesson_url, cookies)
    check_session(session, lesson_url)
    origin = origin_of(lesson_url)

    r1 = session.get(lesson_url, timeout=60)
    r1.raise_for_status()
    lesson_html = r1.text
    props = scorm_props(lesson_html)

    frame_url = urljoin(origin, frame_url_of(lesson_html))
    r2 = session.get(frame_url, timeout=60)           # sets the CloudFront cookies
    r2.raise_for_status()
    signed = sorted(c.name for c in session.cookies if c.name.startswith("CloudFront-"))
    if not signed:
        raise RuntimeError(
            f"GET {frame_url} set no CloudFront-* cookies; the content fetch will 403."
        )

    content_url = urljoin(origin, content_url_of(r2.text))
    r3 = session.get(content_url, timeout=180)
    if r3.status_code != 200:
        raise RuntimeError(
            f"GET {content_url} returned {r3.status_code}. With CloudFront cookies present "
            f"({', '.join(signed)}) this usually means the package has no such file."
        )
    r3.encoding = "utf-8"
    module_html = r3.text

    manifest_url = urljoin(content_url, "imsmanifest.xml")
    rm = session.get(manifest_url, timeout=60)
    manifest = rm.text if rm.status_code == 200 else None

    return {
        "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "course_slug": course_slug_of(lesson_url),
        "lesson_url": r1.url,
        "frame_url": frame_url,
        "content_url": content_url,
        "manifest_url": manifest_url if manifest else None,
        "ids": props,
        "cloudfront_cookies": signed,
        "lesson_title": page_title(lesson_html),
        "module_title": page_title(module_html),
        "entry_filename": content_url.rsplit("/", 1)[-1],
        "module_bytes": len(module_html.encode("utf-8")),
        "cookie_source": getattr(session, "cookie_source", None),
        "_lesson_html": lesson_html,
        "_module_html": module_html,
        "_manifest": manifest,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch a Skilljar SCORM module's HTML.")
    ap.add_argument("url", help="a SCORM lesson URL (.../<lessonId>/scorm/<itemId>) or the course root")
    ap.add_argument("--out", default=None, help="output directory (default Input/skilljar/<course>/<module>)")
    ap.add_argument("--cookies", default=None)
    ap.add_argument("--list", action="store_true", help="probe and report; write nothing")
    a = ap.parse_args()

    try:
        got = fetch(a.url, a.cookies)
    except (AuthError, RuntimeError) as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1

    title = got["module_title"] or got["lesson_title"] or got["entry_filename"]
    print(f"lesson   : {got['lesson_url']}")
    print(f"frame    : {got['frame_url']}")
    print(f"content  : {got['content_url']}")
    print(f"signed by: {', '.join(got['cloudfront_cookies'])}")
    print(f"title    : {title}")
    print(f"module   : {got['module_bytes']:,} bytes"
          f"{'  (+ imsmanifest.xml)' if got['_manifest'] else ''}")

    if a.list:
        return 0

    out = Path(a.out) if a.out else (
        Path("Input/skilljar") / got["course_slug"] / slugify(Path(got["entry_filename"]).stem)
    )
    out.mkdir(parents=True, exist_ok=True)
    (out / "module.html").write_text(got["_module_html"], encoding="utf-8")
    (out / "lesson.html").write_text(got["_lesson_html"], encoding="utf-8")
    if got["_manifest"]:
        (out / "imsmanifest.xml").write_text(got["_manifest"], encoding="utf-8")
    meta = {k: v for k, v in got.items() if not k.startswith("_")}
    (out / "scorm.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    print(f"\nwrote    : {out}")
    for f in sorted(out.iterdir()):
        print(f"  {f.stat().st_size:>10,}  {f.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
