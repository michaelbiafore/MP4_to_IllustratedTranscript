#!/usr/bin/env python3
"""
Assemble the module's formatted-transcript DRAFT Markdown in house style
(Notes/FormattedTranscript_Style.md), ready for the editorial pass.

What the script does (mechanical, repeatable):
  - header block with runtime, figure counts and figure provenance
  - Table of Contents with pandoc-safe anchors
  - one ## per lesson, paragraphs assembled from caption sentences
  - *[~MM:SS]* markers at ~5-minute intervals on the module ladder
  - figures from module_frames_manifest.json placed at their module time
  - lesson-page prose as "> **From the lesson page.**" blocks
  - a module downloads table
  - a Key Takeaways stub

What the script deliberately does NOT do (the editorial pass does):
  - invent ### subsection headings, bold key terms, pick pull-quotes
  - decide which lesson-page paragraphs add something the narration lacks
  - write the corrections list in the intro blockquote
  - fill in Key Takeaways

Usage:
    python scripts/skilljar_build_doc.py <module_dir> [--out PATH] [--title "..."]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PARA_WORDS = 95            # soft target before a paragraph break
PARA_WORDS_HARD = 170      # break regardless, so an unpunctuated run cannot grow forever
PARA_GAP_S = 2.0           # a pause this long starts a new paragraph
TS_INTERVAL_S = 300        # *[~MM:SS]* cadence

FILLER_RE = re.compile(
    r"\b(?:um|uh|erm)\b[,]?\s*", re.I)
DOUBLED_RE = re.compile(r"\b(\w+)(\s+\1\b)+", re.I)


def mmss(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def anchor(text: str) -> str:
    """pandoc 3.6.x: lowercase, punctuation dropped in place, whitespace runs -> one
    '-', dots/hyphens/underscores kept.

    Two details that are easy to get wrong, both verified against pandoc 3.6.4:
      - Dropped punctuation leaves NO separator: "Slash a/b" -> "slash-ab".
      - Runs of *whitespace* collapse to a single '-', but runs of literal '-' do not.
        "Step one - enable it" -> "step-one---enable-it", so a heading written with a
        spaced hyphen gets three of them. Collapsing here silently breaks every such
        TOC link.
    """
    s = text.lower()
    s = re.sub(r"[^a-z0-9 .\-_]", "", s)
    s = re.sub(r"\s+", "-", s.strip())
    # A leading digit makes pandoc drop everything before the first letter.
    m = re.search(r"[a-z]", s)
    return s[m.start():] if m and s[0].isdigit() else s


def alt_text(caption: str) -> str:
    """Escape a caption for use as markdown image alt text.

    Captions are generated from what is on the slide, and slides carry JSON and
    bracketed labels ("{\"matches\": [", "[KEY FINDINGS]"). An unescaped bracket ends
    the alt text early, so pandoc emits no <img> at all and the figure silently
    vanishes from the HTML while still looking correct in the Markdown.
    """
    return (caption.replace("\\", "")
                   .replace("[", r"\[")
                   .replace("]", r"\]"))


def load_corrections(module_dir: Path) -> list[dict]:
    """Caption-track corrections, declared in the document header.

    The official captions are human-made but still mis-render identifiers the
    speaker says aloud (boto3, us-west-2, converse_stream). Corrections live in
    <module_dir>/corrections.json as [{find, replace, note?, regex?}, ...] so the
    document can state exactly what was changed instead of silently editing.

    A course whose sections share one vocabulary can put the file at the course root
    instead; the module's own copy wins when both exist.
    """
    p = module_dir / "corrections.json"
    if not p.exists():
        p = module_dir.parent / "corrections.json"
    if not p.exists():
        return []
    out = []
    for c in json.loads(p.read_text(encoding="utf-8")):
        pattern = c["find"] if c.get("regex") else re.escape(c["find"])
        out.append({**c, "_re": re.compile(pattern, 0 if c.get("case") else re.I)})
    return out


def clean(text: str, corrections: list[dict] | None = None) -> str:
    # Corrections run FIRST. The doubled-word collapser below would otherwise eat a
    # legitimate repetition a correction is keyed on -- a spoken "zero zero three"
    # (the notebook 003_exercise) collapsed to "zero three" and the rule stopped
    # matching.
    for c in corrections or []:
        text = c["_re"].sub(c["replace"], text)
    text = FILLER_RE.sub("", text)
    text = DOUBLED_RE.sub(r"\1", text)
    # Caption tracks routinely leave a space before closing punctuation ("set a
    # reminder ."), because a cue boundary fell there. Typography, not an edit to
    # the words, so it is normalized here rather than declared as a correction.
    text = re.sub(r"\s+([,.!?;:])", r"\1", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    # Deliberately no capitalization here. With an unpunctuated caption track a
    # segment is a cue boundary, not a sentence, so forcing an initial capital puts
    # one mid-sentence. Paragraphs capitalize their own first letter instead.
    return text


def paragraphs(segments: list[dict], corrections: list[dict] | None = None) -> list[dict]:
    """Group sentence segments into paragraphs; keep each paragraph's start time."""
    out: list[dict] = []
    cur: list[str] = []
    start = None
    prev_end = None
    words = 0
    cur_src = None
    prev_txt = None
    for s in segments:
        txt = clean(s["text"], corrections)
        if not txt:
            continue
        # A caption track sometimes emits the same cue twice in a row. A speaker
        # almost never repeats a whole sentence verbatim back to back, so an exact
        # consecutive repeat of five words or more is the track, not the speaker.
        if prev_txt is not None and txt.lower() == prev_txt.lower() and len(txt.split()) >= 5:
            continue
        prev_txt = txt
        gap = (s["t"] - prev_end) if prev_end is not None else 0.0
        # Never let publisher narration and a machine-transcribed span share a
        # paragraph: the document attributes them differently, so the handover has
        # to fall on a paragraph boundary.
        src = s.get("src", "captions")
        if cur and src != cur_src:
            out.append({"t": start, "text": " ".join(cur), "src": cur_src})
            cur, words, start = [], 0, None
        cur_src = src
        # Only break where a sentence actually ends. With a punctuated caption track
        # every segment is a sentence and this is always true; with the unpunctuated
        # fallback a segment is a cue boundary, and breaking there splits a sentence
        # across two paragraphs. PARA_WORDS_HARD stops that from running away.
        ends_sentence = bool(cur) and re.search(r'[.!?]["\')\]]*$', cur[-1])
        if cur and (words >= PARA_WORDS_HARD
                    or ((words >= PARA_WORDS or gap >= PARA_GAP_S) and ends_sentence)):
            out.append({"t": start, "text": " ".join(cur), "src": cur_src})
            cur, words = [], 0
            start = None
        if start is None:
            start = s["t"]
        cur.append(txt)
        words += len(txt.split())
        prev_end = s.get("end", s["t"])
    if cur:
        out.append({"t": start, "text": " ".join(cur), "src": cur_src})
    for para in out:
        para["text"] = para["text"][:1].upper() + para["text"][1:]
    return out


