#!/usr/bin/env python3
"""
Collapse progressive slide reveals among video frame candidates, using OCR.

`skilljar_frames.py dedup` keeps the last frame of every *static run*. On a deck that
animates bullet by bullet, one slide is many static runs, so a 60-minute section
arrives as 150-odd candidates of which maybe 50 are distinct slides. Reviewing the
other 100 by eye is the single most expensive step in building a document, and it is
mechanical work: of eight frames of one slide, the one to keep is the one with every
label revealed.

That is the same subset rule `udemy_pdf_slides.py` applies to a slide PDF —
`drop page i <=> elems(i) subset of elems(i+1)` — but a video frame has no text spans
to compare, so the elements are recovered with OCR instead:

    drop candidate i  <=>  words(i) is a subset of words(j), for a later candidate j
                           of the same lecture, with nothing between them that breaks
                           the chain

Tesseract is noisy on anti-aliased slide text, so the test tolerates a small number of
words in the earlier frame that the later one lost (`--slack`, default 1) and ignores
frames with too little text to judge (`--min-words`, default 3) — an image-only title
card must never be collapsed into the next slide just because the empty set is a
subset of everything.

What it does NOT do is decide which slides are worth showing. It removes frames that
are *strictly superseded* by another frame of the same slide; the human review gate in
`/skilljar-course` Phase 2 still applies to what survives.

Outputs, in the module directory:
    ocr_cache.json            ref -> OCR text (slow to produce, so cached)
    candidates_slides.json    the surviving candidates, each with `title` and `text`
    picks_draft.json          [[ref, "<OCR title>"], ...] -- a starting point to edit
    _sheets_slides/           contact sheets of the survivors, if --sheets

Usage:
    python scripts/udemy_slide_runs.py <module_dir> [--sheets] [--force-ocr]
                                       [--slack 1] [--min-words 3]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

STOP = {"the", "and", "for", "are", "not", "but", "you", "that", "this", "with",
        "from", "they", "what", "when", "how", "its", "it's"}
WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9_.]{2,}")


def mmss(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def ocr(path: Path) -> str:
    """Tesseract via the CLI -- pytesseract is not installed in this venv."""
    r = subprocess.run(["tesseract", str(path), "-", "--psm", "6"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if r.returncode != 0:
        return ""
    return r.stdout


def words(text: str) -> set[str]:
    return {w.lower() for w in WORD_RE.findall(text)} - STOP


def ink(path: Path) -> tuple[float, float]:
    """(lit fraction, bright fraction) of a frame, measured at thumbnail size.

    These decks are light-on-dark, so the share of non-background pixels is a direct
    measure of how much is on the slide, and it separates two kinds of junk frame that
    OCR alone cannot:

    * a **fade to black** between slides reads `lit < 0.005` — OCR still returns the
      corner "Udemy" watermark, so a word count would call it a real slide;
    * a **half-faded** frame mid-transition keeps its layout but renders dim, so it is
      `lit` like a real slide while `bright` collapses. Measured on Module 1, a settled
      slide sits at bright/lit 0.65-0.97 and a fading one at 0.08.
    """
    with Image.open(path) as im:
        a = np.asarray(im.convert("L").resize((320, 180)), dtype=np.float32)
    return float((a > 60).mean()), float((a > 110).mean())


def title_of(text: str) -> str:
    """The first line with real words -- on this deck that is the slide title."""
    for line in text.splitlines():
        line = " ".join(line.split())
        # Drop OCR's bullet glyphs and rules before judging whether a line has content.
        probe = re.sub(r"^[^A-Za-z0-9]+", "", line)
        if len(probe) >= 4 and WORD_RE.search(probe):
            return probe[:90]
    return ""


def norm_title(t: str) -> str:
    """Title key for grouping. The corner watermark is not a title."""
    k = re.sub(r"[^a-z0-9 ]+", "", t.lower()).strip()
    k = re.sub(r"\s+", " ", k)
    return "" if k in {"gdemy", "udemy", "demy"} or len(k) < 5 else k


def collapse(cands: list[dict], slack: int, min_words: int,
             blank_lit: float, fade_ratio: float) -> tuple[list[dict], list[dict]]:
    """Reduce a lecture's candidates to one frame per settled slide.

    Three passes, cheapest and most certain first:

    1. **Blank and fading frames go.** They are transitions, never figures.
    2. **Same-title runs collapse to their fullest member.** On a titled deck this is
       the reliable signal: eight frames captioned "Persistence in Agentic AI" are one
       slide revealing itself, and the one to keep is the one with the most words.
    3. **The subset rule** then catches what is left — untitled slides, and reveals
       whose title OCR'd differently between frames.

    Returns (kept, dropped); each dropped frame records why.
    """
    drop: dict[str, str] = {}                       # ref -> reason

    # --- 1. blanks and fades ------------------------------------------------
    for c in cands:
        lit, bright = c["lit"], c["bright"]
        if lit < blank_lit:
            drop[c["ref"]] = "blank (fade between slides)"
        elif lit > 0 and bright / lit < fade_ratio:
            drop[c["ref"]] = "mid-fade (dim render of a slide shown settled elsewhere)"

    live = [c for c in cands if c["ref"] not in drop]
    toks = {c["ref"]: words(c["text"]) for c in live}

    # --- 2. consecutive same-title runs -------------------------------------
    i = 0
    while i < len(live):
        key = norm_title(live[i]["title"])
        j = i + 1
        if key:
            while (j < len(live) and live[j]["ordinal"] == live[i]["ordinal"]
                   and norm_title(live[j]["title"]) == key):
                j += 1
        if j - i > 1:
            run = live[i:j]
            # Fullest wins; a later frame breaks the tie, being the settled state.
            best = max(run, key=lambda c: (len(toks[c["ref"]]), c["module_t"]))
            for c in run:
                if c["ref"] != best["ref"]:
                    drop[c["ref"]] = f"earlier reveal of {best['ref']} ({key[:40]})"
        i = j

    live = [c for c in live if c["ref"] not in drop]

    # --- 3. subset rule for whatever the titles did not group ---------------
    for i, a in enumerate(live):
        ta = toks[a["ref"]]
        if len(ta) < min_words:
            continue
        for b in live[i + 1:]:
            if b["ordinal"] != a["ordinal"]:
                break                               # different lecture: chain ends
            tb = toks[b["ref"]]
            if len(tb) < min_words:
                continue
            if len(ta - tb) <= slack and len(tb) > len(ta):
                drop[a["ref"]] = f"subset of {b['ref']}"
                break
            # Once a later frame shares almost nothing with a, the slide has changed
            # and no frame beyond it can be a fuller version of this one.
            if len(ta & tb) < max(2, len(ta) // 4):
                break

    kept = [c for c in cands if c["ref"] not in drop]
    dropped = [{**c, "dropped_because": drop[c["ref"]]}
               for c in cands if c["ref"] in drop]
    return kept, dropped


def build_sheets(kept: list[dict], out_dir: Path, cols: int = 4, rows: int = 5,
                 thumb_w: int = 460) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("slides_*.jpg"):
        old.unlink()
    try:
        font = ImageFont.truetype("arial.ttf", 15)
    except OSError:
        font = ImageFont.load_default()

    pad, head = 6, 38
    per = cols * rows
    made = []
    for page in range((len(kept) + per - 1) // per):
        batch = kept[page * per:(page + 1) * per]
        th = round(thumb_w * 9 / 16)
        cell_h = th + head
        sheet = Image.new("RGB", (cols * (thumb_w + pad) + pad,
                                  rows * (cell_h + pad) + pad), "#111111")
        d = ImageDraw.Draw(sheet)
        for k, c in enumerate(batch):
            cx = pad + (k % cols) * (thumb_w + pad)
            cy = pad + (k // cols) * (cell_h + pad)
            with Image.open(c["path"]) as im:
                im = im.convert("RGB").resize((thumb_w, th), Image.LANCZOS)
                sheet.paste(im, (cx, cy + head))
            d.text((cx + 2, cy + 2), f"{c['ref']}  {mmss(c['module_t'])}",
                   fill="#7CFC7C", font=font)
            d.text((cx + 2, cy + 20), (c.get("title") or "")[:58],
                   fill="#DDDDDD", font=font)
        p = out_dir / f"slides_{page + 1:02d}.jpg"
        sheet.save(p, quality=84, optimize=True)
        made.append(p)
    return made


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("--slack", type=int, default=1)
    ap.add_argument("--min-words", type=int, default=3)
    ap.add_argument("--blank-lit", type=float, default=0.005,
                    help="lit fraction below which a frame is a fade to black")
    ap.add_argument("--fade-ratio", type=float, default=0.30,
                    help="bright/lit below which a frame is a dim mid-fade")
    ap.add_argument("--sheets", action="store_true")
    ap.add_argument("--force-ocr", action="store_true")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--rows", type=int, default=5)
    a = ap.parse_args()

    md = Path(a.module_dir)
    cp = md / "candidates.json"
    if not cp.exists():
        raise SystemExit(f"{cp} missing -- run `skilljar_frames.py sheets` first")
    cands = json.loads(cp.read_text(encoding="utf-8"))["video"]
    if not cands:
        print("no video candidates")
        return 0

    # OCR is slow and the ink metrics are cheap, but both are cached together so a
    # re-run with different thresholds costs nothing.
    cache_p = md / "ocr_cache.json"
    cache = json.loads(cache_p.read_text(encoding="utf-8")) \
        if cache_p.exists() and not a.force_ocr else {}
    # Tolerate the older cache shape, which stored a bare OCR string per ref.
    cache = {k: (v if isinstance(v, dict) else {"text": v}) for k, v in cache.items()}
    todo = [c for c in cands if "lit" not in cache.get(c["ref"], {})]
    if todo:
        print(f"OCR + ink on {len(todo)} frame(s)...", flush=True)
        for i, c in enumerate(todo, 1):
            p = Path(c["path"])
            e = cache.setdefault(c["ref"], {})
            if "text" not in e:
                e["text"] = ocr(p)
            e["lit"], e["bright"] = ink(p)
            if i % 50 == 0:
                print(f"  ...{i}/{len(todo)}", flush=True)
        cache_p.write_text(json.dumps(cache, indent=1, ensure_ascii=False),
                           encoding="utf-8")

    for c in cands:
        e = cache.get(c["ref"], {})
        c["text"] = e.get("text", "")
        c["title"] = title_of(c["text"])
        c["lit"], c["bright"] = e.get("lit", 1.0), e.get("bright", 1.0)

    kept, dropped = collapse(cands, a.slack, a.min_words, a.blank_lit, a.fade_ratio)

    (md / "candidates_slides.json").write_text(
        json.dumps({"kept": kept, "dropped": dropped}, indent=1, ensure_ascii=False),
        encoding="utf-8")
    (md / "picks_draft.json").write_text(
        json.dumps([[c["ref"], c["title"]] for c in kept], indent=1, ensure_ascii=False),
        encoding="utf-8")

    by_les: dict[int, int] = {}
    for c in kept:
        by_les[c["ordinal"]] = by_les.get(c["ordinal"], 0) + 1
    import collections
    why = collections.Counter(d["dropped_because"].split(" of ")[0].split(" (")[0]
                              for d in dropped)
    print(f"{len(cands)} candidates -> {len(kept)} slides ({len(dropped)} dropped)")
    for reason, k in why.most_common():
        print(f"    {k:>4}  {reason}")
    for o in sorted(by_les):
        print(f"  L{o:02d}: {by_les[o]}")

    if a.sheets:
        made = build_sheets(kept, md / "_sheets_slides", a.cols, a.rows)
        print(f"{len(made)} sheet(s) -> {md / '_sheets_slides'}")
    print(f"draft picks -> {md / 'picks_draft.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
