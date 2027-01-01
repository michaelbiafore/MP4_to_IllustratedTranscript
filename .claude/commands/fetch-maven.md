# Fetch Maven Course → Illustrated Formatted Transcripts

Turn a **Maven cohort course you are enrolled in** into one polished, self-contained
**formatted transcript** per document (Markdown + portable HTML), with the instructors'
own slides inserted as figures **at the second each slide goes up on screen**.

**Arguments**: $ARGUMENTS

Full design rationale, with the probe evidence behind every claim:
`plans/PLAN_FetchMaven_01.md`.

---

## Why this is the easiest platform in this repo

Nothing is screen-recorded, nothing is machine-transcribed, and nothing is DRM-locked.
Measured on *AI Evals Certification* (22 modules / 71 lessons / 42 videos / 4 h 49 m):

- the **entire syllabus arrives in one HTTP request** — `__NEXT_DATA__` on any lesson
  page carries `content_html` for every lesson in the course, so there is no crawl;
- the **video is unencrypted 1080p** Mux HLS (zero `EXT-X-KEY` lines);
- every lecture ships the **publisher's own English caption track**, well punctuated —
  no Whisper, no gap-filling;
- every video ships **publisher-authored chapter markers** (263 of them, mean 6.3 per
  lecture), which become the `###` subsections;
- the slide decks are **native 1920×1080 vector PDFs on open CloudFront URLs** that need
  no auth at all.

Contrast `/fetch-udemy`, whose first four sections are about working around Widevine.

## The one gotcha: `Referer`

Mux playback tokens carry a `playback_restriction_id`. A request to `stream.mux.com`
without a referrer returns:

```
403 {"error":{"messages":["E184-1"],"type":"not_authorized"}}
```

"not_authorized" reads like a dead cookie and is nothing of the kind. **Send
`Referer: https://maven.com/`** (`maven_auth.REFERER`, and `yt-dlp --referer`). That one
header is the whole difference between "impossible" and "trivial".

Auth is the `authorization` JWT in `Cookies/maven.com_cookies.json`. `maven_auth.py`
checks its expiry and says so rather than letting you read a bare 401.

---

## Usage

```
/fetch-maven <any-syllabus-lesson-url> [--docs all|02,05] [--list]
             [--figures auto|slides-only|none] [--out-dir Output/Formatted]
```

```bash
# 1. catalogue: one page fetch, resolves every video's duration and chapters
.venv/Scripts/python.exe scripts/maven_catalog.py <lesson-url>

# 2. build one document end to end
.venv/Scripts/python.exe scripts/maven_course.py \
    Input/maven/<course-slug>/catalog.json --docs 05
```

Useful flags on `maven_course.py`: `--height` (alignment pull, default 480),
`--demo-height` (re-pull for frame figures, default 1080), `--dice-min` /
`--coverage-min` (override the calibrated defaults in `maven_slide_times.py`),
`--fig-max-px` / `--fig-quality`, `--no-resume`, `--stop-after N`.

---

## The document split is a rule, not a list

`maven_catalog.py` derives it so a different cohort still produces something sensible:

- a module is the default document;
- lessons group into **units** (a "Slides for X" attachment plus the videos after it);
  a module over `SPLIT_MAX_S` with two or more units splits per unit, which is what
  separates a 32-minute demo from the two 4-minute topics sharing its module;
- a document under `MERGE_MIN_S` merges forward;
- `pre` / `bonus` modules fold into document 01;
- office-hours modules and `project` items have no content: recorded, no section;
- a module named "Topics" is renamed after the lectures inside it.

On the measured course that yields **13 documents**, 6–36 minutes each.

---

## Where the figures come from, and why they are timed

`udemy_pdf_slides.py` has to spread a lecture's slides evenly across its runtime,
because under DRM nothing can say when a slide was on screen. Here the video *is* the
deck, so `maven_slide_times.py align` matches deck pages to video frames and the
figures carry **real timestamps**.

Most lectures are a clean render of the deck. A minority are not, and every one of them
failed silently before the frame geometry was measured properly — the alignment still
"succeeded", it just placed a handful of pages, in the wrong order, at low confidence.
`content_box()` now resolves the slide rectangle against four separate confounders:

