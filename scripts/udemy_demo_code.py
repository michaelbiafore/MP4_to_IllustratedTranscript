#!/usr/bin/env python3
"""
Fold a hands-on demo's downloadable source into the document, in place of the marker
`skilljar_build_doc` leaves for it.

Why this matters more here than usual
-------------------------------------
Udemy serves this course's video under Widevine, so a `[Hands-On Demo]` lecture can
carry no figure at all: the reader gets the narration of someone typing, and never sees
what was typed. The course attaches the finished demo as a zip, and that zip IS what the
screen was showing. Inlining it is the closest thing to the screenshot the document
cannot have.

What goes in, and what does not
-------------------------------
* `SETUP.md` is the same install boilerplate in every zip -- skipped.
* `README.md` is the written walkthrough. Skipped by default: the narration is the
  walkthrough, and printing both doubles the document.
* Empty files (`__init__.py`) are listed in the tree but have nothing to show.
* A file over `--max-bytes` is listed with its size rather than inlined, so a 14 KB
  CLAUDE.md does not swamp the lecture that is about shrinking it.

Everything else is inlined as a fenced block, in a deliberate order: configuration
first (what the demo is wired with), then sources in the zip's own order, which is the
order the lecture builds them in (`step1_`, `step2_`, ...).

Per-document override: `<module_dir>/demo_code.json`, keyed by zip file name:

    {"L08_rules-demo.zip": {"include": ["after/CLAUDE.md", ...],
                            "exclude": ["before/CLAUDE.md"],
                            "max_bytes": 6000}}

`include` is an allow-list of zip-relative paths (the leading top folder stripped) and
wins over everything; `exclude` removes paths from the default selection.

Usage:
    python scripts/udemy_demo_code.py <module_dir> <document.md> [--max-bytes 3500]
"""
from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path

LANG = {".py": "python", ".json": "json", ".md": "markdown", ".sql": "sql",
        ".txt": "text", ".ts": "typescript", ".js": "javascript", ".sh": "bash",
        ".yaml": "yaml", ".yml": "yaml", ".toml": "toml"}

SKIP_ALWAYS = {"SETUP.md", "README.md"}

# Configuration the demo is wired with reads first; it explains every later file.
def _rank(rel: str) -> tuple:
    name = rel.rsplit("/", 1)[-1]
    if rel.startswith(".mcp.json") or rel.startswith(".claude/"):
        return (0, rel)
    if name.startswith("step"):
        return (2, rel)
    return (1, rel)


# Same shape as marker_re() but for any attachment, used to sweep up the markers of
# attachments that are not zips once the zip pass has run.
MARKER_ANY = re.compile(r"^<!-- NOTEBOOKS for this lesson: `([^`]+)`.*?-->\n?", re.M | re.S)


def marker_re(zip_name: str) -> re.Pattern:
    # NOT [^>]*: the marker's own text contains "> **From the lesson notebook.**".
    return re.compile(r"^<!-- NOTEBOOKS for this lesson: `"
                      + re.escape(zip_name) + r"`.*?-->$", re.M | re.S)


