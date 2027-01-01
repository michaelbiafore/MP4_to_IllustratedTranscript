#!/usr/bin/env python3
"""
Drive one Maven document (or the whole course) from catalog to verified, portable HTML.

The chain, per document:

    maven_fetch_doc            video + publisher captions -> lesson.srt, decks, extras
    skilljar_build_transcript  one monotonic timestamp ladder across the document
    maven_slide_times align    deck pages <-> video frames  (asserts the partition)
    maven_slide_times render   timed page_figs/
    maven_slide_times manifest module_figs_filtered/ + module_frames_manifest.json
    skilljar_frames            demo lectures only: extract -> dedup -> sheets [-> materialize]
    skilljar_build_doc         the draft
    maven_chapters             publisher chapter markers -> ### subsections
    maven_editorial            intro blockquote, heading tidy, resources table
    <module>/editorial.py      document-specific decisions, if present
    skilljar_build_doc --retoc TOC picks up the ### subsections
    skilljar_emphasis          bold/code vocabulary
    pandoc                     self-contained HTML
    summary_boxes apply        per-section summary boxes, if summaries.json exists
    heading_backlinks          every H2/H3 links back to the Table of Contents
    verify                     the Portability Mandate checks

corrections.json, emphasis_terms.json and summaries.json are looked up in the module
directory first, then at the course root, so a course-wide vocabulary is written once.

Usage:
    python scripts/maven_course.py <catalog.json> --docs all|05,02 [--figures auto]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

# Subprocess output is decoded as UTF-8 and relayed to this console. Deck filenames
# and caption text carry characters cp1252 cannot encode (the Google Slides exports
# with a broken ToUnicode map decode to U+FFFD), and the default Windows console
# codec turns that into a UnicodeEncodeError that aborts the run *after* the step
# it was reporting has already succeeded.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

HERE = Path(__file__).resolve().parent
PY = sys.executable
ROOT = HERE.parent


def run(cmd: list[str]) -> str:
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=ROOT)
    if r.returncode != 0:
        sys.stderr.write(r.stdout or "")
        sys.stderr.write(r.stderr or "")
        raise SystemExit(f"FAILED: {' '.join(str(c) for c in cmd)}")
    return r.stdout or ""


def mmss(s: float) -> str:
    s = int(round(s or 0))
    return f"{s // 60}:{s % 60:02d}"


def find_aux(module_dir: Path, course_root: Path, name: str) -> Path | None:
    for p in (module_dir / name, course_root / name):
        if p.exists():
            return p
    return None


def parse_docs(spec: str, available: list[str]) -> list[str]:
    if spec.strip().lower() == "all":
        return available
    want: list[str] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            want += [f"{n:02d}" for n in range(int(a), int(b) + 1)]
        elif part:
            want.append(f"{int(part):02d}")
    missing = [w for w in want if w not in available]
    if missing:
        raise SystemExit(f"no such document(s): {', '.join(missing)}; "
                         f"have {', '.join(available)}")
    return want


def verify(html: Path, n_figs: int) -> list[str]:
    """The Portability Mandate checks. Returns a list of failures (empty == pass)."""
    t = html.read_text(encoding="utf-8", errors="replace")
    bad = []
    n_data = t.count("data:image")
    if n_data != n_figs:
        bad.append(f"{n_data} embedded images, expected {n_figs}")
    if 'src=".."' in t or 'src="../' in t:
        bad.append("relative src= survived embedding")
    fetched = re.findall(r'(?:src|@import|<link[^>]*href)="https?://[^"]*"', t)
    if fetched:
        bad.append(f"{len(fetched)} fetched external subresource(s)")
    n_todo = t.count("TODO(summary)")
    if n_todo:
        bad.append(f"{n_todo} unwritten summary box(es)")
    if "059669" not in t:
        bad.append("emerald theme not applied")
    ids = set(re.findall(r'id="([^"]+)"', t))
    hrefs = set(re.findall(r'href="#([^"]+)"', t))
    dangling = sorted(hrefs - ids)
    if dangling:
        bad.append(f"{len(dangling)} unresolved anchor(s): {', '.join(dangling[:5])}")
    n_heads = len(re.findall(r'<h[23] id=', t))
    n_links = t.count('class="toclink"')
    if n_heads and n_links != n_heads - 1:
        bad.append(f"{n_links} TOC backlinks, expected {n_heads - 1}")
    return bad


def build_one(cat_path: Path, cat: dict, doc_n: str, out_dir: Path, a) -> dict:
    course_root = cat_path.parent
    doc = next(d for d in cat["documents"] if d["n"] == doc_n)
    module_dir = course_root / f"{doc['n']}_{doc['slug']}"
    stem = doc["file_stem"]
    md = out_dir / f"{stem}_FORMATTED_TRANSCRIPT.md"
    html = out_dir / f"{stem}_FORMATTED_TRANSCRIPT.html"

    print(f"\n=== Doc {doc_n}: {doc['title']} " + "=" * max(0, 44 - len(doc['title'])))

    fetch = [PY, HERE / "maven_fetch_doc.py", cat_path, "--doc", doc_n,
             "--height", a.height]
    if a.cookies:
        fetch += ["--cookies", a.cookies]
    if a.no_resume:
        fetch += ["--no-resume"]
    print(run(fetch).rstrip())

    run([PY, HERE / "skilljar_build_transcript.py", module_dir,
         "--timestamps", "module"])

    n_demo = 0
    if a.figures != "none":
        align = [PY, HERE / "maven_slide_times.py", "align", module_dir]
        # Defaults live in maven_slide_times.py, which documents how they were
        # calibrated; only pass them on when the caller actually overrode one.
        if a.dice_min:
            align += ["--dice-min", a.dice_min]
        if a.coverage_min:
            align += ["--coverage-min", a.coverage_min]
        # align re-extracts every frame of every lecture, 15-30 min of CPU for a
        # result that cannot change while the video and the deck are untouched.
        # The second pass over a document -- the one after summaries.json and the
        # Key Takeaways are authored -- reuses it. A threshold override is a real
        # question about the partition, so that always re-runs.
        prior = module_dir / "slide_times.json"
        if prior.exists() and not a.no_resume and not (a.dice_min or a.coverage_min):
            print(f"  align: reusing {prior.name} (--no-resume to redo)")
        else:
            print(run(align).rstrip())
        run([PY, HERE / "maven_slide_times.py", "render", module_dir,
             "--width", a.fig_max_px])
        print(run([PY, HERE / "maven_slide_times.py", "manifest", module_dir]).rstrip())
        st = json.loads((module_dir / "slide_times.json").read_text(encoding="utf-8"))
        demos = [L for L in (st.get("lectures") or []) if L["kind"] == "demo"]
        n_demo = len(demos)

    # Demo lectures: the deck does not cover them, so their figures are real frames.
    # Everything so far ran on the 480p alignment pull; a 480p frame is not a figure,
    # so these lectures -- and only these -- are re-fetched at full height first.
    # The candidate pass is cheap and idempotent; materialize waits for picks.json.
    if a.figures == "auto" and n_demo:
        only = ",".join(str(L["ordinal"]) for L in demos)
        if int(a.demo_height) > int(a.height):
            up = [PY, HERE / "maven_fetch_doc.py", cat_path, "--doc", doc_n,
                  "--refresh-video", only, "--height", a.demo_height]
            if a.cookies:
                up += ["--cookies", a.cookies]
            print("  " + run(up).strip().replace("\n", "\n  "))
        picks = module_dir / "picks.json"
        fps = str(a.frame_fps)
        for sub in (["extract", "--frame-fps", fps],
                    ["dedup", "--threshold", "14", "--min-run", "2", "--frame-fps", fps],
                    ["sheets", "--min-run", "2", "--frame-fps", fps]):
            run([PY, HERE / "skilljar_frames.py", sub[0], module_dir,
                 "--only", only] + sub[1:])
        if picks.exists():
            run([PY, HERE / "skilljar_frames.py", "materialize", module_dir, picks,
                 "--only", only, "--max-px", a.fig_max_px, "--quality", a.fig_quality,
                 "--frame-fps", fps])
        else:
            names = ", ".join(f"L{L['ordinal']:02d} {L['title']}" for L in demos)
            print(f"  {n_demo} demo lecture(s) — {names}: "
                  f"review _sheets/ and write picks.json")

    run([PY, HERE / "skilljar_build_doc.py", module_dir, "--out", md])
    print("  " + run([PY, HERE / "maven_chapters.py", module_dir, md]).strip())
    ed = [PY, HERE / "maven_editorial.py", module_dir, md]
    if a.keep_prefixes:
        ed.append("--keep-prefixes")
    print("  " + run(ed).strip())

    own = module_dir / "editorial.py"
    if own.exists():
        run([PY, own, md])

    # References go in after the document-specific pass (which may add sections of its
    # own) and before --retoc, so the new ## lands in the Table of Contents. Every URL
    # is requested first; dead ones are reported and never written.
    refs = run([PY, HERE / "maven_references.py", module_dir, md]).strip()
    print("  " + (refs or "references: none"))

    run([PY, HERE / "skilljar_build_doc.py", "--retoc", md])

    terms = find_aux(module_dir, course_root, "emphasis_terms.json")
    cmd = [PY, HERE / "skilljar_emphasis.py", md]
    if terms:
        cmd += ["--terms", terms]
    emph = (run(cmd).strip().splitlines() or [""])[-1]

    subprocess.run(
        ["pandoc", "-f", "markdown-implicit_figures", md.name, "-s",
         "--embed-resources", "-H",
         str((ROOT / "Refs/formatted_transcript_style.html").resolve()),
         "--metadata", f"title={doc['title']}", "-o", html.name],
        cwd=out_dir, check=True)

    sums = find_aux(module_dir, course_root, "summaries.json")
    # h2 only: the h3s here are the publisher's chapter markers, far too fine-grained
    # to each want their own box.
    box_lines = (run([PY, HERE / "summary_boxes.py", "apply", html, sums,
                      "--levels", "h2"]).strip().splitlines()) if sums else []
    links = run([PY, HERE / "heading_backlinks.py", html]).strip()

    man = module_dir / "module_frames_manifest.json"
    n_figs = len(json.loads(man.read_text(encoding="utf-8"))) if man.exists() else 0
    tl = json.loads((module_dir / "module_timeline.json").read_text(encoding="utf-8"))
    mod = json.loads((module_dir / "module.json").read_text(encoding="utf-8"))
    body = md.read_text(encoding="utf-8")
    fails = verify(html, n_figs)

    for line in box_lines:
        print(f"  {line.strip()}")
    if not box_lines:
        print("  summaries: none (write summaries.json)")
    print(f"  {emph}")
    print(f"  {links.split(': ', 1)[-1]}")
    print(f"  {len(mod['lessons'])} lectures · {tl['words']:,} words · "
          f"{n_figs} figures · {html.stat().st_size/1e6:.2f} MB HTML")
    print(f"  verify: {'PASS' if not fails else 'FAIL — ' + '; '.join(fails)}")

    return {"doc": doc_n, "title": doc["title"], "lectures": len(mod["lessons"]),
            "duration_s": mod["duration_s"], "figures": n_figs,
            "words": tl["words"], "md": md, "html": html,
            "html_mb": html.stat().st_size / 1e6,
            "todos": body.count("TODO(editorial)"), "demos": n_demo,
            "verify": fails}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("catalog")
    ap.add_argument("--docs", default="all")
    ap.add_argument("--out-dir", default="Output/Formatted")
    ap.add_argument("--figures", choices=["auto", "slides-only", "none"], default="auto")
    ap.add_argument("--height", default="480",
                    help="video height to download; 480 is ample for slide alignment")
    ap.add_argument("--demo-height", default="1080",
                    help="height to re-fetch a demo lecture at, once alignment shows "
                         "the deck does not cover it and its figures must be frames")
    ap.add_argument("--dice-min", help="override maven_slide_times.DICE_MIN")
    ap.add_argument("--coverage-min", help="override the slides/demo cutoff")
    ap.add_argument("--frame-fps", default="1.0")
    ap.add_argument("--fig-max-px", default="1280")
    ap.add_argument("--fig-quality", default="80")
    ap.add_argument("--keep-prefixes", action="store_true")
    ap.add_argument("--cookies")
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--stop-after", type=int)
    a = ap.parse_args()

    cat_path = Path(a.catalog)
    cat = json.loads(cat_path.read_text(encoding="utf-8"))
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    available = [d["n"] for d in cat["documents"]]
    docs = parse_docs(a.docs, available)
    if a.stop_after:
        docs = docs[:a.stop_after]

    results = [build_one(cat_path, cat, n, out_dir, a) for n in docs]

    print("\n" + "=" * 92)
    print(f"{'#':>3}  {'Document':40} {'lect':>4} {'runtime':>8} {'figs':>5} "
          f"{'words':>7} {'MB':>5}  verify")
    print("-" * 92)
    for r in results:
        print(f"{r['doc']:>3}  {r['title'][:40]:40} {r['lectures']:>4} "
              f"{mmss(r['duration_s']):>8} {r['figures']:>5} {r['words']:>7,} "
              f"{r['html_mb']:>5.2f}  "
              + ("PASS" if not r["verify"] else "FAIL — " + "; ".join(r["verify"])))
    bad = [r for r in results if r["verify"]]
    print("-" * 92)
    print(f"{len(results)} document(s), {sum(r['figures'] for r in results)} figures, "
          f"{sum(r['words'] for r in results):,} words; "
          f"{len(results) - len(bad)} PASS / {len(bad)} FAIL")
    todo = [r for r in results if r["todos"]]
    if todo:
        print("TODO(editorial) left in: "
              + ", ".join(f"{r['doc']} ({r['todos']})" for r in todo))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