| What is in the frame | How it is found | Where it bit |
|---|---|---|
| A matte (deck centred on black) | pixels lit in ≥ half the sampled frames | Doc 04, ~92% scale |
| A **layout change mid-lecture** | the same fraction statistic, not a pixel-wise max — a full-screen talking head that later becomes a browser unions into a 4:3 box that is neither | Doc 09 L02: 1.333 vs the deck's 1.778 |
| **Detached chrome** (a browser URL bar with black between it and the slide) | the longest contiguous run of lit rows/columns, resolved against each other so a one-row-tall bar cannot qualify a column | Doc 09 L02: 1.425 → 1.766 |
| Leftover **tab bar** flush against the slide | trim to the deck's aspect, one row at a time off whichever edge varies least — **but only an edge inset from the frame**, since chrome cannot sit beyond content that already reaches the frame edge | Doc 03: 1.685 → 1.778 |

Two things sit *on top of* the slide and belong to neither side of the comparison, so
both are masked out of the frame masks **and** the page masks:

- **A presenter composited over the deck.** Not a bordered PiP, so there are no edges to
  find; what gives it away is being the only thing that changes between *consecutive*
  samples. Measured: change frequency 0.82 where there is one, 0.07 and 0.04 where there
  is not.
- **The presentation tool's own toolbars.** Figma drops a dark bar over the top of the
  slide on mouse-move; it is static while up, so the change-frequency test misses it, and
  being solid dark it tripled frame ink from 2,538 to 5,855 px — enough for the deck's
  dark *cover* page (86% ink, never actually shown) to out-score the real slide for three
  and a half minutes. Found by per-row darkness frequency among light-slide frames, and
  it must require a **contiguous run**: the real toolbar is 17 adjacent rows at 0.316,
  while the false positives are one or two isolated rows at 0.05–0.17.

Measured effect on the lecture that had all of them (Doc 03): **7 of 21 pages placed and
one out of time order → 20 of 21, strictly ordered**, with run Dice rising across the
board.

- **Metric: ink-mask Dice at 256×144.** Greyscale correlation does not work on
  mostly-white slides (correct page `+0.255` against noise at `−0.10`).
- **Partial reveals resolve themselves** — a page built bullet by bullet matches its
  final form best, so the longest run lands on the settled slide. No OCR; nothing like
  `udemy_slide_runs.py` is needed.
- **The monotonic constraint is applied twice**: as a floor while matching (pages an
  earlier lecture has passed are masked out) and as an assertion afterwards that
  **refuses to continue** on a crossing. The floor is what lets `DICE_MIN` sit at 0.16,
  which is what catches near-identical slides; the assertion is load-bearing, and
  caught a real failure at 0.15 during development.
- **A lecture is restricted to its own deck.** A deck attachment covers the lessons that
  follow it until the next attachment — the same "unit" the catalog split is built on —
  so `deck_unit` is recorded per lesson and `align` masks every page outside it. This is
  a fact about how the course is assembled, not an inference from pixels, and it is what
  stops a lecture its deck matches badly from running away into the next deck's pages.
  Doc 09 did exactly that: 4 pages placed, two of them out of its own deck, which then
  starved the lecture after it. The monotonic floor still orders lectures *within* a unit,
  where several share one deck.
- **Coverage decides slides-vs-demo**, automatically: ≥ 0.70 of lecture seconds matching
  some page means the deck covers the lecture; below that its figures come from video
  frames via the existing `skilljar_frames` chain, and **only that lecture is re-pulled
  at 1080p** (`--only`, `--refresh-video`) since a 480p frame is not a figure.

Verify both numbers in the run output, and read the partition against the deck page
counts — where decks map one-to-one onto lectures it should reproduce their boundaries
exactly:

```
partition: 1-9 / 10-21 / 22-35   monotonic OK
34/35 pages placed; unplaced 31
```

`align` also warns when a page is placed **earlier in time than a page that precedes it
in the deck**. The cross-lecture partition is asserted; this one is only a warning,
because a speaker may legitimately flip back — but it is how the browser-chrome failure
announced itself, and it must not pass silently.

---

## Architecture

Same backbone as `/fetch-udemy` and `/skilljar-course`: **the fetcher emits the
module-directory contract and the downstream half runs unchanged.**

```
<module_dir>/
    module.json   decks/*.pdf   downloads/index.json   slide_times.json
    L01_<lesson_slug>_<slug>/
        lesson.json  lesson.vtt  lesson.srt  ffprobe.json
        lesson.mp4   chapters.json  page_figs/
```

| Script | Job |
|---|---|
| `maven_auth.py` | cookie load, JWT expiry check, the `Referer` rule in one place |
| `maven_api.py` | `__NEXT_DATA__`, video-asset resolution, HLS master parsing |
| `maven_catalog.py` | one page fetch → `catalog.json` + the document split |
| `maven_fetch_doc.py` | one document → the module-directory contract; `--refresh-video` |
| `maven_slide_times.py` | `align` / `render` / `manifest` — the timed figures |
| `maven_chapters.py` | chapter markers → `###` subsections |
| `maven_editorial.py` | intro blockquote, heading tidy, resources table |
| `maven_references.py` | lesson-page links + authored `references.json` → a verified References section |
| `check_links.py` | the link-liveness ladder; shared, not Maven-specific |
| `check_corrections.py` | reports correction rules that never fire; shared |
| `maven_course.py` | the per-document chain and the run table |

