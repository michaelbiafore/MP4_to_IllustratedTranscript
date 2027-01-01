# Fetch YouTube Transcript

Download a YouTube video transcript and save it to the Input directory.

**YouTube URL**: $ARGUMENTS

## Instructions

1. **Run the fetch script** using uv to ensure the correct environment:
   ```bash
   uv run python scripts/fetch_transcript.py "$ARGUMENTS"
   ```

2. **Report the result**:
   - Confirm the output filename and location
   - Show a preview of the transcript (first 10-15 lines)
   - Remind the user they can run `/format-transcript <filename>` on the new file

## Error Handling

- If the video has no transcript available, report this to the user
- If the URL format is invalid, show examples of valid formats:
  - `https://youtu.be/VIDEO_ID`
  - `https://www.youtube.com/watch?v=VIDEO_ID`
- If pytube fails to get the title, the script will error - suggest trying again or checking the URL

## Example Usage

```
/fetch-transcript https://youtu.be/uVZMc-i5EEs
```

Output will be saved as: `Input/{VideoTitle}_RAW_TRANSCRIPT.md`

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
