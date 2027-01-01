#!/usr/bin/env python3
"""
Maven read API.

Two sources, and the first one is the surprise: **the whole course is in one page**.
Any syllabus lesson URL embeds __NEXT_DATA__ whose
props.pageProps.syllabus.sections holds pre / weekly[] / post / bonus, each with
items[].module.module_items[].lesson.content_html for EVERY lesson in the course.
So the catalogue costs one request and no crawl.

The second is api.maven.com, needed only to turn a lesson's `video_asset_id` into a
playable Mux URL:

    GET /syllabi/{syllabus_id}/video_assets/{video_asset_id}
        -> {"playback": {"playback_id", "token", "chapters": [...]}, "processing": false}

See maven_auth.REFERER for why stream.mux.com needs a Referer header.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import maven_auth                                                    # noqa: E402

API_ROOT = "https://api.maven.com"
NEXT_RE = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)

VIDEO_TAG_RE = re.compile(r"<video\b([^>]*)>", re.I)
FILE_TAG_RE = re.compile(r"<file\b([^>]*)>", re.I)
ATTR_RE = re.compile(r'([\w-]+)="([^"]*)"')


def attrs(tag_body: str) -> dict[str, str]:
    return dict(ATTR_RE.findall(tag_body))


def videos_in(html: str) -> list[dict]:
    return [attrs(m.group(1)) for m in VIDEO_TAG_RE.finditer(html or "")]


def files_in(html: str) -> list[dict]:
    return [attrs(m.group(1)) for m in FILE_TAG_RE.finditer(html or "")]


def next_data(sess, url: str) -> dict:
    r = sess.get(url, timeout=60)
    r.raise_for_status()
    m = NEXT_RE.search(r.text)
    if not m:
        raise SystemExit(f"no __NEXT_DATA__ in {url} — is the cookie still valid?")
    return json.loads(m.group(1))


def course_payload(sess, url: str) -> dict:
    """The pageProps a catalogue is built from."""
    pp = next_data(sess, url)["props"]["pageProps"]
    for key in ("syllabus", "course", "cohort", "school"):
        if key not in pp:
            raise SystemExit(f"page payload has no `{key}` — not a syllabus lesson URL?")
    return pp


def iter_groups(sections: dict):
    """(group_label, group_dict) over pre / weekly[] / post / bonus, in course order."""
    yield "pre", sections.get("pre") or {}
    for i, w in enumerate(sections.get("weekly") or [], 1):
        yield (w.get("name") or f"week{i}"), w
    yield "post", sections.get("post") or {}
    yield "bonus", sections.get("bonus") or {}


def video_asset(sess, syllabus_id: int, asset_id: str) -> dict:
    r = sess.get(f"{API_ROOT}/syllabi/{syllabus_id}/video_assets/{asset_id}", timeout=60)
    r.raise_for_status()
    return r.json()


def hls_url(playback: dict) -> str:
    return f"https://stream.mux.com/{playback['playback_id']}.m3u8?token={playback['token']}"


def master_playlist(sess, playback: dict) -> str:
    """Fetched with Mux headers, NOT the maven session cookies (different origin)."""
    r = sess.get(hls_url(playback), headers=maven_auth.mux_headers(), timeout=60)
    if r.status_code == 403:
        raise SystemExit("Mux returned 403 — the Referer header is missing or the "
                         "playback token expired (see maven_auth.REFERER)")
    r.raise_for_status()
    return r.text


def variants(master: str) -> list[dict]:
    """[{bandwidth, resolution, width, height, url}] best first."""
    out, lines = [], master.splitlines()
    for i, l in enumerate(lines):
        if not l.startswith("#EXT-X-STREAM-INF"):
            continue
        bw = int(re.search(r"BANDWIDTH=(\d+)", l).group(1))
        res = re.search(r"RESOLUTION=(\d+)x(\d+)", l)
        w, h = (int(res.group(1)), int(res.group(2))) if res else (0, 0)
        out.append({"bandwidth": bw, "width": w, "height": h,
                    "resolution": f"{w}x{h}", "url": lines[i + 1].strip()})
    return sorted(out, key=lambda v: -v["bandwidth"])


def has_subtitles(master: str) -> bool:
    return "TYPE=SUBTITLES" in master


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="probe one Maven lesson URL")
    ap.add_argument("url")
    ap.add_argument("--cookies")
    a = ap.parse_args()
    s = maven_auth.session(a.cookies)
    pp = course_payload(s, a.url)
    syl = pp["syllabus"]
    nles = nvid = ndeck = 0
    for label, g in iter_groups(syl["sections"]):
        for it in (g.get("items") or []):
            m = it.get("module") or {}
            for mi in (m.get("module_items") or []):
                h = (mi.get("lesson") or {}).get("content_html") or ""
                nles += 1
                nvid += len(videos_in(h))
                ndeck += len(files_in(h))
    print(f"{pp['course']['name']} · cohort {pp['cohort']['name']} · syllabus {syl['id']}")
    print(f"{nles} lessons · {nvid} videos · {ndeck} attached files")
