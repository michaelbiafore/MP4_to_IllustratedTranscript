"""Materialize the Week 1 figure set: course banner, course outline, and the 76 official slides.

Slides 1-70 carry the session timestamp recovered by aligning the 2x screen capture
against the slide PDF; slides 71-76 were never put on screen (the session went straight
from the deck into the live build) and are timed from the transcript.
"""
import json
import os

import fitz
from PIL import Image

ROOT = r"A:\Packages\_WashRoom\MP4_to_IllustratedTranscript"
OUT = os.path.join(ROOT, "Input", "BBG_AI_Prod_Week_01_figs_filtered")
PDF = r"A:\Courses\2026\BBG_Build_Prod_Grade_AI\Week 1_slide.pdf".replace(
    "Week 1_slide.pdf", r"Week_01\Week 1_slide.pdf"
)
BANNER = r"A:\Courses\2026\BBG_Build_Prod_Grade_AI\Course Banner — 03 Build Production Grade AI Systems.png"
OUTLINE = r"A:\Courses\2026\BBG_Build_Prod_Grade_AI\Course Content _ ByteByteGo Classroom.pdf"
MAP = os.path.join(ROOT, "Input", "bbgw1_frame_page_map.json")

WIDTH = 1440            # long edge of every emitted figure
# slides the recording never showed, timed from what Tanya is saying instead
UNSHOWN = {71: 9080, 72: 9110, 73: 11060, 74: 11080, 75: 11100, 76: 11140}


def save(img, path):
    if img.width > WIDTH:
        img = img.resize((WIDTH, round(img.height * WIDTH / img.width)), Image.LANCZOS)
    img.convert("RGB").quantize(colors=128, method=Image.MEDIANCUT).save(path, optimize=True)


def stamp(total_seconds):
    s = int(total_seconds)
    return f"{s // 60:03d}m{s % 60:02d}s"


def main():
    os.makedirs(OUT, exist_ok=True)
    manifest = []

    # --- course banner -------------------------------------------------
    save(Image.open(BANNER), os.path.join(OUT, "fig_000_course_banner.png"))
    manifest.append({"file": "fig_000_course_banner.png", "kind": "banner", "session_s": None})

    # --- six-week course outline (cropped out of the classroom page) ----
    doc = fitz.open(OUTLINE)
    page = doc[0]
    blocks = [b for b in page.get_text("blocks") if b[4].strip()]
    x0 = min(b[0] for b in blocks) - 12
    y0 = min(b[1] for b in blocks) - 12
    x1 = max(b[2] for b in blocks) + 12
    y1 = max(b[3] for b in blocks[:-3]) + 12      # drop the print footer
    pix = page.get_pixmap(matrix=fitz.Matrix(3, 3), clip=fitz.Rect(x0, y0, x1, y1))
    save(Image.frombytes("RGB", (pix.width, pix.height), pix.samples),
         os.path.join(OUT, "fig_000_course_outline.png"))
    manifest.append({"file": "fig_000_course_outline.png", "kind": "outline", "session_s": None})

    # --- slide times ----------------------------------------------------
    rows = json.load(open(MAP, encoding="utf-8"))
    times = {}
    for r in rows:
        if r["score"] < 0.5:
            continue
        times.setdefault(r["page"], r["session_s"])
    times.update(UNSHOWN)

    # --- the deck -------------------------------------------------------
    deck = fitz.open(PDF)
    for i in range(deck.page_count):
        n = i + 1
        t = times[n]
        pix = deck[i].get_pixmap(matrix=fitz.Matrix(3, 3))
        name = f"slide_{n:02d}_{stamp(t)}.png"
        save(Image.frombytes("RGB", (pix.width, pix.height), pix.samples),
             os.path.join(OUT, name))
        manifest.append({
            "file": name, "kind": "slide", "page": n,
            "session_s": t, "shown_live": n not in UNSHOWN,
        })

    with open(os.path.join(ROOT, "Input", "bbgw1_figs_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1)
    total = sum(os.path.getsize(os.path.join(OUT, m["file"])) for m in manifest)
    print(f"{len(manifest)} figures, {total / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()
