#!/usr/bin/env python3
"""
Module-wide frame pipeline: extract -> dedup -> cross-source dedup -> contact sheets
-> materialize curated picks.

Frames come from native 1x lesson video, so frame index maps to real time directly:
    lesson_seconds = (index - 1) / frame_fps
    module_seconds = lesson_offset + lesson_seconds

Two figure sources are merged. Page images (pf_*) are canonical for anything that
exists as a page asset -- publisher PNGs at native resolution, never through H.264.
Video frames contribute what the page cannot: notebook/terminal states, live API
responses, rendered UIs, slides that appear on no page, title cards. A video frame
whose pHash collides with a page image is flagged `dup_of_page` on the sheet, and the
human decides (an annotation layer the page lacks is a real exception).

Subcommands:
    extract      <module_dir> [--frame-fps 1] [--width 1920]
    dedup        <module_dir> [--threshold 14] [--min-run 2]
    sheets       <module_dir> [--out-dir ...] [--cols 5] [--rows 6]
    materialize  <module_dir> <picks_json> [--max-px 1280] [--quality 80]

picks_json: [[ref, "caption"], ...]  where ref is "L03#412" (video frame) or
"pf_276719_01" (page figure), in document order.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skilljar_media import extract_frames  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent
REF_RE = re.compile(r"^L(\d{2})#(\d+)$")


def mmss(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def load_timeline(module_dir: Path) -> dict:
    p = module_dir / "module_timeline.json"
    if not p.exists():
        raise SystemExit(f"{p} missing -- run skilljar_build_transcript.py first")
    return json.loads(p.read_text(encoding="utf-8"))


# Set by main() from --only, so every subcommand narrows the same way without each
# one threading an extra argument through. A Maven document mixes slide lectures
# (figures come from the deck PDF) with demo lectures (figures must come from frames),
# and running the frame chain over the slide lectures would both waste the work and
# hand the reviewer contact sheets for lectures that are already illustrated.
ONLY_ORDINALS: set[int] | None = None


def lesson_dirs(module_dir: Path) -> list[Path]:
    dirs = sorted(module_dir.glob("L[0-9][0-9]_*"))
    if ONLY_ORDINALS is None:
        return dirs
    return [d for d in dirs if int(d.name[1:3]) in ONLY_ORDINALS]


def frame_path(figs_dir: Path, idx: int) -> Path:
    for width in (5, 4, 6):
        p = figs_dir / f"frame_{idx:0{width}d}.jpg"
        if p.exists():
            return p
    raise FileNotFoundError(f"no frame {idx} in {figs_dir}")


# ---------------------------------------------------------------------------
# extract
# ---------------------------------------------------------------------------

def cmd_extract(a) -> int:
    module_dir = Path(a.module_dir)
    total = 0
    for d in lesson_dirs(module_dir):
        mp4 = d / "lesson.mp4"
        if not mp4.exists():
            print(f"  - {d.name}: no video")
            continue
        figs = d / "figs"
        if figs.exists() and any(figs.glob("frame_*.jpg")) and not a.force:
            n = len(list(figs.glob("frame_*.jpg")))
            print(f"  = {d.name}: {n} frames (cached)")
            total += n
            continue
        n = extract_frames(mp4, figs, fps=a.frame_fps, width=a.width)
        print(f"  + {d.name}: {n} frames")
        total += n
    print(f"{total} frames at {a.frame_fps} fps")
    return 0


# ---------------------------------------------------------------------------
# dedup
# ---------------------------------------------------------------------------

def cmd_dedup(a) -> int:
    module_dir = Path(a.module_dir)
    interval = 1.0 / a.frame_fps
    kept_total = 0
    for d in lesson_dirs(module_dir):
        figs = d / "figs"
        if not figs.exists() or not any(figs.glob("frame_*.jpg")):
            continue
        out = d / "dedup.json"
        if not out.exists() or a.force:
            p = subprocess.run(
                [sys.executable, str(SCRIPTS / "_mp4_dedup_segments.py"), str(figs), str(out),
                 "--threshold", str(a.threshold), "--interval", "1"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            if p.returncode != 0:
                print(f"  ! {d.name}: {p.stderr[-400:]}", file=sys.stderr)
                continue
        runs = json.loads(out.read_text(encoding="utf-8"))
        kept = [r for r in runs if r["run_len"] >= a.min_run]
        kept_total += len(kept)
        n_raw = len(list(figs.glob("frame_*.jpg")))
        print(f"  {d.name}: {n_raw} frames -> {len(runs)} runs -> {len(kept)} candidates "
              f"(run_len>={a.min_run})")
    print(f"{kept_total} candidates across the module (interval {interval:g}s)")
    return 0


# ---------------------------------------------------------------------------
# candidates + cross-source dedup
# ---------------------------------------------------------------------------

def collect_candidates(module_dir: Path, *, min_run: int, frame_fps: float,
                       phash_threshold: int = 40) -> dict:
    """Build the module-wide candidate list: page figures first, then video runs."""
    import imagehash

    timeline = load_timeline(module_dir)
    by_ord = {t["ordinal"]: t for t in timeline["timeline"]}

    page_items = []
    page_hashes = []
    for d in lesson_dirs(module_dir):
        lj = d / "lesson.json"
        if not lj.exists():
            continue
        les = json.loads(lj.read_text(encoding="utf-8"))
        figs_here = [f for f in les.get("page_figs", []) if not f.get("duplicate_of")]
        meta = by_ord.get(les["ordinal"], {})
        offset = meta.get("offset_s", 0.0)
        duration = meta.get("duration_s", 0.0)
        for n, fig in enumerate(figs_here, 1):
            path = d / fig["rel_path"]
            if not path.exists():
                continue
            try:
                h = imagehash.phash(Image.open(path), hash_size=16)
            except Exception:                                      # noqa: BLE001
                h = None
            # A page figure has no real timestamp. Spread it proportionally through
            # its lesson by its position in the page, so the document interleaves it
            # with the narration instead of clumping every page figure at the lesson
            # boundary. The manifest still attributes it "lesson page", not a time.
            # The publisher re-exports the same slide across lessons with different
            # bytes, so the MD5 dedup in skilljar_fetch_lesson.py does not catch it.
            # A pHash pass does: an identical re-export scores 0. Flagged, not
            # dropped -- a re-show in a later lesson is still a human call.
            same_as = None
            if h is not None:
                for pi, ph in zip(page_items, page_hashes):
                    if ph is not None and (h - ph) <= 6:
                        same_as = pi["ref"]
                        break
            page_items.append({
                "ref": fig["ref"], "kind": "page", "path": str(path),
                "ordinal": les["ordinal"], "lesson": les["title"],
                "width": fig.get("width"), "height": fig.get("height"),
                "dom_order": fig.get("dom_order"),
                "same_as_page": same_as,
                "module_t": round(offset + duration * n / (len(figs_here) + 1), 2),
            })
            page_hashes.append(h)

    hints_path = module_dir / "downloads" / "cell_hints.json"
    hints = json.loads(hints_path.read_text(encoding="utf-8")) if hints_path.exists() else []

    video_items = []
    for d in lesson_dirs(module_dir):
        dd = d / "dedup.json"
        figs = d / "figs"
        if not dd.exists():
            continue
        ordinal = int(d.name[1:3])
        offset = by_ord.get(ordinal, {}).get("offset_s", 0.0)
        title = by_ord.get(ordinal, {}).get("title", d.name)
        for run in json.loads(dd.read_text(encoding="utf-8")):
            if run["run_len"] < min_run:
                continue
            idx = run["frame_index"]
            try:
                path = frame_path(figs, idx)
            except FileNotFoundError:
                continue
            lesson_t = (idx - 1) / frame_fps
            module_t = offset + lesson_t
            try:
                h = imagehash.phash(Image.open(path), hash_size=16)
            except Exception:                                      # noqa: BLE001
                h = None
            # Cross-source twin detection. Calibrated on this course: a page PNG and
            # the same slide in the video land 14-36 apart on a 256-bit pHash (scaling
            # plus H.264 cost that much), while genuinely different screens sit at 90+.
            # Restricted to the same lesson -- every true twin observed was same-lesson,
            # and the restriction removes the only plausible false-positive class.
            dup_of, dup_dist = None, None
            if h is not None:
                best = None
                for pi, ph in zip(page_items, page_hashes):
                    if ph is None or pi["ordinal"] != ordinal:
                        continue
                    d = int(h - ph)          # imagehash returns numpy int64
                    if d <= phash_threshold and (best is None or d < best[0]):
                        best = (d, pi["ref"])
                if best:
                    dup_dist, dup_of = best
            near = [x for x in hints if abs(x["t"] - module_t) <= 20]
            cell = min(near, key=lambda x: abs(x["t"] - module_t))["cell_index"] if near else None
            video_items.append({
                "ref": f"L{ordinal:02d}#{idx}", "kind": "video", "path": str(path),
                "ordinal": ordinal, "lesson": title, "frame_index": idx,
                "run_len": run["run_len"], "lesson_t": round(lesson_t, 2),
                "module_t": round(module_t, 2), "dup_of_page": dup_of,
                "dup_dist": dup_dist, "cell_hint": cell,
            })

    return {"page": page_items, "video": video_items,
            "counts": {"page": len(page_items), "video": len(video_items),
                       "page_repeats": sum(1 for p in page_items if p.get("same_as_page")),
                       "video_dup_of_page": sum(1 for v in video_items if v["dup_of_page"])}}


# ---------------------------------------------------------------------------
# sheets
# ---------------------------------------------------------------------------

def cmd_sheets(a) -> int:
    module_dir = Path(a.module_dir)
    cands = collect_candidates(module_dir, min_run=a.min_run, frame_fps=a.frame_fps,
                               phash_threshold=a.dup_threshold)
    out_dir = Path(a.out_dir) if a.out_dir else module_dir / "_sheets"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    (module_dir / "candidates.json").write_text(
        json.dumps(cands, indent=2, ensure_ascii=False), encoding="utf-8")

    try:
        font = ImageFont.truetype("arial.ttf", 17)
        small = ImageFont.truetype("arial.ttf", 14)
    except Exception:                                              # noqa: BLE001
        font = small = ImageFont.load_default()

    def render(items: list[dict], prefix: str) -> int:
        per = a.cols * a.rows
        pages = math.ceil(len(items) / per) if items else 0
        for pg in range(pages):
            chunk = items[pg * per:(pg + 1) * per]
            with Image.open(chunk[0]["path"]) as im0:
                th = int(a.thumb_w * im0.height / im0.width)
            label_h = 40
            cell_h = th + label_h
            canvas = Image.new("RGB", (a.cols * a.thumb_w, a.rows * cell_h), (20, 20, 24))
            draw = ImageDraw.Draw(canvas)
            for i, it in enumerate(chunk):
                r, c = divmod(i, a.cols)
                x, y = c * a.thumb_w, r * cell_h
                try:
                    with Image.open(it["path"]) as im:
                        canvas.paste(im.convert("RGB").resize((a.thumb_w, th)), (x, y + label_h))
                except Exception:                                  # noqa: BLE001
                    continue
                draw.rectangle([x, y, x + a.thumb_w, y + label_h], fill=(0, 0, 0))
                head = f"{it['ref']}  {mmss(it['module_t'])}"
                draw.text((x + 4, y + 2), head, fill=(120, 230, 160), font=font)
                bits = [f"L{it['ordinal']:02d}"]
                if it["kind"] == "video":
                    bits.append(f"run {it['run_len']}")
                    if it.get("cell_hint") is not None:
                        bits.append(f"~cell {it['cell_hint']}")
                    if it.get("dup_of_page"):
                        bits.append(f"DUP {it['dup_of_page']} d{it.get('dup_dist')}")
                else:
                    bits.append("page figure")
                    if it.get("same_as_page"):
                        bits.append(f"SAME AS {it['same_as_page']}")
                colour = ((235, 120, 120) if (it.get("dup_of_page") or it.get("same_as_page"))
                          else (170, 170, 190))
                draw.text((x + 4, y + 21), "  ".join(bits), fill=colour, font=small)
            path = out_dir / f"{prefix}_{pg + 1:02d}.jpg"
            canvas.save(path, quality=88)
            print(f"  {path.name}  ({len(chunk)} tiles)")
        return pages

    print(f"page figures: {cands['counts']['page']} "
          f"({cands['counts']['page_repeats']} re-shown from an earlier lesson)")
    render(cands["page"], "pagefigs")
    print(f"video candidates: {cands['counts']['video']} "
          f"({cands['counts']['video_dup_of_page']} flagged as page duplicates)")
    render(sorted(cands["video"], key=lambda v: v["module_t"]), "sheet")
    print(f"\nsheets -> {out_dir}\ncandidates -> {module_dir / 'candidates.json'}")
    return 0


# ---------------------------------------------------------------------------
# materialize
# ---------------------------------------------------------------------------

def resolve_frame_ref(module_dir: Path, ref: str, frame_fps: float) -> dict | None:
    """Build a candidate record for an "L03#412" ref straight from the frames dir."""
    m = re.match(r"L(\d\d)#(\d+)$", str(ref))
    if not m:
        return None
    ordinal, idx = int(m.group(1)), int(m.group(2))
    d = next((p for p in lesson_dirs(module_dir)
              if p.name.startswith(f"L{ordinal:02d}_")), None)
    if d is None:
        return None
    try:
        path = frame_path(d / "figs", idx)
    except FileNotFoundError:
        return None
    meta = {t["ordinal"]: t for t in load_timeline(module_dir)["timeline"]}.get(ordinal, {})
    offset = meta.get("offset_s", 0.0)
    return {"ref": ref, "kind": "video", "path": str(path), "ordinal": ordinal,
            "lesson": meta.get("title", d.name),
            "module_t": round(offset + (idx - 1) / frame_fps, 2)}


def cmd_materialize(a) -> int:
    module_dir = Path(a.module_dir)
    cand_path = module_dir / "candidates.json"
    if not cand_path.exists():
        raise SystemExit("candidates.json missing -- run `sheets` first")
    cands = json.loads(cand_path.read_text(encoding="utf-8"))
    index = {it["ref"]: it for it in cands["page"] + cands["video"]}

    picks = json.loads(Path(a.picks_json).read_text(encoding="utf-8"))

    # Number figures in DOCUMENT order, which is placement order: a figure's position
    # in the finished transcript is its module time, so sorting here keeps figure
    # numbers ascending as the reader scrolls. Stable, so picks order breaks ties.
    def _ref(e):
        return e[0] if isinstance(e, list) else e["ref"]

    # Resolve any picked frame that was never a dedup candidate BEFORE sorting --
    # otherwise it has no module_t here and sorts to the front of the document.
    for e in picks:
        r = _ref(e)
        if r not in index:
            got = resolve_frame_ref(module_dir, r, a.frame_fps)
            if got:
                index[r] = got

    picks.sort(key=lambda e: index.get(_ref(e), {}).get("module_t", 0.0))

    out_dir = module_dir / "module_figs_filtered"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("fig_*"):
        old.unlink()

    manifest = []
    for n, entry in enumerate(picks, 1):
        ref, caption = (entry[0], entry[1]) if isinstance(entry, list) else (entry["ref"], entry["caption"])
        it = index.get(ref)
        if it is None:
            # A reviewer may pick a frame the dedup pass never promoted to a
            # candidate -- a screen that never sat still long enough, but that the
            # narration points straight at. Resolve it from the frame directory.
            it = resolve_frame_ref(module_dir, ref, a.frame_fps)
        if it is None:
            print(f"  ! unknown ref {ref}", file=sys.stderr)
            continue
        src = Path(it["path"])
        ext = ".png" if src.suffix.lower() == ".png" and it["kind"] == "page" else ".jpg"
        name = f"fig_{n:03d}_{ref.replace('#', 'f')}{ext}"
        with Image.open(src) as im:
            im = im.convert("RGB")
            w, h = im.size
            if max(w, h) > a.max_px:
                scale = a.max_px / max(w, h)
                im = im.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
            if ext == ".png":
                # Lesson-page slides are flat vector art, so an adaptive 256-colour
                # palette is visually lossless and roughly a third the size of
                # truecolour PNG -- better than JPEG here, which rings around text.
                # Fall back to truecolour if quantizing somehow costs more.
                alt = out_dir / (Path(name).stem + "__full.png")
                im.quantize(colors=256, method=Image.MAXCOVERAGE,
                            dither=Image.NONE).save(out_dir / name, optimize=True)
                im.save(alt, optimize=True)
                if alt.stat().st_size < (out_dir / name).stat().st_size:
                    alt.replace(out_dir / name)
                else:
                    alt.unlink()
            else:
                im.save(out_dir / name, quality=a.quality, optimize=True)
        size = (out_dir / name).stat().st_size
        manifest.append({
            "figure_num": n, "filename": name, "ref": ref, "source": it["kind"],
            "lesson_ordinal": it["ordinal"], "lesson_title": it["lesson"],
            "module_t": it["module_t"],
            "timestamp": mmss(it["module_t"]) if it["kind"] == "video" else None,
            "attribution": "lesson page" if it["kind"] == "page" else mmss(it["module_t"]),
            "caption": caption, "bytes": size,
            "original": str(src.relative_to(module_dir)) if src.is_relative_to(module_dir) else str(src),
        })
        print(f"  {name}  <- {ref} ({it['kind']}, {size/1024:.0f} KB)")

    (module_dir / "module_frames_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    total = sum(m["bytes"] for m in manifest)
    print(f"\n{len(manifest)} figures, {total/1e6:.2f} MB  (expect ~{total*1.4/1e6:.1f} MB of base64)")
    print(f"manifest -> {module_dir / 'module_frames_manifest.json'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("extract")
    e.add_argument("module_dir")
    e.add_argument("--only", help="comma list of lesson ordinals, e.g. 5,7")
    e.add_argument("--frame-fps", type=float, default=1.0)
    e.add_argument("--width", type=int, default=1920)
    e.add_argument("--force", action="store_true")
    e.set_defaults(fn=cmd_extract)

    d = sub.add_parser("dedup")
    d.add_argument("module_dir")
    d.add_argument("--only", help="comma list of lesson ordinals")
    d.add_argument("--threshold", type=int, default=14)
    d.add_argument("--min-run", type=int, default=2)
    d.add_argument("--frame-fps", type=float, default=1.0)
    d.add_argument("--force", action="store_true")
    d.set_defaults(fn=cmd_dedup)

    s = sub.add_parser("sheets")
    s.add_argument("module_dir")
    s.add_argument("--only", help="comma list of lesson ordinals")
    s.add_argument("--out-dir", default=None)
    s.add_argument("--min-run", type=int, default=2)
    s.add_argument("--frame-fps", type=float, default=1.0)
    s.add_argument("--cols", type=int, default=5)
    s.add_argument("--rows", type=int, default=6)
    s.add_argument("--thumb-w", type=int, default=384)
    s.add_argument("--dup-threshold", type=int, default=40,
                   help="pHash distance at which a video frame counts as a page-figure twin")
    s.set_defaults(fn=cmd_sheets)

    m = sub.add_parser("materialize")
    m.add_argument("module_dir")
    m.add_argument("--only", help="comma list of lesson ordinals")
    m.add_argument("picks_json")
    m.add_argument("--max-px", type=int, default=1280)
    m.add_argument("--quality", type=int, default=80)
    m.add_argument("--frame-fps", type=float, default=1.0,
                   help="only used to time a picked frame that was never a candidate")
    m.set_defaults(fn=cmd_materialize)

    a = ap.parse_args()
    if getattr(a, "only", None):
        global ONLY_ORDINALS
        ONLY_ORDINALS = {int(x) for x in str(a.only).split(",") if x.strip()}
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
