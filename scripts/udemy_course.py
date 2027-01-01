#!/usr/bin/env python3
"""
Drive one Udemy document (or every document of a course) from catalog to verified,
portable HTML.

The chain, per document:

    udemy_fetch_doc        captions -> lesson.srt, Articles -> page.md, Resources
    udemy_pdf_slides       render   slide pages -> page_figs/
    skilljar_build_transcript       one monotonic timestamp ladder across the document
    udemy_pdf_slides       manifest module_figs_filtered/ + module_frames_manifest.json
    skilljar_build_doc              the draft
    udemy_editorial                 headings, intro blockquote, resources table
    <module>/editorial.py           document-specific decisions (Key Takeaways), if present
    skilljar_build_doc --retoc      TOC picks up the ### subsections
    skilljar_emphasis               bold/code vocabulary
    pandoc                          self-contained HTML
    summary_boxes apply             per-section summary boxes, if summaries.json exists
    heading_backlinks               every H2/H3 links back to the Table of Contents
    verify                          the Portability Mandate checks

Summaries are Claude's per-document judgement, like editorial.py: write
<module_dir>/summaries.json as {heading anchor: [bullet, ...]} and this step injects it.
Get the anchors from the built HTML with `summary_boxes.py anchors` — never derive them.
A document with no summaries.json still builds; the run table flags it.

corrections.json and emphasis_terms.json are looked up in the module directory first,
then at the course root, so a course-wide vocabulary can be written once and overridden
per document where a section needs different terms.

Usage:
    python scripts/udemy_course.py <catalog.json> --docs all|01,03-05 [--slides <pdf>]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
ROOT = HERE.parent


def run(cmd: list[str], quiet: bool = True) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=ROOT)
    if r.returncode != 0:
        sys.stderr.write(r.stdout or "")
        sys.stderr.write(r.stderr or "")
        raise SystemExit(f"FAILED: {' '.join(str(c) for c in cmd)}")
    return r.stdout or ""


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
        raise SystemExit(f"No such document(s): {', '.join(missing)}")
    return want


def find_terms(module_dir: Path, course_root: Path, name: str) -> Path | None:
    for p in (module_dir / name, course_root / name):
        if p.exists():
            return p
    return None


def verify(html: Path, n_figs: int) -> list[str]:
    """The Portability Mandate checks. Returns a list of failures (empty == pass)."""
    t = html.read_text(encoding="utf-8", errors="replace")
    bad = []
    n_data = t.count("data:image")
    if n_data != n_figs:
        bad.append(f"{n_data} embedded images, expected {n_figs}")
    if 'src=".."' in t or 'src="../' in t:
        bad.append("relative src= survived embedding")
    # An <a href> to the web is a hyperlink the reader clicks, not a fetch. Only a
    # subresource reference would break offline rendering.
    fetched = re.findall(r'(?:src|@import|<link[^>]*href)="https?://[^"]*"', t)
    if fetched:
        bad.append(f"{len(fetched)} fetched external subresource(s)")
    # A seeded summaries.json ships its placeholders straight into the page unless
    # something checks; the run table's "summaries" column only counts boxes.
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
    # Every section heading links back to the TOC — all of them except the TOC itself,
    # which must not link to itself.
    n_heads = len(re.findall(r'<h[23] id=', t))
    n_links = t.count('class="toclink"')
    if n_heads and n_links != n_heads - 1:
        bad.append(f"{n_links} TOC backlinks, expected {n_heads - 1}")
    return bad


def build_doc(cat_path: Path, cat: dict, doc_n: str, pdf: Path | None,
              out_dir: Path, cookies: str | None = None,
              no_resume: bool = False, figures: str = "pdf",
              video_quality: str = "1", frame_fps: float = 1.0,
              min_run: int = 2, keep_prefixes: bool = False,
              fig_max_px: int = 1280, fig_quality: int = 80,
              slide_fmt: str = "png", slide_px: int = 1280,
              slide_quality: int = 75, practice_repo: Path | None = None) -> dict:
    course_root = cat_path.parent
    doc = next(d for d in cat["documents"] if d["n"] == doc_n)
    module_dir = course_root / f"{doc['n']}_{doc['slug']}"
    title = doc["title"]
    stem = doc["file_stem"]
    md = out_dir / f"{stem}_FORMATTED_TRANSCRIPT.md"
    html = out_dir / f"{stem}_FORMATTED_TRANSCRIPT.html"

    print(f"\n=== Doc {doc_n}: {title} " + "=" * max(0, 46 - len(title)))

    fetch_cmd = [PY, str(HERE / "udemy_fetch_doc.py"), str(cat_path), "--doc", doc_n]
    if cookies:
        fetch_cmd += ["--cookies", cookies]
    if no_resume:
        fetch_cmd += ["--no-resume"]
    if figures == "video":
        fetch_cmd += ["--video", video_quality]
    run(fetch_cmd)
    if figures == "pdf" and pdf:
        run([PY, str(HERE / "udemy_pdf_slides.py"), "render", str(pdf),
             str(course_root / "pdf_map.json"), str(module_dir),
             "--width", str(slide_px), "--fmt", slide_fmt,
             "--quality", str(slide_quality)])
    run([PY, str(HERE / "skilljar_build_transcript.py"), str(module_dir),
         "--timestamps", "module"])
    if figures == "pdf" and pdf:
        run([PY, str(HERE / "udemy_pdf_slides.py"), "manifest", str(module_dir)])

    # Video figures: the candidate pass is cheap and idempotent, so it runs every
    # time; materialize only once a human has written picks.json. A first run
    # therefore produces the contact sheets to review, and the second the figures.
    picks = module_dir / "picks.json"
    if figures == "video":
        fps, mr = str(frame_fps), str(min_run)
        run([PY, str(HERE / "skilljar_frames.py"), "extract", str(module_dir),
             "--frame-fps", fps])
        run([PY, str(HERE / "skilljar_frames.py"), "dedup", str(module_dir),
             "--threshold", "14", "--min-run", mr, "--frame-fps", fps])
        run([PY, str(HERE / "skilljar_frames.py"), "sheets", str(module_dir),
             "--min-run", mr, "--frame-fps", fps])
        if picks.exists():
            run([PY, str(HERE / "skilljar_frames.py"), "materialize", str(module_dir),
                 str(picks), "--max-px", str(fig_max_px),
                 "--quality", str(fig_quality), "--frame-fps", fps])
        else:
            print("  figures: none yet — review _sheets/ and write picks.json")
    run([PY, str(HERE / "skilljar_build_doc.py"), str(module_dir), "--out", str(md)])
    ed = [PY, str(HERE / "udemy_editorial.py"), str(module_dir), str(md)]
    if keep_prefixes:
        ed.append("--keep-prefixes")
    run(ed)


    # A lecture Udemy publishes as an article has no narration; its page text is the
    # lecture, so it goes into the body rather than staying parked in a comment.
    pages_line = run([PY, str(HERE / "udemy_article_pages.py"),
                      str(module_dir), str(md)]).strip()
    # A hands-on demo under DRM can carry no figure at all. The zip the course attaches
    # to it is what the screen was showing, so it is inlined in place of the marker.
    demo_line = run([PY, str(HERE / "udemy_demo_code.py"),
                     str(module_dir), str(md)]).strip()
    # Same argument one level up: where a course ships ONE repository for all its
    # hands-on lectures instead of a zip per lecture, the file a lecture is recorded
    # against is what its screen was showing.
    if practice_repo:
        print(run([PY, str(HERE / "udemy_practice_repo.py"),
                   str(module_dir), str(md), str(practice_repo)]).rstrip())

    own = module_dir / "editorial.py"
    if own.exists():
        run([PY, str(own), str(md)])
    run([PY, str(HERE / "skilljar_build_doc.py"), "--retoc", str(md)])

    terms = find_terms(module_dir, course_root, "emphasis_terms.json")
    cmd = [PY, str(HERE / "skilljar_emphasis.py"), str(md)]
    if terms:
        cmd += ["--terms", str(terms)]
    emph = run(cmd).strip().splitlines()[-1:] or [""]

    subprocess.run(
        ["pandoc", "-f", "markdown-implicit_figures", md.name, "-s", "--embed-resources",
         "-H", str((ROOT / "Refs/formatted_transcript_style.html").resolve()),
         "--metadata", f"title={title}", "-o", html.name],
        cwd=out_dir, check=True)

    # Per-section summary boxes. Authored per document (see summaries.json), looked up
    # like the other vocabulary files so a course-wide file can be overridden per doc.
    sums = find_terms(module_dir, course_root, "summaries.json")
    # Keep every line: after the count, `apply` may warn that a section got no box.
    box_lines: list[str] = []
    if sums:
        box_lines = run([PY, str(HERE / "summary_boxes.py"), "apply",
                         str(html), str(sums)]).strip().splitlines()
    boxes = box_lines[0] if box_lines else ""

    # Heading -> TOC backlinks. Unconditional: needs no per-document input, and a long
    # document is hard to navigate without it.
    links = run([PY, str(HERE / "heading_backlinks.py"), str(html)]).strip()

    man = module_dir / "module_frames_manifest.json"
    n_figs = len(json.loads(man.read_text(encoding="utf-8"))) if man.exists() else 0
    tl = json.loads((module_dir / "module_timeline.json").read_text(encoding="utf-8"))
    mod = json.loads((module_dir / "module.json").read_text(encoding="utf-8"))
    todos = md.read_text(encoding="utf-8").count("TODO(editorial)")
    fails = verify(html, n_figs)

    res = {
        "doc": doc_n, "title": title, "lectures": len(mod["lessons"]),
        "duration_s": mod["duration_s"], "figures": n_figs,
        "segments": tl["segments"], "words": tl["words"],
        "md": md, "html": html, "html_mb": html.stat().st_size / 1e6,
        "todos": todos, "verify": fails, "summaries": boxes,
        "takeaways": "## Key Takeaways" in md.read_text(encoding="utf-8")
                     and "TODO" not in md.read_text(encoding="utf-8").split("## Key Takeaways")[1],
    }
    for line in (pages_line, demo_line):
        for sub in line.splitlines():
            if sub.strip():
                print(f"  {sub.strip()}")
    print(f"  {emph[0]}")
    if box_lines:
        for line in box_lines:
            print(f"  {line.strip()}")
    else:
        print("  summaries: none (write summaries.json)")
    print(f"  {links.split(': ', 1)[-1]}")
    print(f"  {res['lectures']} lectures · {res['words']:,} words · {n_figs} figures · "
          f"{res['html_mb']:.2f} MB HTML")
    print(f"  verify: {'PASS' if not fails else 'FAIL — ' + '; '.join(fails)}"
          + (f" · {todos} TODO(editorial) left" if todos else ""))
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("catalog")
    ap.add_argument("--docs", default="all")
    ap.add_argument("--slides")
    ap.add_argument("--out-dir", default="Output/Formatted")
    ap.add_argument("--cookies", help="cookie file; default is the Cookies/ search order")
    ap.add_argument("--no-resume", action="store_true",
                    help="re-fetch every lecture instead of reusing lesson.json on disk")
    ap.add_argument("--figures", choices=["pdf", "video", "none"], default="pdf",
                    help="pdf: cut the course slide PDF (DRM'd video). "
                         "video: download the progressive MP4 and frame it. "
                         "none: text only")
    ap.add_argument("--video-quality", default="1", help="stream_urls label; 1 == 1080p")
    ap.add_argument("--frame-fps", type=float, default=1.0)
    ap.add_argument("--min-run", type=int, default=2)
    # These decks are light-on-dark with a photographic texture, so they cost far
    # more JPEG bits than the flat vector slides a PDF deck renders. 1100px/q70
    # keeps a 60-figure document near the ~5 MB this repo's documents top out at.
    ap.add_argument("--fig-max-px", type=int, default=1280)
    ap.add_argument("--fig-quality", type=int, default=80)
    # Slide renders are a separate budget from video frames. See render_pages():
    # a deck whose pages are photographs of slides needs webp, not a palette.
    ap.add_argument("--slide-fmt", choices=["png", "webp"], default="png")
    ap.add_argument("--slide-px", type=int, default=1280)
    ap.add_argument("--slide-quality", type=int, default=75)
    ap.add_argument("--practice-repo",
                    help="a cloned practice repository whose README lesson table maps "
                         "hands-on lectures to the files they are recorded against "
                         "(see udemy_practice_repo.py)")
    ap.add_argument("--keep-prefixes", action="store_true",
                    help="keep a lecture heading's 'Topic: ' prefix (see udemy_editorial)")
    a = ap.parse_args()

    cat_path = Path(a.catalog)
    cat = json.loads(cat_path.read_text(encoding="utf-8"))
    avail = [d["n"] for d in cat["documents"]]
    docs = parse_docs(a.docs, avail)
    pdf = Path(a.slides) if a.slides else None
    if pdf is not None and pdf.is_dir():
        # A per-section deck set: pdf_map.json names the deck per segment, so the
        # path passed here is only a fallback. Hand render the directory; deck_for()
        # never falls back when every entry carries its own "pdf".
        print(f"[slides] per-section deck set: {len(list(pdf.glob('*.pdf')))} PDFs "
              f"in {pdf}")
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    results = [build_doc(cat_path, cat, n, pdf, out_dir, a.cookies, a.no_resume,
                         a.figures, a.video_quality, a.frame_fps, a.min_run,
                         a.keep_prefixes, a.fig_max_px, a.fig_quality,
                         a.slide_fmt, a.slide_px, a.slide_quality,
                         Path(a.practice_repo) if a.practice_repo else None)
               for n in docs]

    print("\n" + "=" * 78)
    print(f"{'doc':<4}{'title':<42}{'lec':>4}{'words':>8}{'figs':>6}{'MB':>7}  verify")
    for r in results:
        print(f"{r['doc']:<4}{r['title'][:40]:<42}{r['lectures']:>4}{r['words']:>8,}"
              f"{r['figures']:>6}{r['html_mb']:>7.2f}  "
              f"{'PASS' if not r['verify'] else 'FAIL'}"
              + ("" if r["takeaways"] else "  (takeaways TODO)")
              + ("" if r["summaries"] else "  (summaries TODO)"))
    tot_w = sum(r["words"] for r in results)
    tot_f = sum(r["figures"] for r in results)
    tot_m = sum(r["html_mb"] for r in results)
    print(f"{'':46}{sum(r['lectures'] for r in results):>4}{tot_w:>8,}{tot_f:>6}{tot_m:>7.2f}")
    return 0 if all(not r["verify"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
