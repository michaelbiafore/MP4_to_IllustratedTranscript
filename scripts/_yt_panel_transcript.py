"""Scrape a YouTube video's transcript from the watch page's transcript panel.

Written 2026-12-18, when every other route to the captions of `GZ5yON9Bhpk` was shut:

  * yt-dlp 2026.12.12 — "Sign in to confirm you're not a bot" on EVERY player client,
    cookieless and with the repo's exported cookies alike;
  * the `timedtext` caption URLs out of `ytInitialPlayerResponse` — HTTP 200 with a
    ZERO-BYTE body, for both the manual and the ASR track;
  * innertube `/youtubei/v1/get_transcript` — HTTP 400 `FAILED_PRECONDITION`, with and
    without an API key.

What still works is the thing a person does: open the watch page in a real browser with
the account cookies, click **Show transcript**, and read the panel. YouTube's current
panel renders `transcript-segment-view-model` elements (NOT the old
`ytd-transcript-segment-renderer` — that selector now silently returns zero) and prints
the publisher's chapter titles inline as `<h3>`, so the chapter structure comes free.

Usage:
    PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_yt_panel_transcript.py <url> <out.json>
"""

import asyncio
import json
import os
import sys

from playwright.async_api import async_playwright

COOKIE_FILE = os.path.join("Cookies", "www.youtube.com_cookies.json")

EXTRACT_JS = r"""() => {
  const panel = [...document.querySelectorAll('ytd-engagement-panel-section-list-renderer')]
      .find(p => p.getAttribute('visibility') === 'ENGAGEMENT_PANEL_VISIBILITY_EXPANDED');
  if (!panel) return {err: 'no expanded panel'};
  const out = [];
  const walk = (node) => {
    for (const el of node.children) {
      const tag = el.tagName.toLowerCase();
      if (tag === 'transcript-segment-view-model') {
        const lines = (el.innerText || '').split(/\r?\n/).map(s => s.trim()).filter(Boolean);
        // lines are [timestamp, screen-reader duration, ...caption text]
        out.push({type: 'seg', t: lines[0] || '', text: lines.slice(2).join(' ') || ''});
      } else if (tag === 'h3') {
        const t = (el.innerText || '').trim();
        if (t) out.push({type: 'chapter', title: t});
      } else {
        walk(el);
      }
    }
  };
  walk(panel);
  return {items: out};
}"""


def load_cookies(path):
    """EditThisCookie export -> Playwright cookies, deduped on (name, domain, path).

    The export carries ~355 rows but only 28 distinct cookies; the duplicates are
    repeated VISITOR_INFO1_LIVE entries and Playwright rejects the batch outright.
    """
    raw = json.load(open(path, encoding="utf-8"))
    seen, out = set(), []
    for c in raw:
        key = (c["name"], c.get("domain", ""), c.get("path", "/"))
        if key in seen:
            continue
        seen.add(key)
        pc = {"name": c["name"], "value": c["value"],
              "domain": c.get("domain", ".youtube.com"), "path": c.get("path", "/")}
        if c.get("secure"):
            pc["secure"] = True
        if c.get("sameSite") in ("Strict", "Lax", "None"):
            pc["sameSite"] = c["sameSite"]
        if "expirationDate" in c:
            pc["expires"] = c["expirationDate"]
        out.append(pc)
    return out


async def run(url, out_path):
    cookies = load_cookies(COOKIE_FILE)
    print("cookies: %d unique" % len(cookies))
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(
            viewport={"width": 1500, "height": 1100},
            user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
            locale="en-US")
        await ctx.add_cookies(cookies)
        page = await ctx.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(7000)

        meta = await page.evaluate("""() => {
          const pr = window.ytInitialPlayerResponse || {};
          const vd = pr.videoDetails || {};
          const md = (pr.microformat && pr.microformat.playerMicroformatRenderer) || {};
          return {title: vd.title, author: vd.author, lengthSeconds: vd.lengthSeconds,
                  viewCount: vd.viewCount, desc: vd.shortDescription || '',
                  publishDate: md.publishDate, status: (pr.playabilityStatus||{}).status};
        }""")
        if meta.get("status") != "OK":
            sys.exit("playabilityStatus=%s — cookies are stale, re-export them" % meta.get("status"))
        print("title : %s" % meta["title"])
        print("author: %s   length: %ss" % (meta["author"], meta["lengthSeconds"]))

        await page.evaluate("() => { const e = document.querySelector('#expand'); if (e) e.click(); }")
        await page.wait_for_timeout(1500)
        await page.evaluate("""() => {
            const b = [...document.querySelectorAll('button')].find(
                x => /show transcript/i.test((x.textContent || '') + (x.getAttribute('aria-label') || '')));
            if (b) { b.scrollIntoView(); b.click(); }
        }""")
        await page.wait_for_timeout(6000)

        # The panel lazy-renders: walk it until the segment count stops growing.
        last, stall = -1, 0
        while stall < 5:
            n = await page.evaluate("""() => {
                const p = [...document.querySelectorAll('ytd-engagement-panel-section-list-renderer')]
                    .find(x => x.getAttribute('visibility') === 'ENGAGEMENT_PANEL_VISIBILITY_EXPANDED');
                if (p) {
                    const sc = p.querySelector('#content') || p;
                    sc.scrollTop = sc.scrollHeight;
                    const segs = p.querySelectorAll('transcript-segment-view-model');
                    if (segs.length) segs[segs.length - 1].scrollIntoView();
                }
                return document.querySelectorAll('transcript-segment-view-model').length;
            }""")
            if n == last:
                stall += 1
            else:
                stall, last = 0, n
            await page.wait_for_timeout(800)
        print("segments rendered: %d" % last)

        data = await page.evaluate(EXTRACT_JS)
        if data.get("err"):
            sys.exit(data["err"])
        items = data["items"]
        segs = [i for i in items if i["type"] == "seg"]
        chaps = [i for i in items if i["type"] == "chapter"]
        if len(segs) != last:
            print("WARNING: extracted %d of %d rendered segments" % (len(segs), last))
        print("extracted: %d segments, %d chapter headings" % (len(segs), len(chaps)))

        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        json.dump({"meta": meta, "items": items}, open(out_path, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print("wrote %s" % out_path)
        await browser.close()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    asyncio.run(run(sys.argv[1], sys.argv[2]))
