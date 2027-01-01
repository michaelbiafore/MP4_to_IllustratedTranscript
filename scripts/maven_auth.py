#!/usr/bin/env python3
"""
Maven authentication.

One cookie does everything: `authorization`, a JWT in the Cookie-Editor export at
Cookies/maven.com_cookies.json. It authenticates both the Next.js pages (which carry
the whole syllabus in __NEXT_DATA__) and api.maven.com.

The one non-obvious rule lives here too. Mux playback tokens carry a
`playback_restriction_id`, so stream.mux.com rejects a request with no Referer:

    403 {"error":{"messages":["E184-1"],"type":"not_authorized"}}

"not_authorized" reads like an expired cookie and is nothing of the kind -- the token is
fine, the *referrer domain* is being checked. Every Mux request therefore goes out with
REFERER, and so does every maven.com request, for consistency.
"""
from __future__ import annotations

import base64
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

REFERER = "https://maven.com/"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

COOKIE_SEARCH = [
    Path("Cookies/maven.com_cookies.json"),
    Path("Cookies/cookies_maven.json"),
    Path("cookies_maven.json"),
]


def resolve_cookie_path(explicit: str | Path | None = None) -> Path:
    if explicit:
        p = Path(explicit)
        if not p.exists():
            raise SystemExit(f"cookie file not found: {p}")
        return p
    for p in COOKIE_SEARCH:
        if p.exists():
            return p
    raise SystemExit("no Maven cookie file found; looked for:\n  "
                     + "\n  ".join(str(p) for p in COOKIE_SEARCH))


def load_cookies(path: Path) -> dict[str, str]:
    """Cookie-Editor array export, or a Playwright storage_state."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw if isinstance(raw, list) else raw.get("cookies", [])
    jar: dict[str, str] = {}
    for c in items:
        # Later duplicates are the fresher write in these exports; keep the first
        # occurrence of `authorization` but let plain duplicates collapse harmlessly.
        jar.setdefault(c["name"], c["value"])
    if "authorization" not in jar:
        raise SystemExit(f"{path} has no `authorization` cookie — re-export it while "
                         "signed in to maven.com")
    return jar


def token_expiry(jwt: str) -> datetime | None:
    try:
        payload = jwt.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        exp = json.loads(base64.urlsafe_b64decode(payload)).get("exp")
        return datetime.fromtimestamp(float(exp), tz=timezone.utc) if exp else None
    except Exception:
        return None


def check_expiry(jar: dict[str, str]) -> None:
    """Say the cookie is stale rather than letting the caller read a bare 401."""
    exp = token_expiry(jar["authorization"])
    if exp is None:
        return
    left = exp - datetime.now(timezone.utc)
    if left.total_seconds() <= 0:
        raise SystemExit(
            f"the Maven `authorization` cookie expired {exp:%Y-%m-%d %H:%M UTC}. "
            "Sign in at maven.com and re-export Cookies/maven.com_cookies.json.")
    if left.days <= 3:
        print(f"  ! Maven cookie expires in {left.days}d "
              f"({exp:%Y-%m-%d}) — re-export soon", file=sys.stderr)


def session(cookies: str | Path | None = None) -> requests.Session:
    path = resolve_cookie_path(cookies)
    jar = load_cookies(path)
    check_expiry(jar)
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Referer": REFERER,
                      "Accept": "application/json, text/html;q=0.9"})
    for k, v in jar.items():
        s.cookies.set(k, v, domain=".maven.com")
    s.maven_cookie_path = path          # type: ignore[attr-defined]
    return s


def mux_headers() -> dict[str, str]:
    """stream.mux.com is a different origin: no cookies, but the Referer is required."""
    return {"User-Agent": UA, "Referer": REFERER, "Origin": "https://maven.com"}


if __name__ == "__main__":
    s = session(sys.argv[1] if len(sys.argv) > 1 else None)
    exp = token_expiry(s.cookies.get("authorization", ""))
    print(f"cookies: {s.maven_cookie_path}")       # type: ignore[attr-defined]
    print(f"expires: {exp:%Y-%m-%d %H:%M UTC}" if exp else "expires: unknown")
