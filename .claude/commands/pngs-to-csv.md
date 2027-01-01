# PNGs → CSV

Reconstruct a **single CSV** from a set of **PNG screenshots of a spreadsheet**, where the
images are **row-sequential** — image 1 shows the top rows, image 2 the next block, and so on.

This is a transcription job, not an OCR job. There is no OCR binary in the loop: you read the
images yourself. That makes you accurate on glyphs but vulnerable to three specific failure
modes that this procedure exists to eliminate:

1. **Row drift** — a number read off the wrong row because the eye travelled across a wide gap.
2. **Seam error** — rows silently lost or duplicated where two images meet.
3. **Clipped text transcribed as if complete** — a cell truncated by the next column or by the
   image edge, copied verbatim and quietly wrong.

**Arguments**: $ARGUMENTS

## Argument Parsing

Parse as: `<png_path> [<png_path> ...] [--out PATH] [--delimiter CHAR] [--no-header]`

- **png_path** (one or more, required): the screenshots, **given in row order**. If a path has
  no directory separator, look in `Input/`. Accept a glob (`Input/sheet_*.png`) and sort it
  naturally — but if the filenames don't sort into row order (e.g. `_02` before the unsuffixed
  one), **ask rather than guess**: a wrong order silently scrambles the output.
- **--out PATH** (optional): output CSV. Default `Output/{first_png_stem}.csv`. Resolve
  relative paths against the **current working directory**, and say the full path in the
  report so the user can redirect it.
- **--delimiter CHAR** (optional): default `,`.
- **--no-header** (optional): treat row 1 as data, not as column names.

---

## Phase 1 — Probe before reading

```bash
ls -la <each png>
uv run python -c "from PIL import Image; print([(f, Image.open(f).size) for f in [...]])"
```

Confirm every file exists and note the pixel dimensions — you need them to compute crop boxes
in Phase 3. Do not proceed if a file is missing; a gap in the middle of a sequence is
unrecoverable and must be reported, not papered over.

---

## Phase 2 — Read each image whole

Read every PNG at full resolution with the Read tool, in order. On this first pass, capture:

- the **header row** (column names, left to right);
- every row's values;
- the **row-number gutter**, if the screenshot includes one — this is the single most valuable
  artifact in the image and Phase 3 depends on it;
- any cell whose text appears to **run into the next column** or to be **cut by the image
  edge**. Mark these; do not resolve them yet.

Note the visual sort order too (e.g. grouped by one column, then descending by a count). It is
a free integrity check in Phase 6.

---

## Phase 3 — Prove the images are contiguous

**Never assume two screenshots abut.** They commonly overlap by a row, and they occasionally
skip one. Settle it from evidence:

**With a row-number gutter** — the reliable case. Crop the gutter at the seam from both images
and zoom ~3×, then read the numbers directly:

```bash
uv run python -c "
from PIL import Image
a=Image.open('img1.png'); b=Image.open('img2.png')
a.crop((0, a.height-160, 520, a.height)).resize((1560,480)).save('seam_a.png')
b.crop((0, 0, 520, 160)).resize((1560,480)).save('seam_b.png')"
```

Gutter digits are often clipped to their last digit or two by the crop — that is still enough
to confirm `…7, …8` continues into `…8 (partial), …9`.

**Without a gutter** — match on content. The last full row of image *N* must appear as the
first (often partially cropped) row of image *N+1*, or the two must be provably adjacent in the
sort order. Overlapping rows are transcribed **once**.

Record the row range each image covers, and state it in the final report. If you cannot prove
contiguity, say so plainly and do not invent the join.

---

## Phase 4 — Recover what the edges cut off

A row straddling a seam often has its right-hand columns cut by the bottom of image *N* and
its left-hand columns cut by the top of image *N+1*. **The missing half is usually present in
the other image** — crop and zoom to recover it rather than leaving a hole:

```bash
uv run python -c "
from PIL import Image
a=Image.open('img1.png')
a.crop((880, a.height-62, a.width, a.height)).resize((1248,248)).save('edge.png')"
```

