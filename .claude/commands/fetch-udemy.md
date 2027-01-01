# Fetch Udemy Course → Illustrated Formatted Transcripts

Turn a Udemy course you own into one polished, self-contained **formatted transcript**
per section (Markdown + portable HTML), with the instructor's own slides inserted as
figures, and the Resources and article pages folded in.

**Arguments**: $ARGUMENTS

Full design rationale, with the probe evidence behind every claim:
`plans/PLAN_Update_FetchUdemy_02.md`.

---

## First, check whether this course is actually DRM-locked — many are not

**Do not assume the DRM path.** The CCAR-F course below is Widevine-locked, but that is a
per-course setting, not a Udemy-wide one. *The Agentic AI Security Masterclass* (166
lectures) measured as **130 lectures serving a plain signed progressive MP4** at a true
1920×1080, and only 36 DRM'd — and the 36 were all the short numbered recap lectures that
close each module. The probe is one field:

```
asset.stream_urls.Video[]   -> present  => download it, take real frames
                            -> null     => Widevine; the slide-PDF path below
```

`udemy_fetch_doc.py --video 1` downloads the best progressive MP4 (`1` is Udemy's label
for the 1080p Syndication file), writes a **real `ffprobe.json`** instead of the
synthesized one, and asserts the file duration against `asset.length` — they agreed to
the second on every lecture measured, so a disagreement means a truncated download.
`udemy_course.py --figures video` then runs the whole `skilljar_frames` chain
(extract → dedup → sheets → materialize) that `/skilljar-course` already uses, because
the module-directory contract is the same.

So the decision is:

| `stream_urls` | `--figures` | Figures come from |
|---|---|---|
| present | `video` | frames of the real 1080p lecture video |
| null, deck available | `pdf` | the course slide PDF (the rest of this document) |
| null, no deck | `none` | text only |

### Three helpers the video path needs

- **`udemy_slide_runs.py`** — a deck that animates bullet by bullet makes one slide into
  many static runs, so `dedup` produced **529 candidates for a 62-minute section**.
  This collapses them to settled slides with OCR plus two ink metrics: a fade to black
  reads `lit < 0.005` (OCR still returns the corner watermark, so a word count calls it a
  real slide), and a half-faded frame keeps its layout while `bright/lit` collapses to
  ~0.08 against 0.65–0.97 for a settled slide. Measured: **529 → 144**, with the dropped
  frames reported by reason. Run it after `sheets`; review `_sheets_slides/`, not
  `_sheets/`.
- **`udemy_lab_repo.py`** — some courses attach *all* lab material as a single
  **ExternalLink to a GitHub repo**, so `downloads/` comes back empty and the
  notebook-aware half of the pipeline has nothing to read. This clones the repo, unpacks
  the per-lab zips, matches each to its lecture **by lab code** (`3B`, not by title — the
  wording and case differ), and writes `index.json` entries. It asserts the match is
  one-to-one in both directions and refuses to continue otherwise.
- **`udemy_whisper_gaps.py`** — a course can simply have caption gaps. Nine Lab lectures
  here ship `captions: []` while every narrated lecture has a track. Where the lecture
  also has video, faster-whisper fills it and records `caption_source: "whisper"` so the
  intro blockquote **declares it rather than passing machine transcription off as the
  publisher's words**.

### Two flags worth knowing

- **`--keep-prefixes`** turns off the `Topic: Subtopic` heading strip. That strip is a
  CCAR-F convention; on a course that does not use it, `IAM Platforms: Entra, Bedrock,
  AgentForce` loses the half that says what the lecture is about.
- **`--fig-max-px` / `--fig-quality`** (default 1280/80). Light-on-dark decks with a
  photographic texture cost far more JPEG bits than flat vector slides: at 1280/80 a
  63-figure document reached 6.9 MB of base64. **1100/70** keeps a ~70-figure document
  near the ~5 MB this repo's documents top out at.

---

## The DRM path: when the video really is locked

Udemy serves course video under **Widevine** (`course_is_drmed: true`, encrypted CMAF
on `dash-enc-cdn77`, empty `stream_urls`/`download_urls`). Measured, twice:

