"""Extract the Full Stack Testing figures this summary cites, from the PDF.

The EPUB ships every figure pre-downscaled to 600 px wide; the PDF keeps the
publisher's originals (the ten-skills wheel is 2005 px there, and in fewer bytes).
So locate each "Figure N-M." caption in the PDF text, take the image on that page,
resize the long edge to 1280 px and quantise to a 256-colour palette — these are
line diagrams, and PNG-8 cuts the base64 payload roughly in half with no visible
loss.

Run:  export FST_PDF="/path/to/Full Stack Testing.pdf"
      export FST_EPUB_ASSETS="/path/to/unpacked-epub/OEBPS/assets"
      PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_fst_figs.py
"""
import io
import os
import re
import sys

import fitz
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Output", "Full_Stack_Testing_MOHAN", "figs")


def _require(var, what):
    """Read a path from the environment, or explain what is missing and stop.

    Both inputs are a purchased book living outside the repo, so neither path is
    hardcoded here: they differ per machine and do not belong in version control.
    """
    try:
        return os.environ[var]
    except KeyError:
        sys.exit(f"{var} is not set.\n"
                 f"Set it to {what}, e.g.\n"
                 f'  export {var}="/path/to/..."')


PDF = _require("FST_PDF", "the Full Stack Testing PDF")
EPUB_ASSETS = _require("FST_EPUB_ASSETS",
                       "the unpacked EPUB's OEBPS/assets directory")

WANTED = ["1-1", "1-2", "1-4", "2-6", "2-7", "3-1", "3-2", "3-11", "4-5",
          "5-3", "6-3", "7-6", "7-7", "8-22", "9-3", "10-1", "11-3", "11-4",
          "12-1"]

os.makedirs(OUT, exist_ok=True)
doc = fitz.open(PDF)

# Page index of each figure caption.
caption_page = {}
for i in range(doc.page_count):
    for num in re.findall(r"Figure (\d+-\d+)\.", doc[i].get_text()):
        caption_page.setdefault(num, i)

total = 0
for num in WANTED:
    page_i = caption_page.get(num)
    if page_i is None:
        print(f"Figure {num}: no caption found", file=sys.stderr)
        continue

    # A caption can sit a page away from its own image, and a page can carry
    # several images, so picking "the biggest image on the caption's page"
    # silently returns the wrong figure. The EPUB ships every figure
    # pre-downscaled but correctly identified, so its aspect ratio is the
    # authority: search pages around the caption for the image that matches it.
    chap, idx = num.split("-")
    ref = Image.open(os.path.join(EPUB_ASSETS, f"fst2_{int(chap):02d}{int(idx):02d}.png"))
    want_ratio = ref.width / ref.height

    best = None
    for cand in (page_i, page_i - 1, page_i + 1, page_i - 2, page_i + 2):
        if not 0 <= cand < doc.page_count:
            continue
        for im_info in doc[cand].get_images(full=True):
            xref, w, h = im_info[0], im_info[2], im_info[3]
            err = abs(w / h - want_ratio) / want_ratio
            if best is None or err < best[0]:
                best = (err, xref, cand)

    if best is None or best[0] > 0.02:
        print(f"Figure {num}: no image within 2% of the EPUB aspect ratio "
              f"{want_ratio:.3f} near page {page_i + 1}", file=sys.stderr)
        continue
    _, xref, found_page = best
    if found_page != page_i:
        print(f"Figure {num}: image found on p{found_page + 1}, caption on "
              f"p{page_i + 1}", file=sys.stderr)

    raw = doc.extract_image(xref)["image"]
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    if max(im.size) > 1280:
        scale = 1280 / max(im.size)
        im = im.resize((round(im.width * scale), round(im.height * scale)),
                       Image.LANCZOS)
    im = im.quantize(colors=256, method=Image.Quantize.MEDIANCUT)

    path = os.path.join(OUT, f"fig_{num.replace('-', '_')}.png")
    im.save(path, optimize=True)
    size = os.path.getsize(path)
    total += size
    print(f"Figure {num:>5}  p{page_i + 1:<4} {im.width}x{im.height}  {size / 1024:6.0f} KB")

print(f"\n{len(WANTED)} figures, {total / 1024 / 1024:.2f} MB -> {OUT}")
