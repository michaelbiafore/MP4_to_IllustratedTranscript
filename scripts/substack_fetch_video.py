#!/usr/bin/env python3
"""Download a Substack-hosted (native) video, or any direct mp4, with session cookies.

Substack serves native video from
  https://<pub>.substack.com/api/v1/video/upload/<id>/src?...&type=mp4|hls
The mp4 variant is a plain redirect chain to a CDN object, so requests + the session
cookies are enough; no yt-dlp or HLS muxing needed. Falls back to reporting the HLS URL
if the mp4 variant is refused.

Usage:
    python scripts/substack_fetch_video.py <video_src_url> --out Input/<slug>_video.mp4
                                           [--cookies Cookies/<host>_cookies.json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)"
      " Chrome/124.0 Safari/537.36")


def session_from_cookies(path: Path | None, url: str) -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Referer": f"https://{urlparse(url).netloc}/"})
    if path and path.exists():
        for c in json.loads(path.read_text(encoding="utf-8")):
            try:
                s.cookies.set(c["name"], c["value"], domain=c.get("domain", "").lstrip("."))
            except Exception:                      # noqa: BLE001 - a bad cookie is not fatal
                pass
    return s


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--cookies", type=Path)
    a = ap.parse_args()

    s = session_from_cookies(a.cookies, a.url)
    r = s.get(a.url, stream=True, timeout=120, allow_redirects=True)
    ctype = r.headers.get("content-type", "")
    if r.status_code != 200:
        print(f"!! HTTP {r.status_code} for {a.url[:120]}")
        return 1
    if "mpegurl" in ctype or a.url.endswith(".m3u8"):
        print(f"!! got a playlist ({ctype}); use the type=mp4 variant or yt-dlp on: {r.url}")
        return 2

    a.out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with a.out.open("wb") as fh:
        for chunk in r.iter_content(1 << 20):
            fh.write(chunk)
            n += len(chunk)
    print(f"{a.out}  {n/1e6:.1f} MB  ({ctype})  final-url host "
          f"{urlparse(r.url).netloc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