- **yt-dlp cannot help.** The manifest fetches fine; the segments are encrypted.
- **Playwright cannot screenshot the player.** With a fresh profile *and* with a
  persistent profile, `videoWidth` stayed 0 and `readyState` 0 for 60 s and the canvas
  came back pure black (`mean_R=0.0`). A Playwright-driven Chrome never gets a
  provisioned CDM. **Do not retry this.**

So the `/skilljar-course` move — download the native MP4, take frames from it — is
unavailable. What *is* open, with no cookies at all:

- the **caption VTT** on `vtt-cdn77` (publisher-written on some lectures, Udemy
  auto-generated on others — the document declares which, per lecture),
- `asset.body` **HTML for Article lectures**,
- `asset.thumbnail_sprite` — a 160×90 tile every 5 s. Too small to be a figure; useful
  only as a shot list if you ever need one.

**Figures come from the course's slide PDF instead**, and that is an upgrade, not a
consolation: native vector artwork at 1440×810, no webcam PiP over it, no H.264 loss.

---

## Three deck shapes, three mappers

A whole-course deck with a title card per lecture is indexed by its font hierarchy, and
`udemy_pdf_slides.py map` walks it (below). A **recap deck** is a different animal and
needs `udemy_recap_slides.py` instead. A course that ships **one deck per section** needs
`udemy_section_slides.py` -- see the section on it further down. Measured on the CCAR-F *Training* course
(slug `ccar-f-claude-certified-architect-foundations`, id 7334569, 2026-11-27), whose
"Download The Most Important Points In PDF Slides" lecture links a 71-page Google Slides
deck — export it with `https://docs.google.com/presentation/d/<id>/export/pdf`:

| Font | Pages | Means |
|---|---|---|
| **33 pt** | 11 | section card, "Section 2: ..." |
| **24 pt** | 57 | one recap card per CONCEPT lecture |
| image only | 3 | the course roadmap, plus two pages about downloading the deck |

There is no card-per-lecture hierarchy to walk, but the invariant is just as strict:
within every section the recap cards correspond **one-to-one and in order** with that
section's concept lectures — the ones that are neither the section `Intro`, nor a
`[Section Recap]`, nor a `[Hands-On Demo]`. 5+7+5+6+4+6+4+4+5+5+6 = **57 ↔ 57**, with a
minimum title similarity of 0.86 across the walk. The mapper asserts both the
per-section count and the similarity floor and refuses to continue on either.

Two pages of that deck are about the deck (*"Please do not request edit access"*,
*"File, Download, pick a format"*). They are matched **on their text, not their page
number**, so a re-export that adds a page cannot quietly admit them as figures.

The manifest records `attribution: "course recap slides"` rather than `"course slides"`,
because the document header must not claim a recap deck is "every slide the instructor
shows".

---

## What a DRM'd course leaves out, and how it is filled

* **`udemy_article_pages.py`** — Udemy lets a lecture be a written page. `build_doc`
  parks that page in a comment for a human to mine, which is right when the page
  *supplements* narration and wrong when the page IS the lecture: the section renders as
  a heading with nothing under it. This promotes it. In CCAR-F Training that is 12
  lectures, including a 12 KB exam briefing and the written overview opening seven
  sections. Match the stub and the parked prose **independently within one `##`
  section** — a figure sits between them whenever the section's title card lands on the
  section's first lecture, which is exactly the Article in seven of those documents.
* **`udemy_demo_code.py`** — a `[Hands-On Demo]` under DRM carries narration of someone
  typing and no picture of what was typed. The zip attached to the lecture is what the
  screen was showing, so it is inlined in place of build_doc's marker: a file tree, then
  each source file as a fenced block. `SETUP.md` (identical boilerplate in every zip) and
  `README.md` (the narration already is the walkthrough) are skipped, and a file over
  `--max-bytes` is listed rather than inlined, so the 14 KB `before/CLAUDE.md` does not
  swamp the lecture about shrinking it. 103 files across 13 zips in this course.
