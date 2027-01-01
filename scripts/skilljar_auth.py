#!/usr/bin/env python3
"""
Skilljar authentication helpers for the /skilljar-course pipeline.

Cookies are the only credential needed for the HTML side of the pipeline; the video
and attachment CDNs are reached with their own signatures and need no cookies at all.

The cookie file accepts either:
  - EditThisCookie / Cookie-Editor JSON array export
  - Playwright `storage_state` shape: {"cookies": [...], "origins": []}

Search order (first hit wins):
  1. --cookies / cookie_path argument
  2. Cookies/cookies_skilljar.json
  3. Cookies/<host>_cookies.json          (what Cookie-Editor writes by default)
  4. Cookies/*skilljar*.json

Usage:
    python scripts/skilljar_auth.py --check https://anthropic-partners.skilljar.com/claude-with-the-anthropic-api
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

import requests

COOKIE_DIR = Path("Cookies")

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

REEXPORT_HELP = """\
The Skilljar session cookies are missing or expired.

To re-export them:
  1. Open https://anthropic-partners.skilljar.com in Chrome or Edge and sign in.
  2. With the Cookie-Editor extension, Export -> Export as JSON.
  3. Save the result to Cookies/cookies_skilljar.json
     (or keep the default Cookies/<host>_cookies.json name -- both are found).

Only two cookies matter: sj_sessionid and sj_csrftoken.
"""


class AuthError(RuntimeError):
    """Raised when no usable cookie file exists or the session is dead."""


# ---------------------------------------------------------------------------
# Cookie file discovery + format normalization
# ---------------------------------------------------------------------------

def host_of(url: str) -> str:
    return urlsplit(url).netloc


def find_cookie_file(url: str, explicit: str | Path | None = None) -> Path:
    if explicit:
        p = Path(explicit)
        if not p.exists():
            raise AuthError(f"Cookie file not found: {p}\n\n{REEXPORT_HELP}")
        return p

    candidates = [
        COOKIE_DIR / "cookies_skilljar.json",
        COOKIE_DIR / f"{host_of(url)}_cookies.json",
    ]
    candidates += sorted(COOKIE_DIR.glob("*skilljar*.json"))
    for c in candidates:
        if c.exists():
            return c
    raise AuthError(
        "No Skilljar cookie file found. Looked for:\n  "
        + "\n  ".join(str(c) for c in candidates)
        + f"\n\n{REEXPORT_HELP}"
    )


def read_cookie_file(path: Path) -> list[dict]:
    """Return a list of cookie dicts, regardless of source format."""
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)

    if isinstance(data, dict) and "cookies" in data:          # Playwright storage_state
        return list(data["cookies"])
    if isinstance(data, list):                                 # Cookie-Editor array
        return data
    raise AuthError(
        f"Unrecognized cookie file format in {path}. Expected a JSON array "
        "(Cookie-Editor) or {cookies: [...]} (Playwright storage_state)."
    )


def _host_cookies(cookies: list[dict], host: str) -> list[dict]:
    """Keep only cookies for this host, so unrelated credentials never leak out."""
    base = host.split(":")[0]
    keep = []
    for c in cookies:
        dom = (c.get("domain") or "").lstrip(".")
        if dom and (dom == base or base.endswith("." + dom)):
            keep.append(c)
    return keep


# ---------------------------------------------------------------------------
# Session
# ---------------------------------------------------------------------------

def load_session(url: str, cookie_path: str | Path | None = None) -> requests.Session:
    path = find_cookie_file(url, cookie_path)
    cookies = _host_cookies(read_cookie_file(path), host_of(url))
    if not cookies:
        raise AuthError(
            f"{path} contains no cookies for {host_of(url)}.\n\n{REEXPORT_HELP}"
        )

    s = requests.Session()
    s.headers["User-Agent"] = UA
    s.headers["Accept-Language"] = "en-US,en;q=0.9"
    for c in cookies:
        s.cookies.set(
            c["name"],
            c["value"],
            domain=(c.get("domain") or host_of(url)).lstrip("."),
            path=c.get("path", "/"),
        )
    s.cookie_source = str(path)          # type: ignore[attr-defined]
    return s


def check_session(session: requests.Session, url: str) -> None:
    """Raise AuthError if the session is not signed in. Cheap: one or two GETs.

    A signed-in course root legitimately 302s to the learner's resume point
    (`/<course>` -> `/<course>/<lessonId>` -> `/<course>/<lessonId>/scorm/<itemId>`
    on a SCORM course), so a redirect is a failure only when it heads for the
    login or account pages. Anything else is followed once and judged on the
    page that actually arrives.
    """
    r = session.get(url, timeout=45, allow_redirects=False)
    if r.status_code in (301, 302, 303, 307, 308):
        loc = r.headers.get("Location", "")
        if "/auth/login" in loc or "/accounts/" in loc:
            raise AuthError(f"Session is not signed in (redirect to {loc}).\n\n{REEXPORT_HELP}")
        r = session.get(url, timeout=45)          # follow the resume redirect
        if r.status_code != 200:
            raise AuthError(
                f"GET {url} redirected to {r.url}, which returned "
                f"{r.status_code}.\n\n{REEXPORT_HELP}"
            )
    if r.status_code != 200:
        raise AuthError(f"GET {url} returned {r.status_code}.\n\n{REEXPORT_HELP}")
    if "clp__signin-link" in r.text and "left-nav-return" not in r.text:
        raise AuthError(f"Session is not signed in (sign-in link served).\n\n{REEXPORT_HELP}")


def get(session: requests.Session, url: str, *, tries: int = 3) -> requests.Response:
    """GET with one-shot backoff on 5xx/429. Politeness/jitter is the caller's job."""
    import random
    import time

    last = None
    for attempt in range(tries):
        r = session.get(url, timeout=60)
        if r.status_code < 500 and r.status_code != 429:
            return r
        last = r
        time.sleep((2 ** attempt) + random.random())
    return last                                               # type: ignore[return-value]


def main() -> int:
    ap = argparse.ArgumentParser(description="Check Skilljar cookie auth.")
    ap.add_argument("--check", metavar="URL", required=True)
    ap.add_argument("--cookies", default=None)
    a = ap.parse_args()
    try:
        s = load_session(a.check, a.cookies)
        check_session(s, a.check)
    except AuthError as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1
    print(f"OK: signed in to {host_of(a.check)}")
    print(f"    cookie file: {s.cookie_source}")            # type: ignore[attr-defined]
    print(f"    cookies: {', '.join(sorted(c.name for c in s.cookies))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
