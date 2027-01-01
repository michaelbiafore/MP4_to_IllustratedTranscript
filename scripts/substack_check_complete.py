#!/usr/bin/env python3
"""Check whether a fetched Substack article is the whole post, or stops at a paywall.

Opens the live page in a cookied browser (the same session `fetch_substack.py` uses),
reads the rendered article body, and compares it with the local `*_RAW_SUBSTACK.md`.
Reports the post's audience setting, whether a paywall element is present, both body
lengths, and the tail of each so a truncation is visible at a glance.

Usage:
    python scripts/substack_check_complete.py <url> --raw Input/<slug>_RAW_SUBSTACK.md
                                              [--cookies Cookies/<host>_cookies.json]
                                              [--dump <out.txt>]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.async_api import async_playwright

# Windows consoles default to cp1252 and this prints article headings verbatim.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)"
      " Chrome/124.0 Safari/537.36")


def to_playwright(raw: list[dict]) -> list[dict]:
    out = []
    for c in raw:
        pc = {"name": c["name"], "value": c["value"],
              "domain": c.get("domain", ".substack.com"), "path": c.get("path", "/")}
        ss = str(c.get("sameSite", "lax")).lower()
        pc["sameSite"] = {"no_restriction": "None", "unspecified": "Lax",
                          "lax": "Lax", "strict": "Strict", "none": "None"}.get(ss, "Lax")
        if c.get("secure"):
            pc["secure"] = True
        if c.get("httpOnly"):
            pc["httpOnly"] = True
        out.append(pc)
    return out


JS = r"""
() => {
  const pick = (s) => document.querySelector(s);
  const body = pick('div.available-content') || pick('div.body.markup') || pick('article');
  const paywall = pick('.paywall') || pick('[data-component-name="Paywall"]')
                || pick('.subscribe-widget-wrap') || pick('.paywall-cta');
  const words = body ? body.innerText.trim() : '';
  return {
    text: words,
    chars: words.length,
    paywall: !!paywall,
    paywallText: paywall ? paywall.innerText.trim().slice(0, 200) : '',
    headings: [...document.querySelectorAll('div.available-content h1, div.available-content h2,'
             + ' div.available-content h3')].map(h => h.innerText.trim()).slice(0, 60),
    loggedIn: !!document.querySelector('[data-testid="user-menu"], .user-indicator, img.user-head'),
  };
}
"""


async def main_async(url: str, raw: Path | None, cookies: Path | None,
                     dump: Path | None) -> int:
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        ctx = await browser.new_context(viewport={"width": 1400, "height": 1000},
                                        user_agent=UA)
        if cookies and cookies.exists():
            await ctx.add_cookies(to_playwright(json.loads(cookies.read_text(encoding="utf-8"))))
        page = await ctx.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=90_000)
        await page.wait_for_timeout(2500)
        for _ in range(10):
            await page.mouse.wheel(0, 2500)
            await page.wait_for_timeout(350)
        got = await page.evaluate(JS)
        html = await page.content()
        await browser.close()

    aud = re.search(r'"audience":"([a-z_]+)"', html)
    print(f"url        : {url}")
    print(f"cookies    : {cookies if cookies else '(none)'}")
    print(f"audience   : {aud.group(1) if aud else '?'}")
    print(f"signed in  : {got['loggedIn']}")
    print(f"paywall el : {got['paywall']}  {got['paywallText'][:120]!r}")
    print(f"live body  : {got['chars']} chars")
    if got["headings"]:
        print("headings   : " + " | ".join(got["headings"][:14]))

    if raw and raw.exists():
        local = raw.read_text(encoding="utf-8")
        print(f"local md   : {len(local)} chars  ({raw.name})")
        print(f"live tail  : …{got['text'][-220:]!r}")
        print(f"local tail : …{local.rstrip()[-220:]!r}")

    if dump:
        dump.write_text(got["text"], encoding="utf-8")
        print(f"wrote {dump}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--raw", type=Path)
    ap.add_argument("--cookies", type=Path)
    ap.add_argument("--dump", type=Path)
    a = ap.parse_args()
    if a.cookies is None:
        host = urlparse(a.url).netloc
        cand = Path("Cookies") / f"{host}_cookies.json"
        a.cookies = cand if cand.exists() else None
    return asyncio.run(main_async(a.url, a.raw, a.cookies, a.dump))


if __name__ == "__main__":
    sys.exit(main())
