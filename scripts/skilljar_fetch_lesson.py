#!/usr/bin/env python3
"""
Fetch one Skilljar lesson page: prose -> Markdown, figures -> page_figs/,
attachments -> the MODULE's shared downloads/ directory, JW media id -> lesson.json.

Page shape (verified on two courses):
  #details-pane-summary-content.content
      div.lesson-description-content      <- the prose, headings, <pre> code, <img> figures
      div > h4.sj-text-downloads + ul.no-bullet > li > a[href]   <- attachments (sibling!)

Attachment URLs are CloudFront-signed with an ~1h `Expires`, minted per page render.
They must therefore be downloaded in the same run as the page fetch; --resume re-fetches
the page to re-mint rather than replaying hrefs out of a cached page.html.

Usage:
    python scripts/skilljar_fetch_lesson.py <lesson_url> --module-dir <dir> --ordinal N
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skilljar_auth import AuthError, load_session  # noqa: E402
from skilljar_catalog import slugify  # noqa: E402

# Tried in order, first non-empty wins. Video lessons carry their prose in
# div.lesson-description-content; `lesson-modular` lessons (e.g. the GCP course's
# "Vertex AI Setup") leave that div absent and use the sjwc custom element instead.
# Deliberately NOT falling back to #lesson-main-content: on an exercise lesson with
# no prose it returns only player boilerplate ("This video is still being processed").
DESC_SELECTORS = (
    "div.lesson-description-content",
    "sjwc-lesson-content-item.course-text-content",
)
DESC_SEL = DESC_SELECTORS[0]  # kept for callers that import the single selector
DL_HEADER_SEL = "h4.sj-text-downloads"
JW_RE = re.compile(
    r'assetJWPlayerUrl\s*=\s*"(?://)?(?:content\.jwplatform\.com/players/)?'
    r'([A-Za-z0-9]{6,12})-([A-Za-z0-9]{6,12})\.js"'
)
JW_FALLBACKS = [
    re.compile(r'botr_([A-Za-z0-9]{6,12})_[A-Za-z0-9]{6,12}_div'),
    re.compile(r'cdn\.jwplayer\.com/(?:v2/media|manifests)/([A-Za-z0-9]{6,12})'),
]
ASSET_EXT_RE = re.compile(r"\.(ipynb|zip|csv|pdf|md|py|json|txt|tsv|xlsx|docx)(\?|$)", re.I)
IMG_EXT = {"image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif",
           "image/webp": ".webp", "image/svg+xml": ".svg"}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def url_filename(url: str) -> str:
    """The real filename is the URL's last path segment -- never the link text."""
    name = unquote(urlsplit(url).path.rstrip("/").split("/")[-1])
    return re.sub(r'[\\/:*?"<>|]', "_", name) or "download.bin"


def expires_of(url: str) -> int | None:
    m = re.search(r"[?&]Expires=(\d+)", url)
    return int(m.group(1)) if m else None


# ---------------------------------------------------------------------------
# page figures
# ---------------------------------------------------------------------------

def fetch_page_figures(desc, session, lesson_dir: Path, md5_index: dict, lesson_id: str) -> list[dict]:
    """Download every <img> in the description. MD5-dedupe across the whole module."""
    figs: list[dict] = []
    figs_dir = lesson_dir / "page_figs"
    for order, img in enumerate(desc.find_all("img"), 1):
        src = img.get("src") or img.get("data-src") or ""
        if not src or src.startswith("data:"):
            continue
        if "/static/" in src or "gravatar" in src or "header-logo" in src:
            continue
        try:
            r = session.get(src, timeout=90)
            r.raise_for_status()
        except Exception as e:                                    # noqa: BLE001
            print(f"    ! image failed {src[:80]}: {e}", file=sys.stderr)
            continue

        digest = hashlib.md5(r.content).hexdigest()
        alt = (img.get("alt") or "").strip()
        if digest in md5_index:
            prior = md5_index[digest]
            figs.append({**prior, "duplicate_of": prior["ref"], "dom_order": order, "alt": alt})
            img["src"] = prior["rel_path"]
            continue

        ext = IMG_EXT.get(r.headers.get("Content-Type", "").split(";")[0].strip())
        if not ext:
            ext = Path(urlsplit(src).path).suffix.lower() or ".png"
        figs_dir.mkdir(parents=True, exist_ok=True)
        ref = f"pf_{lesson_id}_{len(list(figs_dir.glob('pf_*'))) + 1:02d}"
        out = figs_dir / f"{ref}{ext}"
        out.write_bytes(r.content)

        try:
            from PIL import Image
            with Image.open(out) as im:
                w, h = im.size
        except Exception:                                          # noqa: BLE001
            w = h = None

        rec = {
            "ref": ref,
            "file": out.name,
            "rel_path": f"page_figs/{out.name}",
            "src": src,
            "md5": digest,
            "bytes": len(r.content),
            "width": w,
            "height": h,
            "alt": alt,
            "dom_order": order,
            "lesson_id": lesson_id,
        }
        md5_index[digest] = rec
        figs.append(rec)
        img["src"] = rec["rel_path"]
    return figs


