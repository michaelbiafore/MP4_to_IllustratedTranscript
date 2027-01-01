#!/usr/bin/env python3
"""
Fetch one DOCUMENT (a contiguous range of course segments) into the module-directory
contract that the rest of this repo's course pipeline already understands.

The downstream half of /skilljar-course is not Skilljar-specific: it reads a directory
shape, never a URL. skilljar_build_transcript.load_lessons() is literally
`module_dir.glob("L[0-9][0-9]_*")` -> lesson.json. So emitting that shape here means
build_transcript / build_doc / emphasis / frames all run unmodified.

    <module_dir>/
        module.json
        downloads/index.json
        L01_<lecture_id>_<slug>/
            lesson.json  lesson.vtt  lesson.srt  ffprobe.json  page_figs/

Three deliberate adaptations, because Udemy's video is Widevine-encrypted and cannot be
downloaded (see plans/PLAN_Update_FetchUdemy_02.md):

  * ffprobe.json is SYNTHESIZED from asset.length. build_transcript reads only
    `duration` from it, to lay the monotonic module timestamp ladder. Integer-second
    resolution is fine for a ~5-minute marker ladder.
  * jw_media_id is always null -- the key exists only so the record shape matches.
  * `seg` and `kind` are carried through, so the slide renderer can find each lecture's
    pages and so Labs/Articles can be told apart.

Usage:
    python scripts/udemy_fetch_doc.py <catalog.json> --doc 01 [--out-root Input/udemy]
"""
from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))

import udemy_auth                                                     # noqa: E402
from udemy_api import API_ROOT, _get                                  # noqa: E402
from udemy_catalog import slugify                                     # noqa: E402
from vtt_to_text import parse_vtt, cues_to_srt                        # noqa: E402

LECTURE_FIELDS = {
    "fields[lecture]": "title,object_index,asset,supplementary_assets,description",
    "fields[asset]": ("asset_type,length,title,filename,body,captions,course_is_drmed,"
                      "external_url,download_urls,stream_urls,thumbnail_sprite,status"),
    "fields[caption]": "id,title,file_name,status,locale_id,video_label,url,source,is_translation",
}

# stream_urls labels, best first. '1' is Udemy's name for the 1080p Syndication file.
QUALITY_ORDER = ["1", "1080", "720", "480", "360"]


def mmss(s: float) -> str:
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def pick_english(caps: list[dict]) -> dict | None:
    if not caps:
        return None
    for c in caps:
        if c.get("locale_id") == "en_US":
            return c
    for c in caps:
        if (c.get("locale_id") or "").startswith("en"):
            return c
    return caps[0]


