#!/usr/bin/env python3
"""Probe Substack article pages for embedded media the markdown fetcher drops.

`fetch_substack.py` keeps images only: iframes (YouTube, Vimeo), native <video>
elements and Substack's own video players never reach the `.md`. This script opens each
URL with the same cookies and reports what media is actually on the page, so a build can
decide what to download.

Usage:
    python scripts/substack_probe_media.py <url> [<url> ...] --cookies-dir Cookies
                                           [--json <out.json>]

Cookie file per URL: <Cookies>/<host>_cookies.json, falling back to cookies_substack.json.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.async_api import async_playwright

JS = r"""
() => {
  const abs = (u) => { try { return new URL(u, location.href).href; } catch { return u; } };
  const out = { iframes: [], videos: [], sources: [], links: [], posters: [] };
  document.querySelectorAll('iframe').forEach(f => {
    const s = f.getAttribute('src') || f.getAttribute('data-src') || '';
    if (s) out.iframes.push(abs(s));
  });
  document.querySelectorAll('video').forEach(v => {
    const s = v.getAttribute('src') || v.currentSrc || '';
    if (s) out.videos.push(abs(s));
    if (v.getAttribute('poster')) out.posters.push(abs(v.getAttribute('poster')));
    v.querySelectorAll('source').forEach(sr => {
      const u = sr.getAttribute('src') || '';
      if (u) out.sources.push(abs(u));
    });
  });
  document.querySelectorAll('a[href]').forEach(a => {
    const h = a.getAttribute('href') || '';
    if (/youtube\.com\/watch|youtu\.be\/|vimeo\.com\/\d|\.mp4|\.m3u8|loom\.com\//i.test(h))
      out.links.push(abs(h));
  });
  // Substack renders native video through a player div that carries the media id
  document.querySelectorAll('[data-component-name*="ideo"], .video-player, .youtube-wrap')
    .forEach(d => out.iframes.push('[player-div] ' + (d.className || d.dataset.componentName || '')));
  const uniq = (a) => [...new Set(a)];
  for (const k of Object.keys(out)) out[k] = uniq(out[k]);
  return out;
}
"""


def cookie_path(url: str, cdir: Path) -> Path | None:
    host = urlparse(url).netloc
    for cand in (cdir / f"{host}_cookies.json", cdir / "cookies_substack.json"):
        if cand.exists():
            return cand
    return None


def to_playwright(raw: list[dict]) -> list[dict]:
    out = []
    for c in raw:
        pc = {"name": c["name"], "value": c["value"],
              "domain": c.get("domain", ".substack.com"), "path": c.get("path", "/")}
        ss = c.get("sameSite", "Lax")
        pc["sameSite"] = {"no_restriction": "None", "unspecified": "Lax",
                          "lax": "Lax", "strict": "Strict"}.get(str(ss).lower(), "Lax")
        if c.get("secure"):
            pc["secure"] = True
        if c.get("httpOnly"):
            pc["httpOnly"] = True
        out.append(pc)
    return out


async def main_async(urls: list[str], cdir: Path, out_json: Path | None) -> int:
    results = {}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        for url in urls:
            ctx = await browser.new_context(
                viewport={"width": 1400, "height": 1000},
                user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                            " (KHTML, like Gecko) Chrome/124.0 Safari/537.36"))
            cp = cookie_path(url, cdir)
            if cp:
                await ctx.add_cookies(to_playwright(json.loads(cp.read_text(encoding="utf-8"))))
            page = await ctx.new_page()
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=90_000)
                await page.wait_for_timeout(2500)
                for _ in range(8):      # lazy-loaded embeds only appear once scrolled
                    await page.mouse.wheel(0, 2200)
                    await page.wait_for_timeout(500)
                found = await page.evaluate(JS)
            except Exception as e:                      # noqa: BLE001 - report, keep going
                found = {"error": [f"{type(e).__name__}: {e}"[:300]]}
            results[url] = found
            slug = url.rstrip("/").split("/")[-1].split("?")[0]
            print(f"\n### {slug}")
            for k, v in found.items():
                if v:
                    print(f"  {k}:")
                    for item in v:
                        print(f"    - {item[:160]}")
            if not any(found.values()):
                print("  (no embedded media found)")
            await ctx.close()
        await browser.close()
    if out_json:
        out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(f"\nwrote {out_json}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("urls", nargs="+")
    ap.add_argument("--cookies-dir", type=Path, default=Path("Cookies"))
    ap.add_argument("--json", type=Path, dest="out_json")
    a = ap.parse_args()
    return asyncio.run(main_async(a.urls, a.cookies_dir, a.out_json))


if __name__ == "__main__":
    sys.exit(main())