* **`udemy_recap_summaries.py`** — seeds each document's `summaries.json` from the recap
  deck's own bullets, which are already the substantive per-lecture summary the house
  style asks for, and reports what is left. On CCAR-F Training it filled 77 of 133 boxes
  (57 from the deck, 20 mechanical ones for Course Downloads and Resources). **It merges
  rather than clobbers** — any bullet list that is not the `TODO(summary)` placeholder
  survives a re-run.

Mark the corrections worth declaring with `"declare": true`, and give any rule whose
`find` is a regex a readable `"says"` (and a `"shows"` when the replacement is a
template like `_`). Without that the document header printed raw regex source and
declared two one-off repairs while never mentioning the 427 mis-heard occurrences of the
product name.

---

## Where the figures actually come from

A course that ships a single slide PDF can be cut into per-lecture page ranges with no
fuzzy matching at all, because the deck's **font hierarchy is its index**. Measured on
CCAR-F (569 pages, 112 lectures):

| Font | Pages | Means |
|---|---|---|
| **96 pt** | 19 | topic card ↔ the 19 `Intro:` lectures |
| **72 pt** | 81 | lecture card ↔ the 81 regular lectures |
| 57 pt | 469 | content slides |

19↔19 and 81↔81. Walking the 100 cards against the 100 slide-bearing lectures in order,
the font class matched the lecture class **100 times out of 100**. `udemy_pdf_slides.py
map` **asserts that and refuses to continue on any mismatch** — every figure in every
document depends on the alignment being exact, so it fails loudly rather than guessing.

Labs and Articles are excluded from the walk: no page title in the deck mentions "Lab",
because the Labs are screen recordings with no slides.

**Duplicates and partial reveals.** Each page gets an element signature — every text
span as `(x, y, text)` plus every image block as `(x, y, w, h)`. A progressive build
keeps earlier elements at identical positions and adds new ones, so `drop page i ⟺
elems(i) ⊆ elems(i+1)` collapses a build chain to its fullest final member and removes
adjacent duplicates at the same time. Pages with no text fall back to a perceptual hash.
*On CCAR-F this dropped nothing* — median overlap between consecutive pages is 0.056,
because an exported deck is already one page per finished slide. The pass still runs,
for decks that are captures of an animated presentation.

---

## What a Lab lecture gets

Nothing, visually — Labs have no slides and their video cannot be captured by any
automated route. Their narration is still transcribed in full and their Resources
collected. To illustrate them, record them yourself (the player plays normally in a
real browser, and EaseUS capture of it works — confirmed), then drop the file in as
`L##_*/lesson.mp4` with a true `ffprobe.json`, and the existing
`skilljar_frames.py` → `skilljar_screentype.py` → `skilljar_codespans.py` →
`skilljar_check_codecover.py` chain runs unchanged. Record **1920×1080** (the source is
capped there), fullscreen, one file per Lab.

---

## A third deck shape: one PDF per section

Measured on CCAR-P (slug `claude-certified-architect-professional-complete-course`,
id 7365947, 2026-12-06), whose "Course Setup" **Article** attaches
`CCAR-P Slides - All Sections.zip`: 13 per-section PDFs, **1,300 pages**, every page a
full-bleed **1920×1080 JPEG**. Every one of its 102 lectures is Widevine-locked, so
this deck is the only possible figure source — and it is a generous one, averaging
~16 slides per concept lecture.

`udemy_section_slides.py <deck_dir> <catalog.json>` maps it, and writes the same
`pdf_map.json` shape the other two mappers write, so `render` and `manifest` are
unchanged. Four things make it a different problem:

- **A title card is a page that HAS a text layer.** There is no font hierarchy to
  read: 1,218 of the 1,300 pages return zero text spans, and the 82 that return text
  are exactly the per-lecture title cards. The card test is `has text`, asserted.
- **Not every lecture has a card**, so `do_map`'s zip-in-order walk cannot be used —
  it requires card count == lecture count. Cards are matched by title similarity,
  monotonic within a deck, and the lectures left over are reported, not given pages
  they do not own. Here: **81/81 cards placed, minimum similarity 0.92**, with 19
  lectures correctly left bare (18 `Practice:` screen recordings and a 2-minute
  `Exam Day`).
