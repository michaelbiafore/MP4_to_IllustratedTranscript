# pngs-to-csv — install notes

A portable Claude Code skill. Reconstructs one CSV from row-sequential PNG screenshots of a
spreadsheet, reading the images directly — no OCR binary.

Everything lives in `SKILL.md`. There are no bundled scripts, no `.venv`, no project layout
assumptions, and no repo-relative paths: the whole thing is one Markdown file you can copy
anywhere.

## Install

Copy the `pngs-to-csv/` folder into either:

| Location | Scope |
|---|---|
| `<your-repo>/.claude/skills/pngs-to-csv/` | that project only |
| `~/.claude/skills/pngs-to-csv/` | every project on the machine |

Claude picks it up from the `description` in the frontmatter — ask for a CSV from spreadsheet
screenshots and it triggers on its own.

### Prefer an explicit slash command?

Copy `SKILL.md` to `<your-repo>/.claude/commands/pngs-to-csv.md` instead, and invoke it as
`/pngs-to-csv img1.png img2.png`. The YAML frontmatter is harmless there. Both installs can
coexist.

## Requirements

- **`uv`** on PATH — the crop/zoom steps call `uv run --with pillow python -c ...`, which
  fetches Pillow into a throwaway environment (~135 ms) and needs no Python project in the
  working directory.
- No `uv`? Any Python with **Pillow** installed works — substitute plain `python` in those
  snippets.
- Nothing else. No OCR engine, no system packages.

## What it writes

- The CSV, by default **beside the first PNG**, named after its stem. Override with `--out`.
- Scratch crops used for verification go to a system temp directory, not your folder.

## Provenance

Ported from `.claude/commands/pngs-to-csv.md` in the `MP4_to_IllustratedTranscript` repo.
Changes made for portability: `uv run` → `uv run --with pillow`; the repo's `Input/` and
`Output/` defaults replaced with paths relative to the source PNGs; scratch crops redirected to
a temp directory; hard-coded column pixel offsets turned into measured arguments; file paths
passed as `argv` rather than interpolated into the source string, so the snippets survive
different shells.