def render(zip_path: Path, cfg: dict, default_max: int) -> tuple[str, int]:
    zf = zipfile.ZipFile(zip_path)
    entries = [n for n in zf.namelist() if not n.endswith("/")]
    # Every zip nests everything under one folder named after the demo.
    tops = {n.split("/", 1)[0] for n in entries if "/" in n}
    top = tops.pop() if len(tops) == 1 else ""
    def rel(n: str) -> str:
        return n[len(top) + 1:] if top and n.startswith(top + "/") else n

    max_bytes = cfg.get("max_bytes", default_max)
    include = cfg.get("include")
    exclude = set(cfg.get("exclude") or [])

    chosen = []
    for n in entries:
        r = rel(n)
        if include is not None:
            if r not in include:
                continue
        else:
            if r.rsplit("/", 1)[-1] in SKIP_ALWAYS or r in exclude:
                continue
        chosen.append((r, n))
    chosen.sort(key=lambda t: _rank(t[0]))

    sizes = {rel(n): zf.getinfo(n).file_size for n in entries}
    inlined = {r for r, n in chosen if sizes[r] and sizes[r] <= max_bytes}

    L: list[str] = []
    L.append(f"> **The demo's own files.** Udemy serves this lecture's video under DRM, "
             f"so the screen itself cannot be shown. What follows is the finished state "
             f"of the code the lecture builds, taken from the zip the course attaches to "
             f"this lecture ({len(entries)} "
             f"file{'' if len(entries) == 1 else 's'}, {len(inlined)} shown in full).")
    L.append("")
    L.append("```text")
    L.append(f"{top or zip_path.stem}/")
    for r in sorted(sizes):
        if not sizes[r]:
            tag = "  (empty)"
        elif r in inlined:
            tag = ""
        else:
            tag = "  (not shown below)"
        L.append(f"  {r}{tag}")
    L.append("```")
    L.append("")

    for r, n in chosen:
        body = zf.read(n).decode("utf-8", errors="replace").replace("\r\n", "\n").rstrip()
        if not body:
            continue
        if len(body.encode("utf-8")) > max_bytes:
            L.append(f"*`{r}` — {sizes[r]:,} B, too long to inline; it is in "
                     f"`{zip_path.as_posix()}`.*")
            L.append("")
            continue
        lang = LANG.get("." + r.rsplit(".", 1)[-1].lower(), "text") if "." in r else "text"
        fence = "````" if "```" in body else "```"
        L.append(f"**`{r}`**")
        L.append("")
        L.append(f"{fence}{lang}")
        L.append(body)
        L.append(fence)
        L.append("")
    return "\n".join(L).rstrip() + "\n", len(inlined)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("doc")
    ap.add_argument("--max-bytes", type=int, default=3500)
    a = ap.parse_args()

    mdir = Path(a.module_dir)
    doc = Path(a.doc)
    idx = mdir / "downloads" / "index.json"
    if not idx.exists():
        print("  = no downloads")
        return 0
    cfg_p = mdir / "demo_code.json"
    cfg_all = json.loads(cfg_p.read_text(encoding="utf-8")) if cfg_p.exists() else {}

    text = doc.read_text(encoding="utf-8")
    n_done = 0
    for d in json.loads(idx.read_text(encoding="utf-8")):
        if not d["file"].lower().endswith(".zip"):
            continue
        zp = mdir / "downloads" / d["file"]
        m = marker_re(d["file"]).search(text)
        if not m:
            print(f"  ! no marker for {d['file']}")
            continue
        cfg = cfg_all.get(d["file"], {})
        block, n_inlined = render(zp, cfg, a.max_bytes)
        # Not every zip a lecture carries is demo code. CCAR-P attaches its whole
        # 78 MB slide deck to the setup lecture, and folding THAT in printed a tree
        # of thirteen PDFs with a "too long to inline" line under each -- noise, and
        # doubly so because those same PDFs are already this document's figures.
        # A zip nothing could be inlined from is not source: drop the marker and say
        # why, rather than render a listing of attachments.
        if cfg.get("skip") or n_inlined == 0:
            why = ("skipped by demo_code.json" if cfg.get("skip")
                   else "nothing in it is inlinable source")
            print(f"  = {d['file']}: {why}")
            text = text[:m.start()] + text[m.end():]
            continue
        text = text[:m.start()] + block + text[m.end():]
        n_done += 1

    # build_doc parks a marker for EVERY downloadable attachment, but only a zip can
    # be unpacked into source. A lecture whose attachment is a PDF -- CCAR-P's exam
    # cheat sheet -- therefore left its marker in the finished document, where the
    # HTML build turned it into a stray comment. Any marker still standing after the
    # loop above has no zip behind it, so it is removed; the attachment is already
    # listed in the document's Course Downloads table.
    left = list(MARKER_ANY.finditer(text))
    if left:
        for m in left:
            print(f"  = dropped the attachment marker for {m.group(1)} "
                  f"(not a zip, so there is nothing to inline)")
        text = MARKER_ANY.sub("", text)

    doc.write_text(text, encoding="utf-8")
    print(f"  + demo code folded in for {n_done} lecture(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
