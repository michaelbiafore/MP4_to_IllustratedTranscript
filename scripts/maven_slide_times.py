#!/usr/bin/env python3
"""
Align a module's slide deck(s) against its lecture videos, so every slide figure
carries the time it was actually on screen.

Why this exists
---------------
udemy_pdf_slides.do_manifest spreads a lecture's pages evenly across its runtime,
because under Widevine "nothing in the PDF says when a slide was on screen, and the
video that would say so is DRM-locked". On Maven the video is NOT locked, and it is a
clean full-frame render of the same deck pages -- no webcam PiP, no browser chrome. So
placement stops being an approximation and becomes a measurement.

The metric (measured, plans/PLAN_FetchMaven_01.md §3.2)
-------------------------------------------------------
z-normalised greyscale correlation does NOT work: slides are mostly white with sparse
ink, so the correct page scored +0.255 against noise around -0.10. A naive >0.5 cutoff
returns almost nothing and looks like the method failing.

**Ink-mask Dice at 256x144** is the metric: on one measured frame the correct page
scored 0.375 against 0.103 for the best non-duplicate rival.

Two properties fall out of it for free:
  * Partial reveals resolve themselves -- a page built bullet by bullet matches its
    final form best, so the longest run lands on the settled slide. No OCR, no ink
    heuristics, and udemy_slide_runs.py is not needed.
  * Identical pages (this deck repeats one agenda slide as a per-lecture divider) tie
    exactly. The tie is broken by the monotonic floor below, never by score.

The invariant, and why the threshold is low
-------------------------------------------
Pages are taught front to back, so a lecture cannot be showing a page an earlier
lecture has already moved past. That is enforced TWICE: as a floor applied while
matching (pages below it are masked out), and as an assertion afterwards that refuses
to continue on a crossing.

The floor is what lets DICE_MIN sit at 0.16. Dice is weak where consecutive slides
share a layout and differ only in fine text -- Doc 02 pages 40/41 are the same template
around two different arXiv screenshots, and score 0.20 correct against 0.16 for each
other. Raising the threshold to reject that ambiguity instead rejected the slides
themselves: at 0.25 the lecture read as 43% covered and was misclassified a screen demo,
when in fact every frame of it is a deck page. Measured on Doc 02:

    dice_min   L05 coverage   partition
    0.25         43.4%  ->  misread as a demo
    0.20         78.3%      OK
    0.16         82.7%      OK          <- default
    0.15  (no floor)        VIOLATED: a frame of p42 claimed p18

So the floor does the discrimination that the threshold cannot, and the assertion is
load-bearing rather than decorative -- it is what caught the 0.15 failure.

Usage:
    python scripts/maven_slide_times.py align  <module_dir> [--dice-min 0.16]
    python scripts/maven_slide_times.py render <module_dir> [--width 1280]
"""
from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import fitz
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

MATCH_W, MATCH_H = 256, 144
INK_THRESHOLD = 200          # 8-bit grey below this counts as ink
DICE_MIN = 0.16           # calibrated below; the monotonic floor is what makes it safe
LOOKBACK = 1              # pages a lecture may re-show from the one before it
COVERAGE_MIN = 0.70          # below this a lecture is a demo, not a slide deck
SLIDE_W = 1280               # house rule: downscale before base64
MIN_RUN_S = 3                # a page must hold the screen this long to be a figure


def mmss(s: float) -> str:
    s = int(round(s or 0))
    return f"{s // 60}:{s % 60:02d}"


def ink_mask(im: Image.Image) -> np.ndarray:
    g = im.convert("L").resize((MATCH_W, MATCH_H), Image.BILINEAR)
    return np.asarray(g, dtype=np.uint8) < INK_THRESHOLD


def deck_masks(pdf: Path) -> tuple[np.ndarray, fitz.Document]:
    doc = fitz.open(pdf)
    out = []
    for i in range(doc.page_count):
        page = doc[i]
        zoom = MATCH_W / page.rect.width
        pm = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
        out.append(ink_mask(Image.open(io.BytesIO(pm.tobytes("png")))))
    return np.stack(out), doc


PROBE_W, PROBE_H = 480, 270  # measure the matte here, then crop before matching
MATTE_LEVEL = 24             # 8-bit grey at or below this is the surround, not slide
MATTE_MIN_AREA = 0.50        # a box smaller than this is not a matte; distrust it
MATTE_SLACK = 0.02           # a box this close to full frame is no matte at all
MATTE_LIT_FRAC = 0.5         # lit in this share of frames to count as slide region
MATTE_SIDE_FRAC = 0.5        # and lit across this share of the opposite extent