def page_prose(page_md: str) -> str:
    """Strip the generated page.md header, keep the lesson's own body."""
    lines = page_md.splitlines()
    body: list[str] = []
    for ln in lines:
        if ln.startswith("# ") or ln.startswith("*Lesson page "):
            continue
        body.append(ln)
    return "\n".join(body).strip()


def build(module_dir: Path, out_path: Path, title: str | None = None) -> dict:
    module_dir = Path(module_dir)
    mod = json.loads((module_dir / "module.json").read_text(encoding="utf-8"))
    timeline = json.loads((module_dir / "module_timeline.json").read_text(encoding="utf-8"))

    man_path = module_dir / "module_frames_manifest.json"
    figures = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else []
    figs_by_lesson: dict[int, list[dict]] = {}
    for f in figures:
        figs_by_lesson.setdefault(f["lesson_ordinal"], []).append(f)
    for v in figs_by_lesson.values():
        v.sort(key=lambda f: (f["module_t"], f["figure_num"]))

    corrections = load_corrections(module_dir)

    dl_path = module_dir / "downloads" / "index.json"
    downloads = json.loads(dl_path.read_text(encoding="utf-8")) if dl_path.exists() else []

    doc_title = title or mod.get("title") or (
        f"{mod.get('course_title', '')}: {mod.get('section_title', '')}".strip(": "))
    rel_figs = f"../../{module_dir.as_posix()}/module_figs_filtered"

    n_page = sum(1 for f in figures if f["source"] == "page")
    n_video = sum(1 for f in figures if f["source"] == "video")

    L: list[str] = []
    L.append(f"# {doc_title}")
    L.append("")
    # Platform wording comes from module.json so the same builder serves Skilljar and
    # Udemy. A Udemy course's video is DRM-locked, so its figures come from the
    # publisher's slide PDF rather than from lesson pages or frames.
    platform = mod.get("platform", "skilljar")
    unit = "lectures" if platform in ("udemy", "maven") else "lessons"
    if platform == "maven":
        who = ", ".join(mod.get("instructors") or []) or mod.get("school") or ""
        L.append(f"**Source:** Maven cohort course — *{mod['course_name']}*"
                 + (f" ({who})" if who else "")
                 + f", {mod['cohort']} · document {mod['doc']}: {mod['title']} "
                 f"({len(mod['lessons'])} {unit})  ")
    elif platform == "udemy":
        where = (f"document {mod['document']} of the course"
                 if mod.get("document") else f"section {mod['section_index']}")
        L.append(f"**Source:** Udemy course — *{mod['course_title']}*, "
                 f"{where}: {mod['section_title']} "
                 f"({len(mod['lessons'])} {unit})  ")
    else:
        L.append(f"**Source:** Anthropic Partners Skilljar course — *{mod['course_title']}*, "
                 f"section {mod['section_index']}: {mod['section_title']} "
                 f"({len(mod['lessons'])} lessons)  ")
    L.append(f"**Runtime:** ~{mmss(mod['duration_s'])}  ")
    filled = [g for g in timeline["timeline"] if g.get("gapfill_s")]
    gap_words = sum(g["gapfill_words"] for g in filled)
    srcs = {l.get("caption_source") for l in mod["lessons"]} - {None}
    if platform == "maven":
        src_line = (f"**Transcript:** the publisher's own English caption track on each "
                    f"lecture, {timeline['segments']:,} segments / "
                    f"{timeline['words']:,} words")
    elif platform == "udemy":
        mix = []
        n_man = sum(1 for l in mod["lessons"] if l.get("caption_source") == "manual")
        n_auto = sum(1 for l in mod["lessons"] if l.get("caption_source") == "auto")
        if n_man:
            mix.append(f"{n_man} publisher-written")
        if n_auto:
            mix.append(f"{n_auto} Udemy auto-generated")
        which = f" ({', '.join(mix)})" if mix else ""
        src_line = (f"**Transcript:** the publisher's own English caption tracks"
                    f"{which}, {timeline['segments']:,} segments / "
                    f"{timeline['words']:,} words")
    else:
        src_line = (f"**Transcript:** official English caption tracks (JW Platform), "
                    f"{timeline['segments']:,} segments / {timeline['words']:,} words")
    if filled:
        src_line += (f" — of which {gap_words:,} words across {len(filled)} lesson(s) "
                     f"were machine-transcribed to cover spans the publisher's tracks "
                     f"omit (faster-whisper large-v3, marked *machine-transcribed*)")
    L.append(src_line + "  ")
    if figures:
        if platform == "maven":
            # Maven's video is unencrypted and renders the deck full-frame, so every
            # slide is matched to the second it went up. Saying "untimed" here, as the
            # Udemy path must, would understate what the reader is looking at.
            L.append(f"**Figures:** {len(figures)} — pages of the instructor's own "
                     f"slide decks, each placed at the moment it appears in the "
                     f"lecture video  ")
        elif platform == "udemy":
            # Describe the figures that are actually here. A whole-course lecture deck
            # really does carry every slide; a recap deck carries one card per teaching
            # lecture, and claiming otherwise over-sells what the reader is looking at.
            attrs = {f.get("attribution") for f in figures}
            if n_page and not n_video and attrs == {"course recap slides"}:
                what = (("a page" if len(figures) == 1 else "pages")
                        + " of the course's downloadable recap deck, captioned "
                        "individually below")
            elif n_page and not n_video:
                what = "every slide the instructor shows in these " + unit
            else:
                what = f"{n_video} from the lecture video, {n_page} from the slide deck"
            L.append(f"**Figures:** {len(figures)} — {what}  ")
        else:
            L.append(f"**Figures:** {len(figures)} — {n_video} from the lesson videos "
                     f"(timestamped), {n_page} from the lesson pages (marked *lesson page*)  ")
    if downloads:
        L.append(f"**Downloads:** {len(downloads)} course asset(s), listed below  ")
    gaps = [g for g in timeline["timeline"] if g.get("caption_gap_s")]
    # A lecture the platform publishes as a written PAGE has no caption track because
    # it has no narration, and `udemy_article_pages` puts its prose in the body. It is
    # not a defective source, and flagging it as one told the reader the document was
    # missing something it in fact carries in full.
    def _is_page(g: dict) -> bool:
        lj = module_dir / g.get("dir", "") / "lesson.json"
        if not lj.exists():
            return False
        return json.loads(lj.read_text(encoding="utf-8")).get("udemy_kind") == "article"

    missing = [g for g in timeline["timeline"]
               if not g["segments"] and not _is_page(g)]
    for g in gaps:
        L.append(f"**Incomplete source:** the publisher's caption track for "
                 f"*{g['title']}* stops at {mmss(g['caption_end_s'])} of "
                 f"{mmss(g['duration_s'])}, leaving {mmss(g['caption_gap_s'])} of that "
                 f"lesson uncaptioned  ")
    for g in missing:
        L.append(f"**Incomplete source:** *{g['title']}* has no caption track  ")
    # A gap-filled span is still a defective source -- declare it in the header even
    # though the narration is no longer missing, because its provenance differs.
    for g in filled:
        where = ("has no published caption track at all; the whole lesson"
                 if not g.get("has_captions") else
                 f"stops at {mmss(g['caption_end_s'])} of {mmss(g['duration_s'])}; "
                 f"{mmss(g['gapfill_from_s'])}–{mmss(g['duration_s'])}")
        L.append(f"**Machine-transcribed span:** the publisher's track for "
                 f"*{g['title']}* {where} was transcribed from the lesson audio with "
                 f"faster-whisper large-v3 ({g['gapfill_words']:,} words)  ")
    for g in [x for x in timeline["timeline"] if x.get("unpunctuated")]:
        L.append(f"**Unpunctuated source:** the caption track for *{g['title']}* carries "
                 f"no sentence punctuation ({g['punct_per_100w']} marks per 100 words "
                 f"against a 4-7 norm), so its sentence breaks follow the caption "
                 f"cue boundaries rather than the speaker's sentences  ")
    L.append("")
    if corrections:
        # Term-level fixes are listed; whole-sentence rewrites (punctuation restoration
        # on an unpunctuated track) are only counted, or the comment runs to pages.
        # A rule may carry "says": how a reader would write the spoken form. Without
        # it the header printed raw regex source, which tells the reader nothing.
        def _shown(c: dict) -> str:
            return c.get("says") or c["find"]
        terms = [c for c in corrections if len(_shown(c)) <= 40]
        long_ = len(corrections) - len(terms)
        note = "; ".join(f"{_shown(c)} -> {c['replace']}" for c in terms)
        if long_:
            note += (f"; plus {long_} whole-segment rewrites restoring sentence "
                     f"punctuation (see corrections.json)")
        L.append(f"<!-- CORRECTIONS applied (declare these in the intro blockquote): {note} -->")
    L.append("> TODO(editorial): one-paragraph intro blockquote. State that the narration comes "
             "from the publisher's own caption tracks rather than machine transcription, that "
             "timestamps mark a single continuous ladder across the module's lessons, which "
             "figures came from the lesson pages instead of the video and why, and the "
             "corrections listed in the comment above.")
    L.append("")
    L.append("---")
    L.append("")

    # ---- TOC -------------------------------------------------------------
    L.append("## Table of Contents")
    L.append("")
    for les in timeline["timeline"]:
        L.append(f"- [{les['title']}](#{anchor(les['title'])})")
    if downloads:
        L.append(f"- [Course Downloads](#{anchor('Course Downloads')})")
    L.append(f"- [Key Takeaways](#{anchor('Key Takeaways')})")
    L.append("")
    L.append("---")
    L.append("")

    # ---- body ------------------------------------------------------------
    next_ts = 0.0
    for les in timeline["timeline"]:
        lesson_dir = module_dir / les["dir"]
        L.append(f"## {les['title']}")
        L.append("")

        paras = paragraphs(les["segments"], corrections)
        figs = list(figs_by_lesson.get(les["ordinal"], []))
        fig_i = 0

        if not paras:
            L.append(f"*[~{mmss(les['offset_s'])}]*")
            L.append("")
            L.append("> TODO(editorial): this lesson has no caption track; source it from the "
                     "lesson page and say so.")
            L.append("")

        for p in paras:
            if p["t"] >= next_ts:
                # Label the paragraph with the LATEST boundary it has passed, not the
                # first one still pending. A lecture that contributes no narration --
                # an Article, whose "duration" is Udemy's reading-time estimate -- can
                # leave several 5-minute boundaries behind in a single step, and
                # printing the oldest of them put "*[~5:00]*" at the top of a lecture
                # that really begins at 34:54.
                while next_ts + TS_INTERVAL_S <= p["t"]:
                    next_ts += TS_INTERVAL_S
                L.append(f"*[~{mmss(next_ts if next_ts else p['t'])}]*")
                next_ts += TS_INTERVAL_S
            while fig_i < len(figs) and figs[fig_i]["module_t"] <= p["t"]:
                f = figs[fig_i]
                L.append(f"![Figure {f['figure_num']}: {alt_text(f['caption'])}]"
                         f"({rel_figs}/{f['filename']})")
                L.append("")
                L.append(f"*Figure {f['figure_num']} — {f['attribution']}*")
                L.append("")
                fig_i += 1
            L.append(p["text"])
            L.append("")

        while fig_i < len(figs):                      # trailing figures
            f = figs[fig_i]
            L.append(f"![Figure {f['figure_num']}: {alt_text(f['caption'])}]"
                         f"({rel_figs}/{f['filename']})")
            L.append("")
            L.append(f"*Figure {f['figure_num']} — {f['attribution']}*")
            L.append("")
            fig_i += 1

        page_md_path = lesson_dir / "page.md"
        if page_md_path.exists():
            prose = page_prose(page_md_path.read_text(encoding="utf-8"))
            if prose:
                L.append("<!-- LESSON PAGE SOURCE — editorial pass: keep only what the narration "
                         "does not already say, as \"> **From the lesson page.** …\" blocks, and "
                         "delete the rest of this comment block.")
                L.append("")
                L.append(prose)
                L.append("")
                L.append("-->")
                L.append("")

        nbs = [d for d in downloads if d["ordinal"] == les["ordinal"]]
        if nbs:
            names = ", ".join(f"`{d['file']}`" for d in nbs)
            L.append(f"<!-- NOTEBOOKS for this lesson: {names} — editorial pass: insert "
                     "final-state cells as fenced blocks where the video builds them "
                     "incrementally, attributed \"> **From the lesson notebook.** …\". -->")
            L.append("")

        L.append("---")
        L.append("")

    # ---- downloads -------------------------------------------------------
    if downloads:
        L.append("## Course Downloads")
        L.append("")
        L.append("| File | Lesson | Size |")
        L.append("|------|--------|------|")
        for d in sorted(downloads, key=lambda x: (x["ordinal"], x["file"])):
            L.append(f"| `{d['file']}` | {d['lesson_title']} | {d['bytes']:,} B |")
        L.append("")
        L.append(f"*Retrieved from the lesson pages; stored in "
                 f"`{(module_dir / 'downloads').as_posix()}`.*")
        L.append("")
        L.append("---")
        L.append("")

    L.append("## Key Takeaways")
    L.append("")
    L.append("| Concept | Summary |")
    L.append("|---------|---------|")
    L.append("| **TODO(editorial)** | One row per major theme. |")
    L.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(L).rstrip() + "\n", encoding="utf-8")

    return {"path": str(out_path), "title": doc_title, "lessons": len(timeline["timeline"]),
            "figures": len(figures), "page_figs": n_page, "video_figs": n_video,
            "downloads": len(downloads), "chars": out_path.stat().st_size}