# ---------------------------------------------------------------------------
# prose -> markdown
# ---------------------------------------------------------------------------

def description_to_markdown(desc) -> str:
    """Markdownify the lesson description, fencing <pre> blocks by hand.

    Lesson code often contains literal ``` (e.g. a prompt that asks for ```json),
    which markdownify's 3-backtick fence would terminate early. Each <pre> is
    therefore lifted out, fenced with a run longer than anything inside it, and
    substituted back after conversion.
    """
    blocks: list[str] = []
    for pre in desc.find_all("pre"):
        code = pre.get_text()
        code = code.replace("\r\n", "\n").strip("\n")
        longest = max((len(m) for m in re.findall(r"`+", code)), default=0)
        fence = "`" * max(3, longest + 1)
        blocks.append(f"{fence}\n{code}\n{fence}")
        token = f"@@SJPRE{len(blocks) - 1}@@"
        pre.replace_with(BeautifulSoup(f"<p>{token}</p>", "lxml").p)

    md = markdownify(str(desc), heading_style="ATX", strip=["script", "style"])
    for i, block in enumerate(blocks):
        md = md.replace(f"@@SJPRE{i}@@", block)
    md = re.sub(r"\n{3,}", "\n\n", md).strip()
    return md + "\n"


# ---------------------------------------------------------------------------
# attachments
# ---------------------------------------------------------------------------

def find_download_links(soup) -> tuple[list[dict], list[str]]:
    """Primary selector first, then three fallbacks. Returns (links, skipped_urls)."""
    found: dict[str, dict] = {}

    def add(a, origin: str) -> None:
        href = a.get("href") or ""
        if not href or href.startswith(("#", "mailto:", "javascript:")):
            return
        text = re.sub(r"\s*\(opens in new tab\)\s*$", "", a.get_text(" ", strip=True))
        found.setdefault(href, {"url": href, "text": text, "via": origin})

    hdr = soup.select_one(DL_HEADER_SEL)
    if hdr:
        block = hdr.find_parent("div")
        for a in (block.select("ul a[href]") if block else []):
            add(a, "downloads-block")

    for a in soup.select('a[href*="cc.sj-cdn.net/"]'):
        if "/assets/" in a.get("href", ""):
            add(a, "sj-cdn-assets")

    for a in soup.select('[class*="attach"] a[href], [class*="download"] a[href], '
                         '[class*="resource"] a[href], [class*="material"] a[href]'):
        add(a, "class-heuristic")

    for a in soup.find_all("a", href=ASSET_EXT_RE):
        add(a, "extension")

    # Everything else that might be an asset and was NOT taken, for the gap log.
    skipped = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href in found or href.startswith(("#", "mailto:", "javascript:", "/")):
            continue
        if any(k in href for k in ("/static/", "/accounts/", "/auth/", "gravatar",
                                   "skilljar.com", "jwplayer", "jwplatform",
                                   "partnerhub.claude.com", "everpath-course-content")):
            continue
        skipped.append(href)
    return list(found.values()), skipped