- **`--cross-deck N` names a deck whose cards belong to OTHER sections.** Ten
  lectures spread over seven sections keep their slides in a separate
  "Exam Update" deck, each card suffixed `(from Dec 7)`. That deck groups its three
  "Smaller Additions" lectures at the end, so its segments run 12, 21, 31, 59, 66,
  85, 86, 24, 60, 77 — **the monotonic floor must not apply to a cross-deck**, or two
  cards get pushed past every lecture they own and a third lands in another section.
- **`--ignore-card TEXT`** for a card that is deliberately not a video lecture (here
  "How to Run the Labs", which Udemy publishes as an Article). Naming it explicitly
  means a re-export that adds a card fails loudly instead of quietly donating its
  pages to the neighbouring lecture.

**Captions are OCR'd**, because `slide_caption` reads a text layer these pages do not
have: tesseract TSV, so line height stands in for font size. Two rules the plain port
got wrong — the title must be in the **top 42 %** of the page (an arrow label beside a
tall glyph measures as tall as the headline, and opened one caption with "| result"),
and the deck's running eyebrow is dropped **by geometry**, anything above the title
and smaller than it, because its highlighted word changes colour page to page so OCR
groups it differently every time and a frequency test never catches it.

**Render these as WebP, not PNG.** `render_pages` gained `--fmt` / `--quality` for
exactly this: a deck whose pages are themselves photographs of slides defeats a
palette, because every page carries soft shadows and a spot illustration. Measured on
one 21-page lecture: PNG-256 at 1280 px is 80 KB a page and would make the largest
document **15.5 MB**; WebP at 1440 px / q75 is 22 KB a page and **4.3 MB**, at higher
resolution than the PNG. JPEG at the same size rings visibly on the slides' hairline
rules.

```bash
.venv/Scripts/python.exe scripts/udemy_section_slides.py \
    Input/udemy/<slug>/downloads/slides Input/udemy/<slug>/catalog.json \
    --cross-deck 11 --ignore-card "How to Run the Labs"

.venv/Scripts/python.exe scripts/udemy_course.py Input/udemy/<slug>/catalog.json \
    --docs all --slides Input/udemy/<slug>/downloads/slides \
    --slide-fmt webp --slide-px 1440 --slide-quality 75 \
    --practice-repo Input/udemy/<slug>/downloads/practice-repo --keep-prefixes
```

---

## When the hands-on lectures live in ONE repository

`udemy_demo_code.py` unpacks a zip attached to one lecture. A course may instead ship a
single GitHub repository for all of its practice lectures, and then
`udemy_practice_repo.py` is the right tool. It matters most under DRM: CCAR-P's 18
`Practice:` lectures are screen recordings with no slides in the deck, so without this
they are the only sections that render as prose with nothing to look at — and the prose
is a narration of someone typing ("we change max tokens from three hundred to twenty").

**The mapping is the repository's own table, not a guess.** `README.md` carries a
`| Lesson | File(s) | What you run |` table in course order; it is parsed and matched to
the document's lectures by title. A repo shared across courses will have rows that match
no lecture here — that is normal and reported. **A hands-on lecture that matches NO row
is fatal**, because shipping it bare is the failure this script exists to prevent.

Per-document override, `<module_dir>/practice_code.json`, keyed by segment:

```json
{"5":  {"files": ["requirements.txt", ".env.example", "first_request.py"],
        "run": "python first_request.py"},
 "48": {"files": ["agent.py", "coordinator.py"], "max_bytes": 6000},
 "83": {"skip": true}}
```

Three of CCAR-P's 18 needed one: two where the lecture spans rows the README keeps
apart, and one **deliberate `skip`** — "Settings Scopes and Permission Rules" edits
Claude Code settings live on screen, and the repository's only `.claude/settings.json`
is the committed state for the *hooks* lecture. Inlining it would put a file under the
lecture that does not show what the lecture shows, which is worse than showing nothing.
That lecture is the one genuine candidate for a recorded MP4.

The script appends a sentence to the document's intro blockquote saying how many
lectures got folded-in source and where it came from, because `udemy_editorial` writes
that blockquote two steps earlier and cannot know yet.