Reused unchanged: `skilljar_build_transcript`, `skilljar_build_doc` (plus a `maven`
branch in its header wording), `skilljar_emphasis`, `skilljar_frames` (plus `--only`),
`summary_boxes` (plus `--levels`), `heading_backlinks`, `vtt_to_text`, pandoc +
`Refs/formatted_transcript_style.html`.

## References, and proving the links are live

Every document ends with a **References** table, and nothing reaches it unverified.
`maven_references.py` gathers two sources — the hrefs the lesson pages carried
(`lessons[].links` in `module.json`) and an authored `references.json` for the papers,
tools and benchmarks the *narration or the slides* name but never link — and passes
every URL through `check_links.py` first.

The ladder matters, because a bare `requests` GET is refused by plenty of live sites:

```
requests + library UA  ->  + Chrome UA  ->  + Safari UA  ->  headless Chromium
```

Verdicts decide what happens: `live` is linked, `login` is linked and flagged
**(sign-in required)** (LinkedIn answers 999 to everything, and a Google Docs `/copy`
URL needs a session — dropping those would lose the instructors' own contact details),
and `dead`/`error` are **never written**, only reported. Verdicts are cached in
`links_cache.json` at the course root, so a rebuild does not re-hit the network;
`--refresh` re-checks.

Two rules learned the hard way:

- **Verify the identity of a link, not just its status.** A constructed URL can return
  200 and be the wrong page, and a paywalled one (the NYT article Doc 09 shows on
  screen) returns 403 whatever you do — link an open equivalent and say so, rather than
  shipping a guess. Every arXiv and ACL citation in this course was confirmed by
  fetching its title.
- **Only cite what the lecture actually mentions.** The References table is the
  document's own bibliography, not a reading list.

## Per-document authoring

`corrections.json` and `emphasis_terms.json` live at the course root and are shared;
`summaries.json`, `references.json`, `picks.json` and `editorial.py` live in the module
directory and are per document.

**The caption tracks need corrections.** They are punctuated and publisher-grade, but
they mis-hear technical names constantly — measured on two documents: `LIM`/`LOM`/`LMSA`
→ LLM-as-a-judge, `emails` → evals, `cloud model` → Claude model, `blue, rosh and
meteor` → BLEU, ROUGE and METEOR, `good heart's law` → Goodhart's law, `EVELS` → Evals,
`Bang and Company` → Bain & Company. Give every rule a readable `says` (and `shows`
where the replacement is a template), and set `"declare": true` on the ones worth naming
in the header — without that the intro blockquote prints raw regex source. The first
eight declared rules are listed inline and the rest summarised.

**Run `check_corrections.py` after a build.** A mis-written pattern fails silently — the
document builds, `verify` passes, and the mis-heard term ships while the intro
blockquote tells the reader it was corrected. `\bDP\s?B?[AV]AL\b` is the case that
prompted the script: it requires "DPBAAL", so it never matched the "DPBAL" it was
written for and eight occurrences shipped. It replays the rules **in file order**, each
against the output of the ones before it (which is what `skilljar_build_doc.clean`
does), so a rule pre-empted by an earlier one is not reported; and it flags any pattern
containing a newline, since corrections are applied per paragraph and can never span
one.

Keys for `summaries.json` come from `summary_boxes.py anchors` and are never guessed.
Where a lecture's title equals the document title, pandoc disambiguates the heading id
with a `-1` suffix (`quantitative-evals-in-action-1`).

## Verified output

Both test documents pass the Portability Mandate checks:

| # | Document | Lectures | Runtime | Figures | Words | HTML |
|---|---|---|---|---|---|---|
| 02 | What Is AI Evals? & Getting Buy-in | 5 | 25:47 | 41 | 3,967 | 3.61 MB |
| 05 | Evaluation Methodologies | 3 | 17:25 | 20 | 2,530 | 1.77 MB |

## Entitlement

Material the user bought, fetched with their own credentials, for their own study,
staying local. Nothing circumvents a protection measure: the video is served
unencrypted and the decks are downloads the course hands out. Every slide is footed
*"© Stella Liu & Amy Chen … Do not distribute without permission"* — leave it intact.