For a cell clipped by the **next column** rather than by the image edge, zoom in to confirm the
truncation is real (the final glyph will be cut mid-stroke, e.g. `not in corp|`). The full
string is **not present anywhere in the images** and cannot be recovered by looking harder —
so infer the most plausible completion from the column's other values and the row's context,
write it, and **flag it explicitly in the report** as inferred. Never present an inference as
a reading.

---

## Phase 5 — Second pass: pair the key column with the numeric ones

The highest-risk error is a number landing on the wrong row, and it is invisible in the output.
Defeat it by cropping the **identifier column** and the **numeric columns** and pasting them
**side by side**, so no wide gap separates what your eye must associate:

```bash
uv run python -c "
from PIL import Image
img=Image.open('img1.png')
def pair(y0,y1,out):
    L=img.crop((0,y0,185,y1)); R=img.crop((985,y0,img.width,y1))
    c=Image.new('RGB',(L.width+R.width, y1-y0),'white')
    c.paste(L,(0,0)); c.paste(R,(L.width,0))
    c.resize((int(c.width*2.4), int(c.height*2.4))).save(out)
pair(8,590,'pair_1.png'); pair(590,img.height,'pair_2.png')"
```

Read those crops and reconcile against Phase 2. Every numeric value gets seen twice, in two
different spatial arrangements. Do the same for any other column where a misread would be
costly and hard to spot.

---

## Phase 6 — Emit via the `csv` module, then validate

Write a small generator script holding the rows as a Python list and emit with `csv.writer` —
**never** hand-assemble comma-joined strings, which breaks the moment a cell contains a comma,
a quote or a newline:

```python
import csv
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, delimiter=DELIM)
    w.writerow(HEADER)
    w.writerows(ROWS)
```

Then **validate the artifact, not your intention** — read the file back:

```python
rows = list(csv.reader(open(OUT, encoding="utf-8")))
assert len({len(r) for r in rows}) == 1          # uniform column count
# numeric columns really are numeric
# row count == (sum of rows per image) - (overlapping rows counted once)
# print the seam rows by index and eyeball them against the screenshots
# if the sheet was visibly sorted, assert that order still holds
```

The sort-order check is worth the four lines: a transposed or dropped row usually breaks a
monotonic sequence, which catches errors no per-cell review would.

---

## Phase 7 — Report

State, concisely:

- output path (**absolute**, since `Output/` resolves against the cwd and the PNGs often live
  elsewhere — offer to move it if the user likely meant a folder beside the source);
- row and column counts, and the sheet row range each image covered;
- the contiguity finding ("image 1 ends at row 38; image 2 opens with a clipped row 38 above
  its first full row 39 — nothing missing between them");
- **every inferred or uncertain value**, with the reasoning and the blast radius ("if wrong,
  it's one find-and-replace across 14 rows");
- any structural quirk that looks like a transcription gap but isn't (e.g. legitimately empty
  cells in the source).

---

## Quality Checklist

- [ ] Every PNG probed for existence and dimensions before any reading.
- [ ] Images read in **row order**; ambiguous filename ordering queried, not guessed.
- [ ] Contiguity **proved** at every seam from the gutter or from matching content; overlapping
      rows transcribed exactly once; the row range per image stated.
- [ ] Values clipped by an image edge recovered from the adjoining image.
- [ ] Values clipped by a **column boundary** identified as unrecoverable, inferred, and
      **flagged as inferred** in the report.
- [ ] Numeric (and other high-risk) columns verified a second time via the paired-crop pass.
- [ ] Written with `csv.writer`; round-trips through `csv.reader` at a uniform column count.
- [ ] Row count reconciles against the per-image counts; seam rows printed and checked.
- [ ] Visible sort order of the source asserted to still hold, where one exists.
- [ ] Empty cells in the source preserved as empty — and called out so they don't read as loss.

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

**For this command:** it does not build a formatted-transcript HTML itself, so there is
nothing to run here *today*. Apply the rule the moment that changes — if this command
grows an HTML document with a Table of Contents, or you hand its output to a `/format-*`
command, that document gets the backlinks. **Slide decks are exempt**: a reveal.js deck
has no TOC, and its navigation is the deck itself.
