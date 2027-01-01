#!/usr/bin/env python3
"""
Test that reference URLs are live before a document ships them.

A document that cites a paper, a tool or a benchmark should link to it, and a link
that 404s is worse than no link at all. This checks a batch of URLs and caches the
verdicts so a rebuild does not re-hit the network.

The escalation ladder matters. A bare `requests` GET is refused by a lot of sites
that are perfectly alive -- arxiv.org, LinkedIn and several vendor docs sites all
answer 403 to an unadorned client. Calling those dead would strip correct links out of
the document, so each URL is retried with a real browser User-Agent and then, if
Playwright is installed, rendered in headless Chromium before it is reported broken.

    requests + library UA  ->  requests + Chrome UA  ->  requests + Safari UA
                           ->  headless Chromium (Playwright)

Verdicts:
    live      2xx, or a redirect chain ending in 2xx
    login     reachable but gated (401/402/403/429 that even a browser cannot pass)
    dead      404/410, DNS failure, connection refused, timeout on every attempt
    error     something else; the status is recorded verbatim

Usage:
    python scripts/check_links.py URL [URL ...] [--cache PATH] [--json OUT]
    python scripts/check_links.py --from-file links.txt --cache Input/.../links_cache.json
    python scripts/check_links.py --from-md doc.md          # every http(s) link in a doc
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

CHROME_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
SAFARI_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/17.4 Safari/605.1.15")
LIB_UA = "python-requests/link-check"

ACCEPT = ("text/html,application/xhtml+xml,application/xml;q=0.9,"
          "image/avif,image/webp,*/*;q=0.8")
# 999 is LinkedIn's anti-bot status. The page is there and a signed-in human sees it;
# no User-Agent or headless browser gets past it, so it belongs with the gated set
# rather than being reported as a broken link.
GATED = {401, 402, 403, 429, 999}
DEAD = {404, 410}
MD_LINK_RE = re.compile(r"\((https?://[^)\s]+)\)|<(https?://[^>\s]+)>")


def _session() -> requests.Session:
    s = requests.Session()
    s.mount("https://", HTTPAdapter(max_retries=1))
    s.mount("http://", HTTPAdapter(max_retries=1))
    return s


def _attempt(sess: requests.Session, url: str, ua: str) -> tuple[int | None, str, str]:
    """One GET. Returns (status, final_url, note). status None == transport failure."""
    headers = {"User-Agent": ua, "Accept": ACCEPT,
               "Accept-Language": "en-US,en;q=0.9"}
    try:
        # stream=True so a large PDF or video is not pulled into memory just to learn
        # that it exists; the body is closed as soon as the status line is known.
        r = sess.get(url, headers=headers, timeout=25, allow_redirects=True,
                     stream=True)
        status, final = r.status_code, r.url
        r.close()
        return status, final, ""
    except requests.exceptions.SSLError as e:
        return None, url, f"ssl: {str(e)[:80]}"
    except requests.exceptions.ConnectionError as e:
        return None, url, f"connection: {str(e)[:80]}"
    except requests.exceptions.Timeout:
        return None, url, "timeout"
    except requests.exceptions.RequestException as e:
        return None, url, f"request: {str(e)[:80]}"


def _playwright(url: str) -> tuple[int | None, str, str]:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None, url, "playwright not installed"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(user_agent=CHROME_UA)
            resp = pg.goto(url, timeout=30000, wait_until="domcontentloaded")
            status = resp.status if resp else None
            final = pg.url
            b.close()
            return status, final, "via playwright"
    except Exception as e:                                          # noqa: BLE001
        return None, url, f"playwright: {str(e)[:80]}"


def classify(status: int | None, note: str) -> str:
    if status is None:
        return "dead" if ("connection" in note or "timeout" in note) else "error"
    if 200 <= status < 300:
        return "live"
    if status in DEAD:
        return "dead"
    if status in GATED:
        return "login"
    return "error"


def check(url: str, use_playwright: bool = True) -> dict:
    """Walk the ladder until something says live, then stop."""
    if url.startswith("mailto:"):
        return {"url": url, "verdict": "mailto", "status": None,
                "final_url": url, "note": "not fetched", "tried": []}
    sess = _session()
    tried: list = []
    status, final, note = None, url, "not attempted"
    for ua in (LIB_UA, CHROME_UA, SAFARI_UA):
        status, final, note = _attempt(sess, url, ua)
        tried.append(status if status is not None else note)
        verdict = classify(status, note)
        if verdict == "live":
            return {"url": url, "verdict": "live", "status": status,
                    "final_url": final, "note": note, "tried": tried}
        if status in DEAD:
            # A 404 is the same from every client; no point changing hats.
            return {"url": url, "verdict": "dead", "status": status,
                    "final_url": final, "note": note, "tried": tried}
        time.sleep(0.3)
    if use_playwright:
        p_status, p_final, p_note = _playwright(url)
        tried.append(p_status if p_status is not None else p_note)
        if classify(p_status, p_note) == "live":
            return {"url": url, "verdict": "live", "status": p_status,
                    "final_url": p_final, "note": p_note, "tried": tried}
    return {"url": url, "verdict": classify(status, note), "status": status,
            "final_url": final, "note": note, "tried": tried}


def check_all(urls: list[str], cache_path: Path | None = None,
              refresh: bool = False, workers: int = 6,
              use_playwright: bool = True) -> dict[str, dict]:
    cache: dict[str, dict] = {}
    if cache_path and cache_path.exists() and not refresh:
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    todo = [u for u in dict.fromkeys(urls) if u not in cache]
    if todo:
        # Playwright drives a real browser and must not be run from six threads at
        # once, so the requests ladder runs in parallel and only the few URLs it
        # cannot settle are handed to the browser, one at a time.
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for res in ex.map(lambda u: check(u, use_playwright=False), todo):
                cache[res["url"]] = res
        if use_playwright:
            for u in todo:
                if cache[u]["verdict"] not in ("live", "dead", "mailto"):
                    cache[u] = check(u, use_playwright=True)
    if cache_path:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, indent=1, ensure_ascii=False),
                              encoding="utf-8")
    return {u: cache[u] for u in dict.fromkeys(urls) if u in cache}


MARKS = {"live": "OK  ", "dead": "DEAD", "login": "GATE",
         "error": "ERR ", "mailto": "MAIL"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--from-file", help="one URL per line")
    ap.add_argument("--from-md", help="extract every http(s) link from a markdown file")
    ap.add_argument("--cache")
    ap.add_argument("--json", dest="out_json")
    ap.add_argument("--refresh", action="store_true", help="ignore cached verdicts")
    ap.add_argument("--no-playwright", action="store_true")
    a = ap.parse_args()

    urls = list(a.urls)
    if a.from_file:
        urls += [l.strip() for l in Path(a.from_file).read_text(encoding="utf-8")
                 .splitlines() if l.strip() and not l.lstrip().startswith("#")]
    if a.from_md:
        text = Path(a.from_md).read_text(encoding="utf-8")
        urls += [m.group(1) or m.group(2) for m in MD_LINK_RE.finditer(text)]
    if not urls:
        ap.error("no URLs given")

    res = check_all(urls, Path(a.cache) if a.cache else None, a.refresh,
                    use_playwright=not a.no_playwright)
    order = {"dead": 0, "error": 1, "login": 2, "mailto": 3, "live": 4}
    for u in sorted(res, key=lambda u: (order.get(res[u]["verdict"], 9), u)):
        r = res[u]
        extra = f"  -> {r['final_url']}" if r.get("final_url") not in (None, u) else ""
        print(f"{MARKS[r['verdict']]} {str(r['status'] or r['note'])[:30]:>30}  "
              f"{u}{extra}")
    counts: dict[str, int] = {}
    for r in res.values():
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    print("  ".join(f"{k}: {v}" for k, v in sorted(counts.items())))
    if a.out_json:
        Path(a.out_json).write_text(json.dumps(res, indent=1, ensure_ascii=False),
                                    encoding="utf-8")
    return 1 if (counts.get("dead") or counts.get("error")) else 0


if __name__ == "__main__":
    raise SystemExit(main())
