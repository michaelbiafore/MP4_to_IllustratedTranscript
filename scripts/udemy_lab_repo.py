#!/usr/bin/env python3
"""
Distribute a course's companion GitHub repo into its module directories.

Some Udemy courses attach their lab material as a single **ExternalLink to a GitHub
repo** rather than as per-lecture downloadable assets, so `udemy_fetch_doc.py` collects
the link and nothing else — `downloads/` stays empty and the notebook-aware half of the
pipeline (`skilljar_notebooks.py`, the `~cell N` contact-sheet hints, the "From the lab
notebook" fold-in) has nothing to read.

This script closes that gap. It clones the repo, unpacks the per-lab zips, works out
which lecture each lab belongs to, and writes the files into that lecture's module
`downloads/` with the `index.json` entries the rest of the pipeline expects.

**Matching is by lab code, not by title.** The repo names a zip
`Module 3/Lab 3B - Least privilege tools stop tool misuse.zip` while the course calls
the lecture `Lab 3B - Least Privilege Tools`; the titles differ in wording and case but
the code `3B` is exact, so that is the key. Every zip must match exactly one lecture and
every lab lecture must be claimed — the script asserts both and refuses to continue
otherwise, because a silently unmatched lab is a document that quietly loses its code.

RTF READMEs are flattened to plain text: they are the lab briefs, and a reader of the
finished document should not have to open a word processor to see one.

Usage:
    python scripts/udemy_lab_repo.py <catalog.json> \
        [--repo <git-url|local-dir>] [--out-root Input/udemy] [--keep-clone]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from udemy_catalog import slugify  # noqa: E402

# "Lab 3B", "LAB 3C-Code Validator", "Lab_1A_Build_Your_First_Agent" -> ("3", "B").
# The trailing guard is a lookahead rather than \b: in "Lab_1A_Build" the underscore is
# a word character, so \b never fires after the "A" and the code is missed.
LAB_CODE_RE = re.compile(r"\blab[ _-]*(\d{1,2})[ _-]*([A-Fa-f])(?![A-Za-z0-9])", re.I)

# Files worth carrying into the document's workspace. Everything else in a lab zip is
# packaging noise.
KEEP_SUFFIXES = {".ipynb", ".py", ".md", ".txt", ".json", ".csv", ".yaml", ".yml", ".rtf"}


def lab_code(text: str) -> str | None:
    m = LAB_CODE_RE.search(text)
    return f"{int(m.group(1))}{m.group(2).upper()}" if m else None


def rtf_to_text(raw: str) -> str:
    """Flatten the simple, TextEdit-authored RTF these READMEs use.

    Not a general RTF parser and does not need to be: the briefs carry no tables,
    images or nested groups — just paragraphs, bold runs and escaped unicode.
    """
    s = raw
    s = re.sub(r"\{\\\*?\\(?:fonttbl|colortbl|stylesheet|info|pict)[^{}]*"
               r"(?:\{[^{}]*\}[^{}]*)*\}", "", s)          # drop header groups
    s = re.sub(r"\\'([0-9a-fA-F]{2})", lambda m: bytes([int(m.group(1), 16)])
               .decode("cp1252", "replace"), s)            # \'93 -> smart quote
    s = re.sub(r"\\u(-?\d+)\s?\??", lambda m: chr(int(m.group(1)) % 65536), s)
    s = re.sub(r"\\(?:par|line)\b[ ]?", "\n", s)
    s = re.sub(r"\\[a-zA-Z]+-?\d*[ ]?", "", s)             # remaining control words
    s = s.replace("\\\n", "\n")
    s = re.sub(r"[{}]", "", s)
    s = re.sub(r"[ \t]+\n", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def ensure_repo(spec: str, workdir: Path) -> Path:
    """A local path is used in place; a URL is cloned shallow into workdir."""
    p = Path(spec)
    if p.exists():
        return p
    dest = workdir / "repo"
    print(f"cloning {spec}")
    r = subprocess.run(["git", "clone", "--depth", "1", spec, str(dest)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"git clone failed:\n{r.stderr.strip()}")
    return dest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("catalog")
    ap.add_argument("--repo", help="git URL or local directory holding the lab zips")
    ap.add_argument("--out-root", default="Input/udemy")
    ap.add_argument("--keep-clone", action="store_true")
    a = ap.parse_args()

    cat = json.loads(Path(a.catalog).read_text(encoding="utf-8"))
    course_root = Path(a.out_root) / cat["course_slug"]

    # The repo link is an ExternalLink the fetcher already collected; fall back to it
    # so the command normally needs no --repo at all.
    repo_spec = a.repo
    if not repo_spec:
        for lp in sorted(course_root.glob("*/downloads/links.json")):
            for rec in json.loads(lp.read_text(encoding="utf-8")):
                url = rec.get("external_url") or ""
                if "github.com" in url:
                    repo_spec = url
                    print(f"repo from {lp.parent.parent.name}/downloads/links.json")
                    break
            if repo_spec:
                break
    if not repo_spec:
        raise SystemExit("No --repo given and no github.com ExternalLink found. "
                         "Fetch at least one document first, or pass --repo.")

    work = Path(tempfile.mkdtemp(prefix="udemy_labs_"))
    try:
        repo = ensure_repo(repo_spec, work)
        zips = sorted(repo.rglob("*.zip"))
        if not zips:
            raise SystemExit(f"No .zip files under {repo}")

        # --- match every zip to exactly one lab lecture -------------------
        labs = [l for l in cat["lectures"] if l["kind"] == "lab"]
        by_code: dict[str, list[dict]] = {}
        for l in labs:
            c = lab_code(l["title"])
            if c:
                by_code.setdefault(c, []).append(l)

        unmatched_zip, dupes = [], []
        plan: list[tuple[Path, dict]] = []
        for z in zips:
            c = lab_code(z.stem) or lab_code(f"{z.parent.name} {z.stem}")
            hits = by_code.get(c or "", [])
            if len(hits) == 1:
                plan.append((z, hits[0]))
            elif not hits:
                unmatched_zip.append((z, c))
            else:
                dupes.append((z, c, [h["seg"] for h in hits]))

        claimed = {id(lec) for _, lec in plan}
        unclaimed = [l for l in labs if id(l) not in claimed]

        for z, c in unmatched_zip:
            print(f"  ! no lab lecture for {z.name!r} (code {c})", file=sys.stderr)
        for z, c, segs in dupes:
            print(f"  ! {z.name!r} (code {c}) matches segments {segs}", file=sys.stderr)
        for l in unclaimed:
            print(f"  ! lab lecture seg{l['seg']} {l['title']!r} has no zip",
                  file=sys.stderr)
        if unmatched_zip or dupes or unclaimed:
            raise SystemExit("Lab matching is not one-to-one — refusing to continue. "
                             "Every figure and code block in a Lab section depends on "
                             "this being exact.")
        print(f"{len(plan)} labs matched one-to-one\n")

        # --- which document, and which ordinal within it ------------------
        docs = {d["n"]: d for d in cat["documents"]}
        omit = set(cat.get("omit_kinds") or [])
        by_seg = {l["seg"]: l for l in cat["lectures"]}
        seg_to_doc: dict[int, tuple[str, int]] = {}
        for n, d in docs.items():
            members = [by_seg[s] for s in d["segments"] if by_seg[s]["kind"] not in omit]
            for ordinal, lec in enumerate(members, 1):
                seg_to_doc[lec["seg"]] = (n, ordinal)

        added: dict[Path, list[dict]] = {}
        for z, lec in sorted(plan, key=lambda t: t[1]["seg"]):
            n, ordinal = seg_to_doc[lec["seg"]]
            d = docs[n]
            module_dir = course_root / f"{d['n']}_{d['slug']}"
            if not module_dir.exists():
                print(f"  - {z.name}: {module_dir.name} not fetched yet, skipping")
                continue
            dl = module_dir / "downloads"
            dl.mkdir(parents=True, exist_ok=True)

            stage = work / "unzip" / z.stem
            stage.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(z) as zf:
                zf.extractall(stage)

            recs = added.setdefault(module_dir, [])
            code = lab_code(z.stem)
            for src in sorted(stage.rglob("*")):
                # __MACOSX holds AppleDouble twins of every real file; they are not
                # notebooks and would double the cell index if parsed.
                if (not src.is_file() or "__MACOSX" in src.parts
                        or src.name.startswith("._")
                        or src.suffix.lower() not in KEEP_SUFFIXES):
                    continue
                if src.suffix.lower() == ".rtf":
                    name = f"L{ordinal:02d}_{slugify(src.stem, 40)}.txt"
                    (dl / name).write_text(
                        rtf_to_text(src.read_text(encoding="utf-8", errors="replace")),
                        encoding="utf-8")
                else:
                    name = f"L{ordinal:02d}_{re.sub(r'[^\w.\-]+', '_', src.name)}"
                    shutil.copyfile(src, dl / name)
                recs.append({
                    "id": None, "asset_type": "LabRepo", "title": src.name,
                    "ordinal": ordinal, "lesson_id": lec["id"],
                    "lesson_title": lec["title"], "seg": lec["seg"],
                    "file": name, "original_name": src.name,
                    "bytes": (dl / name).stat().st_size,
                    "lab_code": code, "repo": repo_spec,
                })
            print(f"  + doc {n} L{ordinal:02d} {lec['title'][:40]:<42} "
                  f"lab {code}: {len([r for r in recs if r['lab_code'] == code])} files")

        # --- merge into index.json, idempotently ---------------------------
        for module_dir, recs in added.items():
            idx_path = module_dir / "downloads" / "index.json"
            existing = json.loads(idx_path.read_text(encoding="utf-8")) \
                if idx_path.exists() else []
            # Drop any previous pass's entries so re-running cannot duplicate them.
            kept = [e for e in existing if e.get("asset_type") != "LabRepo"]
            merged = kept + recs
            idx_path.write_text(json.dumps(merged, indent=1, ensure_ascii=False),
                                encoding="utf-8")
            print(f"{module_dir.name}/downloads/index.json: "
                  f"{len(kept)} kept + {len(recs)} lab files")
        if not added:
            print("Nothing written — no matching module directory has been fetched.")
        return 0
    finally:
        if not a.keep_clone:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
