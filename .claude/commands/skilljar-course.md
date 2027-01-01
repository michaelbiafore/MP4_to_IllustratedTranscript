# Skilljar Course → Illustrated Formatted Transcript

Turn one **module (section) of a Skilljar course** into a polished, self-contained
**formatted transcript** (Markdown + portable HTML) with the genuinely interesting
screenshots inserted as figures.

Nothing is screen-recorded and nothing is machine-transcribed. The platform hands over
better sources than a capture ever could:

- the **whole ordered curriculum** from a single page fetch (no clicking "Next"),
- the **native 1920×1080 lesson video**, *downloaded* from JW Platform rather than
  screen-recorded — see [Where the lesson video actually comes from](#where-the-lesson-video-actually-comes-from),
- the publisher's **official English caption track** (no Whisper artifacts),
- the **lesson page** prose and its figures at native resolution (no print-to-PDF),
- every **lesson attachment** (notebooks, data files) via its signed download link.

Full design rationale, with the probe evidence behind each claim:
`plans/PLAN_Skilljar_to_FormattedTranscript_01.md`.

**Arguments**: $ARGUMENTS

## Argument Parsing

Parse as: `<course-or-lesson-url> [--module <id|"Section Title"|N>] [--quality 1080|720|480]
[--frame-fps N] [--timestamps module|lesson] [--include-quiz] [--min-run K] [--title "..."]
[--no-cleanup] [--no-resume]`

- **url** (required): any lesson URL, e.g.
  `https://anthropic-partners.skilljar.com/claude-in-amazon-bedrock/276716`, or a bare
  course URL.
- **--module**: a lesson id (→ the section containing it), a section title, or a 1-based
  section index. **Default:** the section containing the lesson named in the URL. With a
  bare course URL and no `--module`, print the section tree and stop.
- **--quality**: HLS rendition height. Default **1080**.
- **--frame-fps**: frame sampling rate on native 1× video. Default **1** (one frame per
  real second).
- **--timestamps**: `module` (one monotonic ladder across the module, default) or `lesson`.
- **--include-quiz**: keep `lesson-quiz` lessons. Default: skip them.
- **--min-run**: dedup run length floor for curation candidates. Default **2**; use **3**
  on a screencast with heavy live typing at 1 fps (see Phase 2).
- **--frame-fps 2** is the setting to reach for when the module must not miss a slide;
  pair it with `--min-run 2`. Phase 2 has the measured trade-off.

**Credentials:** `Cookies/cookies_skilljar.json` or `Cookies/<host>_cookies.json`
(Cookie-Editor JSON array, or a Playwright `storage_state`). Only `sj_sessionid` and
`sj_csrftoken` matter. Video and attachment CDNs need no cookies.

---

## Where the lesson video actually comes from

**This is the single thing that makes the command worth having, so it is worth
understanding before running it.** The lesson MP4 is *downloaded from the platform's
CDN*, at the resolution the instructor published. It is not screen-recorded, and no
recorder (EaseUS or otherwise) is involved at any point.

### The chain, in four steps

**1. The player config is in the lesson page HTML, in plain text.** Skilljar plays
lessons through **JW Platform**, and the lesson page hands you the media id:

```html
<script>
    videoJsArgs.assetJWPlayerUrl = "//content.jwplatform.com/players/fHW3vrEe-Akyo8gQO.js";
    videoJsArgs.assetJWPlayerDivId = "botr_fHW3vrEe_Akyo8gQO_div";
</script>
```

`fHW3vrEe` is the media id; the second token is the player id and is not needed.

**2. That media id opens a manifest that needs no cookies at all.**

```bash
curl -s https://cdn.jwplayer.com/v2/media/fHW3vrEe
```

```
title:    "001 - Accessing the API.mp4"      <- the instructor's own filename
duration: 151
sources:  https://cdn.jwplayer.com/manifests/fHW3vrEe.m3u8      (HLS, all variants)
          https://cdn.jwplayer.com/videos/fHW3vrEe-B9NwIVRu.mp4   180p
          https://cdn.jwplayer.com/videos/fHW3vrEe-muagBOKI.mp4   270p
          https://cdn.jwplayer.com/videos/fHW3vrEe-4Xe8IV8X.mp4   406p
          https://cdn.jwplayer.com/videos/fHW3vrEe-m7ew0xq8.mp4   720p
          https://cdn.jwplayer.com/videos/fHW3vrEe-hFUVmOoC.mp4  1080p
          https://cdn.jwplayer.com/videos/fHW3vrEe-eNgUZBQ2.m4a  audio only
tracks:   https://cdn.jwplayer.com/tracks/XTHklR8u.srt          captions, English
          ... French, German, Japanese, Korean, Portuguese, Spanish
```

The session cookies are needed only to read the **lesson page** that reveals the media
id. The media itself is served openly.

**3. The progressive MP4 URLs are 403 — use the HLS manifest.** Fetching any
`cdn.jwplayer.com/videos/*.mp4` directly returns `403 Forbidden`, with or without a
`Referer` or `Origin` header. This has been tested; do not waste time on it. The HLS
manifest beside them is open and resolves to signed CloudFront variant playlists, so:

```bash
# list the variants first -- format ids are per-video, never hard-code one
uv run python -m yt_dlp -F "https://cdn.jwplayer.com/manifests/fHW3vrEe.m3u8"
#   230  mp4  1920x1080  30 | ~4.14MiB  230k m3u8 | avc1.640028  mp4a.40.2

uv run python -m yt_dlp -f 230 --no-progress \
    -o lesson.%(ext)s "https://cdn.jwplayer.com/manifests/fHW3vrEe.m3u8"
```

`scripts/skilljar_fetch_video.py` does this for you: it resolves the format list, picks
the `m3u8` variant whose height matches `--quality` (falling back downward), downloads,
remuxes to MP4, and asserts the result is within ±2 s of the manifest duration. It
selects **only `m3u8` variants** — the `https` progressive entries in the same list are
the 403 URLs from step 3 and will fail if chosen. **Always pass `--no-progress`**:
yt-dlp's default writer emits thousands of carriage-return lines that flood a tool
transcript.

**4. Captions come from the same manifest.** The English `.srt` track is downloaded
beside the video, which is why faster-whisper never runs (see Phase 1).

### What the result looks like

Per lesson, roughly 10 seconds of wall clock:

```
L01_276716_accessing-the-api/lesson.mp4    1920x1080  h264/aac   2:32    4.3 MB
L02_276719_making-a-request/lesson.mp4     1920x1080  h264/aac   7:35   18.1 MB
L03_276722_multi-turn-conversations/...    1920x1080  h264/aac   9:06   25.6 MB
```

A 69-minute module is ~195 MB and takes about five minutes end to end, against
69 minutes of real-time capture.

### Why this matters beyond convenience

Every defect the old screen-recording workflow had to work around is simply absent:

| Screen-recording problem | Status here |
|---|---|
| Player chrome over every slide | Gone — the frames are the published video |
| 2× capture → chipmunk audio needing `atempo` repair | Gone — native 1× |
| Whisper mangling (`CloudCode`, `NCP`, `CadQuery`) | Gone — publisher's caption track |
| VAD dropping words during silent typing | Gone |
| Capture that stops early or corrupts its tail | Gone, and duration is asserted against the manifest |
| Re-encoding loss on slides | Gone — original H.264 at 1920×1080 |

The JW title also carries the instructor's own ordinal (`001 - …`, `05 - 002 - …`),
which is a free cross-check on catalog ordering.

### Caveats

- **This is JW Platform's shape.** It holds for any Skilljar course on the same player.
  A course on a different host needs the discovery step redone — `skilljar_fetch_lesson.py`
  tries the `assetJWPlayerUrl` regex, then the `botr_<id>_` div id, then any
  `cdn.jwplayer.com/(v2/media|manifests)/<id>` reference, and a Playwright
  response-sniffing pass is the documented last resort.
- **A lesson may legitimately have no video** (`lesson-modular`). That is recorded as
  `video: null` and reported, not treated as a failure.
- **Entitlement.** This fetches course material the user is licensed to access, using
  their own credentials, for their own study. Output stays local; nothing is
  redistributed. Do not point the command at content the user has no entitlement to.

---

## Phase 1 — Fetch everything (one command)

```bash
.venv/Scripts/python.exe scripts/skilljar_fetch_module.py "<url>" \
    --module "<spec>" --quality 1080 --timestamps module
```

Does catalog → lesson pages → videos + captions → module transcript, sequentially and
politely, resuming anything already on disk. Writes:

```
Input/skilljar/{course}/catalog.json, chatdata.json
Input/skilljar/{course}/{module}/
    downloads/                    ALL module attachments, flat, + index.json
    L01_<id>_<slug>/              page.html page.md page_figs/ lesson.mp4 lesson.srt ffprobe.json
    module_RAW_TRANSCRIPT.txt     [M:SS] text, one sentence per line, ## LESSON markers
    module_timeline.json          per-lesson offsets + the segment list
    module.json
```

Then index the notebooks:

```bash
.venv/Scripts/python.exe scripts/skilljar_notebooks.py <module_dir>
```

**Check before going on.** `skilljar_build_transcript.py` prints a per-lesson line and
flags two defects that are **common, not hypothetical** — across 30 lessons of this
course, three tracks were truncated and one was unpunctuated:

| Flag | Meaning | What to do |
|---|---|---|
| `** captions stop at M:SS of M:SS **` | The publisher's caption file ends before its own video does. Confirm with a fresh download — it has always been the source, not the fetch. | Fill the gap from the lesson page and mark it inline. `skilljar_build_doc.py` adds an **Incomplete source:** header line automatically. |
| `** caption track carries no sentence punctuation **` | Measured as sentence-ending marks per 100 words; the norm is 4-7, and a bad track reads under 1.5. Left alone it collapses a five-minute lesson into six enormous "sentences". | The transcript builder falls back to cue-boundary segmentation so the text is at least readable. Restore the sentence breaks in `corrections.json` as whole-segment rewrites; a **Unpunctuated source:** header line is added automatically. |

Also confirm every lesson's video duration matches its JW manifest, and note its caption
cue count.

### Capturing the lesson pages as PDFs

Optional, but cheap and worth having as an archival record of what the pages said on
the day — and as a cross-check that the Markdown extractor dropped nothing:

```bash
.venv/Scripts/python.exe scripts/skilljar_page_pdf_live.py <module_dir> <module_dir>/page_pdfs_live
.venv/Scripts/python.exe scripts/skilljar_export_pdfs.py   <module_dir> <module_dir>/page_pdfs
```

- **`skilljar_page_pdf_live.py`** prints each page as the browser renders it, walking
  the course's own **Next** control from the module's first lesson. The footer control
  carries no `href` — it is `onmouseup="onNextLessonClick('/course/276719', event)"` —
  so the walker reads that attribute. The walk stops at the module boundary and reports
  whether the chain visited exactly the lessons `module.json` lists, in order, which is
  an independent confirmation of the catalog.
- **`skilljar_export_pdfs.py`** rebuilds a clean PDF from the extracted `page.md` plus
  its figures: no nav chrome, no cookie banner, no network dependency. It also copies
  the module's attachments alongside.

A lesson page with no written content beyond its video is reported, not treated as a
failure — the three exercise lessons in *Working with the API* are all video-only, and
their briefs come from video frames instead.

Whatever those pages say that the narration does not belongs in the document as
`> **From the lesson page.** …` (Phase 3), not left sitting in a PDF nobody opens.

---

## Phase 2 — Figures

> **If the module contains a live coding walkthrough, read
> [Reference — making sure the code is actually illustrated](#reference-making-sure-the-code-is-actually-illustrated)
> before running any of this, and use `--frame-fps 2`.** The steps below are the
> general path; a module where the instructor works in a notebook needs the extra
> screen-type / coverage-gate pass, because dedup-and-review alone has already shipped
> one document with a 2.5-minute notebook walkthrough and no notebook in it.

```bash
.venv/Scripts/python.exe scripts/skilljar_frames.py extract <module_dir> --frame-fps 1
.venv/Scripts/python.exe scripts/skilljar_frames.py dedup   <module_dir> --threshold 14 --min-run 3 --frame-fps 1
.venv/Scripts/python.exe scripts/skilljar_frames.py sheets  <module_dir> --min-run 3 --frame-fps 1
```

Two calibration points, both from real runs:

| Module | Sampling | Frames | Runs | Candidates | Sheets |
|---|---|---|---|---|---|
| Working with the API, 69 min | `--frame-fps 1 --min-run 3` | 4,158 | 1,021 | 334 | 12 |
| Prompt evaluations, 42 min | `--frame-fps 2 --min-run 2` | 5,034 | 946 | 456 | 16 |
| Prompt engineering, 34 min | `--frame-fps 2 --min-run 2` | 4,115 | 549 | 288 | 10 |

**Raise `--frame-fps` to 2 when missing a slide would be worse than reviewing more
sheets.** At 2 fps a `--min-run` of 2 still means a full second of stability, so
mid-animation frames are filtered while brief reveals survive. The cost is real but
bounded: most of the extra candidates are keystroke-level typing that the notebook
supersedes, and they are quick to reject on a contact sheet. At 1 fps use
`--min-run 3` for heavy live typing, 2 for a pure-slides module.

Pass the **same `--frame-fps` to all three** — `sheets` uses it to turn a frame index
back into a real timestamp, and a mismatch silently mislabels every figure.

`dedup` keeps the **last** frame of each static run — the settled, fullest state of an
animated build. `sheets` merges both figure sources into contact sheets in
`<module_dir>/_sheets/`:

- `pagefigs_NN.jpg` — the lesson-page images, labelled `pf_<lesson>_<n>`, with
  `SAME AS pf_…` in red where a later lesson re-shows an earlier lesson's slide. The
  publisher re-exports the same diagram with different bytes, so the MD5 dedup in
  `skilljar_fetch_lesson.py` does not catch it and a pHash pass does (an identical
  re-export scores 0). The Prompt evaluations module had three.
- `sheet_NN.jpg` — video candidates in module-time order, labelled
  `L03#412  7:21` with a second line carrying `run N`, a `~cell N` notebook hint where
  one aligns, and `DUP pf_… d26` in red where the frame collides with a page image, with the pHash
  distance that triggered it.

**The `--dup-threshold` is 40, and that number was measured, not guessed.** A page PNG
and the same slide in the video land **14–36** apart on a 256-bit pHash (rescaling plus
H.264 costs that much); genuinely different screens sit at **90+**. The comparison is
restricted to the same lesson. Re-measure if a course's slides look different.

**Two things the hashes cannot do for you, so look for them by eye:**

1. **A video frame re-showing an earlier lesson's slide is not flagged**, because the
   video comparison is same-lesson only. In Prompt evaluations, one L03 frame was a
   re-show of an L02 workflow slide and only the eye caught it.
2. **The same slide exported at a different crop scores far apart.** Two figures that
   were visually identical but framed differently measured **100** — well past any
   sane threshold. Low distance is good evidence of a duplicate; high distance is *not*
   evidence of difference.

### The review gate — do this by eye, every time

On a coding module, review the **proposal** rather than all 700 candidates, on sheets
big enough to read the code: see
[Reviewing and captioning at a resolution you can actually read](#reviewing-and-captioning-at-a-resolution-you-can-actually-read).

**Read every sheet.** Confirm candidates at full resolution before keeping them
(`<module_dir>/L*/figs/frame_NNNNN.jpg`). Keep a frame only if it is unique and
informative. Drop it if it is:

1. a human or body part,
2. a duplicate of a screen already kept,
3. a **partial reveal** of something shown more completely later — of eight frames of one
   slide, keep the one with every label revealed,
4. a logo, ad, or end card.

**Sourcing rule.** Page images are canonical for anything that exists as a page asset:
publisher PNGs at native resolution, never re-encoded through H.264. Video frames
contribute what the page cannot — notebook and terminal states, live API responses,
rendered UIs, slides on no page, title cards. A `DUP` flag means prefer the page copy,
**unless** the frame carries an annotation layer the page lacks (a hover popup, a
highlighted line); that exception is a human call.

**Notebooks help here.** `downloads/notebooks.json` holds every cell's source. Use it to
write captions that name what is actually on screen — "defines `stream_response`, printing
each `content_block_delta`" rather than "a streaming function" — and to settle two frames
of the same cell differing by one line. The `~cell N` hint is a hint; confirm it.

Write picks as `[[ref, "caption"], …]` in document order, where `ref` is `L03#412` or
`pf_276719_01`. Captions must be concrete — what is on screen, what command, what value —
never "Screenshot at 12:00".

```bash
.venv/Scripts/python.exe scripts/skilljar_frames.py materialize <module_dir> picks.json \
    --max-px 1280 --quality 80
```

The 1280 px downscale is **mandatory**, not optional: budget ≈ 1.4 × the figure-set size
for the final HTML, and 1920 px figures blow past what email will carry. Lesson-page
figures are saved as 256-colour PNG — they are flat vector art, so quantizing is visually
lossless and far smaller than truecolour (on the pilot it took the figure set from
7.09 MB to 4.47 MB, and the finished HTML to 6.1 MB). Figures are numbered in **document
order**, which is module-time order, not pick order.

---

## Phase 3 — Document

```bash
.venv/Scripts/python.exe scripts/skilljar_build_doc.py <module_dir>
```

Writes a **draft** to `Output/Formatted/Skilljar_<Course>_<Module>_TRANSCRIPT.md`
with the header block, TOC, one `##` per lesson, paragraphs assembled from caption
sentences, `*[~MM:SS]*` markers every ~5 minutes on the module ladder, figures at their
module time, a downloads table, and `TODO(editorial)` markers.

Before the editorial pass, survey the captions for mis-rendered identifiers and record
them in `<module_dir>/corrections.json` as `[{"find": ..., "replace": ..., "note": ...}]`
(add `"regex": true` for a pattern, `"case": true` for case-sensitive). Corrections are
applied **before** filler-stripping and doubled-word collapsing, so a rule may safely be
keyed on a legitimate repetition — a spoken "zero zero three" (the notebook
`003_exercise`) is collapsed to "zero three" if the order is reversed. `skilljar_build_doc.py` applies them and lists them
in a comment for the intro blockquote, so every change to the instructor's words is
declared rather than silent. The pilot needed 17: `Bodo3` → boto3, `Betterock` → Bedrock,
`Bactics` → backticks, `con verse` → converse, `tem perature` → temperature, and so on.
**The official captions are human-made but not clean** — do not skip this.

### The editorial pass — the part that is not mechanical

Work through the draft and:

- **Write the intro blockquote.** Say that the narration is the publisher's own caption
  track rather than machine transcription; that timestamps form one continuous ladder
  across the module's lessons; which figures came from lesson pages and why some therefore
  carry no timestamp; and any corrections made. Name any lesson missing video or captions.
- **Add `###` subsections** where a lesson changes topic. **Do not number headings** — a
  leading digit makes pandoc drop everything before the first letter — and keep em dashes
  out of headings (they produce doubled hyphens).
- **Bold** tools, commands, product names, key terms. Pull memorable lines into `>`
  blockquotes. Turn enumerations into bullet lists. Use `` `code` `` for literal
  identifiers.
- **Fold in the lesson pages.** Each lesson's `page.md` is embedded in the draft inside an
  HTML comment. Keep only what the narration does not already say, as
  `> **From the lesson page.** …`, then delete the comment block. These pages are real
  documents — headings, code, figures — and routinely carry facts the instructor never
  says aloud.
- **Fold in the notebooks** where the video builds code incrementally: insert the
  final-state cell as a fenced block attributed `> **From the lesson notebook.** …`, and
  drop the half-typed frames it supersedes. Notebook `outputs[]` are the author's run, not
  the recording — use them only where the video shows no result, and say so.
- **`chatdata.json`** (academy-wide `<note>`/`<transcript>` summaries, read by title) is a
  terminology oracle and gap-filler only. It is paraphrase, not narration: never quote it
  as the instructor's words. Attribute as `> **From the course notes.** …`.
- **Fill in Key Takeaways** — one row per major theme.

Write the pass as a script in the module directory (`<module_dir>/editorial.py`) that
applies each decision to an anchor string, rather than editing the Markdown by hand: the
draft can then be regenerated and the editorial pass replayed, byte for byte. Then:

```bash
.venv/Scripts/python.exe <module_dir>/editorial.py <doc.md>          # your decisions
.venv/Scripts/python.exe scripts/skilljar_build_doc.py --retoc <doc.md>   # TOC gains the ### entries
.venv/Scripts/python.exe scripts/skilljar_emphasis.py <doc.md>     --terms <module_dir>/emphasis_terms.json                         # bold/code vocabulary pass
```

`skilljar_emphasis.py` ships an API-flavoured default vocabulary. **Write a
`emphasis_terms.json` per module** (`{"code": [...], "bold": [...]}`) — on a module
about prompt engineering rather than the API, the defaults matched nothing at all and
the pass silently did no work. Check its report line: zero lines changed means the
vocabulary is wrong for the module, not that the document needed nothing.

Four attribution devices, so a reader can always tell narration from source: plain prose
(narration) · *lesson page* · *lesson notebook* · *course notes*.

---

## Phase 4 — Portable HTML and verification

Run **from `Output/Formatted/`** so the `../../Input/…` figure paths resolve:

```bash
cd Output/Formatted
pandoc -f markdown-implicit_figures "<Title>_TRANSCRIPT.md" \
  -s --embed-resources -H "../../Refs/formatted_transcript_style.html" \
  --metadata title="<Title>" -o "<Title>_TRANSCRIPT.html"
```

Then make every section heading a link back to the Table of Contents — standard for
every formatted transcript (see `Notes/FormattedTranscript_Style.md` §5.1). Run it
**last**, after any other HTML post-processor (`summary_boxes apply`, `caption_figures`),
so nothing rewrites the headings afterwards:

```bash
../../.venv/Scripts/python.exe ../../scripts/heading_backlinks.py \
  "<Title>_TRANSCRIPT.html"
```

It needs no per-document input and is idempotent (previous wrappers and its own CSS are
stripped first), so rebuilds are free; `--strip` reverses it.

Then verify — all of it, every run (see the [Portability Mandate](../../CLAUDE.md)).
On a coding module the coverage gate is part of this, and must print PASS against the
**built manifest**, not just against the picks file:

```bash
.venv/Scripts/python.exe scripts/skilljar_check_codecover.py <module_dir>
```


```bash
f="<Title>_TRANSCRIPT.html"
grep -o 'data:image' "$f" | wc -l            # == figure count
grep -o 'src="\.\.' "$f" | wc -l             # == 0
grep -oE '(src|href)="https?://' "$f" | wc -l  # == 0
grep -c '059669' "$f"                        # theme applied

# one TOC backlink per section heading: toclinks == H2+H3 count - 1 (the TOC itself)
grep -o 'class="toclink"' "$f" | wc -l
grep -oE '<h[23] id="' "$f" | wc -l

# every anchor resolves -- compare against ALL ids, not just h1-h3:
grep -oE 'id="[^"]+"'    "$f" | sed -E 's/id="([^"]+)"/\1/'    | sort -u > /tmp/ids
grep -oE 'href="#[^"]+"' "$f" | sed -E 's/href="#([^"]+)"/\1/' | sort -u > /tmp/hrefs
comm -23 /tmp/hrefs /tmp/ids                 # MUST be empty
```

pandoc emits `cbN-M` anchors inside code blocks, so a heading-only id comparison produces
hundreds of false positives. Also spot-decode a few base64 payloads with PIL to confirm
they are real images, and take one headless-Edge screenshot to confirm the theme renders.

---

## Phase 5 — Cleanup

Delete `L*/figs/`, `_sheets/`, `dedup.json`, `candidates.json`, `page_figs_md5.json`.
On the pilot this took the module directory from **1.1 GB to 234 MB**.

**Keep** `module_figs_filtered/`, `module_frames_manifest.json`, `module_RAW_TRANSCRIPT.txt`,
`module_timeline.json`, each `lesson.srt`, each `page.md` + `page_figs/`, `catalog.json`,
**all of `downloads/`** — the signatures that fetched those files expire within the hour,
so a deleted notebook means re-rendering the lesson page — plus `corrections.json`,
`picks.json` and `editorial.py`, which together make the document reproducible: rerunning
build_doc → editorial → retoc → emphasis regenerates it byte for byte. Delete `lesson.mp4`
unless `--no-cleanup` (~187 MB for a 69-minute module at 1080p); re-fetching takes a few
minutes, so keep it only while figure curation may still be revisited.

---

## Report

Module and lesson count · runtime · transcript source and segment/word counts · raw →
candidate → kept frame counts with exclusions · figure split (video / lesson page) ·
downloads collected · output paths and sizes · every verification result.

## Things not to lose

- Say **where every figure came from**, and why some carry timestamps and some do not.
- Flag any lesson that was incomplete, caption-less, or video-less — in the header, not
  silently.
- Prefer the fullest build state of an animated slide.
- Captions written after looking at the frame at full size.
- **Every notebook or code the narration points at is shown.** Not a judgement call —
  `skilljar_check_codecover.py` must print PASS. See the reference section below.

---

# Reference — making sure the code is actually illustrated

**Read this before Phase 2 on any module with a live coding walkthrough.** It exists
because the first build of *Working with the API* failed badly in a way the ordinary
process could not detect.

## The failure it prevents

The instructor says:

> "So back inside of my notebook, let me show you how we're going to create that
> client, get the model ID, and create a user message."

and the finished document went straight on to a slide and three lesson-page diagrams.
**No notebook anywhere** — a 2.5-minute hole over the exact code walkthrough the
sentence promises. Measured afterwards, the module had **38.3 minutes of code editor on
screen, 55% of its runtime**, and the document illustrated almost none of it: **19 of
26 code-screen runs were under-covered** and 20 of 55 narration code mentions had no
figure within 25 s.

**Why ordinary curation cannot catch this.** Dedup → contact sheets → "keep what looks
interesting" only ever evaluates frames that *are* on the sheet. Nothing about the
surviving frames says a figure is missing. The reader cannot tell either. So the
requirement has to come from the source, not from the frames.

The standing rule for these documents: **any mention of a notebook or other code is
accompanied by an image of that notebook or code.**

## The four tools, in the order they run

### 1. `skilljar_screentype.py` — what was on screen, measured

```bash
.venv/Scripts/python.exe scripts/skilljar_screentype.py <module_dir> --frame-fps 2
```

Labels every extracted frame `code` / `slide` / `browser` and groups them into runs.
Mean luma over the frame is sharply bimodal and needs nothing cleverer:

| Screen | Mean luma | Tint (G−B) |
|---|---|---|
| dark VS Code / terminal | **27 – 39** | ~0 |
| Anthropic slide (cream) | **220 – 240** | ≥ 2 |
| browser (AWS docs/console) | **200 – 215** | ~0 |

`--dark-max 90` separates editor from everything light with a margin of over a hundred
levels. Writes `screentype_runs.json`. **Re-measure on a course that does not use a dark
editor theme** — the threshold is the only assumption in the whole chain.

### 2. `skilljar_codespans.py` — what the narration points at

```bash
.venv/Scripts/python.exe scripts/skilljar_codespans.py <module_dir>
```

Finds sentences that promise a view of code: *"back inside my notebook"*, *"this cell"*,
*"let's run it"*, *"scroll down"*. Writes `code_spans.json`.

**Keep it to deixis.** The script can also fire on identifiers harvested from the lesson
notebooks (`--use-identifiers`), and on this module that matched **723 of 791 segments,
98% of the runtime** — on a course that is *about* an API, those words are the ordinary
subject of every sentence. A gate that flags everything is not a gate. Tightened to
deixis it flags **11%**, which is the real figure.

Watch for loose patterns: `running the` matched *"US East 1 might not be running the
exact model"*, which is about a region, not a screen. Narrow to
`running the (cell|code|notebook|script|function|file|loop)`.

### 3. `skilljar_propose_figs.py` — a mechanical first pass

```bash
.venv/Scripts/python.exe scripts/skilljar_propose_figs.py <module_dir> \
    --min-spacing 12 --identical 20
```

Tags each candidate with its screen type, clusters near-identical screens keeping the
**last** (settled) member, collapses a screen re-shown unchanged later in the same
lesson keeping the **first**, enforces minimum spacing preferring the longer `run_len`,
then **tops up every code run** until it meets the gate's density. Writes `picks_auto`.

**pHash cannot judge code frames at fine granularity.** Measured on real pairs:

| Pair | Distance |
|---|---|
| identical notebook state 109 s apart | **18** |
| settled cell vs the same cell one line shorter | **54** |
| empty cell vs two lines of code | **72** |

One extra line of text scores ~50, so a clustering threshold that would merge
build-states would also merge genuinely different cells. Use pHash only to collapse
**essentially identical** screens (≤ 20) and let `run_len` carry the settled-state
signal — a settled cell sits 3–10 s before it is run, a mid-keystroke frame does not.
Median `run_len` of the accepted code frames here was 12 half-seconds (6 s).

### 4. `skilljar_check_codecover.py` — the gate

```bash
.venv/Scripts/python.exe scripts/skilljar_check_codecover.py <module_dir> --picks picks_final.json
.venv/Scripts/python.exe scripts/skilljar_check_codecover.py <module_dir>   # vs the built manifest
```

Two requirements, both must pass:

1. every code-screen run ≥ 8 s carries a kept video figure, `ceil(dur / 60 s)` of them,
   so a five-minute walkthrough cannot be discharged by one screenshot;
2. every narration code span has a figure within 25 s.

**The re-show allowance.** A walkthrough often returns to an unchanged screen while the
instructor describes what comes next. Demanding a fresh figure there puts the same
picture in the document twice, so a run also passes when a frame inside it is
perceptually identical (≤ 20) to a figure the document already carries from that lesson.
The report says so explicitly — `unchanged screen, shown as L02#161 at 3:51`. A screen
that appears **nowhere** still fails.

**Run it against both inputs.** The picks file and the built manifest must give the same
verdict; if they disagree, the checker is broken, not the document. (It was: the
manifest branch did not supply image paths, so the re-show check silently fell back to
"uncovered".)

**Run it before Phase 5, not after.** The re-show allowance re-hashes the frames inside
a run, which it reads from `L*/figs/` — the directory cleanup deletes. Run after cleanup
and every run or span that was discharged by a re-show flips to FAIL, which looks like a
regression and is not one. Record the pre-cleanup verdict.

**A span spoken over a slide is excused, and says so.** When `screentype_runs.json` shows
no code on screen within `--near` of a narration span, there is no notebook frame to
show and the slide is already a figure, so the span is reported as
`no code on screen within 25s` rather than failed. This is what the deixis patterns
produce on sentences like *"when we run this code, we return some kind of signal"*, said
over a slide about graders. A span over a real code screen still fails.

## Reviewing and captioning at a resolution you can actually read

`skilljar_frames.py sheets` packs 30 thumbnails at 384 px — fine for keep-or-drop,
useless for writing "defines `stream_response`, printing each `contentBlockDelta`".

```bash
.venv/Scripts/python.exe scripts/skilljar_seed_captions.py <module_dir> picks.json <old_manifest.json>
.venv/Scripts/python.exe scripts/skilljar_review_sheets.py picks_seeded.json <module_dir>/_review --per 4 --only-todo
```

- **`skilljar_seed_captions.py`** carries captions forward from a previous build of the
  same module. Page figures match by their stable `pf_<lesson>_<n>` ref; video frames
  match by same lesson + within 4 s + pHash ≤ 24. On the rebuild this inherited 54 of
  183 captions, leaving 130 to write.
- **`skilljar_review_sheets.py`** puts 4 frames at 960 px on one sheet with a label bar
  carrying ref, module timestamp, screen type and the `~cell N` hint. Code is legible at
  that size; 2×2 is also cheaper per frame to read than one image at a time.

**What to drop, by eye, that no tool catches:** mid-keystroke frames
(`boto3.client("bedrock-runtime", re)`), a cell shown twice with only the cursor moved,
a frame scrolled so the point of interest is off-screen, a page export cropped through
the top of a cell, and partial builds of a diagram whose fullest state appears later.
33 of 183 candidates went this way on the rebuild.

## Recording the review so it replays

Write decisions to `<module_dir>/caption_decisions.json`, then apply them:

```json
{
  "_drops": { "L02#126": "mid-keystroke: boto3.client(\"bedrock-runtime\", re)" },
  "_adds":  { "L08#726": "Zoomed in on the whole event log: every contentBlockDelta…" },
  "captions": { "L02#161": "Back inside the notebook: the Bedrock Runtime client…" }
}
```

```bash
.venv/Scripts/python.exe scripts/skilljar_apply_decisions.py picks_seeded.json \
    caption_decisions.json picks_final.json
```

Every drop carries its reason, so the next person can see what was rejected and why.
`_adds` exists because the gate sometimes demands a frame the dedup pass never promoted
to a candidate — a screen that never sat still long enough but that the narration points
straight at; `materialize` resolves such a ref directly from the frames directory. The
script **fails** if any figure still has a `TODO` caption.

## Sizing

Dark flat editor screenshots compress far better than expected — **38 KB mean at
1280 px q80**, versus the ~200 KB guessed. 1200 px q76 holds legibility and saves ~13%.
The rebuild: **150 figures, 9.0 MB of images, 11.7 MB of portable HTML**. Budget
~1.4 × the figure-set size for base64.

## Gotchas that cost time here

- **`module_timeline.json` segment times are already on the module ladder** when built
  with `--timestamps module`. Adding `offset_s` again double-counts it and puts every
  span in the wrong place. Frame indices *are* lesson-local, so `screentype` is right to
  add the offset and `codespans` is wrong to.
- **`materialize` sorts picks by `module_t` before the unknown-ref fallback runs**, so an
  added frame sorted to figure 1. Resolve refs first, then sort.
- **Never write regex through a shell heredoc.** `\b` became a literal backspace byte
  (0x08); the patterns still looked correct in an editor and matched nothing. Use the
  Write tool, or build the escape from a named constant.
- **GNU grep treats a backslash-escaped backtick as a start-of-buffer anchor**, not as a
  literal backtick, so the obvious way to count inline code spans reports **zero** in a
  document full of them. Count them in Python instead:

  ```python
  len(re.findall(r"`([^`\n]+)`", doc))
  ```
- **Edge's `--print-to-pdf` silently refuses a relative path** ("Access is denied").
- **Skilljar's footer Next control has no `href`** — it is
  `onmouseup="onNextLessonClick('/course/276719', event)"`. Walking the chain means
  reading that attribute. Doing so is worth it: it independently confirms the catalog's
  lesson order and where the module ends.

## What it bought

| | First build | Rebuild |
|---|---|---|
| figures | 65 | **150** |
| code / notebook screenshots | ~0 | **93** |
| lesson page images | 22 | 31 |
| code-screen runs under-covered | **19 of 26** | **0** |
| code mentions with no figure | **20 of 55** | **0** |

---

## House rule — heading → TOC backlinks

Every formatted HTML this repo produces must have **every H2 and H3 heading link
back to its Table of Contents**. These documents run to 20+ sections and several MB, and
that backlink is the reader's way back to the map, so it is not optional polish.

**How** — one idempotent command, run *last*, after any other HTML post-processor
(`summary_boxes apply`, `caption_figures`), so nothing rewrites the headings afterwards:

```
.venv/Scripts/python.exe scripts/heading_backlinks.py "Output/Formatted/<built>.html"
```

(From inside `Output/Formatted/`, as the themed pandoc builds run:
`../../.venv/Scripts/python.exe ../../scripts/heading_backlinks.py "<built>.html"`.)

**Hints, rationale, the CSS contract and the verification check:**
[`Notes/FormattedTranscript_Style.md` §5.1](../../Notes/FormattedTranscript_Style.md)
— plus the docstring of `scripts/heading_backlinks.py` itself. Verify with
`class="toclink"` count == `<h2 id=` + `<h3 id=` count − 1 (the TOC does not link to
itself). `--strip` reverses it.

**For this command it is already wired in** — see the HTML build step above. Do not drop
it or move it earlier in the sequence.