# ---------------------------------------------------------------------------
# post-editorial helpers
# ---------------------------------------------------------------------------

def retoc(path: Path) -> int:
    """Rebuild the Table of Contents from the document's real ## / ### headings.

    The editorial pass adds ### subsections after the draft is generated, so the
    TOC is regenerated at the end rather than guessed up front.
    """
    text = path.read_text(encoding="utf-8")
    # The rule that closes the TOC has to be matched as a whole line. Splitting on the
    # bare substring "---" finds the one *inside* an anchor instead: a heading like
    # "Lab 1A - Build Your First Agent" slugs to "lab-1a---build-your-first-agent", so
    # the old TOC was only half-replaced and its tail survived as stray text.
    rule = re.compile(r"(?m)^---[ \t]*$")

    def after_rule(s: str) -> str:
        m = rule.search(s)
        return s[m.end():] if m else s

    body = after_rule(text.split("## Table of Contents", 1)[1])
    lines, in_code, in_comment = [], False, False
    for ln in body.splitlines():
        # Headings inside an HTML comment are not headings. The draft parks lesson-page
        # prose in a "<!-- LESSON PAGE SOURCE ... -->" block for the editorial pass, and
        # that prose carries its own ###. Pandoc drops the comment, so a TOC entry built
        # from one points at an id that never exists -- which is exactly what the
        # unresolved-anchor check in maven_course.verify reports.
        if in_comment:
            if "-->" in ln:
                in_comment = False
            continue
        if "<!--" in ln and "-->" not in ln.split("<!--", 1)[1]:
            in_comment = True
            continue
        if ln.startswith("```"):
            in_code = not in_code
        if in_code:
            continue
        if ln.startswith("## "):
            title = ln[3:].strip()
            lines.append(f"- [{title}](#{anchor(title)})")
        elif ln.startswith("### "):
            title = ln[4:].strip()
            lines.append(f"  - [{title}](#{anchor(title)})")
    toc = "## Table of Contents\n\n" + "\n".join(lines) + "\n\n---"
    head, _, rest = text.partition("## Table of Contents")
    after = after_rule(rest)
    path.write_text(head + toc + after, encoding="utf-8")
    return len(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the module's draft formatted transcript.")
    ap.add_argument("module_dir", nargs="?")
    ap.add_argument("--out", default=None)
    ap.add_argument("--title", default=None)
    ap.add_argument("--retoc", metavar="DOC",
                    help="Rebuild an existing document's TOC from its real headings "
                         "(run after the editorial pass adds ### subsections).")
    a = ap.parse_args()

    if a.retoc:
        n = retoc(Path(a.retoc))
        print(f"TOC rebuilt: {n} entries")
        return 0

    module_dir = Path(a.module_dir)
    mod = json.loads((module_dir / "module.json").read_text(encoding="utf-8"))
    if mod.get("file_stem"):
        default_name = mod["file_stem"] + "_FORMATTED_TRANSCRIPT.md"
    else:
        default_name = ("Skilljar_"
                        + re.sub(r"[^A-Za-z0-9]+", "_",
                                 f"{mod['course_title']} {mod['section_title']}").strip("_")
                        + "_FORMATTED_TRANSCRIPT.md")
    out = Path(a.out) if a.out else Path("Output/Formatted") / default_name
    res = build(module_dir, out, a.title)
    print(f"{res['path']}  ({res['chars']:,} bytes)")
    print(f"  {res['lessons']} lessons, {res['figures']} figures "
          f"({res['video_figs']} video / {res['page_figs']} page), "
          f"{res['downloads']} downloads")
    print("  next: editorial pass, then pandoc (see Notes/FormattedTranscript_Style.md §5)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
