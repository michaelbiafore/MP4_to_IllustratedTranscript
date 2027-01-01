#!/usr/bin/env python3
"""Align a lecture capture to its slide deck under the constraint that slides advance.

Per-frame nearest-page classification fails on real decks: consecutive pages are often
builds of one slide (same title, one more box), so the best and runner-up scores sit
within noise of each other, and a margin test throws the frame away. But a presenter
moves *forward* through a deck, which is a strong prior the classifier ignores.

So: score every frame against every page, then choose the page sequence maximising the
total score subject to page numbers being non-decreasing (a monotonic DP, O(frames x
pages) via a running maximum). Ambiguous builds resolve by position in the run; stretches
that are not the deck at all (live demo, browser, black) are flagged afterwards by their
low score rather than being allowed to break the ordering.

Usage:
    python scripts/align_deck_monotonic.py <frames_dir> <deck.pdf> --out <map.json>
        [--interval 5] [--speedup 2.0] [--offset 0]
        [--rect 60,30,1900,990] [--pip 1560,0,1920,210] [--min-score 0.70] [--min-run 2]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import fitz
import numpy as np
from PIL import Image

TW, TH = 320, 180


def thumb(img: Image.Image, pip, bottom_rows: int = 0) -> np.ndarray:
    t = np.asarray(img.convert("L").resize((TW, TH), Image.BILINEAR), dtype=np.float32)
    if pip:
        t[pip[1]:pip[3], pip[0]:pip[2]] = 0.0
    if bottom_rows:
        # the player chrome overlays the foot of the slide whenever the mouse moves;
        # blank that band in BOTH page and frame thumbnails so matching does not depend
        # on whether the controls happened to be visible in a given frame
        t[TH - bottom_rows:, :] = 0.0
    t -= t.mean()
    n = np.linalg.norm(t)
    return (t / n if n > 1e-6 else t).ravel()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frames")
    ap.add_argument("deck")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--interval", type=float, default=5.0)
    ap.add_argument("--speedup", type=float, default=2.0)
    ap.add_argument("--offset", type=float, default=0.0)
    ap.add_argument("--rect", default="60,34,1860,1047")
    ap.add_argument("--pip", default="1560,0,1920,210")
    ap.add_argument("--chrome-h", type=int, default=70,
                    help="height in frame pixels of the player chrome overlaying the "
                         "bottom of the slide; masked in page and frame alike")
    ap.add_argument("--min-score", type=float, default=0.70)
    ap.add_argument("--min-run", type=int, default=2)
    ap.add_argument("--junk-score", type=float, default=0.72,
                    help="frames whose best page score is below this are excluded from "
                         "the alignment entirely (they are not the deck)")
    a = ap.parse_args()

    L, T, R, B = (int(v) for v in a.rect.split(","))
    px0, py0, px1, py1 = (int(v) for v in a.pip.split(","))
    sw, sh = R - L, B - T
    pip = (max(0, int((px0 - L) / sw * TW)), max(0, int((py0 - T) / sh * TH)),
           min(TW, int((px1 - L) / sw * TW) + 1), min(TH, int((py1 - T) / sh * TH) + 1))

    bottom_rows = max(0, round(a.chrome_h / (B - T) * TH))
    doc = fitz.open(a.deck)
    P = np.stack([thumb(Image.frombytes("RGB", (pm.width, pm.height), pm.samples), pip,
                        bottom_rows)
                  for pm in (doc[i].get_pixmap(matrix=fitz.Matrix(2, 2))
                             for i in range(doc.page_count))])
    n_pages = doc.page_count
    doc.close()

    files = sorted(Path(a.frames).glob("*.jpg"))
    S = np.empty((len(files), n_pages), dtype=np.float32)
    for i, f in enumerate(files):
        S[i] = P @ thumb(Image.open(f).crop((L, T, R, B)), pip, bottom_rows)
        if (i + 1) % 250 == 0:
            print(f"  scored {i + 1}/{len(files)} frames")

    # Frames that match nothing well (black gaps, the live demo, a browser) must not take
    # part in the DP: the path is monotonic, so one junk frame early on can pin the start
    # at a wrong page and lock every real slide before it out of the alignment.
    best_per_frame = S.max(axis=1)
    usable = np.flatnonzero(best_per_frame >= a.junk_score)
    if usable.size == 0:
        print("!! no frame scores above --junk-score; check --rect")
        return 1
    S_all, files_all = S, files
    S = S[usable]
    print(f"  {usable.size}/{len(files_all)} frames enter the alignment "
          f"(score >= {a.junk_score})")

    # monotonic DP: dp[f, p] = S[f, p] + max(dp[f-1, q] for q <= p)
    F = len(S)
    dp = np.empty((F, n_pages), dtype=np.float32)
    bk = np.zeros((F, n_pages), dtype=np.int32)
    dp[0] = S[0]
    for f in range(1, F):
        run_max = np.maximum.accumulate(dp[f - 1])
        run_arg = np.zeros(n_pages, dtype=np.int32)
        best_q, best_v = 0, dp[f - 1, 0]
        for p in range(n_pages):
            if dp[f - 1, p] > best_v:
                best_v, best_q = dp[f - 1, p], p
            run_arg[p] = best_q
        dp[f] = S[f] + run_max
        bk[f] = run_arg

    path = np.empty(F, dtype=np.int32)
    path[F - 1] = int(np.argmax(dp[F - 1]))
    for f in range(F - 1, 0, -1):
        path[f - 1] = bk[f, path[f]]

    page_of = {int(fi): int(path[k]) + 1 for k, fi in enumerate(usable)}
    rows = []
    for i, f in enumerate(files_all):
        pg = page_of.get(i)
        sc = float(S_all[i, pg - 1]) if pg else float(best_per_frame[i])
        mp4_t = i * a.interval
        rows.append({"frame": f.name, "mp4_s": round(mp4_t, 2),
                     "session_s": round(mp4_t * a.speedup + a.offset, 2),
                     "page": pg, "score": round(sc, 4),
                     "on_deck": bool(pg is not None and sc >= a.min_score)})

    # a page counts as shown once it holds --min-run consecutive on-deck samples
    shown: dict[int, float] = {}
    run_pg, run_len, run_start = None, 0, None
    for r in rows:
        if r["on_deck"] and r["page"] == run_pg:
            run_len += 1
        else:
            run_pg, run_len, run_start = (r["page"], 1, r["session_s"]) if r["on_deck"] else (None, 0, None)
        if run_pg is not None and run_len == a.min_run and run_pg not in shown:
            shown[run_pg] = run_start

    off = [r for r in rows if not r["on_deck"]]
    a.out.write_text(json.dumps({
        "deck": a.deck, "frames": str(a.frames), "interval_s": a.interval,
        "speedup": a.speedup, "offset_s": a.offset,
        "min_score": a.min_score, "min_run": a.min_run,
        "n_frames": F, "n_pages": n_pages,
        "junk_score": a.junk_score, "n_in_dp": int(usable.size),
        "n_on_deck": len(rows) - len(off), "n_off_deck": len(off),
        "pages_shown": len(shown),
        "shown_session_s": {str(k): v for k, v in sorted(shown.items())},
        "frames_detail": rows,
    }, indent=2), encoding="utf-8")

    print(f"{len(rows) - len(off)}/{len(rows)} frames on deck; {len(shown)}/{n_pages} pages located")
    missing = [p for p in range(1, n_pages + 1) if p not in shown]
    if missing:
        print(f"pages never located: {missing}")
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
