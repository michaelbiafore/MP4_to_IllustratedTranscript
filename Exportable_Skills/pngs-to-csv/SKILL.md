---
name: pngs-to-csv
description: Reconstruct a single CSV from row-sequential PNG screenshots of a spreadsheet, reading the images directly rather than shelling out to OCR. Use this whenever someone hands over screenshots, screen captures, or photos of a spreadsheet, table, or grid and wants the data back as CSV, TSV, or a real sheet — including phrasings like "transcribe this table", "turn these screenshots into a spreadsheet", "I couldn't export it so I just grabbed screenshots", or any request supplying several images that each cover a successive block of rows. Reach for it even when the job looks like a quick retype, because the procedure exists to defeat three failure modes that are invisible in the finished file — row drift, rows lost or doubled where two images meet, and text clipped by a column boundary copied as if it were complete.
---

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

Each of these produces a file that *looks* finished. That is why the phases below spend their
effort on proof rather than on speed.

## Inputs

Take from the request: `<png_path> [<png_path> ...] [--out PATH] [--delimiter CHAR] [--no-header]`

- **png_path** (one or more, required): the screenshots, **in row order**. Accept a glob and
  sort it naturally — but if the filenames don't sort into row order (e.g. `_02` sorting before
  the unsuffixed original), **ask rather than guess**: a wrong order silently scrambles the
  output, and the result still looks plausible.
- **--out PATH** (optional): output CSV. Default: **beside the first PNG**, named after its
  stem — `<dir of first png>/<first_png_stem>.csv`. Writing the result next to its source is
  what someone handing you a folder of screenshots expects. Resolve a relative `--out` against
  the current working directory, and state the absolute path in the report.
- **--delimiter CHAR** (optional): default `,`.
- **--no-header** (optional): treat row 1 as data, not as column names.

## Dependencies

The crop/zoom snippets need **Pillow**. `uv run --with pillow` fetches it into a throwaway
environment in well under a second and works in any directory, with or without a Python project
present — which is what keeps this skill portable. If `uv` isn't installed, substitute plain
`python` in any directory where Pillow is already available.

The snippets below take their file paths as **command-line arguments** rather than embedding
them in the source string. That keeps them safe from quoting differences between shells.

---

## Phase 1 — Probe before reading

```bash
uv run --with pillow python -c "
import sys
from PIL import Image
for f in sys.argv[1:]:
    im = Image.open(f)
    print(f, im.size, im.mode)
" <png_path> [<png_path> ...]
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
  artifact in the image, and Phase 3 depends on it;
- the approximate **x pixel boundary of each column**, which you'll need to build the crops in
  Phases 4 and 5. These differ per sheet, so measure them here rather than reusing any numbers
  you've seen before;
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
uv run --with pillow python -c "
import sys, tempfile, pathlib
from PIL import Image
a, b = Image.open(sys.argv[1]), Image.open(sys.argv[2])
d = pathlib.Path(tempfile.mkdtemp(prefix='pngs2csv_'))
a.crop((0, a.height - 160, 520, a.height)).resize((1560, 480)).save(d / 'seam_a.png')
b.crop((0, 0, 520, 160)).resize((1560, 480)).save(d / 'seam_b.png')
print(d / 'seam_a.png'); print(d / 'seam_b.png')
" img1.png img2.png
```

Read the two printed paths. The `520` is the gutter width and the `160` the slice depth — widen
either if the digits don't land inside the crop. Gutter digits are often clipped to their last
digit or two, and that is still enough to confirm `…7, …8` continues into `…8 (partial), …9`.

**Without a gutter** — match on content. The last full row of image *N* must appear as the
first (often partially cropped) row of image *N+1*, or the two must be provably adjacent in the
sort order. Overlapping rows are transcribed **once**.

Record the row range each image covers, and state it in the final report. If you cannot prove
contiguity, say so plainly and do not invent the join.

Scratch crops go to a temp directory on purpose — they're debris, and leaving them in the
user's folder next to their real data is both confusing and easy to forget to clean up.

---

## Phase 4 — Recover what the edges cut off

A row straddling a seam often has its right-hand columns cut by the bottom of image *N* and
its left-hand columns cut by the top of image *N+1*. **The missing half is usually present in
the other image** — crop and zoom to recover it rather than leaving a hole:

```bash
uv run --with pillow python -c "
import sys, tempfile, pathlib
from PIL import Image
a = Image.open(sys.argv[1])
x0, depth = int(sys.argv[2]), int(sys.argv[3])     # left edge of the cut columns; rows to grab
d = pathlib.Path(tempfile.mkdtemp(prefix='pngs2csv_'))
out = d / 'edge.png'
a.crop((x0, a.height - depth, a.width, a.height)).resize((1248, 248)).save(out)
print(out)
" img1.png 880 62
```

For a cell clipped by the **next column** rather than by the image edge, zoom in to confirm the
truncation is real (the final glyph will be cut mid-stroke, e.g. `not in corp|`). The full
string is **not present anywhere in the images** and cannot be recovered by looking harder —
so infer the most plausible completion from the column's other values and the row's context,
write it, and **flag it explicitly in the report** as inferred. Never present an inference as
a reading: the user can check a flagged guess in seconds, but an unflagged one can survive for
years.

---

## Phase 5 — Second pass: pair the key column with the numeric ones

The highest-risk error is a number landing on the wrong row, and it is invisible in the output.
Defeat it by cropping the **identifier column** and the **numeric columns** and pasting them
**side by side**, so no wide gap separates what your eye must associate:

```bash
uv run --with pillow python -c "
import sys, tempfile, pathlib
from PIL import Image
img = Image.open(sys.argv[1])
key_w, num_x = int(sys.argv[2]), int(sys.argv[3])  # width of the key column; left edge of the numerics
d = pathlib.Path(tempfile.mkdtemp(prefix='pngs2csv_'))
def pair(y0, y1, name):
    L = img.crop((0, y0, key_w, y1)); R = img.crop((num_x, y0, img.width, y1))
    c = Image.new('RGB', (L.width + R.width, y1 - y0), 'white')
    c.paste(L, (0, 0)); c.paste(R, (L.width, 0))
    c.resize((int(c.width * 2.4), int(c.height * 2.4))).save(d / name)
    print(d / name)
pair(8, img.height // 2, 'pair_1.png')
pair(img.height // 2, img.height, 'pair_2.png')
" img1.png 185 985
```

`key_w` and `num_x` come from the column boundaries you measured in Phase 2 — they are
properties of the sheet in front of you, not constants. Split into two crops (or more) so each
stays legible after the 2.4× zoom.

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

- output path (**absolute**, since the PNGs often live somewhere other than the working
  directory — offer to move it if the user likely meant a different folder);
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
- [ ] Scratch crops left in the temp directory, not in the user's folder.
