#!/usr/bin/env python3
"""
One page fetch -> catalog.json: every module, every lesson, every video duration, and
the document split.

The split is a RULE, not a hand-written list, so a different cohort or course still
produces something sensible:

  * A module is the default document.
  * Lessons group into UNITS inside a module: a "Slides for X" attachment lesson plus
    the video lessons that follow it. A module longer than SPLIT_MAX with two or more
    units splits per unit (adjacent small units re-merge) -- that is what separates a
    32-minute demo from the two 4-minute topics sharing its module.
  * A content document under MERGE_MIN merges forward into the next one.
  * `pre` and `bonus` modules carry overview and reference material rather than
    teaching, so they all fold into document 01.
  * Office-hour scheduling modules and `project` items have no content. They are
    recorded in the catalogue and produce no section.

Durations come from the Mux rendition playlist (sum of #EXTINF), not from any manifest
field -- there is no duration in the asset record at all.

Usage:
    python scripts/maven_catalog.py <lesson-url> [--out Input/maven/<slug>/catalog.json]
    python scripts/maven_catalog.py <lesson-url> --list
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import maven_auth                                                    # noqa: E402
import maven_api                                                     # noqa: E402

SPLIT_MAX_S = 35 * 60      # above this a multi-unit module is a candidate to split
MERGE_MIN_S = 10 * 60      # below this a document merges forward
UNIT_MIN_S = 10 * 60       # below this a split-out unit re-merges with its neighbour


def slugify(text: str, limit: int = 48) -> str:
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^\w\s-]", "", t).strip().lower()
    t = re.sub(r"[\s_-]+", "-", t)
    return t[:limit].strip("-") or "untitled"


def title_case_stem(text: str, words: int = 7) -> str:
    # "&" survives into a filename as a shell metacharacter and as an entity in a URL,
    # so it becomes a word. Everything else non-alphanumeric goes.
    text = re.sub(r"\s*&\s*", " and ", text or "")
    clean = re.sub(r"[^\w\s-]", "", text).split()
    return "_".join(w.capitalize() if w.islower() else w for w in clean[:words]) or "Document"


def mmss(s: float) -> str:
    s = int(round(s or 0))
    return f"{s // 60}:{s % 60:02d}"


# ---------------------------------------------------------------------------
# harvest
# ---------------------------------------------------------------------------

def harvest(sess, url: str) -> dict:
    pp = maven_api.course_payload(sess, url)
    syl = pp["syllabus"]
    syllabus_id = syl["id"]
    base = re.match(r"(https://maven\.com/[^/]+/[^/]+/[^/]+)/syllabus", url)
    portal = base.group(1) if base else url

    modules, lessons, seq = [], [], 0
    for group, g in maven_api.iter_groups(syl["sections"]):
        for it in (g.get("items") or []):
            if it.get("section_type") == "event":
                continue
            m = it.get("module") or {}
            if not m:
                continue
            mrec = {"slug": m.get("slug"), "title": m.get("title") or "",
                    "group": group, "description_html": m.get("description_html") or "",
                    "lesson_seqs": []}
            for mi in (m.get("module_items") or []):
                les = mi.get("lesson") or {}
                html = les.get("content_html") or ""
                vids = maven_api.videos_in(html)
                files = maven_api.files_in(html)
                seq += 1
                kind = ("project" if mi.get("item_type") == "project"
                        else "video" if vids
                        else "deck" if files
                        else "prose")
                rec = {
                    "seq": seq, "module_slug": mrec["slug"], "module_title": mrec["title"],
                    "group": group, "kind": kind,
                    "item_slug": mi.get("slug"), "lesson_slug": les.get("slug"),
                    "title": les.get("title") or "", "icon": les.get("icon"),
                    "url": f"{portal}/syllabus/modules/{mrec['slug']}/{mi.get('slug')}",
                    "content_html": html,
                    "links": re.findall(r'href="([^"]+)"', html),
                    "video_asset_id": vids[0].get("video_asset_id") if vids else None,
                    "video_filename": vids[0].get("filename") if vids else None,
                    "decks": [{"src": f.get("src"), "filename": f.get("filename"),
                               "filetype": f.get("filetype")} for f in files],
                    "duration_s": None, "chapters": [],
                }
                mrec["lesson_seqs"].append(seq)
                lessons.append(rec)
            modules.append(mrec)

    return {
        "url": url, "portal": portal,
        "school": pp["school"].get("name"), "school_slug": pp["school"].get("slug"),
        "course_name": pp["course"].get("name"), "course_slug": pp["course"].get("slug"),
        "course_id": pp["course"].get("id"),
        "cohort": pp["cohort"].get("name"), "cohort_slug": pp["cohort"].get("slug"),
        "cohort_id": pp["cohort"].get("id"), "syllabus_id": syllabus_id,
        "instructors": [i.get("name") for i in (pp["course"].get("instructor_infos") or [])
                        if isinstance(i, dict) and i.get("name")],
        "modules": modules, "lessons": lessons,
    }


def fill_durations(sess, cat: dict, cache: Path | None = None) -> None:
    """Resolve every video asset: duration from the rendition playlist, plus chapters."""
    blob = {}
    if cache and cache.exists():
        blob = json.loads(cache.read_text(encoding="utf-8"))
    for rec in cat["lessons"]:
        aid = rec.get("video_asset_id")
        if not aid:
            continue
        if aid in blob:
            rec["duration_s"], rec["chapters"] = blob[aid]["duration_s"], blob[aid]["chapters"]
            continue
        asset = maven_api.video_asset(sess, cat["syllabus_id"], aid)
        pb = asset.get("playback") or {}
        master = maven_api.master_playlist(sess, pb)
        best = maven_api.variants(master)[0]
        rend = sess.get(best["url"], headers=maven_auth.mux_headers(), timeout=60)
        rend.raise_for_status()
        dur = sum(float(x) for x in re.findall(r"#EXTINF:([\d.]+)", rend.text))
        rec["duration_s"] = round(dur, 3)
        rec["chapters"] = sorted(pb.get("chapters") or [],
                                 key=lambda c: c.get("start_seconds", 0))
        rec["best_resolution"] = best["resolution"]
        rec["has_subtitles"] = maven_api.has_subtitles(master)
        blob[aid] = {"duration_s": rec["duration_s"], "chapters": rec["chapters"],
                     "best_resolution": best["resolution"],
                     "has_subtitles": rec["has_subtitles"]}
        print(f"  {rec['seq']:3} {mmss(dur):>6} {best['resolution']:>9} "
              f"ch={len(rec['chapters']):2} {rec['title'][:44]}")
    if cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(blob, indent=1, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# document split
# ---------------------------------------------------------------------------

def module_units(cat: dict, mod: dict) -> list[list[int]]:
    """Split a module's lessons into (deck + following videos) units."""
    by_seq = {l["seq"]: l for l in cat["lessons"]}
    units: list[list[int]] = []
    for s in mod["lesson_seqs"]:
        rec = by_seq[s]
        if rec["kind"] == "deck" or not units:
            units.append([s])
        else:
            units[-1].append(s)
    return units