def html_to_markdown(html: str) -> str:
    """Minimal, dependency-free: these Article bodies are simple <p>/<strong>/<a> HTML."""
    from html import unescape
    s = html
    s = re.sub(r"<\s*br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<\s*/p\s*>", "\n\n", s, flags=re.I)
    s = re.sub(r"<\s*/(h[1-6])\s*>", "\n\n", s, flags=re.I)
    s = re.sub(r"<\s*h([1-6])[^>]*>", lambda m: "\n" + "#" * int(m.group(1)) + " ", s, flags=re.I)
    s = re.sub(r"<\s*(strong|b)\s*[^>]*>(.*?)<\s*/\s*\1\s*>", r"**\2**", s, flags=re.I | re.S)
    s = re.sub(r"<\s*(em|i)\s*[^>]*>(.*?)<\s*/\s*\1\s*>", r"*\2*", s, flags=re.I | re.S)
    s = re.sub(r"<\s*code\s*[^>]*>(.*?)<\s*/\s*code\s*>", r"`\1`", s, flags=re.I | re.S)
    s = re.sub(r'<\s*a[^>]*href="([^"]+)"[^>]*>(.*?)<\s*/\s*a\s*>', r"[\2](\1)", s, flags=re.I | re.S)
    s = re.sub(r"<\s*li\s*[^>]*>", "\n- ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = unescape(s)
    s = re.sub(r"[ \t]+\n", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def fetch_supplementary(sess, cid: int, lid: int, assets: list[dict], dl_dir: Path,
                        index: list[dict], links: list[dict], lec: dict,
                        ordinal: int) -> list[dict]:
    """Resources split two ways on purpose.

    Downloadable assets (File / SourceCode) go into downloads/index.json with the key
    names skilljar_build_doc.py expects, so they render in its "Course Downloads" table.
    ExternalLinks are not files -- they have no size and nothing is stored -- so they go
    to downloads/links.json and become a Resources table in the editorial pass instead.
    """
    out = []
    for sa in assets:
        aid = sa.get("id")
        try:
            det = _get(sess, f"{API_ROOT}/users/me/subscribed-courses/{cid}/lectures/{lid}"
                             f"/supplementary-assets/{aid}/",
                       params={"fields[asset]": "asset_type,title,filename,external_url,"
                                                "download_urls,body,status"})
        except Exception as e:                                        # noqa: BLE001
            print(f"      ! supplementary {aid}: {e}", file=sys.stderr)
            continue
        kind = det.get("asset_type")
        title = det.get("title") or det.get("filename") or str(aid)
        base = {"id": aid, "asset_type": kind, "title": title, "ordinal": ordinal,
                "lesson_id": lid, "lesson_title": lec["title"], "seg": lec["seg"]}

        if kind == "ExternalLink":
            rec = {**base, "external_url": det.get("external_url")}
            links.append(rec)
            out.append(rec)
            continue

        urls = det.get("download_urls") or {}
        cand = next((u["file"] for v in urls.values() for u in v if u.get("file")), None)
        if not cand:
            print(f"      ! no download url for {title!r} ({kind})", file=sys.stderr)
            continue
        dl_dir.mkdir(parents=True, exist_ok=True)
        name = f"L{ordinal:02d}_" + re.sub(r"[^\w.\-]+", "_",
                                           det.get("filename") or f"asset_{aid}")
        try:
            r = requests.get(cand, timeout=180)
            r.raise_for_status()
            (dl_dir / name).write_bytes(r.content)
        except Exception as e:                                        # noqa: BLE001
            print(f"      ! download {name}: {e}", file=sys.stderr)
            continue
        rec = {**base, "file": name, "original_name": det.get("filename"),
               "bytes": len(r.content)}
        index.append(rec)
        out.append(rec)
        print(f"      + download {name} ({len(r.content):,} bytes)")
    return out


def pick_stream(asset: dict, quality: str) -> dict | None:
    """Best progressive MP4 at or below `quality`.

    Not every course is Widevine-locked. Where `course_is_drmed` is false, Udemy still
    serves a signed progressive MP4 in `stream_urls` -- a real 1920x1080 h264 file, so
    the lesson can be framed exactly like a Skilljar one. DRM'd lectures have
    `stream_urls: null` and only an encrypted CMAF manifest; they get no video.
    """
    vids = (asset.get("stream_urls") or {}).get("Video") or []
    have = {str(v.get("label")): v for v in vids if v.get("file")}
    order = QUALITY_ORDER[QUALITY_ORDER.index(quality):] if quality in QUALITY_ORDER \
        else QUALITY_ORDER
    for label in order:
        if label in have:
            return have[label]
    return None


def probe(path: Path) -> dict:
    """Real ffprobe, so the timestamp ladder rests on the file rather than metadata."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json",
         "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {path.name}: {r.stderr.strip()[:200]}")
    info = json.loads(r.stdout)
    v = next((s for s in info["streams"] if s.get("codec_type") == "video"), {})
    return {
        "duration": float(info["format"]["duration"]),
        "size": int(info["format"]["size"]),
        "width": v.get("width"), "height": v.get("height"),
        "codec": v.get("codec_name"), "r_frame_rate": v.get("r_frame_rate"),
        "synthesized": False, "source": "ffprobe of the downloaded progressive MP4",
    }


def fetch_video(sess, asset: dict, dest: Path, quality: str,
                expect_s: float) -> dict | None:
    """Download lesson.mp4 and ffprobe it. Returns the video record, or None."""
    src = pick_stream(asset, quality)
    if not src:
        return None
    tmp = dest.with_suffix(".part")
    with sess.get(src["file"], stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(tmp, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
    tmp.replace(dest)
    info = probe(dest)
    # The API's asset.length and the real file have agreed to the second on every
    # lecture measured; a real disagreement means a truncated download, not a quirk.
    drift = abs(info["duration"] - expect_s)
    info.update({"label": str(src.get("label")), "drift_s": round(drift, 2)})
    if drift > 2.0:
        print(f"      ! {dest.name}: {info['duration']:.0f}s on disk vs "
              f"{expect_s:.0f}s declared", file=sys.stderr)
    return info


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("catalog")
    ap.add_argument("--doc", required=True, help="document number, e.g. 01")
    # The course root is WHERE THE CATALOG IS, not <out-root>/<course_slug>. Those
    # agree for a freshly fetched course and stop agreeing the moment the directory
    # is renamed -- which this course needed, its 54-character slug putting figure
    # paths one byte over Windows' 260-char MAX_PATH. Deriving the path from the slug
    # silently re-created the long directory and wrote every lecture into it, while
    # udemy_course.py went on reading the short one and reported "no lesson
    # directories found". --out-root is kept for callers that pass it explicitly.
    ap.add_argument("--out-root", default=None,
                    help="override the course root; by default the catalog's own "
                         "directory is used")
    ap.add_argument("--cookies")
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--video", nargs="?", const="1", default=None,
                    choices=QUALITY_ORDER,
                    help="also download the progressive MP4 at this quality "
                         "(default 1, i.e. 1080p) where the lecture is not DRM'd")
    a = ap.parse_args()

    cat = json.loads(Path(a.catalog).read_text(encoding="utf-8"))
    doc = next((d for d in cat["documents"] if d["n"] == a.doc), None)
    if not doc:
        print(f"No document {a.doc!r}. Have: "
              f"{', '.join(d['n'] for d in cat['documents'])}", file=sys.stderr)
        return 2

    omit = set(cat.get("omit_kinds") or [])
    by_seg = {l["seg"]: l for l in cat["lectures"]}
    members = [by_seg[s] for s in doc["segments"] if by_seg[s]["kind"] not in omit]
    skipped = [by_seg[s] for s in doc["segments"] if by_seg[s]["kind"] in omit]

    cp = udemy_auth.resolve_cookie_path(Path(a.cookies) if a.cookies else None)
    sess = udemy_auth.make_session(cp)
    if not udemy_auth.session_is_authenticated(sess):
        print(f"Not authenticated with {cp}.", file=sys.stderr)
        return 2

    course_root = (Path(a.out_root) / cat["course_slug"] if a.out_root
                   else Path(a.catalog).resolve().parent)
    module_dir = course_root / f"{doc['n']}_{doc['slug']}"
    module_dir.mkdir(parents=True, exist_ok=True)
    dl_dir = module_dir / "downloads"
    dl_index: list[dict] = []
    dl_links: list[dict] = []

    print(f"{cat['course_title']}")
    print(f"Doc {doc['n']}: {doc['title']}  segs {doc['first']}-{doc['last']}  "
          f"{len(members)} lectures" + (f" ({len(skipped)} omitted)" if skipped else ""))
    print(f"-> {module_dir}\n")

    records = []
    cid = cat["course_id"]
    for ordinal, lec in enumerate(members, 1):
        d = module_dir / f"L{ordinal:02d}_{lec['id']}_{slugify(lec['title'], 40)}"
        d.mkdir(parents=True, exist_ok=True)
        lj = d / "lesson.json"
        if lj.exists() and not a.no_resume:
            rec = json.loads(lj.read_text(encoding="utf-8"))
            records.append(rec)
            # Re-populate the module-level resource indexes from the cached record.
            # Skipping straight to `continue` left dl_index/dl_links empty while the
            # files were still rewritten unconditionally below, so a resumed run
            # silently emptied downloads/index.json and links.json -- and the
            # document lost its whole Resources table with nothing reporting it.
            for sa in rec.get("downloads") or []:
                (dl_links if sa.get("external_url") else dl_index).append(sa)
            print(f"  = L{ordinal:02d} {lec['title'][:46]:<48} [cached]")
            continue

        body = _get(sess, f"{API_ROOT}/users/me/subscribed-courses/{cid}"
                          f"/lectures/{lec['id']}/", params=LECTURE_FIELDS)
        asset = body.get("asset") or {}
        duration = float(asset.get("length") or lec["length_s"] or 0)

        # --- captions -> lesson.srt ---------------------------------------
        cap = pick_english(asset.get("captions") or [])
        n_cues = 0
        cap_end = 0.0
        cap_source = None
        if cap and cap.get("url"):
            r = requests.get(cap["url"], timeout=90)
            r.raise_for_status()
            (d / "lesson.vtt").write_text(r.text, encoding="utf-8")
            cues = parse_vtt(r.text)
            (d / "lesson.srt").write_text(cues_to_srt(cues), encoding="utf-8")
            n_cues = len(cues)
            cap_end = max((c.end for c in cues), default=0.0)
            cap_source = cap.get("source")

        # --- video + ffprobe.json -----------------------------------------
        # A real MP4 when the lecture is not DRM'd, so the frame pipeline has
        # something to work on; otherwise the duration is synthesized as before and
        # the lecture is simply carried without figures.
        video = None
        if a.video:
            mp4 = d / "lesson.mp4"
            if mp4.exists() and not a.no_resume:
                try:
                    video = {**probe(mp4), "label": "cached"}
                except Exception as e:                                # noqa: BLE001
                    print(f"      ! re-probing {mp4.name}: {e}", file=sys.stderr)
                    mp4.unlink(missing_ok=True)
            if video is None:
                try:
                    video = fetch_video(sess, asset, mp4, a.video, duration)
                except Exception as e:                                # noqa: BLE001
                    print(f"      ! video L{ordinal:02d}: {e}", file=sys.stderr)
                    mp4.unlink(missing_ok=True)

        if video:
            (d / "ffprobe.json").write_text(json.dumps(video, indent=1), encoding="utf-8")
        else:
            (d / "ffprobe.json").write_text(
                json.dumps({"duration": duration, "synthesized": True,
                            "source": "udemy asset.length (video is DRM-protected)"}, indent=1),
                encoding="utf-8")

        # --- Article body -> page.md --------------------------------------
        page_md = ""
        if asset.get("body"):
            page_md = html_to_markdown(asset["body"])
            (d / "page.md").write_text(
                f"# {lec['title']}\n\n_Udemy lecture page_\n\n{page_md}\n", encoding="utf-8")

        sup = fetch_supplementary(sess, cid, lec["id"],
                                  body.get("supplementary_assets") or [],
                                  dl_dir, dl_index, dl_links, lec, ordinal)

        rec = {
            "id": lec["id"], "ordinal": ordinal, "seg": lec["seg"],
            "title": lec["title"], "page_title": lec["title"], "kind": f"lecture-{lec['kind']}",
            "udemy_kind": lec["kind"],
            "url": f"{cat['course_url'].rstrip('/')}/learn/lecture/{lec['id']}",
            "dir": d.name, "jw_media_id": None,
            "asset_type": asset.get("asset_type"),
            "duration_s": duration,
            "caption_source": cap_source,          # 'manual' (publisher) | 'auto'
            "caption_cues": n_cues,
            "caption_end_s": round(cap_end, 2),
            "drmed": bool(asset.get("course_is_drmed")),
            "video": video,                         # None when DRM'd or not requested
            "page_md_chars": len(page_md),
            "page_figs": [],                        # filled by udemy_pdf_slides.py render
            "downloads": sup,
            "downloads_complete": True,
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        lj.write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
        records.append(rec)

        gap = duration - cap_end
        flag = ""
        if n_cues == 0:
            flag = "  ** no captions **"
        elif gap > 10:
            flag = f"  ** captions stop at {mmss(cap_end)} of {mmss(duration)} **"
        if a.video:
            vid = (f"{video['width']}x{video['height']} {video['size'] / 1e6:>5.1f}MB"
                   if video else ("DRM  " if asset.get("course_is_drmed") else "novid"))
            flag = f"  {vid}{flag}"
        print(f"  + L{ordinal:02d} {lec['title'][:46]:<48} {mmss(duration):>6} "
              f"{n_cues:>4} cues  {cap_source or '-':<6}{flag}")
        time.sleep(0.4 + random.random() * 0.4)

    dl_dir.mkdir(parents=True, exist_ok=True)
    (dl_dir / "index.json").write_text(json.dumps(dl_index, indent=1, ensure_ascii=False),
                                       encoding="utf-8")
    (dl_dir / "links.json").write_text(json.dumps(dl_links, indent=1, ensure_ascii=False),
                                       encoding="utf-8")

    (module_dir / "module.json").write_text(json.dumps({
        "platform": "udemy",
        "course_id": cid,
        "course_slug": cat["course_slug"],
        "course_title": cat["course_title"],
        "document": doc["n"],
        "section_index": doc["section_index"],
        "section_title": doc["title"],
        "module_slug": doc["slug"],
        "file_stem": doc["file_stem"],
        "first_seg": doc["first"], "last_seg": doc["last"],
        "lessons": records,
        "omitted": [{"seg": s["seg"], "title": s["title"], "kind": s["kind"]} for s in skipped],
        "downloads_total": len(dl_index),
        "links_total": len(dl_links),
        "duration_s": sum(r["duration_s"] for r in records),
        "timestamps": "module",
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }, indent=1, ensure_ascii=False), encoding="utf-8")

    man = sum(1 for r in records if r["caption_source"] == "manual")
    auto = sum(1 for r in records if r["caption_source"] == "auto")
    none_ = sum(1 for r in records if not r["caption_cues"])
    total = sum(r["duration_s"] for r in records)
    print(f"\n{len(records)} lectures, {int(total)//60}m{int(total)%60:02d}s · "
          f"captions: {man} publisher, {auto} auto, {none_} missing · "
          f"downloads: {len(dl_index)}, links: {len(dl_links)}")
    print(f"module.json -> {module_dir / 'module.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