# --- browser chrome -------------------------------------------------------
# A lecture presented from a browser (Doc 03 is presented out of Figma) keeps the tab
# bar and the URL bar inside the lit region, so the measured content box comes out
# TALLER than the deck's 16:9. Measured there: 396x235, aspect 1.685 against 1.778.
# Matching that against full-bleed page masks displaces every stroke, which is the same
# failure the matte crop was written for -- 7 of 21 pages placed, and one of them out
# of time order. The excess is always furniture, and furniture is the part of the frame
# that never changes, so it is trimmed one row at a time off whichever edge varies least.
ASPECT_TOL = 0.015           # |box aspect - page aspect| this close needs no trim
ASPECT_MAX_TRIM = 0.25       # refuse to "fix" a box that is the wrong shape by more

# --- presenter composited over the slide ----------------------------------
# Some lectures composite a background-removed talking head over the deck. There is no
# bordered PiP to find by edges; what gives it away is that it is the only thing that
# changes between CONSECUTIVE samples. A slide changes a few dozen times in a lecture,
# so a slide pixel's change frequency is ~1%, while the presenter's is 50-80%.
# Measured: 0.824 max on the lecture that has one, 0.068 and 0.040 on two that do not.
OCCL_LEVEL = 6               # 8-bit grey delta below this is codec noise
OCCL_FREQ = 0.20             # change this often and you are not slide content
OCCL_MIN_PX = 40             # a smaller blob is noise, not a presenter
OCCL_MIN_FRAMES = 20         # too few samples for the statistic to mean anything
OCCL_MAX_AREA = 0.25         # refuse to mask away more of the slide than this
OCCL_PAD = 0.02              # of the slide's smaller side

# --- the presentation tool's own toolbars ---------------------------------
# Figma's present mode drops a dark toolbar over the top of the slide whenever the
# mouse moves. It is not caught by the change-frequency test above (it is static while
# it is up), and because it is a solid dark band it adds ink by the thousand: measured
# on Doc 03, frame ink tripled from 2,538 to 5,855 px the moment it appeared, which was
# enough for the deck's dark COVER page -- 86% ink, and never actually shown -- to
# out-score the real slide for three and a half minutes.
# The statistic is per-row darkness frequency, counted only over frames whose slide is
# light overall so that genuinely dark slides do not look like chrome. Measured on
# Doc 03: 0.316 across rows 2-9% of slide height, and 0.000 on every other row.
# A toolbar is a SOLID BAND that goes dark together, which is what separates it from
# a slide that happens to have a dark element near an edge. Measured across the course:
# the real toolbar is 17 adjacent rows all at 0.316, while the false positives are one
# or two isolated rows at 0.048-0.165 (a dark footer rule on a handful of slides, and a
# one-pixel edge artifact). Requiring both a frequency floor and a contiguous run
# separates every observed case.
BAND_EDGE = 0.12             # only the outer 12% of rows can be toolbar
BAND_LIGHT = 140             # a slide this bright overall is not a dark slide
BAND_DARK = 90               # a row this dark inside a light slide is chrome
BAND_FREQ = 0.10             # dark this often (and not always) and it is an overlay
BAND_MIN_ROWS = 4            # fewer adjacent rows than this is slide content, not chrome