def dur_of(cat: dict, seqs: list[int]) -> float:
    by_seq = {l["seq"]: l for l in cat["lessons"]}
    return sum(by_seq[s].get("duration_s") or 0.0 for s in seqs)


def has_content(cat: dict, seqs: list[int]) -> bool:
    by_seq = {l["seq"]: l for l in cat["lessons"]}
    return any(by_seq[s]["kind"] in ("video", "deck") for s in seqs)


def build_documents(cat: dict) -> list[dict]:
    by_slug = {m["slug"]: m for m in cat["modules"]}
    by_seq = {l["seq"]: l for l in cat["lessons"]}

    # 1. pre/bonus reference modules all become document 01.
    front: list[int] = []
    teaching: list[dict] = []
    for m in cat["modules"]:
        seqs = list(m["lesson_seqs"])
        if m["group"] in ("pre", "bonus", "post"):
            front += seqs
            continue
        if not has_content(cat, seqs):            # office hours, Submit your Playbook
            continue
        teaching.append({"module": m, "seqs": seqs})

    # 2. split an over-long multi-unit module per unit, re-merging small units.
    groups: list[dict] = []
    for t in teaching:
        m, seqs = t["module"], t["seqs"]
        units = module_units(cat, m)
        if dur_of(cat, seqs) > SPLIT_MAX_S and len(units) > 1:
            merged: list[list[int]] = []
            for u in units:
                if merged and dur_of(cat, merged[-1]) < UNIT_MIN_S:
                    merged[-1] += u
                else:
                    merged.append(list(u))
            for u in merged:
                groups.append({"title": titles_from(cat, u) or m["title"],
                               "modules": [m["slug"]], "seqs": u})
        else:
            # "Topics" names a bucket, not a subject. Let the lectures name the document.
            title = (titles_from(cat, seqs) if is_generic(m["title"]) else m["title"])
            groups.append({"title": title or m["title"],
                           "modules": [m["slug"]], "seqs": seqs})

    # 3. merge a short document forward into the next.
    out: list[dict] = []
    for g in groups:
        if out and dur_of(cat, out[-1]["seqs"]) < MERGE_MIN_S:
            out[-1]["seqs"] += g["seqs"]
            out[-1]["modules"] += [s for s in g["modules"] if s not in out[-1]["modules"]]
            out[-1]["title"] = merge_titles(out[-1]["title"], g["title"])
        else:
            out.append(dict(g))

    docs = [{"n": "01", "title": "Course Overview & Welcome",
             "modules": [m["slug"] for m in cat["modules"]
                         if m["group"] in ("pre", "bonus", "post")],
             "seqs": front}] if front else []
    for g in out:
        docs.append({"n": f"{len(docs) + 1:02d}", "title": clean_title(g["title"]),
                     "modules": g["modules"], "seqs": g["seqs"]})

    for d in docs:
        d["slug"] = slugify(d["title"])
        d["file_stem"] = title_case_stem(d["title"])
        d["duration_s"] = round(dur_of(cat, d["seqs"]), 1)
        d["videos"] = sum(1 for s in d["seqs"] if by_seq[s]["kind"] == "video")
        d["decks"] = [dk for s in d["seqs"] for dk in by_seq[s]["decks"]]
    return docs


