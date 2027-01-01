#!/usr/bin/env python3
"""
Fetch one DOCUMENT of a Maven course into the module-directory contract that the rest
of this repo's course pipeline already understands.

    <module_dir>/
        module.json
        decks/<nn>_<name>.pdf          the module's slide deck(s)
        downloads/index.json           Google Docs/Drive extras
        L01_<lesson_slug>_<slug>/
            lesson.json  lesson.vtt  lesson.srt  ffprobe.json
            lesson.mp4   chapters.json  page.md   page_figs/

Unlike Udemy, every field here is real:

  * ffprobe.json is a REAL ffprobe of a REAL download -- Maven's video is unencrypted
    (see plans/PLAN_FetchMaven_01.md §1), so nothing is synthesized.
  * lesson.srt comes from the publisher's own "English CC" track in the HLS manifest,
    not from Whisper.
  * chapters.json is the publisher's own outline, used later for ### subsections.

Video is downloaded at --height (default 480). That is deliberate: slide alignment runs
at 256x144, so 480p is ample and about a quarter of the bytes. Pass --height 1080 for
the demo-heavy lectures whose figures are real frames.

Usage:
    python scripts/maven_fetch_doc.py <catalog.json> --doc 05 [--height 480]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import maven_auth                                                    # noqa: E402
import maven_api                                                     # noqa: E402
from maven_catalog import slugify, mmss                              # noqa: E402
from udemy_fetch_doc import html_to_markdown, probe                  # noqa: E402
from vtt_to_text import parse_vtt, cues_to_srt                       # noqa: E402

YTDLP = Path(sys.executable).parent / "yt-dlp.exe"
if not YTDLP.exists():
    YTDLP = Path("yt-dlp")


def ytdlp_pull(url: str, stem: Path, height: int) -> None:
    """Download video+audio and the English subtitle track to <stem>.mp4 / <stem>.en.vtt."""
    cmd = [str(YTDLP), "-q", "--no-warnings", "--no-progress",
           "--referer", maven_auth.REFERER,
           "--write-subs", "--sub-langs", "en", "--sub-format", "vtt",
           "-f", f"bv*[height<={height}]+ba/b",
           "--merge-output-format", "mp4",
           "-o", f"{stem}.%(ext)s", url]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout or "").strip()[:400])


def write_srt(stem: Path, dest: Path) -> int:
    """yt-dlp writes <stem>.en.vtt; convert to the SRT build_transcript reads."""
    vtt = stem.with_suffix(".en.vtt")
    if not vtt.exists():
        cands = sorted(stem.parent.glob(f"{stem.name}.*.vtt"))
        if not cands:
            return 0
        vtt = cands[0]
    cues = parse_vtt(vtt.read_text(encoding="utf-8", errors="replace"))
    if not cues:
        return 0
    dest.write_text(cues_to_srt(cues), encoding="utf-8")
    shutil.copyfile(vtt, dest.with_suffix(".vtt"))
    if vtt != dest.with_suffix(".vtt"):
        vtt.unlink(missing_ok=True)
    return len(cues)


def fetch_deck(sess, deck: dict, dest: Path) -> dict:
    r = sess.get(deck["src"], timeout=300)
    r.raise_for_status()
    dest.write_bytes(r.content)
    pages = None
    try:
        import fitz
        pages = fitz.open(dest).page_count
    except Exception:
        pass
    return {"filename": deck.get("filename"), "src": deck["src"],
            "path": dest.name, "bytes": len(r.content), "pages": pages}


GOOGLE_DOC_RE = re.compile(r"docs\.google\.com/document/d/([\w-]+)")
GOOGLE_DRIVE_RE = re.compile(r"drive\.google\.com/file/d/([\w-]+)")


def fetch_google_extras(sess, links: list[str], dl_dir: Path,
                        index: list[dict], title: str, ordinal: int = 0) -> None:
    """The Playbook Template and the Glossary export as PDF with no auth.

    The index entry carries both vocabularies on purpose. `title`/`path`/`source_url`
    are what maven_editorial.py reads; `file`/`ordinal`/`lesson_title` are what the
    shared skilljar_build_doc.py reads, and it raised KeyError('ordinal') on the first
    Maven document that actually had a download attached.
    """
    for href in links:
        m1, m2 = GOOGLE_DOC_RE.search(href), GOOGLE_DRIVE_RE.search(href)
        if not (m1 or m2):
            continue
        fid = (m1 or m2).group(1)
        url = (f"https://docs.google.com/document/d/{fid}/export?format=pdf" if m1
               else f"https://drive.google.com/uc?export=download&id={fid}")
        name = f"{slugify(title, 40)}.pdf"
        if any(e["path"] == name for e in index):
            continue
        try:
            r = sess.get(url, timeout=180, headers={"User-Agent": maven_auth.UA})
            r.raise_for_status()
            if not r.content.startswith(b"%PDF"):
                continue
            dl_dir.mkdir(parents=True, exist_ok=True)
            (dl_dir / name).write_bytes(r.content)
            index.append({"title": title, "path": name, "source_url": href,
                          "export_url": url, "bytes": len(r.content),
                          "file": name, "ordinal": ordinal, "lesson_title": title})
            print(f"      + download {name} ({len(r.content)/1e3:.0f} KB)")
        except Exception as e:                                      # noqa: BLE001
            print(f"      ! {title}: {e}", file=sys.stderr)


def refresh_video(module_dir: Path, sess, cat: dict, ordinals: set[int],
                  height: int) -> int:
    """Re-pull just these lessons' video at a different height.

    Alignment runs at 256x144, so the whole document is fetched at 480p. A lecture the
    deck turns out NOT to cover needs real frames as figures, and a 480p frame is not
    a figure -- so once `maven_slide_times align` has classified it, its video alone is
    re-fetched at 1080p. Captions, chapters and lesson.json are already correct and are
    left alone; only lesson.mp4 and ffprobe.json change.
    """
    done = 0
    for d in sorted(module_dir.glob("L[0-9][0-9]_*")):
        rec = json.loads((d / "lesson.json").read_text(encoding="utf-8"))
        if rec["ordinal"] not in ordinals or not rec.get("video_asset_id"):
            continue
        probe_p = d / "ffprobe.json"
        if probe_p.exists():
            have = json.loads(probe_p.read_text(encoding="utf-8")).get("height") or 0
            if have >= height:
                print(f"  = L{rec['ordinal']:02d} already {have}p")
                done += 1
                continue
        asset = maven_api.video_asset(sess, cat["syllabus_id"], rec["video_asset_id"])
        (d / "lesson.mp4").unlink(missing_ok=True)
        ytdlp_pull(maven_api.hls_url(asset["playback"]), d / "lesson", height)
        info = probe(d / "lesson.mp4")
        probe_p.write_text(json.dumps(info, indent=1), encoding="utf-8")
        print(f"  ^ L{rec['ordinal']:02d} {rec['title'][:44]:<46} "
              f"re-pulled at {info['width']}x{info['height']}")
        done += 1
    print(f"refresh-video: {done} lesson(s) at <= {height}p")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("catalog")
    ap.add_argument("--doc", required=True)
    ap.add_argument("--height", type=int, default=480)
    ap.add_argument("--cookies")
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--refresh-video", metavar="ORDINALS",
                    help="re-download only these lessons' video at --height and stop; "
                         "used to pull a demo lecture at 1080p once alignment has "
                         "shown the deck does not cover it")
    a = ap.parse_args()

    cat_path = Path(a.catalog)
    cat = json.loads(cat_path.read_text(encoding="utf-8"))
    doc = next((d for d in cat["documents"] if d["n"] == a.doc), None)
    if not doc:
        raise SystemExit(f"no document {a.doc}; have "
                         + ", ".join(d["n"] for d in cat["documents"]))
    by_seq = {l["seq"]: l for l in cat["lessons"]}
    sess = maven_auth.session(a.cookies)

    module_dir = cat_path.parent / f"{doc['n']}_{doc['slug']}"
    module_dir.mkdir(parents=True, exist_ok=True)
    deck_dir, dl_dir = module_dir / "decks", module_dir / "downloads"
    dl_index: list[dict] = []
    idx_path = dl_dir / "index.json"
    if idx_path.exists() and not a.no_resume:
        dl_index = json.loads(idx_path.read_text(encoding="utf-8"))

    if a.refresh_video:
        return refresh_video(module_dir, sess, cat,
                             {int(x) for x in a.refresh_video.split(",") if x.strip()},
                             a.height)

    print(f"=== Doc {doc['n']}: {doc['title']} "
          f"({doc['videos']} videos, {mmss(doc['duration_s'])})")

    # A deck attachment covers the video lessons that FOLLOW it, until the next
    # attachment -- the "unit" the catalog split is already built on. Recording it per
    # lesson lets maven_slide_times restrict a lecture to its own deck's pages, which is
    # a stronger constraint than the global monotonic floor and is what keeps a lecture
    # its deck matches badly from running away into the next deck.
    decks, lessons_out, ordinal, unit = [], [], 0, -1
    for seq in doc["seqs"]:
        rec = by_seq[seq]

        if rec["kind"] == "deck":
            unit += 1
            deck_dir.mkdir(parents=True, exist_ok=True)
            for i, dk in enumerate(rec["decks"], 1):
                name = f"{len(decks) + 1:02d}_{slugify(dk.get('filename') or 'deck', 40)}.pdf"
                dest = deck_dir / name
                if dest.exists() and not a.no_resume:
                    info = {"filename": dk.get("filename"), "src": dk["src"],
                            "path": name, "bytes": dest.stat().st_size}
                    try:
                        import fitz
                        info["pages"] = fitz.open(dest).page_count
                    except Exception:
                        info["pages"] = None
                else:
                    info = fetch_deck(sess, dk, dest)
                info["lesson_title"] = rec["title"]
                info["unit"] = unit
                decks.append(info)
                print(f"  deck {name}  {info.get('pages')}pp "
                      f"{info['bytes']/1e6:.1f} MB")
            continue

        if rec["kind"] == "project":
            continue

        ordinal += 1
        d = module_dir / f"L{ordinal:02d}_{rec['lesson_slug'][:10]}_{slugify(rec['title'], 36)}"
        d.mkdir(parents=True, exist_ok=True)
        lj = d / "lesson.json"

        if lj.exists() and not a.no_resume and (d / "lesson.srt").exists():
            cached = json.loads(lj.read_text(encoding="utf-8"))
            # Fields added to the record after a document was first fetched are
            # backfilled from the catalog rather than forcing a re-download of the
            # video to get them. `links` feeds maven_references.py and `deck_unit`
            # tells maven_slide_times which deck this lecture is taught from.
            if "links" not in cached or "deck_unit" not in cached:
                cached["links"] = rec.get("links") or []
                cached["deck_unit"] = unit
                lj.write_text(json.dumps(cached, indent=1, ensure_ascii=False),
                              encoding="utf-8")
            lessons_out.append(cached)
            print(f"  = L{ordinal:02d} {rec['title'][:46]:<48} [cached]")
            continue

        video_info, n_cues = None, 0
        if rec["kind"] == "video" and rec.get("video_asset_id"):
            asset = maven_api.video_asset(sess, cat["syllabus_id"], rec["video_asset_id"])
            pb = asset.get("playback") or {}
            (d / "chapters.json").write_text(
                json.dumps(rec.get("chapters") or pb.get("chapters") or [],
                           indent=1, ensure_ascii=False), encoding="utf-8")
            mp4 = d / "lesson.mp4"
            if not mp4.exists() or a.no_resume:
                ytdlp_pull(maven_api.hls_url(pb), d / "lesson", a.height)
            n_cues = write_srt(d / "lesson", d / "lesson.srt")
            video_info = probe(mp4)
            (d / "ffprobe.json").write_text(json.dumps(video_info, indent=1),
                                            encoding="utf-8")
            drift = abs(video_info["duration"] - (rec.get("duration_s") or 0))
            if drift > 2.0:
                print(f"      ! {mp4.name}: {video_info['duration']:.0f}s on disk vs "
                      f"{rec['duration_s']:.0f}s from the manifest", file=sys.stderr)
        else:
            md = html_to_markdown(rec["content_html"])
            if md:
                (d / "page.md").write_text(f"# {rec['title']}\n\n{md}\n", encoding="utf-8")
            (d / "ffprobe.json").write_text(
                json.dumps({"duration": 0.0, "synthesized": True,
                            "source": "text lesson — no video"}, indent=1),
                encoding="utf-8")

        fetch_google_extras(sess, rec.get("links") or [], dl_dir, dl_index,
                            rec["title"], ordinal)

        out = {
            "id": rec["lesson_slug"], "ordinal": ordinal, "seq": seq,
            "title": rec["title"], "page_title": rec["title"],
            "kind": rec["kind"], "url": rec["url"],
            "module_slug": rec["module_slug"], "module_title": rec["module_title"],
            "icon": rec.get("icon"),
            "video_asset_id": rec.get("video_asset_id"),
            "video_filename": rec.get("video_filename"),
            "jw_media_id": None,
            "duration_s": (video_info or {}).get("duration", 0.0),
            "caption_source": "publisher" if n_cues else None,
            "caption_cues": n_cues,
            "chapters": rec.get("chapters") or [],
            # Every href on the lesson page. maven_references.py turns these into the
            # document's References section, after check_links.py has confirmed each
            # one still resolves.
            "links": rec.get("links") or [],
            "deck_unit": unit,
            "page_figs": [],                    # filled by maven_slide_times.py render
        }
        lj.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        lessons_out.append(out)
        print(f"  + L{ordinal:02d} {rec['title'][:46]:<48} "
              f"{mmss(out['duration_s']):>6} {n_cues:>4} cues "
              f"{len(out['chapters']):>2} ch")

    if dl_index:
        dl_dir.mkdir(parents=True, exist_ok=True)
        idx_path.write_text(json.dumps(dl_index, indent=1, ensure_ascii=False),
                            encoding="utf-8")

    (module_dir / "module.json").write_text(json.dumps({
        "platform": "maven",
        "doc": doc["n"], "title": doc["title"], "slug": doc["slug"],
        "file_stem": doc["file_stem"],
        "course_name": cat["course_name"], "course_slug": cat["course_slug"],
        "cohort": cat["cohort"], "instructors": cat["instructors"],
        "school": cat["school"], "url": cat["url"],
        "modules": doc["modules"],
        "duration_s": round(sum(l["duration_s"] for l in lessons_out), 1),
        "lessons": lessons_out, "decks": decks,
        "downloads": dl_index,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "video_height": a.height,
    }, indent=1, ensure_ascii=False), encoding="utf-8")

    print(f"  {len(lessons_out)} lessons · {mmss(sum(l['duration_s'] for l in lessons_out))} "
          f"· {len(decks)} deck(s) · {len(dl_index)} download(s)")
    print(f"module.json -> {module_dir / 'module.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