def content_box(frames: np.ndarray,
                target_aspect: float | None = None) -> tuple[int, int, int, int] | None:
    """The slide's rectangle inside a matted frame, or None when it fills the frame.

    Some lectures render the deck centred on black rather than full-bleed (Doc 04
    sits at ~92%). The page masks are full-bleed, so matching an un-cropped frame
    displaces every stroke by several pixels at the match resolution -- enough that
    fine-text pages lose to whichever page happens to be nearly blank, which shows
    up as 100% coverage spread over two or three pages.

    A matte is black for the whole lecture, so the box comes from how OFTEN a pixel is
    lit rather than from the pixel-wise maximum. The maximum was the original statistic
    and it fails on a lecture that changes layout: Doc 09's Linguistic Metrics opens on
    a full-screen talking head and only later switches to a browser showing the deck, so
    `max` unions the two and returns a 4:3 box that is neither -- measured 360x270,
    aspect 1.333 against the deck's 1.778. Requiring a pixel to be lit in at least half
    the frames returns 360x207 (1.739) instead, and is within a pixel of the maximum on
    every lecture that does not change layout.

    The extent is then the LONGEST CONTIGUOUS RUN of lit rows and columns rather than
    the first-to-last bounding box, because chrome can be a detached bright strip with
    black between it and the slide. On that same lecture the browser's URL bar is a
    bright band at rows 28-45, the slide runs from row ~65 to ~225, and the gap between
    them is black: the bounding box spans both and comes out at 1.425, while the longest
    run finds the slide alone. On a lecture that is simply matted there is one run and
    the two agree exactly.
    """
    if frames.size == 0:
        return None
    lit = (frames > MATTE_LEVEL).mean(axis=0) > MATTE_LIT_FRAC
    h, w = lit.shape

    def longest_run(flags: np.ndarray) -> tuple[int, int] | None:
        best = cur = None
        for i, on in enumerate(flags):
            if on:
                cur = (i, i) if cur is None else (cur[0], i)
                if best is None or cur[1] - cur[0] > best[1] - best[0]:
                    best = cur
            else:
                cur = None
        return best

    # Rows and columns are resolved against each other: a column counts as slide if it
    # is lit down most of the slide's ROWS, which is what keeps a one-row-tall URL bar
    # from making every column it spans look like slide.
    rows_i, cols_i = np.arange(h), np.arange(w)
    for _ in range(3):
        c = longest_run(lit[rows_i].mean(axis=0) > MATTE_SIDE_FRAC)
        if not c:
            return None
        cols_i = np.arange(c[0], c[1] + 1)
        rr = longest_run(lit[:, cols_i].mean(axis=1) > MATTE_SIDE_FRAC)
        if not rr:
            return None
        rows_i = np.arange(rr[0], rr[1] + 1)
    t, b, l, r = int(rows_i[0]), int(rows_i[-1]), int(cols_i[0]), int(cols_i[-1])
    if (b - t + 1) * (r - l + 1) < MATTE_MIN_AREA * h * w:
        # A small box is usually a measurement that has gone wrong -- but not when its
        # SHAPE is the deck's. Doc 09's guest lecture presents Google Slides in a window
        # filling 38% of the frame, and the box converges on 295x167, aspect 1.7665
        # against the deck's 1.7778: agreement to 0.6% on a quantity nothing in the
        # measurement was aiming at. That is far better evidence than size is.
        shaped = (target_aspect
                  and abs((r - l + 1) / (b - t + 1) - target_aspect)
                  <= ASPECT_TOL * target_aspect)
        if not shaped:
            print(f"  ! content box {r-l+1}x{b-t+1} of {w}x{h} is too small to trust "
                  "— matching the full frame", file=sys.stderr)
            return None
        print(f"  small box {r-l+1}x{b-t+1} of {w}x{h} "
              f"({100*(b-t+1)*(r-l+1)/(h*w):.0f}% of frame) kept: its aspect "
              f"{(r-l+1)/(b-t+1):.3f} matches the deck's {target_aspect:.3f}")
    full = ((b - t + 1) >= (1 - MATTE_SLACK) * h
            and (r - l + 1) >= (1 - MATTE_SLACK) * w)
    if target_aspect:
        t, b, l, r = fit_aspect(frames, t, b, l, r, target_aspect, h, w)
        full = full and (b - t + 1) >= (1 - MATTE_SLACK) * h
    if full:
        return None
    return t, b, l, r


def fit_aspect(frames: np.ndarray, t: int, b: int, l: int, r: int,
               target: float, fh: int, fw: int) -> tuple[int, int, int, int]:
    """Trim the furniture that makes a content box the wrong shape for the deck.

    The deck's pages have a fixed aspect, so the slide region of the frame must have it
    too. Anything making the box the wrong shape -- a browser tab bar above the slide,
    a player control strip below it -- is chrome, and chrome is static. Trim a row at a
    time from whichever edge has the lower temporal variance until the shape is right.

    **Only an edge that is inset from the frame may be trimmed.** Chrome sits between
    the matte and the slide, so if the content already runs to the very edge of the
    frame there is no room for chrome beyond it, and a wrong aspect means the OTHER
    dimension was under-measured instead. Doc 05's Human Evals is the case that proves
    it: 451x270 at 1.670 in a 480x270 frame, touching the top and bottom edges. Trimming
    16 rows to force 1.778 cut real slide away and took the lecture from 9 pages at 100%
    coverage down to 5 at 83%.
    """
    bh, bw = b - t + 1, r - l + 1
    if bh < 2 or bw < 2 or abs(bw / bh - target) <= ASPECT_TOL * target:
        return t, b, l, r
    std = frames[:, t:b + 1, l:r + 1].std(axis=0)

    if bw / bh < target:                                    # too tall: trim rows
        can_top, can_bot = t > 0, b < fh - 1
        if not (can_top or can_bot):
            print(f"  aspect: box {bw}x{bh} ({bw/bh:.3f}) is taller than the deck's "
                  f"{target:.3f}, but it runs to both frame edges — not trimming")
            return t, b, l, r
        n = bh - int(round(bw / target))
        if not 0 < n <= ASPECT_MAX_TRIM * bh:
            return t, b, l, r
        top = bot = 0
        for _ in range(n):
            # Pick the quieter of the edges that are actually trimmable.
            if can_top and (not can_bot
                            or std[top].mean() <= std[bh - 1 - bot].mean()):
                top += 1
            else:
                bot += 1
        print(f"  aspect: box {bw}x{bh} ({bw/bh:.3f}) is taller than the deck's "
              f"{target:.3f} — trimmed {top} row(s) off the top, {bot} off the "
              f"bottom -> {bw/(bh-top-bot):.3f}")
        return t + top, b - bot, l, r

    can_lft, can_rgt = l > 0, r < fw - 1                    # too wide: trim columns
    if not (can_lft or can_rgt):
        print(f"  aspect: box {bw}x{bh} ({bw/bh:.3f}) is wider than the deck's "
              f"{target:.3f}, but it runs to both frame edges — not trimming")
        return t, b, l, r
    n = bw - int(round(bh * target))
    if not 0 < n <= ASPECT_MAX_TRIM * bw:
        return t, b, l, r
    lft = rgt = 0
    for _ in range(n):
        if can_lft and (not can_rgt
                        or std[:, lft].mean() <= std[:, bw - 1 - rgt].mean()):
            lft += 1
        else:
            rgt += 1
    print(f"  aspect: box {bw}x{bh} ({bw/bh:.3f}) is wider than the deck's "
          f"{target:.3f} — trimmed {lft} column(s) off the left, {rgt} off the "
          f"right -> {(bw-lft-rgt)/bh:.3f}")
    return t, b, l + lft, r - rgt