## Argument parsing

Parse as: `<course_url> [--docs all|01,03-05] [--slides <pdf>] [--out-dir <dir>]
[--list] [--cookies <path>] [--omit article,lab] [--no-resume]`

- **course_url** — `https://www.udemy.com/course/<slug>/...`, any form.
- **--docs** — which documents to build. A *document* is a contiguous run of lecture
  segments; most are a whole section, but a long section carrying two independent
  topics is split (see `DOCUMENTS` in `scripts/udemy_catalog.py`). Default `all`.
- **--slides** — the course slide PDF. Without it the documents are text-only.
- **--list** — print the curriculum tree with global segment numbers and stop.
- **--omit** — lecture kinds to leave out. Default `article`, which drops Udemy's
  housekeeping pages ("Optimize your Udemy Learning Environment") while keeping the
  domain content. Quizzes are never fetched.

**Credentials:** `Cookies/www.udemy.com_cookies.json` (a Cookie-Editor export), or
`Cookies/cookies_udemy.json`. The `access_token` cookie must go out **both** as a cookie
and as an `Authorization: Bearer` header — cookies alone were measured insufficient.
`udemy_auth.resolve_cookie_path()` searches and reports every path it tried.

---

## Run it

```bash
# 1. curriculum -> catalog.json (ONE API call; never drive Playwright to click "Next")
.venv/Scripts/python.exe scripts/udemy_catalog.py "<course_url>"

# 2. map the deck onto it -- asserts the alignment, writes pdf_map.json
#    a whole-course deck, one title card per lecture:
.venv/Scripts/python.exe scripts/udemy_pdf_slides.py map "<slides.pdf>" \
    Input/udemy/<slug>/catalog.json
#    a recap deck, one summary card per teaching lecture. Same pdf_map.json shape,
#    so `render` and `manifest` below are unchanged:
.venv/Scripts/python.exe scripts/udemy_recap_slides.py "<recap.pdf>" \
    Input/udemy/<slug>/catalog.json

# 3. build every document end to end, verified
.venv/Scripts/python.exe scripts/udemy_course.py Input/udemy/<slug>/catalog.json \
    --docs all --slides "<slides.pdf>"
```

Step 3 runs, per document: `udemy_fetch_doc` → `udemy_pdf_slides render` →
`skilljar_build_transcript` → `udemy_pdf_slides manifest` → `skilljar_build_doc` →
`udemy_editorial` → **`udemy_article_pages`** → **`udemy_demo_code`** → `<module>/editorial.py` → `--retoc` →
`skilljar_emphasis` → pandoc → **`summary_boxes apply`** → **`heading_backlinks`** → verify.

Between the first build and the second, seed the summary boxes from the deck:

```bash
.venv/Scripts/python.exe scripts/udemy_recap_summaries.py \
    Input/udemy/<slug>/catalog.json "<recap.pdf>"
```

`verify()` fails any document that still contains `TODO(summary)`, so a seeded
placeholder cannot ship unnoticed.

Then write the summaries (below) and re-run step 3 for those documents — everything is
replayable, so the second pass costs only the rebuild.

---

## The module-directory contract

The downstream half of `/skilljar-course` is **not Skilljar-specific** — it reads a
directory shape, never a URL (`skilljar_build_transcript.load_lessons()` is just
`module_dir.glob("L[0-9][0-9]_*")`). So this command is a new *fetcher*, not a new
pipeline, and nine existing scripts run unmodified:

```
Input/udemy/{course_slug}/
  catalog.json  pdf_map.json  corrections.json  emphasis_terms.json
  {NN}_{slug}/
      summaries.json            per-section summary bullets (see Section summaries)
      module.json  module_RAW_TRANSCRIPT.txt  module_timeline.json
      module_frames_manifest.json  module_figs_filtered/
      downloads/index.json      files (File / SourceCode assets)
      downloads/links.json      ExternalLinks -- not files, so not in index.json
      L01_{lecture_id}_{slug}/
          lesson.json  lesson.vtt  lesson.srt  ffprobe.json  page.md  page_figs/
```

