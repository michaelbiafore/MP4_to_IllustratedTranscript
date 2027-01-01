# Anthropic Skilljar → Illustrated Transcript — Process Notes

*Written 2026-11-07, after producing five illustrated transcripts from the Anthropic Partners
Skilljar course **Claude with the Anthropic API**. Part 1 records exactly what was done by hand;
Part 2 records what that implies for a general, automated `/skilljar-course` skill.*

> There is an empty placeholder at `Mandates/MANDATE_SkilljarCourse_to_FormattedTranscript.md`
> (0 bytes). This file is the working notes; that one is presumably meant to become the formal
> mandate once the skill exists.

---

## 0. What was produced

| Module | Source recording(s) | Real runtime | Figures (MP4 / lesson page) | Output |
|---|---|---|---|---|
| Tool Use | `Anthropic_Tool_Use_20261024_010257.mp4` (1×) | 42m 20s | 67 / 0 | `Skilljar_Anthropic_ToolUse.html` |
| RAG | `Anthropic_RAG_20261031_184708.mp4` (1×) | 27m 29s | 68 / 0 | `Skilljar_Anthropic_RAG.html` |
| Claude Features | `20261105_171944.mp4` + `20261105_182522.mp4` (2×) | 61m 16s | 45 / 33 | `Skilljar_Anthropic_ClaudeFeatures.html` |
| Anthropic Apps | `20261105_185349.mp4` (2×) | 16m 05s | 23 / 11 | `Skilljar_Anthropic_Apps.html` |
| Agents & Workflows | `20261105_191037.mp4` (2×) | 27m 45s | 5 / 28 | `Skilljar_Anthropic_AgentsWorkflows.html` |

All outputs live in `Output/Formatted/` as `.md` + portable `.html` (except Karp, HTML-only on
request). The figure split flips completely once lesson-page PDFs are available — see §2.3.

---

## 1. The manual pipeline (`MP4+FasterWhisp`)

### 1.1 Inputs

