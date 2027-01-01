# Gridify Slides — Thumbnail Grid Viewer

Generate an HTML file that displays all slides from a reveal.js deck as a grid of thumbnails.

**Input file**: $ARGUMENTS

## Instructions

1. **Resolve the input file path**:
   - If the path contains only a filename (no directory separators), look for it in the `Output/Slides/` directory
   - If the path contains a full path, use that path directly

2. **Read the input HTML file** and verify it is a reveal.js presentation (contains `<div class="reveal">` and `<div class="slides">`)

3. **Count the number of slides** by counting top-level `<section>` elements inside `<div class="slides">` (do not count nested `<section>` elements used for vertical slides)

4. **Derive the output filename**:
   - Extract the base filename (without path and without `.html` extension)
   - The output filename is: `{base_filename}_grid.html`
   - Place the output in the same directory as the input file

5. **Generate the grid HTML file** with this exact structure:

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{base_filename} — Thumbnail Grid</title>
<style>
  body { background: #111; margin: 0; padding: 20px; }
  .grid { display: flex; flex-wrap: wrap; gap: 16px; justify-content: center; }
  .cell { position: relative; width: 320px; height: 240px; overflow: hidden; border: 1px solid #333; border-radius: 6px; }
  .cell iframe { width: 960px; height: 700px; transform: scale(0.333); transform-origin: top left; border: none; pointer-events: none; }
  .label { position: absolute; bottom: 4px; right: 8px; color: #888; font: bold 12px sans-serif; }
</style>
</head>
<body>
<div class="grid">
<script>
for (let i = 0; i < SLIDE_COUNT; i++) {
  document.write(
    '<div class="cell">' +
    '<iframe src="INPUT_FILENAME#/' + i + '"></iframe>' +
    '<div class="label">' + (i+1) + '</div>' +
    '</div>'
  );
}
</script>
</div>
</body>
</html>
```

Replace:
- `SLIDE_COUNT` with the actual number of slides counted in step 3
- `INPUT_FILENAME` with just the filename (not full path) of the input HTML file, since the grid file is in the same directory

6. **Report** the output file path and the number of slides found.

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
