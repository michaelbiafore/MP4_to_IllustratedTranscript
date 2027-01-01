#!/usr/bin/env python3
"""Probe a batch of Substack post URLs: metadata, body availability, media embeds.

Writes Cookies-authenticated JSON payloads to scratch/sb/<key>.json and prints a
one-line summary per post so truncation / paywalling is visible at a glance.
"""
from __future__ import annotations
import json, re, sys, time
from pathlib import Path
from urllib.parse import urlparse, unquote

import requests
from bs4 import BeautifulSoup

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

ROOT = Path(__file__).resolve().parent.parent
COOK = ROOT / "Cookies"
OUT  = ROOT / "scratch" / "sb"
OUT.mkdir(parents=True, exist_ok=True)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")


def jar_for(host: str) -> requests.cookies.RequestsCookieJar:
    jar = requests.cookies.RequestsCookieJar()
    cands = [COOK / f"{host}_cookies.json", COOK / "substack.com_cookies.json",
             COOK / "cookies_substack.json"]
    seen = set()
    for p in cands:
        if not p.exists():
            continue
        for c in json.loads(p.read_text(encoding="utf-8")):
            key = (c["name"], c.get("domain", ""))
            if key in seen:
                continue
            seen.add(key)
            try:
                jar.set(c["name"], c["value"], domain=c.get("domain", "." + host),
                        path=c.get("path", "/"))
            except Exception:
                pass
    return jar


def parse(url: str):
    u = urlparse(url)
    host = u.netloc
    m = re.search(r"/p/([^/?#]+)", u.path)
    return host, (m.group(1) if m else None)


def text_words(html: str) -> int:
    return len(BeautifulSoup(html or "", "html.parser").get_text(" ", strip=True).split())


def probe(url: str) -> dict:
    host, slug = parse(url)
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept": "application/json"})
    s.cookies = jar_for(host)
    rec = {"url": url, "host": host, "slug": slug}

    r = s.get(f"https://{host}/api/v1/posts/{slug}", timeout=60)
    rec["pub_api_status"] = r.status_code
    post = {}
    if r.ok:
        try:
            post = r.json()
        except Exception:
            post = {}
    rec["id"] = post.get("id")
    rec["title"] = post.get("title")
    rec["subtitle"] = post.get("subtitle")
    rec["audience"] = post.get("audience")
    rec["wordcount"] = post.get("wordcount")
    rec["post_date"] = post.get("post_date")
    rec["type"] = post.get("type")
    rec["canonical_url"] = post.get("canonical_url")
    rec["video_upload_id"] = (post.get("videoUpload") or {}).get("id")
    bylines = post.get("publishedBylines") or []
    rec["byline"] = ", ".join(b.get("name", "") for b in bylines) or None
    body = post.get("body_html") or ""
    rec["pub_body_words"] = text_words(body)
    rec["source"] = "pub"

    # Fall back to the reader by-id endpoint when the publication API withholds the body.
    if rec["id"] and (not body or (rec["wordcount"] or 0) > rec["pub_body_words"] * 1.15):
        s2 = requests.Session()
        s2.headers.update({"User-Agent": UA, "Accept": "application/json",
                           "Referer": "https://substack.com/inbox"})
        s2.cookies = jar_for("substack.com")
        r2 = s2.get(f"https://substack.com/api/v1/posts/by-id/{rec['id']}"
                    f"?allowMeteredUnlock=true", timeout=60)
        rec["byid_status"] = r2.status_code
        if r2.ok:
            try:
                d = r2.json()
            except Exception:
                d = {}
            p2 = d.get("post") or {}
            b2 = p2.get("body_html") or ""
            rec["byid_body_words"] = text_words(b2)
            rec["membership"] = (d.get("subscription") or {}).get("membership_state")
            if rec["byid_body_words"] > rec["pub_body_words"]:
                post, body, rec["source"] = p2, b2, "byid"
                rec["byline"] = rec["byline"] or (d.get("publication") or {}).get("author_name")
                rec["video_upload_id"] = rec["video_upload_id"] or (p2.get("videoUpload") or {}).get("id")

    rec["body_words"] = text_words(body)
    rec["truncated"] = bool(rec["wordcount"] and rec["body_words"] < rec["wordcount"] * 0.9)

    soup = BeautifulSoup(body, "html.parser")
    rec["n_images"] = len(soup.find_all("img"))
    iframes = [i.get("src") or "" for i in soup.find_all("iframe")]
    rec["iframes"] = [i for i in iframes if i]
    yt = set()
    for a in soup.find_all(["a", "iframe"]):
        h = a.get("href") or a.get("src") or ""
        h = unquote(h)
        m = re.search(r"(?:youtube\.com/(?:watch\?v=|embed/)|youtu\.be/)([\w-]{11})", h)
        if m:
            yt.add(m.group(1))
    # Substack wraps YouTube in a youtube2 embed div carrying the id in an attribute.
    for d in soup.find_all(attrs={"data-attrs": True}):
        try:
            da = json.loads(d["data-attrs"])
        except Exception:
            continue
        for k in ("videoId", "video_id"):
            if isinstance(da.get(k), str) and len(da[k]) == 11:
                yt.add(da[k])
        if isinstance(da.get("url"), str):
            m = re.search(r"(?:youtube\.com/(?:watch\?v=|embed/)|youtu\.be/)([\w-]{11})", da["url"])
            if m:
                yt.add(m.group(1))
    rec["youtube"] = sorted(yt)
    rec["native_video"] = sorted({v.get("src") for v in soup.find_all(["video", "source"]) if v.get("src")})

    key = f"{host.replace('.', '_')}__{slug}"
    (OUT / f"{key}.json").write_text(json.dumps({"meta": rec, "body_html": body},
                                                ensure_ascii=False, indent=1), encoding="utf-8")
    rec["key"] = key
    return rec


def main():
    urls = [u.strip() for u in Path(sys.argv[1]).read_text(encoding="utf-8").split() if u.strip()]
    seen, uniq = set(), []
    for u in urls:
        c = u.split("?")[0]
        if c not in seen:
            seen.add(c); uniq.append(u)
    rows = []
    for i, u in enumerate(uniq, 1):
        try:
            rec = probe(u)
        except Exception as e:
            print(f"[{i:2}] FAIL {u}\n     {type(e).__name__}: {e}", flush=True)
            continue
        rows.append(rec)
        print(f"[{i:2}] {rec['host']:<42} {str(rec['audience']):<10} "
              f"wc={str(rec['wordcount']):<6} got={rec['body_words']:<6} "
              f"src={rec['source']:<5} {'TRUNC' if rec['truncated'] else '':<5} "
              f"img={rec['n_images']:<3} yt={len(rec['youtube'])} vid={1 if rec['video_upload_id'] else 0}"
              f"\n     {rec['title']}", flush=True)
        time.sleep(0.4)
    (OUT / "_index.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{len(rows)} posts -> scratch/sb/")


if __name__ == "__main__":
    main()
