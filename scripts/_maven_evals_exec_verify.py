#!/usr/bin/env python3
"""Verify a built revision of the Maven evals executive summary.

Runs three groups of check over
`Output/Maven_Evals_Course_STELLA_LIU/00_Executive_Summary_AI_Evals_And_Analytics_<NN>.html`:

  1. the house-style checks of `Notes/FormattedTranscript_Style.md` — figures embedded,
     no fetched subresource, emerald theme, every internal anchor resolving, one TOC
     backlink per section heading;
  2. the structural invariants this document adds — the fenced-div boxes became real
     divs, every anchored box kept its id, every inline SVG survived the assemble step;
  3. the claims each revision was written to make, so a later edit cannot quietly undo
     one. Revision 01's benchmark subscripts, revision 02's section 3.3 answers and
     revision 03's named actors are each asserted by name.

Finally it runs `scripts/check_links.py` over every external link and accepts two
verdicts: `live`, and `login` for a publisher that refuses automated clients (ACM,
Cambridge, Wiley, ScienceDirect, MIT Press all do). A `login` URL is a real page; the
document marks those *publisher page* in section 13.

Usage:
    PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_maven_evals_exec_verify.py 03
    PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_maven_evals_exec_verify.py 03 --no-links
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCDIR = ROOT / "Output" / "Maven_Evals_Course_STELLA_LIU"
STEM = "00_Executive_Summary_AI_Evals_And_Analytics"
PY = ROOT / ".venv" / "Scripts" / "python.exe"

# Boxes that carry an anchor other sections link to. Pandoc emits `<div id=… class=…>`
# for these, so a pattern looking for `<div class="box` will not find them.
ANCHORED_BOXES = {
    "01": ["revision", "baseline", "analytics-work", "granularity", "operational-profile",
           "sizing-defect"],
    "02": ["revision", "baseline", "analytics-work", "granularity", "metric-two-senses",
           "categories", "levels", "two-test-sets", "semantic-similarity", "coverage"],
    "03": ["revision", "baseline", "analytics-work", "granularity", "metric-two-senses",
           "categories", "levels", "two-test-sets", "semantic-similarity", "coverage",
           "frameworks", "the-loop", "sensors-actuators", "lexicon-mapping",
           "thin-condition", "where-breaks", "refs-frameworks"],
}

# What each revision was written to establish. Plain substrings, checked against the
# whitespace-collapsed HTML.
CLAIMS = {
    "01": [("thirteen boundaries", "figure 2 still says twelve"),
           ("NOT A STEP IN THAT SEQUENCE", "figure 5 lost its ordering marker"),
           ("a turn-level metric crossed a threshold", "figure 7's monitoring row is unrepaired"),
           ("MECE IS A DISCIPLINE", "the MECE box is gone")],
    "02": [("provenance, not monotonicity", "3.3's mapping answer is gone"),
           ("COVERING CHECKLIST", "the orthogonality box is gone"),
           ("C4 model", "the C4 answer is gone"),
           ("fibre sits over a base space", "the metric/scoring-function box is gone"),
           ("One quality dimension only", "figure 11's rubric cell is unrepaired"),
           ("(PRD)", "PRD is not expanded in place"),
           ("(SLO)", "SLO is not expanded in place")],
    "03": [("Subject-matter experts</strong> read traces first", "T1 lost its actor"),
           ("the domain.", "the quadruple's test-set row is gone"),
           ("A loop you cannot close is not a controller", "the seam box is gone"),
           ("Figure 21", "the control-loop figure lost its caption")],
}
N_SVG = {"01": 6, "02": 6, "03": 7}
N_FIGURES_IN_HEADER = {"01": 20, "02": 20, "03": 21}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rev", help="revision number, e.g. 03 (or 00 for the original)")
    ap.add_argument("--no-links", action="store_true", help="skip the network check")
    a = ap.parse_args()
    rev = a.rev

    suffix = "" if rev in ("00", "") else f"_{rev}"
    html = DOCDIR / f"{STEM}{suffix}.html"
    md = DOCDIR / f"{STEM}{suffix}.md"
    if not html.exists():
        sys.exit(f"no such build: {html}")

    doc = html.read_text(encoding="utf-8", errors="replace")
    src = md.read_text(encoding="utf-8")
    flat = re.sub(r"\s+", " ", doc)
    fails: list[str] = []

    def check(cond, msg):
        if not cond:
            fails.append(msg)

    # ---- 1. house style ------------------------------------------------
    n_imgs = len(re.findall(r"^!\[", src, re.MULTILINE))
    check(doc.count("data:image") >= n_imgs,
          f"figures: {doc.count('data:image')} data: URIs for {n_imgs} markdown images")
    check(not re.search(r'src="\.\.', doc), 'portability: a relative src=".." survived')
    check(not re.search(r'(?:src|srcset|@import|<link[^>]*href)="https?://', doc),
          "portability: a fetched external subresource is present")
    check("059669" in doc, "theme: emerald #059669 not found")

    ids = set(re.findall(r'id="([^"]+)"', doc))
    missing = sorted({h for h in re.findall(r'href="#([^"]+)"', doc)} - ids)
    check(not missing, f"anchors: {len(missing)} unresolved -> {', '.join(missing[:8])}")

    heads = re.findall(r'<h([23]) id="[^"]*"[^>]*>(.*?)</h\1>', doc, re.DOTALL)
    linked = sum(1 for _l, inner in heads if "<a " in inner and "toclink" not in inner)
    want = len(heads) - 1 - linked
    check(doc.count('class="toclink"') == want,
          f"backlinks: {doc.count('class=\"toclink\"')} for {len(heads)} H2/H3, want {want}")

    # ---- 2. structure --------------------------------------------------
    check(":::" not in doc, "fenced divs: a literal ::: survived into the HTML")
    for cls in ("box concept", "box fact", "box gap", "box pair", "box trap", "box rule"):
        check(f'class="{cls}"' in doc, f'boxes: nothing carries class="{cls}"')
    for anchor in ANCHORED_BOXES.get(rev, []):
        check(f'id="{anchor}"' in doc, f"boxes: #{anchor} lost its id")
    if rev in N_SVG:
        check(doc.count("<svg") == N_SVG[rev],
              f"figures: {doc.count('<svg')} inline SVGs, want {N_SVG[rev]}")
    if rev in N_FIGURES_IN_HEADER:
        check(f"**Figures:** {N_FIGURES_IN_HEADER[rev]} " in src,
              f"header: the figure count is not {N_FIGURES_IN_HEADER[rev]}")

    # ---- 3. the claims each revision makes -----------------------------
    for r in sorted(CLAIMS):
        if r <= rev:
            for text, msg in CLAIMS[r]:
                check(text in flat, f"rev {r}: {msg}")

    # revision 01's subscript convention, if this build is 01 or later
    if rev >= "01":
        n_sub = doc.count("<sub>1</sub>") + doc.count("<sub>2</sub>")
        check(n_sub >= 25, f"subscripts: only {n_sub} <sub> in the prose")
        # Every USE of `benchmark` must carry a sense subscript. A MENTION of the word
        # may stay bare — this document always italicises those — as may the bracketed
        # editorial form inside a quotation, and alt text transcribing a slide.
        prose = re.sub(r"<svg.*?</svg>", "", doc, flags=re.DOTALL)
        prose = re.sub(r"<img[^>]*>", "", prose)
        prose = re.sub(r"\s+", " ", prose)
        prose = prose.replace("<sub>1</sub>", "₁").replace("<sub>2</sub>", "₂")
        # \b after the optional plural blocks backtracking, so "benchmarks₂" cannot
        # match as a bare "benchmark" followed by an "s".
        for m in re.finditer(r"[Bb]enchmark(?:s|ing)?\b", prose):
            ctx = prose[max(0, m.start() - 110):m.end() + 50]
            mention = re.search(r"<em>[^<]*[Bb]enchmark", ctx)
            editorial = prose[m.end():m.end() + 12].startswith("[₁")
            check(bool(mention) or editorial,
                  f"benchmark: a bare USE survives -> …{ctx[-100:]}…")

    # ---- 4. the links --------------------------------------------------
    urls = sorted({u for u in re.findall(r'href="(https?://[^"]+)"', doc)})
    if urls and not a.no_links:
        out = ROOT / "scratch" / f"exec_summary_{rev}_links.json"
        out.parent.mkdir(exist_ok=True)
        r = subprocess.run([str(PY), str(ROOT / "scripts" / "check_links.py"), *urls,
                            "--cache", str(out.with_name("links.json")), "--json", str(out)],
                           capture_output=True, text=True, cwd=ROOT)
        if r.stdout.strip():
            print("    " + r.stdout.strip().splitlines()[-1])
        rows = json.loads(out.read_text(encoding="utf-8")) if out.exists() else []
        if isinstance(rows, dict):
            rows = rows.get("results", list(rows.values()))
        for row in rows:
            verdict = row.get("verdict", row.get("status", "?"))
            check(verdict in ("live", "login"),
                  f"link {verdict}: {row.get('url', '?')}")

    print(f"{html.name}  {html.stat().st_size / 1e6:.1f} MB  {len(urls)} external links  "
          f"{'PASS' if not fails else 'FAIL'}")
    for f in fails:
        print(f"  !! {f}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