def toolbar_rows(frames: np.ndarray) -> tuple[int, int]:
    """Rows of transient toolbar at the top and bottom of the slide.

    Returns (n_top, n_bottom) counted from each edge. A row belongs to a toolbar if it
    goes dark in some -- but not all -- of the frames whose slide is light overall, and
    it is within BAND_EDGE of an edge. The mask runs from the edge through the furthest
    such row, because the strip between the edge and the toolbar is chrome as well.
    """
    T, h, w = frames.shape
    if T < OCCL_MIN_FRAMES or h < 10:
        return 0, 0
    f = frames.astype(np.float32)
    light = f.mean(axis=(1, 2)) > BAND_LIGHT
    n_light = int(light.sum())
    if n_light < OCCL_MIN_FRAMES:
        return 0, 0
    dark = ((f.mean(axis=2) < BAND_DARK) & light[:, None]).sum(0) / n_light
    edge = max(1, int(h * BAND_EDGE))
    flag = [bool(BAND_FREQ < d < 1.0) for d in dark]

    def band(ys: range) -> list[int]:
        """Rows in `ys` that belong to a contiguous run of at least BAND_MIN_ROWS."""
        keep, run = [], []
        for y in ys:
            if flag[y]:
                run.append(y)
            else:
                if len(run) >= BAND_MIN_ROWS:
                    keep += run
                run = []
        if len(run) >= BAND_MIN_ROWS:
            keep += run
        return keep

    top_rows = band(range(edge))
    bot_rows = band(range(h - edge, h))
    top = max(top_rows) + 1 if top_rows else 0
    bot = h - min(bot_rows) if bot_rows else 0
    if top or bot:
        print(f"  toolbar: {top} row(s) at the top, {bot} at the bottom go dark "
              f"transiently — masked in both frames and pages")
    return top, bot


def occlusion_box(frames: np.ndarray) -> tuple[int, int, int, int] | None:
    """A presenter composited over the slide, as a box anchored to its own corner.

    Returns a box in the coordinates of `frames` (already cropped to the slide), or
    None when nothing in the frame changes often enough to be a person. The blob is
    extended to the nearest corner because that is where such an overlay is anchored,
    and because the player's own controls sit in the same corner and come and go.

    The box is masked out of the page masks as well as the frames: the slide really is
    hidden there, so neither side should be scored on it.
    """
    T = frames.shape[0]
    if T < OCCL_MIN_FRAMES:
        return None
    h, w = frames.shape[1:]
    acc = np.zeros((h, w), dtype=np.int32)
    for i in range(1, T, 200):                      # chunked: the full diff stack of a
        j = min(T, i + 200)                         # 26-minute lecture is ~0.5 GB
        d = np.abs(frames[i:j].astype(np.int16) - frames[i - 1:j - 1].astype(np.int16))
        acc += (d > OCCL_LEVEL).sum(axis=0)
    hot = (acc / max(1, T - 1)) > OCCL_FREQ
    if hot.sum() < OCCL_MIN_PX:
        return None
    hr, hc = np.where(hot)
    t, b, l, r = int(hr.min()), int(hr.max()), int(hc.min()), int(hc.max())
    pad = max(2, int(OCCL_PAD * min(h, w)))
    t, b = max(0, t - pad), min(h - 1, b + pad)
    l, r = max(0, l - pad), min(w - 1, r + pad)
    if (t + b) / 2 > h / 2:
        b = h - 1
    else:
        t = 0
    if (l + r) / 2 > w / 2:
        r = w - 1
    else:
        l = 0
    if (b - t + 1) * (r - l + 1) > OCCL_MAX_AREA * h * w:
        print(f"  ! overlay box {r-l+1}x{b-t+1} covers more than "
              f"{OCCL_MAX_AREA:.0%} of the slide — not masking", file=sys.stderr)
        return None
    print(f"  overlay: presenter over the slide at x{l}-{r} y{t}-{b} of {w}x{h} "
          f"({100*(b-t+1)*(r-l+1)/(h*w):.0f}% of the slide) — masked in both "
          f"frames and pages")
    return t, b, l, r


