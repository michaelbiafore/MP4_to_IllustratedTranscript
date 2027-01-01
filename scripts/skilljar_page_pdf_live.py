#!/usr/bin/env python3
"""Print each live Skilljar lesson page of a module to PDF, walking the "Next" chain.

This complements ``skilljar_export_pdfs.py``, which rebuilds a clean PDF from the
extracted ``page.md``.  This one renders the page as the browser actually shows it --
nav chrome, attachment buttons, embedded blocks and all -- so nothing the Markdown
extractor dropped is lost.

The walk starts at the first lesson of the module and follows each page's "Next"
control, asserting that the chain visits exactly the lessons ``module.json`` lists and
in the same order.  A mismatch is reported, not silently accepted.

    python scripts/skilljar_page_pdf_live.py <module_dir> <out_dir> [--start-url URL]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skilljar_auth import (  # noqa: E402
    _host_cookies,
    find_cookie_file,
    host_of,
    read_cookie_file,
)

from playwright.sync_api import sync_playwright  # noqa: E402

# The footer "Next" control carries NO href -- Skilljar wires it through an inline
# handler, `onNextLessonClick('/course-slug/276719', event)`. Reading the attribute is
# the only way to see where it points without actually clicking it.
NEXT_JS = """
() => {
  const scope = document.querySelector('#lp-footer') || document;
  for (const el of scope.querySelectorAll('.next-lesson-button a, a, [onmouseup]')) {
    for (const attr of ['onmouseup', 'onkeydown', 'onclick']) {
      const v = el.getAttribute(attr);
      if (!v) continue;
      const m = v.match(/onNextLessonClick\\(\\s*['"]([^'"]+)['"]/);
      if (m) return m[1];
    }
    const href = el.getAttribute('href');
    if (href && /\\/\\d{5,}(?:[/?#]|$)/.test(href) &&
        el.closest('.next-lesson-button')) return href;
  }
  return null;
}
"""

HIDE_CSS = """
#onetrust-consent-sdk, #onetrust-banner-sdk, .ot-sdk-row,
.cookie-banner, #cookie-banner, .intercom-lightweight-app { display: none !important; }
"""


def safe_name(s: str) -> str:
    return "".join(("-" if c in '<>:"/\\|?*' else c) for c in s).strip(" .") or "untitled"


def lesson_id_of(url: str) -> str | None:
    m = re.search(r"/(\d{5,})(?:[/?#]|$)", url or "")
    return m.group(1) if m else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--start-url", default=None)
    ap.add_argument("--timeout", type=int, default=45000)
    a = ap.parse_args()

    mod = Path(a.module_dir)
    out = Path(a.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    module = json.loads((mod / "module.json").read_text(encoding="utf-8"))
    lessons = module["lessons"]
    expected = [str(L["id"]) for L in lessons]
    title_by_id = {str(L["id"]): L["title"] for L in lessons}
    start = a.start_url or lessons[0]["url"]

    host = host_of(start)
    raw = _host_cookies(read_cookie_file(find_cookie_file(start)), host)
    cookies = [
        {
            "name": c["name"],
            "value": c["value"],
            "domain": (c.get("domain") or host),
            "path": c.get("path", "/"),
            "secure": bool(c.get("secure", True)),
            "httpOnly": bool(c.get("httpOnly", False)),
            "sameSite": "Lax",
        }
        for c in raw
    ]
    if not cookies:
        raise SystemExit(f"no cookies for {host}")

    visited: list[str] = []
    made: list[Path] = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": 1280, "height": 1600})
        ctx.add_cookies(cookies)
        page = ctx.new_page()

        url = start
        for step in range(len(expected) + 2):
            lid = lesson_id_of(url)
            if lid is None or lid in visited:
                break
            if lid not in expected:
                # The chain runs on into the module quiz and the next section; the
                # module boundary is where this walk stops.
                print(f"  . chain left the module at {lid}; stopping")
                break
            page.goto(url, wait_until="domcontentloaded", timeout=a.timeout)
            try:
                page.wait_for_load_state("networkidle", timeout=12000)
            except Exception:
                pass
            page.add_style_tag(content=HIDE_CSS)
            # Scroll the whole page so lazy images decode before the print snapshot.
            page.evaluate(
                "async () => { const h = document.body.scrollHeight;"
                " for (let y = 0; y < h; y += 600) { window.scrollTo(0, y);"
                " await new Promise(r => setTimeout(r, 80)); } window.scrollTo(0, 0); }"
            )
            page.wait_for_timeout(600)

            visited.append(lid)
            n = len(visited)
            title = title_by_id.get(lid) or (page.title() or lid)
            pdf_path = out / f"{n:02d}_{safe_name(title)}.pdf"
            page.pdf(
                path=str(pdf_path),
                format="A4",
                print_background=True,
                margin={"top": "12mm", "bottom": "12mm", "left": "10mm", "right": "10mm"},
            )
            made.append(pdf_path)
            print(f"  + {pdf_path.name}  {pdf_path.stat().st_size // 1024} KB  ({url})")

            nxt = None
            path = page.evaluate(NEXT_JS)
            if path and lesson_id_of(path) not in visited:
                nxt = path if path.startswith("http") else f"https://{host_of(url)}{path}"
            if nxt is None:
                print(f"  . no further 'Next' control after {title}")
                break
            url = nxt

        browser.close()

    print(f"\n{len(made)} PDFs -> {out}")
    print(f"Next-chain visited {len(visited)} lessons: {' -> '.join(visited)}")
    if visited == expected:
        print("chain matches module.json order exactly")
    else:
        print(f"!! chain differs from module.json: expected {' -> '.join(expected)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