GENERIC_TITLE_RE = re.compile(r"^(topics?|bonus|resources?|extras?|misc)$", re.I)


def is_generic(title: str) -> bool:
    return bool(GENERIC_TITLE_RE.match(clean_title(title)))


def titles_from(cat: dict, seqs: list[int], limit: int = 4) -> str:
    """Name a document after the lectures in it."""
    by_seq = {l["seq"]: l for l in cat["lessons"]}
    names = [clean_title(by_seq[s]["title"]) for s in seqs
             if by_seq[s]["kind"] == "video"]
    names = [n for n in names if n and n != "Untitled"][:limit]
    return ", ".join(names)


def clean_title(t: str) -> str:
    """Drop the `Module 3: ` ordinal and any leading emoji -- the document is numbered."""
    t = re.sub(r"^[\s\W_]*(?:Module|Topic)\s*\d*\s*[:.\-]\s*", "", t or "").strip()
    t = re.sub(r"^(?:\ud83d[\udca1]|\U0001f4a1)\s*", "", t).strip()
    t = re.sub(r"^Topic:\s*", "", t).strip()
    return t or "Untitled"


def merge_titles(a: str, b: str) -> str:
    a, b = clean_title(a), clean_title(b)
    return a if a.lower() in b.lower() else f"{a} & {b}"


# ---------------------------------------------------------------------------

def print_table(cat: dict, docs: list[dict]) -> None:
    by_seq = {l["seq"]: l for l in cat["lessons"]}
    print(f"\n{cat['course_name']} — {cat['cohort']}")
    print(f"{len(cat['modules'])} modules · {len(cat['lessons'])} lessons · "
          f"{sum(1 for l in cat['lessons'] if l['kind'] == 'video')} videos · "
          f"{sum(len(l['decks']) for l in cat['lessons'])} decks · "
          f"{mmss(sum(l.get('duration_s') or 0 for l in cat['lessons']))} total\n")
    print(f"{'#':>3}  {'Document':46} {'vids':>4} {'runtime':>8} {'decks':>5}")
    print("-" * 72)
    for d in docs:
        print(f"{d['n']:>3}  {d['title'][:46]:46} {d['videos']:>4} "
              f"{mmss(d['duration_s']):>8} {len(d['decks']):>5}")
    print("-" * 72)
    print(f"{'':>3}  {'TOTAL':46} {sum(d['videos'] for d in docs):>4} "
          f"{mmss(sum(d['duration_s'] for d in docs)):>8} "
          f"{sum(len(d['decks']) for d in docs):>5}")
    skipped = [m for m in cat["modules"]
               if not any(m["slug"] in d["modules"] for d in docs)]
    if skipped:
        print("\nno content (recorded, no section): "
              + "; ".join(m["title"] for m in skipped))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--out")
    ap.add_argument("--cookies")
    ap.add_argument("--list", action="store_true", help="print the table, write nothing")
    ap.add_argument("--no-durations", action="store_true")
    a = ap.parse_args()

    sess = maven_auth.session(a.cookies)
    cat = harvest(sess, a.url)
    out = Path(a.out) if a.out else Path("Input/maven") / cat["course_slug"] / "catalog.json"
    if not a.no_durations:
        print("resolving video assets…")
        fill_durations(sess, cat, cache=out.parent / "assets_cache.json")
    cat["documents"] = build_documents(cat)
    print_table(cat, cat["documents"])
    if not a.list:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(cat, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"\ncatalog -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
