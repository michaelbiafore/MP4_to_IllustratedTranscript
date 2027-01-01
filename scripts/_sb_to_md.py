#!/usr/bin/env python3
"""Turn the probed Substack payloads in scratch/sb/*.json into raw markdown + figures.

For each `<host>__<slug>.json` written by `_sb_probe.py`:
  * strips Substack's subscription widgets, share buttons and paywall CTAs,
  * downloads every article image into `Input/<slug>_figs/`, naming each file from the
    bytes' *real* format (Substack serves JPEG under `.png` URLs and vice versa),
  * converts the remaining HTML to markdown, keeping each image inline with its caption,
  * writes `Input/<slug>_RAW_SUBSTACK.md` with a metadata header.

Usage:  _sb_to_md.py [key ...]        # default: every key in scratch/sb/_index.json
"""
from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

import requests
from bs4 import BeautifulSoup
from markdownify import MarkdownConverter
from PIL import Image

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent.parent
SB = ROOT / "scratch" / "sb"
INPUT = ROOT / "Input"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")

# Substack chrome that carries no article content.
JUNK_SELECTORS = [
    ".subscription-widget-wrap", ".subscription-widget-wrap-editor", ".subscribe-widget",
    ".button-wrapper", ".paywall", ".paywall-cta", ".poll-embed", ".share-dialog",
    ".pencraft", ".footer-wrap", ".subscribe-footer", ".digest-post-embed",
    "[data-component-name='SubscribeWidget']", "[data-component-name='Paywall']",
]
EXT = {"JPEG": ".jpg", "PNG": ".png", "GIF": ".gif", "WEBP": ".webp", "AVIF": ".avif"}


def original_url(img) -> str | None:
    """Prefer the un-resized original behind Substack's /image/fetch/ proxy."""
    for cand in (img.get("src"), img.get("data-src"), (img.get("srcset") or "").split(" ")[0]):
        if not cand:
            continue
        m = re.search(r"/image/fetch/[^/]*(?:/[^/]*)*?/(https?%3A%2F%2F\S+)$", cand)
        if m:
            return unquote(m.group(1))
        if cand.startswith("http"):
            return cand
    return None


def caption_of(img) -> str:
    """The figcaption that belongs to this image, if Substack supplied one."""
    node = img
    for _ in range(6):
        node = node.parent
        if node is None:
            break
        cap = node.find("figcaption")
        if cap:
            txt = cap.get_text(" ", strip=True)
            if txt:
                return re.sub(r"\s+", " ", txt)
    return ""


def fetch_images(soup: BeautifulSoup, slug: str, session: requests.Session) -> int:
    figs = INPUT / f"{slug}_figs"
    n = 0
    for img in soup.find_all("img"):
        url = original_url(img)
        if not url or url.startswith("data:"):
            img.decompose()
            continue
        # Substack avatars / icons are not article figures.
        if re.search(r"/(profile|pub|substack_profile|icon|emoji)/", url):
            img.decompose()
            continue
        n += 1
        figs.mkdir(parents=True, exist_ok=True)
        cap = caption_of(img)
        try:
            raw = session.get(url, timeout=120).content
            fmt = Image.open(io.BytesIO(raw)).format        # the URL extension lies
        except Exception as e:                               # noqa: BLE001
            print(f"    ! image {n} failed ({type(e).__name__}): {url[:90]}")
            img.decompose()
            n -= 1
            continue
        name = f"fig_{n:02d}{EXT.get(fmt, '.img')}"
        (figs / name).write_bytes(raw)
        marker = soup.new_tag("p")
        marker.string = f"@@FIG|{n}|{figs.name}/{name}|{cap}@@"
        target = img
        # Replace the whole captioned-image container, not just the <img>.
        for _ in range(6):
            p = target.parent
            if p is None or p.name in ("body", "[document]"):
                break
            cls = " ".join(p.get("class") or [])
            if "captioned-image-container" in cls or p.name == "figure":
                target = p
            else:
                break
        target.replace_with(marker)
    return n


class SubstackMd(MarkdownConverter):
    """Keep Substack footnote anchors readable and drop empty link shells."""

    def convert_a(self, el, text, parent_tags=None):
        href = el.get("href") or ""
        if not text.strip():
            return ""
        if "#footnote" in href:
            return text
        return super().convert_a(el, text, parent_tags=parent_tags)


def to_markdown(soup: BeautifulSoup) -> str:
    md = SubstackMd(heading_style="ATX", bullets="-", strong_em_symbol="*",
                    escape_underscores=False, escape_asterisks=False).convert_soup(soup)
    md = re.sub(r"@@FIG\|(\d+)\|([^|]+)\|(.*?)@@",
                lambda m: f"![Figure {m.group(1)}: {m.group(3) or 'TODO'}]({m.group(2)})",
                md, flags=re.S)
    md = re.sub(r"\n{3,}", "\n\n", md)
    md = re.sub(r"[ \t]+\n", "\n", md)
    return md.strip() + "\n"


def process(key: str) -> dict:
    data = json.loads((SB / f"{key}.json").read_text(encoding="utf-8"))
    meta, body = data["meta"], data["body_html"]
    slug = meta["slug"]
    soup = BeautifulSoup(body, "html.parser")
    for sel in JUNK_SELECTORS:
        for node in soup.select(sel):
            node.decompose()

    session = requests.Session()
    session.headers.update({"User-Agent": UA, "Referer": f"https://{meta['host']}/"})
    n_img = fetch_images(soup, slug, session)
    md = to_markdown(soup)

    header = [
        f"# {meta['title']}", "",
        f"**Subtitle:** {meta.get('subtitle') or '—'}  ",
        f"**Publication:** {meta['host']}  ",
        f"**Author:** {meta.get('byline') or '—'}  ",
        f"**Published:** {(meta.get('post_date') or '')[:10]}  ",
        f"**Audience:** {meta.get('audience')}  ",
        f"**Declared wordcount:** {meta.get('wordcount')} / extracted {meta['body_words']}  ",
        f"**URL:** {meta.get('canonical_url') or meta['url']}  ",
        f"**Figures downloaded:** {n_img}  ",
    ]
    if meta.get("truncated"):
        header.append("**NOTE:** paywall-truncated — only the free portion was retrievable.  ")
    out = INPUT / f"{slug}_RAW_SUBSTACK.md"
    out.write_text("\n".join(header) + "\n\n---\n\n" + md, encoding="utf-8")
    return {"key": key, "slug": slug, "images": n_img, "md": str(out),
            "md_words": len(md.split())}


def main() -> None:
    keys = sys.argv[1:] or [r["key"] for r in
                            json.loads((SB / "_index.json").read_text(encoding="utf-8"))]
    for k in keys:
        try:
            r = process(k)
            print(f"{r['slug']:<48} {r['md_words']:>6} words  {r['images']:>3} figs")
        except Exception as e:                               # noqa: BLE001
            print(f"{k:<48} FAILED {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