def frame_masks(mp4: Path, fps: float = 1.0,
                target_aspect: float | None = None
                ) -> tuple[np.ndarray, np.ndarray | None]:
    """Sample the lecture at `fps` and return (ink masks, occlusion mask).

    Sampling happens at PROBE_W x PROBE_H so the matte can be measured, and the ink
    masks are built from the cropped region at MATCH_W x MATCH_H. The occlusion mask
    is on the MATCH grid and is None unless a presenter is composited over the slide;
    do_align applies it to the page masks too.
    """
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-i", str(mp4),
             "-vf", f"fps={fps},scale={PROBE_W}:{PROBE_H}", f"{td}/f_%05d.png"],
            check=True)
        files = sorted(Path(td).glob("f_*.png"))
        if not files:
            return np.zeros((0, MATCH_H, MATCH_W), dtype=bool), None
        grey = np.stack([np.asarray(Image.open(f).convert("L"), dtype=np.uint8)
                         for f in files])
        box = content_box(grey, target_aspect)
        if box:
            t, b, l, r = box
            print(f"  matte: slide at x{l}-{r} y{t}-{b} of "
                  f"{PROBE_W}x{PROBE_H} — cropping before match")
            grey = grey[:, t:b + 1, l:r + 1]
        masks = np.stack([ink_mask(Image.fromarray(g)) for g in grey])

        # Two kinds of thing sit on top of the slide and belong to neither side of the
        # comparison: a presenter composited over it, and the presentation tool's own
        # toolbars. Both are measured on the probe-resolution crop and scaled to the
        # match grid by fraction, since the two resolutions differ.
        h, w = grey.shape[1:]
        occ = np.zeros((MATCH_H, MATCH_W), dtype=bool)

        ob = occlusion_box(grey)
        if ob:
            ot, ob_, ol, orr = ob
            occ[int(ot / h * MATCH_H):int(np.ceil((ob_ + 1) / h * MATCH_H)),
                int(ol / w * MATCH_W):int(np.ceil((orr + 1) / w * MATCH_W))] = True

        n_top, n_bot = toolbar_rows(grey)
        if n_top:
            occ[:int(np.ceil(n_top / h * MATCH_H)), :] = True
        if n_bot:
            occ[MATCH_H - int(np.ceil(n_bot / h * MATCH_H)):, :] = True

        if not occ.any():
            return masks, None
        if occ.sum() > OCCL_MAX_AREA * occ.size:
            print(f"  ! occlusion would mask {100*occ.sum()/occ.size:.0f}% of the "
                  f"slide — matching the whole frame instead", file=sys.stderr)
            return masks, None
        return masks & ~occ, occ


def dice_matrix(frames: np.ndarray, pages: np.ndarray) -> np.ndarray:
    """(T, P) Dice overlap between every frame mask and every page mask."""
    if frames.size == 0:
        return np.zeros((0, pages.shape[0]))
    F = frames.reshape(frames.shape[0], -1).astype(np.float32)
    P = pages.reshape(pages.shape[0], -1).astype(np.float32)
    inter = F @ P.T
    denom = F.sum(1)[:, None] + P.sum(1)[None, :]
    return 2.0 * inter / np.maximum(denom, 1.0)


def runs_from(best: list[tuple[int, float]], dice_min: float) -> list[dict]:
    """Collapse the per-second argmax into contiguous runs of one page."""
    runs: list[dict] = []
    cur: dict | None = None
    for t, (p, s) in enumerate(best):
        page = p if s >= dice_min else -1
        if cur and cur["page"] == page:
            cur["end"] = t
            cur["scores"].append(s)
        else:
            if cur:
                runs.append(cur)
            cur = {"page": page, "start": t, "end": t, "scores": [s]}
    if cur:
        runs.append(cur)
    for r in runs:
        r["dice"] = round(float(np.mean(r["scores"])), 3)
        r["seconds"] = r["end"] - r["start"] + 1
        del r["scores"]
    return runs


def enforce_monotonic(claims: list[dict]) -> list[str]:
    """Pages must be consumed in lecture order. Report crossings; never silently fix."""
    problems = []
    last_max = -1
    for c in claims:
        pages = sorted(c["pages"])
        if not pages:
            continue
        if pages[0] <= last_max:
            problems.append(
                f"L{c['ordinal']:02d} '{c['title']}' claims p{pages[0]+1}, "
                f"but an earlier lecture already used up to p{last_max+1}")
        last_max = max(last_max, pages[-1])
    return problems


# ---------------------------------------------------------------------------
# align
# ---------------------------------------------------------------------------