Three adaptations, each commented in the code:

1. **`ffprobe.json` is synthesized** from `asset.length` — there is no local MP4 to
   probe. `build_transcript` reads only `duration`, to lay the timestamp ladder.
2. **`jw_media_id` is always `null`** — the key exists so the record shape matches.
3. **`seg` and `udemy_kind`** are carried through, so the slide renderer can find each
   lecture's pages and Labs/Articles can be told apart.

`corrections.json` and `emphasis_terms.json` are looked up in the module directory
first, then at the course root — write the vocabulary once per course, override per
document where a section needs different terms.

---

## Editorial

`scripts/udemy_editorial.py` does the mechanical, replayable part:

- **Heading structure.** An `Intro:` lecture becomes the `##` for its topic and the
  lectures after it become `###` under it, both with their redundant prefixes stripped
  ("Intro: The Exam" → "The Exam"; "The Exam: What Architects Decide" → "What Architects
  Decide"). A **Lab keeps its label and stays `##`** — it is a standalone session, not a
  subsection of whatever topic preceded it.
- **The intro blockquote** — caption provenance per document, the one continuous
  timestamp ladder, where the figures came from and why they carry no timestamp, and
  the corrections applied.
- **The Resources table** from `links.json`.

Per-document judgement — **Key Takeaways**, pull quotes — goes in
`<module_dir>/editorial.py`, applied to anchor strings so the whole document regenerates
byte for byte.

---

## Section summaries (required — every document gets them)

Every section and subsection in the TOC carries a shaded **summary box** directly under
its heading: 3 bullets, up to 5, and 1 is fine when that is all there is. They are the
reader's way into a 20-section document, so this is not optional polish.

Write **substance, not a label** — the decision and the reason for it, the measured
number, the name of the thing. From CCAR-F doc 01, *Deterministic vs. Probabilistic
Controls*:

> - The worked failure: a support agent with four tools skipped the customer lookup
>   before refunding in **12% of production cases** — even though the prompt already
>   told it to always call that tool.
> - Neither prompt fix closes it. Adding restrictions leaves a non-zero error rate, and
>   few-shot examples only cost tokens while still leaving the model free to forget.
> - The fix is a **hook** on the refund tool that looks up and holds the customer ID,
>   then returns an allow/deny decision in code.

Bullets are HTML, so `<code>`, `<strong>` and `<em>` all work and should be used the way
the body text uses them.

**The loop**, after the document's HTML exists:

```bash
# 1. list the anchors pandoc actually produced, and stub a file to fill in
.venv/Scripts/python.exe scripts/summary_boxes.py anchors \
    "Output/Formatted/<stem>_TRANSCRIPT.html" \
    --skeleton "Input/udemy/<slug>/<NN>_<mod>/summaries.json"

# 2. fill it in from the .md  (strip figure lines while reading:
#    grep -v '^!\[' file.md | grep -v '^\*Figure ')

# 3. inject -- or just re-run udemy_course.py, which now does this step itself
.venv/Scripts/python.exe scripts/summary_boxes.py apply \
    "Output/Formatted/<stem>_TRANSCRIPT.html" \
    "Input/udemy/<slug>/<NN>_<mod>/summaries.json"
```

`summaries.json` is `{heading anchor: [bullet, ...]}` and lives in the module directory,
found by the same module-then-course-root lookup as `emphasis_terms.json`. `apply` is
idempotent — it strips any previous boxes and CSS first — so documents can be rebuilt
freely. `--out` writes a separate file instead of editing in place (that is how the
one-off `Sum_*.html` twins were made; new courses get the boxes in the primary HTML,
since there is no un-summarised original to tell them apart from).

**Never derive an anchor by hand.** Pandoc 3.6 keeps the dot in "vs.", so
`### CLAUDE.md vs. Skill vs. Hook` is `claude.md-vs.-skill-vs.-hook`, with a dot after
*each* "vs." — guessing it cost a failed run. `anchors` prints the truth, and `apply`
exits non-zero naming any key that matched no heading, which aborts the course build
rather than quietly dropping a box.

`table-of-contents` and `key-takeaways` are skipped by design: the first has nothing to
summarise, the second already is the summary.

---

## Heading backlinks (automatic — nothing to author)

`scripts/heading_backlinks.py` runs straight after the summaries and makes **every H2 and
H3 a link back to the Table of Contents**, so a reader 4,000 px into a 5 MB document can
get back to the map in one click. It needs no per-document input, so it is unconditional.

The heading keeps its own `id` — only its text is wrapped — and inbound TOC links go on
resolving:

```html
<h2 id="the-exam"><a class="toclink" href="#table-of-contents"
    title="Back to Table of Contents">The Exam</a></h2>
```

Headings deliberately **do not look like links**; 20 emerald underlined headings would
wreck the page. The affordance is on hover: a small ↑ appears and the text shifts to the
accent colour. Two things the CSS must keep doing — `color: inherit`, or the theme's
`a { color: var(--accent) }` repaints every H2 out of its near-black; and
`text-decoration: none` on `:hover`, or the theme underlines the whole heading. The arrow
is suppressed in print. The theme already sets `scroll-behavior: smooth`, so the jump
back is animated.

The TOC heading itself is skipped (it must not link to itself), as is any heading that
already contains a link — nesting `<a>` is invalid HTML, and the script reports what it
skipped. `--strip` reverses the whole thing.

---

## Verification (every document, every run)

`udemy_course.py` runs these and prints PASS/FAIL per document:

- embedded `data:image` count == figure count
- no surviving `src=".."`
- **no fetched external subresource** — an `<a href="https://…">` in the Resources table
  is a hyperlink the reader clicks, not a fetch, and is fine
- emerald theme (`059669`) present
- every `href="#…"` resolves against **all** ids, not just headings
- **one TOC backlink per section heading** — `class="toclink"` count == H2+H3 count − 1
  (the Table of Contents itself does not link to itself)

See the [Portability Mandate](../../CLAUDE.md).

---

## Gotchas

- **Never write a regex through a shell heredoc.** Writing `corrections.json` that way
  silently turned `\\.` into `\.` and the JSON would not parse. Use the Write tool.
- **An escape inside a per-document `editorial.py` fold-in gets interpreted twice.**
  `print("\n...")` inside a `"""…"""` block became a real newline and split the quoted
  code line in the built document. Write `\\n` in the editorial source.
- **Quote lab code from the notebook, never from memory.** A paraphrased "risk rules"
  table was written for Lab 6C before checking; the real lab is **AST-based and says so
  explicitly** ("structural, not regex"). Read `downloads/notebooks.json` first.
- **The document split and the filename tag are per course.** `COURSE_DOCUMENTS` and
  `COURSE_TAGS` in `udemy_catalog.py` are keyed by course slug; an unlisted course gets
  **one document per Section** and a tag derived from its slug. Do not leave the previous
  course's split in place — it silently produces documents with the wrong titles and
  boundaries.
- **A heading containing " - " breaks a naive TOC rebuild.** `Lab 1A - Build Your First
  Agent` slugs to `lab-1a---build-your-first-agent`, whose `---` was matched by
  `retoc`'s terminator search, so only half the old TOC was replaced and its tail
  survived as stray text. Fixed by matching the rule as a whole line; the dangling-anchor
  check in `verify()` is what caught it.
- **Check the kind of recap lectures a course ships.** In this course the numbered
  lectures that close each module are a *three-presenter studio panel*, with the speakers
  unlabelled in the caption track. Left unexplained, the dialogue reads as a mis-parse.
- **The old default cookie path is wrong.** `udemy_auth.COOKIE_PATH` still points at a
  project-root `cookies_udemy.json` that does not exist; use `resolve_cookie_path()`.
- **The emphasis pass must not touch the metadata header** — it was bolding product
  names inside the course title on the `**Source:**` line. `META_RE` guards it now.
- **Check the emphasis report line.** Zero lines changed means the vocabulary is wrong
  for the document, not that the document needed nothing.
- **Entitlement.** This fetches material the user bought, with their own credentials,
  for their own study; output stays local. The DRM is routed around — the slide PDF and
  labs repo are downloads the course itself provides — never circumvented.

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
