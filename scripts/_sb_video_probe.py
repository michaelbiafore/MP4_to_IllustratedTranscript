#!/usr/bin/env python3
"""Dump videoUpload / transcription details for Substack `podcast`-type posts."""
from __future__ import annotations
import json, re, sys
from pathlib import Path
import requests

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

ROOT = Path(__file__).resolve().parent.parent
COOK = ROOT / "Cookies"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")


def jar_for(host):
    jar = requests.cookies.RequestsCookieJar()
    for p in (COOK / f"{host}_cookies.json", COOK / "substack.com_cookies.json"):
        if p.exists():
            for c in json.loads(p.read_text(encoding="utf-8")):
                try: jar.set(c["name"], c["value"], domain=c.get("domain", "." + host), path=c.get("path", "/"))
                except Exception: pass
    return jar


for arg in sys.argv[1:]:
    host, slug = arg.split("/p/")[0].replace("https://", ""), arg.split("/p/")[1]
    s = requests.Session(); s.headers.update({"User-Agent": UA}); s.cookies = jar_for(host)
    d = s.get(f"https://{host}/api/v1/posts/{slug}", timeout=60).json()
    vu = d.get("videoUpload") or {}
    ea = vu.get("extractedAudio") or {}
    tr = ea.get("transcription") or {}
    print("=" * 90)
    print(f"{host}/p/{slug}")
    print(f"  title    : {d.get('title')}")
    print(f"  subtitle : {d.get('subtitle')}")
    print(f"  date     : {d.get('post_date')}")
    print(f"  video    : id={vu.get('id')} {vu.get('width')}x{vu.get('height')} "
          f"dur={vu.get('duration')}s mux={vu.get('mux_playback_id')} "
          f"size={vu.get('primary_file_size')}")
    print(f"  transcription status: {tr.get('status')}")
    for k in ("cdn_url",):
        if tr.get(k): print(f"    {k}: {tr[k][:140]}")
    for c in (tr.get("signed_captions") or []):
        print(f"    captions[{c.get('language') or c.get('lang')}]: {str(c.get('url'))[:140]}")
    out = ROOT / "scratch" / "sb" / f"{host.replace('.','_')}__{slug}__video.json"
    out.write_text(json.dumps({"videoUpload": vu, "title": d.get("title"),
                               "subtitle": d.get("subtitle"), "post_date": d.get("post_date")},
                              ensure_ascii=False, indent=1), encoding="utf-8")