def do_align(module_dir: Path, dice_min: float, coverage_min: float,
             fps: float) -> int:
    mod = json.loads((module_dir / "module.json").read_text(encoding="utf-8"))
    decks = mod.get("decks") or []
    if not decks:
        print("no deck attached to this document — nothing to align")
        (module_dir / "slide_times.json").write_text(
            json.dumps({"deck": None, "lectures": []}, indent=1), encoding="utf-8")
        return 0

    # Several decks in one module concatenate in attachment order; the monotonic walk
    # then runs across the concatenation exactly as it does across a single deck.
    masks, docs, page_origin = [], [], []
    # unit -> [first page index, last page index + 1] over the concatenation. A deck
    # attachment covers the lessons that follow it, so a lecture can be restricted to
    # the pages of its own deck.
    unit_range: dict[int, list[int]] = {}
    for dk in decks:
        pdf = module_dir / "decks" / dk["path"]
        m, doc = deck_masks(pdf)
        start = len(page_origin)
        masks.append(m)
        docs.append(doc)
        page_origin += [(dk["path"], i) for i in range(doc.page_count)]
        u = dk.get("unit")
        if u is not None:
            r = unit_range.setdefault(u, [start, start])
            r[0], r[1] = min(r[0], start), max(r[1], len(page_origin))
    pages = np.concatenate(masks, axis=0)
    print(f"deck: {len(decks)} file(s), {pages.shape[0]} pages")
    # The pages all share one aspect; it is what tells frame_masks how much of a
    # browser-presented frame is chrome rather than slide.
    r0 = docs[0][0].rect
    target_aspect = float(r0.width) / float(r0.height) if r0.height else None

    lectures = []
    # Lowest page a lecture may still claim. A lecture often opens on the slide the
    # previous one closed with, so the floor trails the previous maximum by LOOKBACK
    # rather than sitting just past it.
    floor = 0
    for d in sorted(module_dir.glob("L[0-9][0-9]_*")):
        lj, mp4 = d / "lesson.json", d / "lesson.mp4"
        if not lj.exists() or not mp4.exists():
            continue
        rec = json.loads(lj.read_text(encoding="utf-8"))
        frames, occ = frame_masks(mp4, fps, target_aspect)
        # A presenter composited over the slide hides page ink as well as frame ink, so
        # the same region comes out of BOTH sides of the comparison. Masking only the
        # frames would penalise exactly the pages with the most content in that corner.
        lec_pages = (pages & ~occ) if occ is not None else pages
        D = dice_matrix(frames, lec_pages)
        # Apply the monotonic constraint DURING matching, not only as a check after.
        # A deck is taught front to back, so a lecture cannot be showing a page an
        # earlier lecture has already moved past. Without this the argmax for a frame
        # whose true page is hard to tell apart from its neighbour can land hundreds of
        # pages away -- measured: a frame of deck page 42 claimed page 18, which the
        # post-hoc assertion then (correctly) refused to accept. Masking those pages out
        # first both removes that failure and lets the accept threshold sit low enough
        # to catch near-identical slides.
        # The lecture's own deck comes first: it is a fact about how the course is
        # assembled, not an inference from pixels, and it is what stops a lecture whose
        # deck matches poorly from running away into the next deck's pages. Doc 09's
        # Linguistic Metrics did exactly that -- 4 pages placed, two of them out of its
        # own deck entirely, which then starved the lecture after it.
        rng = unit_range.get(rec.get("deck_unit"))
        if rng and rng[1] > rng[0]:
            D[:, :rng[0]] = 0.0
            D[:, rng[1]:] = 0.0
        # The floor still does the ordering WITHIN a unit, where several lectures share
        # one deck (Doc 07 teaches six lectures off a single 40-page deck).
        if floor > 0:
            D[:, :floor] = 0.0
        best = [(int(D[t].argmax()), float(D[t].max())) for t in range(D.shape[0])]
        runs = runs_from(best, dice_min)
        matched = sum(r["seconds"] for r in runs if r["page"] >= 0)
        total = max(1, len(best))
        coverage = matched / total
        keep = [r for r in runs if r["page"] >= 0 and r["seconds"] >= MIN_RUN_S]
        # One figure per page: the longest run wins, so a slide the speaker returns to
        # is still placed where it was actually taught from.
        bypage: dict[int, dict] = {}
        for r in keep:
            prev = bypage.get(r["page"])
            if prev is None or r["seconds"] > prev["seconds"]:
                bypage[r["page"]] = r
        lectures.append({
            "ordinal": rec["ordinal"], "title": rec["title"], "dir": d.name,
            "duration_s": rec["duration_s"], "sampled_s": len(best),
            "coverage": round(coverage, 3),
            "kind": "slides" if coverage >= coverage_min else "demo",
            "pages": sorted(bypage),
            "runs": [{"page": p, "pdf": page_origin[p][0],
                      "pdf_page": page_origin[p][1] + 1,
                      "t_start": float(r["start"]) / fps,
                      "t_end": float(r["end"]) / fps,
                      "seconds": r["seconds"] / fps, "dice": r["dice"]}
                     for p, r in sorted(bypage.items())],
        })
        print(f"  L{rec['ordinal']:02d} {rec['title'][:40]:<42} "
              f"cov {coverage*100:5.1f}%  {len(bypage):3} pages  [{lectures[-1]['kind']}]")
        # The partition check below is across lectures. Within one lecture the pages are
        # also taught in order, so a page placed earlier in time than a page that
        # precedes it in the deck is a misplacement -- the figure would land in the wrong
        # paragraph. It is a warning rather than an assertion because a speaker may
        # legitimately flip back, but it is how the browser-chrome failure announced
        # itself (p15 at 24:04 behind p19 at 17:23) and it must not pass silently.
        back = [(a, bb) for a, bb in zip(lectures[-1]["runs"], lectures[-1]["runs"][1:])
                if bb["t_start"] < a["t_start"]]
        for a, bb in back:
            print(f"    ! p{a['pdf_page']} is placed at {mmss(a['t_start'])} but "
                  f"p{bb['pdf_page']}, later in the deck, is placed at "
                  f"{mmss(bb['t_start'])}", file=sys.stderr)
        if bypage:
            floor = max(floor, max(bypage) + 1 - LOOKBACK)

    problems = enforce_monotonic(lectures)
    if problems:
        print("\nMONOTONIC PARTITION VIOLATED — the deck or the curriculum changed.",
              file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)
        raise SystemExit("refusing to continue: every figure depends on this alignment")

    used = {p for L in lectures for p in L["pages"]}
    unused = [i for i in range(pages.shape[0]) if i not in used]
    out = {
        "deck_pages": pages.shape[0], "dice_min": dice_min,
        "coverage_min": coverage_min, "fps": fps,
        "page_origin": [{"pdf": a, "page": b + 1} for a, b in page_origin],
        "lectures": lectures,
        "unused_pages": [i + 1 for i in unused],
    }
    (module_dir / "slide_times.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    spans = " / ".join(f"{min(L['pages'])+1}-{max(L['pages'])+1}" if L["pages"] else "—"
                       for L in lectures)
    print(f"\npartition: {spans}   monotonic OK")
    print(f"{len(used)}/{pages.shape[0]} pages placed"
          + (f"; unplaced {', '.join(str(i+1) for i in unused)}" if unused else ""))
    print(f"slide_times -> {module_dir / 'slide_times.json'}")
    return 0