- One or more screen recordings (EaseUS RecExperts, `C:\Users\biafo\Videos\EaseUS RecExperts\`).
- A sibling directory of course material under
  `A:\A_Startup\Nate_B_Jones\Subscriptions\Prep_Courses\03_Building_With_Claude_API\<Module>\`
  containing print-to-PDF lesson pages, Jupyter notebooks, and data assets.

### 1.2 Probe first — three checks that cost seconds and save hours

```bash
ffprobe -v quiet -print_format json -show_format -show_streams "<mp4>"
```

1. **Duration vs. real content.** A 2× capture reports half the real runtime. Record both.
2. **Audio stream present?** Some EaseUS captures have none (see `easeus-no-audio-track` memory).
3. **Orientation.** Extract *one* frame and look at it:
   ```bash
   ffmpeg -ss 400 -i "<mp4>" -frames:v 1 -vf "scale=1100:-1" -q:v 3 probe.jpg -y
   ```
   My notes claimed every 4K EaseUS file was rotated 180°. **That held for two files and broke
   on the third** (`Karp_Earnings_Call_20261104_010153.mp4`, upright). Never pre-apply
   `hflip,vflip` on resolution alone. All five Skilljar captures were upright.

### 1.3 Transcription — the 2× variant is not optional

Whisper degrades badly on sped-up speech. For a 2× recording **slow the audio back to 1× before
transcribing**, do not rescale timestamps afterwards:

```bash
uv run python scripts/_transcribe_slowed.py "<mp4>" --speedup 2 \
    --model large-v3-turbo --language en --device auto
```

The helper extracts audio, applies pitch-preserving `atempo` (`atempo=0.5` for 2×), and runs
faster-whisper on the restored-tempo audio. Because the slowed audio *is* real-content time, the
emitted timestamps land on the real timeline with no further arithmetic. Writes:

- `Input/{slug}_RAW_TRANSCRIPT.txt` — `[M:SS] text` per segment
- `Input/{slug}_transcript.json`

For a 1× recording use `scripts/transcribe_mp4.py` with the same model flags.

Observed throughput on this machine: CUDA / float16, roughly real-time-to-2×-real-time.

### 1.4 Frame extraction — pick the interval so labels are real seconds

For a 2× recording, sampling at `fps=2` gives **two frames per recording-second = one frame per
second of real content**. Then `interval = 1` everywhere downstream makes every label real time.

```bash
ffmpeg -i "<mp4>" -vf "fps=2,scale=1920:-1" -q:v 3 \
    "Input/{slug}_figs/frame_%05d.jpg" -y -loglevel error
```

Note `%05d` — the shared `_montage_from_runs.py` assumes `%04d` and will fail; I used a small
inline montage script instead. **Fix that script to glob rather than format.**

Frame→time: `real_seconds = (index - 1) × interval`.

4K sources are downscaled to 1920 at extraction; 1920 is enough for legible code screenshots and
roughly quarters the disk cost (a 25-min 2× 4K capture is ~540 MB of frames at 1920).

### 1.5 Deduplication, then review by eye

```bash
uv run python scripts/_mp4_dedup_segments.py "Input/{slug}_figs" dedup.json \
    --threshold 14 --interval 1
```

Neighbour-based change detection on a 256-bit pHash; keeps the **last** frame of each static run,
which is what you want for animated slide builds (the settled, fullest state). Typical reduction:
1,665 frames → 159 runs. Filter to `run_len >= 2` (or `>= 3` for very busy screencasts) and build
contact sheets, 42 per sheet, labelled `#index  M:SS`.

Then **read every sheet** and confirm candidates at full resolution before keeping them.

Two refinements that mattered:

- **Webcam PiP breaks pHash.** The Karp recording had a speaker inset; masking its rect to black
  before hashing (and only before hashing — figures come from the unmasked frames) made dedup work.
- **A brightness split separates slides from talking heads.** `white_fraction >= 0.15` on a
  240×135 grayscale thumbnail cleanly separated 267 slide frames from 324 camera frames. But it
  also set aside a *dark* title sequence — always inspect the frames the filter rejected. On the
  Karp job that recovered five opening cards and the YouTube end-screen that revealed the video's
  true provenance.

### 1.6 Curation rules (verbatim from `MP4+WizWhisp`, and they hold)

Drop a frame if it is (1) a human/body part, (2) a duplicate of a kept screen, (3) a **partial
reveal** of something shown more completely later, or (4) a logo/ad/end-screen. Rule 3 does the
most work on Anthropic decks, which build label-by-label — of eight frames of one slide, keep the
one with all four tags revealed.

Write picks as `[[frame_index, "caption"], ...]`. Captions must be concrete: what is on screen,
what command, what value. Never "Screenshot at 12:00".

### 1.7 Materialize and downscale

```bash
uv run python scripts/mp4wizwhisp_curate.py "Input/{slug}_figs" \
    "Input/{slug}_figs_filtered" "Input/{slug}_frames_manifest.json" <interval> picks.json
```

Then **downscale to 1280 px / JPEG q76–82**. Without this, 67 figures at 1920 produced an 18 MB
figure set → ~24 MB of base64. At 1280/q80 the same set is 5 MB → ~7 MB of HTML. Budget roughly
**1.4 × the figure-set size** for the final file.

### 1.8 Write the Markdown, build the HTML

House style is `Notes/FormattedTranscript_Style.md`. Header block, intro blockquote declaring the
corrections made, TOC with anchors, `##`/`###` sections, `*[~MM:SS]*` at ~5-minute intervals,
figures placed at the moment they appear, Key Takeaways table.

```bash
cd Output/Formatted
pandoc -f markdown-implicit_figures "{Title}.md" -s --embed-resources \
  -H "../../Refs/formatted_transcript_style.html" --metadata title="{Title}" -o "{Title}.html"
```

**Anchor gotchas (pandoc 3.6.x):** headings starting with a digit lose everything before the first
letter (`## 1. Introducing` → `#introducing`), so don't number headings. Dots survive
(`#the-init-command-and-claude.md`). Em dashes produce doubled hyphens — avoid them in headings.

**Verification, every time:**

```bash
grep -o 'data:image' f.html | wc -l          # == figure count
grep -o 'src="\.\.' f.html | wc -l           # == 0
grep -oE '(src|href)="https?://' f.html | wc -l   # == 0
grep -c '059669' f.html                      # theme applied
# every TOC link resolves:
grep -oE 'id="[^"]+"' f.html | sed -E 's/id="([^"]+)"/\1/' | sort -u > ids
grep -oE 'href="#[^"]+"' f.html | sed -E 's/href="#([^"]+)"/\1/' | sort -u > hrefs
comm -23 hrefs ids    # MUST be empty
```

Compare ids against **all** ids, not just `<h1-3>` ids — pandoc emits `cbN-M` anchors inside code
blocks and a heading-only comparison produces hundreds of false positives. I got this wrong once.

Also spot-decode a few base64 payloads with PIL to confirm they are real images, and take one
headless-Edge screenshot to confirm the theme renders.

### 1.9 Cleanup

Delete `{slug}_figs/`, `_montage_*/`, `picks.json`, the extracted WAV, scratch JSON. **Keep**
`{slug}_figs_filtered/`, the manifest, and both transcript files — that lets the HTML be rebuilt
without re-running Whisper. Raw frames for one module are 150–550 MB; always clean up.

---

## 2. Incorporating the directory material

### 2.1 What the directories hold

Four kinds of asset, all downloaded from the lesson pages:

1. **Lesson pages as PDF** — one per lesson, browser print-to-PDF. The footer carries
   `11/5/26, 7:19 PM · <Lesson title> · https://anthropic-partners.skilljar.com/claude-with-the-anthropic-api/<id> · n/m`.
2. **Jupyter notebooks** — the lesson's starter and completed code.
3. **Data assets** — `earth.pdf`, `images.zip`, `streaming.csv`, `app_starter.zip`, `report.md`.
4. Occasionally a PDF walkthrough of an external signup (`VoyageAI_API_Key_Directions.pdf`).

### 2.2 Extracting them

**Text** (`PYTHONUTF8=1` matters — ligature crashes otherwise):

```python
doc = fitz.open(path)
txt = "\n".join(pg.get_text() for pg in doc)
```

**Images** — the lesson diagrams come out at a clean **1280×720**, chrome-free:

```python
for pno in range(len(doc)):
    for i, img in enumerate(doc[pno].get_images(full=True)):
        pix = fitz.Pixmap(doc, img[0])
        if pix.n - pix.alpha >= 4: pix = fitz.Pixmap(fitz.csRGB, pix)
        data = pix.tobytes("png")
        h = hashlib.md5(data).hexdigest()   # dedupe across pages AND lessons
```

MD5-dedupe is essential: the same summary slide appears in two different lesson PDFs
(`prompt_caching p4_1` ≡ `rules_of_prompt_caching p1_0`).

**Notebooks** — dump cells with `json.load(...)["cells"]`, `"".join(c["source"])`. Diff the
`_complete` / numbered variants against the base to find the final state of the code.

**Zips** — `unzip -l` is enough to describe the project structure in prose; extract only if a
figure is needed.

### 2.3 The sourcing rule — this is the key decision

> **The recording shows the lesson videos playing inside the course player, with playback chrome
> across them. The lesson PDFs embed the identical diagrams at full resolution, clean. Wherever a
> diagram exists in both, use the lesson-page version.**

Mark those figures *lesson page* instead of a timestamp, and say so in the header so the reader
knows why some figures have times and some don't.

The MP4 then contributes only what the pages cannot:

- Notebook and terminal states, live API responses, rendered UIs.
- **Slides that appear in no lesson page at all.** Real examples: "The /init Command",
  "Test Driven Development Workflow", "Without Thinking Enabled", "Redacted Thinking", the
  Image-to-CAD result panel, the "repeatable recipes" takeaway, and two app mock-ups.
- Module title cards.

Effect on the figure split: Tool Use and RAG had no lesson PDFs available and ran 100 % MP4.
Agents & Workflows — a pure-slides module whose PDFs covered nearly everything — ran **28 lesson
page / 5 MP4**. Claude Features, which mixes slides with heavy notebook work, ran 33/45.

### 2.4 Non-redundancy

The user's standing instruction is "all figures unless redundant". What that meant in practice:

- Drop blank-vs-filled variants of the same slide; keep the filled one.
- Drop a diagram duplicated across two lesson pages.
- Drop an MP4 frame whose lesson-page twin is cleaner — **unless** the frame carries an annotation
  layer the page lacks (the citations UI with its hover popup beat the static page version).
- Keep both when one strictly adds information to the other.

### 2.5 How the extra material appears in the document

Three devices, all explicitly attributed so the reader can tell narration from page:

- `> **From the lesson page.** …` — a fact the instructor never says aloud. Examples: the extended-
  thinking feature-compatibility caveat, the Web Search console prerequisite, the 1024-token cache
  floor being a *sum*, the full VoyageAI signup walkthrough, the RRF `k=60` default.
- Fenced code blocks lifted from the notebooks, giving the finished code the video only builds
  incrementally.
- A short prose note describing a data asset the narration only gestures at — the 14-section
  `report.md` corpus, the `app_starter.zip` tree.

### 2.6 Filling holes in the audio

The material is also a repair kit:

- **Claude Features Part 1** degraded into noise at ~45:59 (`"not just plug-in in. That visit the
  exists in your neighborhood…"`) and never recovered. Part 2 was a clean re-record of that same
  lesson, so Part 1's tail was dropped entirely and the section sourced from Part 2.
- **Agents & Workflows** had two mid-sentence audio drops (the VAD gate cutting silence while the
  instructor typed). Both were completed from the lesson page and marked inline.
- **Tool Use** skipped a whole lesson — the recording clicked past "Tool schemas", so the narration
  jumps from step one to step three. That entire step was restored from the lesson page under a
  clearly-marked heading.

Always say in the header which lessons came from where.

### 2.7 Transcription artifacts worth pre-registering

Whisper reliably mangles the same terms across this course. Correct them and **list the corrections
in the intro blockquote** so the document stays honest:

`CloudCode`/`Cloud` → **Claude Code**/**Claude** · `Cloud.md` → `CLAUDE.md` · `NCP` → **MCP** ·
`Pallinger`/`pounder` → **Palantir** · `CAD query` → **CadQuery** · `FF Impeg` → **FFmpeg** ·
`Whisper CPP` → **whisper.cpp** · `stringing.csv` → `streaming.csv` · `entropic magic string` →
`ANTHROPIC_MAGIC_STRING…` · `function arcs` → **function args** · `sui generis` (heard as "super
generous") · `it clears the world` → **it declares to the world** · `CLI can use that set of tools`
→ **Claude can use that set of tools** · `attractive for billing` → **for building**.

Flag genuinely ambiguous ones rather than guessing — "I'll let **Sean** talk about this" may be
*Shyam*; there was no on-screen confirmation, so it was left as transcribed and marked uncertain.

---

## 3. Observations that drive the automation design

### 3.1 Lesson IDs are not sequential

Collected from the PDF footers. **A crawler must follow "Next", not enumerate IDs.**

| Module | Lesson IDs in order |
|---|---|
| Tool Use | 287747, 287751, 287756, 287753, 287757, 287752, 287750, 287758, 287749, 313160, 287760, 287755 |
| RAG | 287763, 287776, 287759, 287764, 287761, 287767, 287766 |
| Claude Features | 287773, 287778, 287768, 287771, 287772, 287770, 287777 |
| Anthropic Apps | 287787, 287788, 287805, 287792 |
| Agents & Workflows | 287796, 287804, 287800, 287801, 287803, 287798, 287794 |

Base URL: `https://anthropic-partners.skilljar.com/claude-with-the-anthropic-api/<id>`

Note 313160 sitting inside an otherwise 2877xx block — a lesson added later. Enumeration would
have missed it or produced garbage.

### 3.2 The PDFs are print-to-PDF of the lesson page

Which means the page itself carries those 1280×720 diagrams as ordinary assets. **Expected but
unverified:** a Playwright scrape can pull them directly from the DOM at native resolution,
skipping the PDF round-trip entirely. Worth probing early — if true it removes a whole step.

### 3.3 The video is *not* the page images

Every module had slides in the video with no page equivalent. So capturing page assets does **not**
remove the need for the lesson video. Both sources are required for completeness.

### 3.4 The recordings are lossy in ways the source would not be

Screen-recording at 2× cost us: degraded audio needing `atempo` repair, one totally corrupt
five-minute tail, two mid-sentence dropouts, player chrome over every slide, and a module that
simply stops early (Anthropic Apps promises Computer Use and Agents; the capture ends after MCP).
**If the underlying video file can be fetched directly, all of this disappears.** That is the single
biggest win available.

---

## 4. Design sketch for a general `/skilljar-course` skill

### 4.1 Auth

Follow `scripts/udemy_auth.py`: accept either a Cookie-Editor JSON array or a Playwright
`storage_state`, at `Cookies/cookies_skilljar.json`; fall back to an interactive Playwright login
that writes `storage_state` back. **No such file exists yet** — it has to be captured once.

### 4.2 Navigate

Launch Chromium with the stored state, open the course root, walk lessons by clicking **Next**.
Per lesson record: id (from URL), title, ordinal, and the raw HTML.

Stop condition: Next absent/disabled. Guard with a max-lesson cap and a visited-id set so a
circular nav can't loop forever.

### 4.3 Capture the page

Two options; **prefer the second**:

- `page.pdf()` — reproduces exactly what is in the directories today, so the existing PyMuPDF
  extraction works unchanged. Safe, known-good, but a lossy round-trip.
- **Save the DOM text as Markdown/HTML and download the `<img>` assets directly.** Cleaner, native
  resolution, no re-extraction. Verify §3.2 first.

Either way also download anything linked as lesson attachments (notebooks, zips, CSVs) — these are
what made the Tool Use and RAG transcripts substantially richer.

### 4.4 Capture the video — probe before resorting to screen recording

Use `scripts/inspect_substack_video.py` as the template: open the lesson, sniff network responses
and the DOM for `.mp4` / `.m3u8` / a player config blob. If found, stream it to disk with the
`fetch_substack_video_mp4.py` pattern (streaming, not Playwright's in-memory fetch — there is a
512 MB string cap).

Concatenate per-lesson MP4s into one module MP4 only if that is actually easier; per-lesson files
are probably better, because each lesson's transcript then needs no offset arithmetic and a single
bad lesson can be re-fetched alone.

**Fallbacks, in order:**
1. Direct video source → transcribe at 1× with `transcribe_mp4.py`. No speed correction, no chrome.
2. A platform-provided caption/transcript track, if one exists (check — never verified).
3. Screen recording as today, with `_transcribe_slowed.py --speedup N`.

### 4.5 Assemble

From here it is the existing pipeline, unchanged: dedup → montage → curate → materialize →
downscale → write Markdown in house style → pandoc → verify → clean up. The sourcing rule of §2.3
still applies, now with the page assets as the clean source.

### 4.6 Open questions to settle before writing the skill

1. Is there a Skilljar caption/transcript endpoint? Would make §4.4 nearly free.
2. What is the actual video host and URL shape? Everything in §4.4 hinges on this.
3. Do the page `<img>` assets match the PDF-embedded images 1:1 (§3.2)?
4. Does "Next" cross module boundaries, or stop at the end of a module?
5. Is there a course-manifest JSON behind the curtain that would give the full lesson list in one
   request instead of a click-walk?
6. Rate limiting / bot detection — the Udemy work needed a UI fallback when the API path was
   blocked; assume the same may be true here.

### 4.7 Reusable assets already on disk

| Need | Use |
|---|---|
| Cookie loading + interactive login | `scripts/udemy_auth.py` |
| Playwright lesson walk | `scripts/udemy_ui.py` |
| Video source discovery | `scripts/inspect_substack_video.py` |
| Streaming video download | `scripts/fetch_substack_video_mp4.py` |
| Page → PDF | `scripts/_print_deck_pdf.py` |
| 2× audio repair + transcribe | `scripts/_transcribe_slowed.py` |
| 1× transcribe | `scripts/transcribe_mp4.py` |
| pHash run segmentation | `scripts/_mp4_dedup_segments.py` |
| Contact sheets | `scripts/_montage_from_runs.py` — **fix the `%04d` assumption** |
| Curate + manifest | `scripts/mp4wizwhisp_curate.py` |
| Emerald HTML theme | `Refs/formatted_transcript_style.html` |
| House style spec | `Notes/FormattedTranscript_Style.md` |

### 4.8 Things the skill must not lose

The parts of these five transcripts that took judgement, not mechanism:

- Saying **where every figure came from**, and why some carry timestamps and some don't.
- Declaring corrected transcription artifacts, and flagging the ones left uncertain.
- Noticing when a recording is **incomplete or corrupt** and saying so in the header rather than
  silently shipping a gap.
- Preferring the fullest build state of an animated slide.
- Captions that describe the actual content, written after looking at the frame at full size.

A fully automatic pipeline can do the capture and the mechanics. The review pass — contact sheets,
full-resolution confirmation, and the editorial decisions above — should stay a deliberate step,
not be assumed away.