def download_attachments(links: list[dict], dl_dir: Path, lesson: dict) -> list[dict]:
    """Download into the module-level downloads/ dir. Signatures are the credential."""
    if not links:
        return []
    dl_dir.mkdir(parents=True, exist_ok=True)
    index_path = dl_dir / "index.json"
    index = load_json(index_path, [])
    by_sha = {e["sha256"]: e for e in index}
    taken = {e["file"] for e in index}
    out: list[dict] = []

    now = int(time.time())
    for link in links:
        exp = expires_of(link["url"])
        if exp is not None and exp <= now:
            print(f"    ! signature already expired for {link['text']!r} -- re-fetch the lesson "
                  f"page to re-mint it", file=sys.stderr)
            continue
        name = url_filename(link["url"])
        try:
            r = requests.get(link["url"], timeout=180,
                             headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            r.raise_for_status()
        except Exception as e:                                    # noqa: BLE001
            print(f"    ! download failed {name}: {e}", file=sys.stderr)
            continue

        digest = sha256_of(r.content)
        if digest in by_sha:
            out.append({**by_sha[digest], "duplicate": True})
            continue

        target = name
        if target in taken:                                       # cross-lesson collision
            target = f"L{lesson['ordinal']:02d}_{name}"
        (dl_dir / target).write_bytes(r.content)
        taken.add(target)

        rec = {
            "file": target,
            "original_name": name,
            "lesson_id": lesson["id"],
            "lesson_title": lesson["title"],
            "ordinal": lesson["ordinal"],
            "bytes": len(r.content),
            "sha256": digest,
            "source_url_path": urlsplit(link["url"]).path,        # path only -- never the signature
            "via": link["via"],
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        index.append(rec)
        by_sha[digest] = rec
        out.append(rec)
        print(f"    + download {target} ({len(r.content):,} bytes)")

    save_json(index_path, index)
    return out


# ---------------------------------------------------------------------------
# chatData
# ---------------------------------------------------------------------------

def extract_chatdata(html: str) -> list[dict]:
    """window.__chatData holds <note>/<transcript> blocks for the whole academy."""
    m = re.search(r'window\.__chatData\s*=\s*\{', html)
    if not m:
        return []
    start = html.find("'", m.end())
    if start < 0:
        return []
    # Walk to the closing quote of this JS single-quoted string, honouring escapes.
    i, n = start + 1, len(html)
    buf = []
    while i < n:
        c = html[i]
        if c == "\\" and i + 1 < n:
            nxt = html[i + 1]
            buf.append({"n": "\n", "t": "\t", "r": "\r", "'": "'", '"': '"', "\\": "\\"}.get(nxt, nxt))
            i += 2
            continue
        if c == "'":
            break
        buf.append(c)
        i += 1
    blob = "".join(buf)

    recs = []
    for mm in re.finditer(r"<(note|transcript)\s+title=\"(.*?)\">(.*?)</\1>", blob, re.S):
        recs.append({"kind": mm.group(1), "title": mm.group(2).strip(),
                     "text": mm.group(3).strip()})
    return recs


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def fetch_lesson(url: str, module_dir: Path, lesson: dict, session,
                 *, resume: bool = True) -> dict:
    module_dir = Path(module_dir)
    lesson_dir = module_dir / f"L{lesson['ordinal']:02d}_{lesson['id']}_{slugify(lesson['title'])}"
    lesson_json = lesson_dir / "lesson.json"

    if resume and lesson_json.exists():
        prior = json.loads(lesson_json.read_text(encoding="utf-8"))
        if prior.get("downloads_complete", True):
            print(f"  = L{lesson['ordinal']:02d} {lesson['title']} (cached)")
            return prior

    lesson_dir.mkdir(parents=True, exist_ok=True)
    r = session.get(url, timeout=90)
    r.raise_for_status()
    html = r.text
    (lesson_dir / "page.html").write_text(html, encoding="utf-8")

    soup = BeautifulSoup(html, "lxml")
    title_el = soup.find("title")
    page_title = title_el.get_text(strip=True) if title_el else lesson["title"]

    # --- prose + figures -------------------------------------------------
    desc = None
    for _sel in DESC_SELECTORS:
        cand = soup.select_one(_sel)
        if cand is not None and cand.get_text(strip=True):
            desc = cand
            break
    md5_index_path = module_dir / "page_figs_md5.json"
    md5_index = load_json(md5_index_path, {})
    figs: list[dict] = []
    page_md = ""
    if desc is not None:
        figs = fetch_page_figures(desc, session, lesson_dir, md5_index, lesson["id"])
        save_json(md5_index_path, md5_index)
        page_md = description_to_markdown(desc)
    (lesson_dir / "page.md").write_text(
        f"# {page_title}\n\n*Lesson page {lesson['id']} — {url}*\n\n{page_md}", encoding="utf-8"
    )

    # --- attachments -> module downloads/ --------------------------------
    links, skipped = find_download_links(soup)
    downloads = download_attachments(links, module_dir / "downloads", lesson)
    if skipped:
        print(f"    ~ {len(skipped)} other link(s) not downloaded: "
              + ", ".join(s[:60] for s in skipped[:4]))

    # --- video ------------------------------------------------------------
    media_id = None
    m = JW_RE.search(html)
    if m:
        media_id = m.group(1)
    else:
        for rx in JW_FALLBACKS:
            mm = rx.search(html)
            if mm:
                media_id = mm.group(1)
                break

    rec = {
        "id": lesson["id"],
        "ordinal": lesson["ordinal"],
        "title": lesson["title"],
        "page_title": page_title,
        "kind": lesson["kind"],
        "url": url,
        "dir": lesson_dir.name,
        "jw_media_id": media_id,
        "page_md_chars": len(page_md),
        "page_figs": figs,
        "downloads": downloads,
        "skipped_links": skipped,
        "downloads_complete": len(downloads) == len(links),
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    save_json(lesson_json, rec)
    print(f"  + L{lesson['ordinal']:02d} {lesson['title']}: {len(page_md):,} md chars, "
          f"{len(figs)} figs, {len(downloads)} downloads, jw={media_id}")
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch one Skilljar lesson page.")
    ap.add_argument("url")
    ap.add_argument("--module-dir", required=True)
    ap.add_argument("--ordinal", type=int, default=1)
    ap.add_argument("--title", default=None)
    ap.add_argument("--kind", default="video")
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--cookies", default=None)
    a = ap.parse_args()

    try:
        session = load_session(a.url, a.cookies)
    except AuthError as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1

    lid = urlsplit(a.url).path.rstrip("/").split("/")[-1]
    lesson = {"id": lid, "ordinal": a.ordinal, "title": a.title or f"Lesson {lid}", "kind": a.kind}
    rec = fetch_lesson(a.url, Path(a.module_dir), lesson, session, resume=not a.no_resume)

    chat = extract_chatdata((Path(a.module_dir) / rec["dir"] / "page.html").read_text(encoding="utf-8"))
    print(f"  chatData records: {len(chat)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