# ---------------------------------------------------------------------------
# render
# ---------------------------------------------------------------------------

def _tidy(line: str) -> str:
    """Strip the control bytes Google Slides exports leave in the text layer."""
    line = "".join(" " if (ord(c) < 32 or 0x7F <= ord(c) < 0xA0) else c for c in line)
    for a, b in (("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'"),
                 (" ", " "),
                 # Google Slides exports whose ToUnicode map is broken render the
                 # quote glyphs as spacing accents. _legible() only rejects a line
                 # that is MOSTLY mojibake, so a single one of these rides through
                 # into a caption: "OpenAIˇss Evals", "DONˇT T trust".
                 ("ˇ", "'"), ("˝", '"'), ("˛", '"'),
                 ("ﬁ", "fi"), ("ﬂ", "fl")):
        line = line.replace(a, b)
    # Those same pages double the letter after the apostrophe ("OpenAIˇss",
    # "Donˇt t"). Collapse it -- except "'ll", which is a real English doubling.
    line = re.sub(r"'(?!ll)([A-Za-z])\s?\1\b", r"'\1", line)
    # A backtick would open inline code in the caption. In this deck it is a
    # mis-mapped glyph rather than real punctuation, so it simply goes.
    line = line.replace("`", "")
    return re.sub(r"\s{2,}", " ", line).strip()


def _legible(line: str) -> bool:
    """Reject a line whose font has a broken ToUnicode map.

    One page of the Module 3 deck decodes as reversed mojibake
    ('))netsil ( )\xd0is\xc8~\xd0Rf(...'). Printing that as a figure caption is worse
    than printing nothing, so a line must be mostly letters and spaces to qualify.
    """
    if len(line) < 4:
        return False
    good = sum(c.isalnum() or c in " .,:;&!?/'\"()-" for c in line)
    return good / len(line) >= 0.85 and sum(c.isalpha() for c in line) >= 3


def slide_caption(page: fitz.Page, limit: int = 180) -> str:
    """The page's running `Header / Subheading` line, which is its natural caption."""
    lines = [_tidy(l) for l in page.get_text().split("\n")]
    lines = [l for l in lines
             if l and "Do not distribute" not in l and "©" not in l and _legible(l)]
    if not lines:
        return ""
    cap = lines[0]
    if len(lines) > 1 and len(cap) + len(lines[1]) + 3 <= limit:
        cap = f"{cap} — {lines[1]}"
    return cap[:limit].strip(" —")


def do_render(module_dir: Path, width: int) -> int:
    st_path = module_dir / "slide_times.json"
    st = json.loads(st_path.read_text(encoding="utf-8"))
    if not st.get("lectures"):
        print("no alignment — nothing to render")
        return 0
    docs: dict[str, fitz.Document] = {}

    for L in st["lectures"]:
        d = module_dir / L["dir"]
        out_dir = d / "page_figs"
        out_dir.mkdir(parents=True, exist_ok=True)
        for old in out_dir.glob("pf_*.png"):
            old.unlink()
        rec = json.loads((d / "lesson.json").read_text(encoding="utf-8"))
        figs = []
        for n, r in enumerate(sorted(L["runs"], key=lambda x: x["t_start"]), 1):
            pdf_name = r["pdf"]
            if pdf_name not in docs:
                docs[pdf_name] = fitz.open(module_dir / "decks" / pdf_name)
            doc = docs[pdf_name]
            page = doc[r["pdf_page"] - 1]
            zoom = width / page.rect.width
            pm = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
            im = Image.open(io.BytesIO(pm.tobytes("png"))).convert("RGB")
            im = im.quantize(colors=256, method=Image.MEDIANCUT)
            ref = f"pf_{rec['id']}_{n:02d}"
            fp = out_dir / f"{ref}.png"
            im.save(fp, optimize=True)
            figs.append({"ref": ref, "file": fp.name,
                         "rel_path": f"page_figs/{fp.name}",
                         "pdf": pdf_name, "pdf_page": r["pdf_page"],
                         "lesson_t": round(r["t_start"], 1),
                         "held_s": round(r["seconds"], 1), "dice": r["dice"],
                         "width": im.size[0], "height": im.size[1],
                         "bytes": fp.stat().st_size,
                         "caption": slide_caption(page)})
        rec["page_figs"] = figs
        rec["slide_coverage"] = L["coverage"]
        rec["figure_kind"] = L["kind"]
        (d / "lesson.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False),
                                       encoding="utf-8")
        print(f"  L{rec['ordinal']:02d} {len(figs):3} figures  "
              f"{sum(f['bytes'] for f in figs)/1e6:.2f} MB")
    return 0


def do_manifest(module_dir: Path) -> int:
    """Collect the timed page figures into the manifest skilljar_build_doc.py reads.

    Unlike the Udemy path these carry a REAL timestamp -- `module_t` is the lecture's
    offset on the module ladder plus the second the slide actually went up.
    """
    tl = json.loads((module_dir / "module_timeline.json").read_text(encoding="utf-8"))
    offsets = {e["ordinal"]: (e["offset_s"], e["duration_s"]) for e in tl["timeline"]}
    out_dir = module_dir / "module_figs_filtered"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("fig_*"):
        old.unlink()

    items = []
    for d in sorted(module_dir.glob("L[0-9][0-9]_*")):
        lj = d / "lesson.json"
        if not lj.exists():
            continue
        rec = json.loads(lj.read_text(encoding="utf-8"))
        offset, _dur = offsets.get(rec["ordinal"], (0.0, 0.0))
        for f in (rec.get("page_figs") or []):
            items.append({
                "module_t": round(offset + f["lesson_t"], 2),
                "lesson_t": f["lesson_t"],
                "ordinal": rec["ordinal"], "lesson_title": rec["title"],
                "ref": f["ref"], "src": d / f["rel_path"],
                "caption": f.get("caption") or "",
                "pdf_page": f.get("pdf_page"), "held_s": f.get("held_s"),
            })
    items.sort(key=lambda x: (x["module_t"], x["ref"]))

    manifest = []
    for n, it in enumerate(items, 1):
        name = f"fig_{n:03d}_{it['ref']}.png"
        (out_dir / name).write_bytes(Path(it["src"]).read_bytes())
        manifest.append({
            "figure_num": n, "filename": name, "ref": it["ref"], "source": "page",
            "lesson_ordinal": it["ordinal"], "lesson_title": it["lesson_title"],
            "module_t": it["module_t"], "timestamp": mmss(it["module_t"]),
            "attribution": "course slides, timed against the lecture video",
            "caption": it["caption"], "pdf_page": it["pdf_page"],
            "held_s": it["held_s"],
            "bytes": (out_dir / name).stat().st_size,
            "original": str(Path(it["src"]).relative_to(module_dir)),
        })
    (module_dir / "module_frames_manifest.json").write_text(
        json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    mb = sum(m["bytes"] for m in manifest) / 1e6
    print(f"{len(manifest)} figures, {mb:.2f} MB -> {out_dir}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("align")
    a1.add_argument("module_dir")
    a1.add_argument("--dice-min", type=float, default=DICE_MIN)
    a1.add_argument("--coverage-min", type=float, default=COVERAGE_MIN)
    a1.add_argument("--fps", type=float, default=1.0)
    a2 = sub.add_parser("render")
    a2.add_argument("module_dir")
    a2.add_argument("--width", type=int, default=SLIDE_W)
    a3 = sub.add_parser("manifest")
    a3.add_argument("module_dir")
    a = ap.parse_args()

    if a.cmd == "align":
        return do_align(Path(a.module_dir), a.dice_min, a.coverage_min, a.fps)
    if a.cmd == "render":
        return do_render(Path(a.module_dir), a.width)
    return do_manifest(Path(a.module_dir))


if __name__ == "__main__":
    raise SystemExit(main())
