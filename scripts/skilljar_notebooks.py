#!/usr/bin/env python3
"""
Parse the module's downloaded notebooks into a cell index, and align cells to the
transcript so a frame can be tied to the cell it probably shows.

Why: the expensive part of curation is writing a caption that says what is actually
on screen. With the notebook's own text to hand, a frame of a cell gets "defines
run_test_case, averaging scores across the dataset" instead of vague prose. The
alignment is a *hint* shown on the contact sheet -- never an automatic caption.

Outputs (in the module's downloads/ directory):
    notebooks.json    per notebook: cells with source, imports, defs, names, literals
    cell_hints.json   per cell: candidate module-time, the matched identifiers, score

Usage:
    python scripts/skilljar_notebooks.py <module_dir>
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

MIN_IDENT_LEN = 6
MIN_MATCHES = 2
STOP_IDENTS = {
    "import", "return", "message", "messages", "response", "result", "results",
    "client", "content", "prompt", "output", "string", "number", "object", "append",
    "python", "system", "models", "params", "stream", "status", "config", "format",
}


def _ast_names(src: str) -> tuple[list[str], list[str], list[str], list[str]]:
    """Return (imports, defs, assigned_names, string_literals) for a code cell."""
    imports: list[str] = []
    defs: list[str] = []
    names: list[str] = []
    literals: list[str] = []
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return imports, defs, names, literals
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            imports += [f"{node.module}.{a.name}" for a in node.names if node.module]
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defs.append(node.name)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    names.append(t.id)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            s = node.value.strip()
            if 8 <= len(s) <= 120:
                literals.append(s)
    return imports, defs, names, literals


def parse_notebook(path: Path) -> dict:
    nb = json.loads(path.read_text(encoding="utf-8"))
    cells = []
    for i, c in enumerate(nb.get("cells", [])):
        src = "".join(c.get("source") or [])
        if not src.strip():
            continue
        rec: dict = {
            "cell_index": i,
            "cell_type": c.get("cell_type"),
            "source": src.rstrip("\n"),
            "lines": src.count("\n") + 1,
        }
        if c.get("cell_type") == "code":
            imports, defs, names, literals = _ast_names(src)
            rec.update({"imports": imports, "defs": defs, "names": names,
                        "literals": literals[:8]})
            outs = []
            for o in c.get("outputs") or []:
                if "text" in o:
                    outs.append("".join(o["text"])[:2000])
                elif (o.get("data") or {}).get("text/plain"):
                    outs.append("".join(o["data"]["text/plain"])[:2000])
            rec["outputs"] = outs
        cells.append(rec)
    return {"file": path.name, "cells": cells,
            "language": (nb.get("metadata", {}).get("kernelspec", {}) or {}).get("language")}


# ---------------------------------------------------------------------------
# alignment
# ---------------------------------------------------------------------------

def _variants(ident: str) -> list[str]:
    """snake_case identifiers are spoken as words -- match both spellings."""
    out = [ident.lower()]
    if "_" in ident:
        out.append(ident.replace("_", " ").lower())
    return out


def align_cells(notebooks: list[dict], timeline: dict,
                owners: dict[str, int] | None = None) -> list[dict]:
    """Align each cell to a transcript segment, scoped to the owning lesson.

    Scoping matters: every notebook in a module repeats the same boto3 client-setup
    cell, so an unscoped search collapses all of them onto whichever segment first
    mentions "client". A notebook belongs to the lesson that offered it for download
    (downloads/index.json), so only that lesson's segments are searched, and cell
    order is forced monotonic within a notebook.
    """
    owners = owners or {}
    by_ord: dict[int, list[dict]] = {}
    for les in timeline["timeline"]:
        by_ord[les["ordinal"]] = [
            {"t": s["t"], "text": s["text"].lower(), "ordinal": les["ordinal"],
             "lesson": les["title"]}
            for s in les["segments"]
        ]
    if not by_ord:
        return []

    hints = []
    for nb in notebooks:
        ordinal = owners.get(nb["file"])
        segments = by_ord.get(ordinal) if ordinal else None
        if not segments:
            continue                      # unknown owner: no honest way to place it
        floor = 0.0
        for cell in nb["cells"]:
            idents = {i for i in (cell.get("defs", []) + cell.get("names", []))
                      if len(i) >= MIN_IDENT_LEN and i.lower() not in STOP_IDENTS}
            if not idents:
                continue
            best = None
            for seg in segments:
                if seg["t"] < floor:
                    continue
                matched = {i for i in idents if any(v in seg["text"] for v in _variants(i))}
                if len(matched) < MIN_MATCHES:
                    continue
                score = len(matched)
                if best is None or score > best["score"]:
                    best = {"score": score, "t": seg["t"], "ordinal": seg["ordinal"],
                            "lesson": seg["lesson"], "matched": sorted(matched)}
            if best:
                floor = best["t"]          # cells advance through the lesson
                hints.append({
                    "notebook": nb["file"],
                    "cell_index": cell["cell_index"],
                    "defs": cell.get("defs", []),
                    "first_line": cell["source"].splitlines()[0][:80],
                    **best,
                })
    hints.sort(key=lambda h: h["t"])
    return hints


def notebook_owners(module_dir: Path) -> dict[str, int]:
    """notebook filename -> lesson ordinal, from the module download index."""
    idx_path = module_dir / "downloads" / "index.json"
    if not idx_path.exists():
        return {}
    return {e["file"]: e["ordinal"] for e in json.loads(idx_path.read_text(encoding="utf-8"))}


def build(module_dir: Path) -> dict:
    module_dir = Path(module_dir)
    dl = module_dir / "downloads"
    nb_paths = sorted(dl.glob("*.ipynb")) if dl.exists() else []
    notebooks = [parse_notebook(p) for p in nb_paths]

    # Attach the owning lesson BEFORE writing: notebooks.json used to be persisted
    # first, so the file on disk always carried lesson_ordinal: null even though the
    # in-memory value was right and the alignment hints used it.
    owners = notebook_owners(module_dir)
    for nb in notebooks:
        nb["lesson_ordinal"] = owners.get(nb["file"])

    if notebooks:
        (dl / "notebooks.json").write_text(
            json.dumps(notebooks, indent=2, ensure_ascii=False), encoding="utf-8")

    hints: list[dict] = []
    tl_path = module_dir / "module_timeline.json"
    if notebooks and tl_path.exists():
        timeline = json.loads(tl_path.read_text(encoding="utf-8"))
        hints = align_cells(notebooks, timeline, owners)
        (dl / "cell_hints.json").write_text(
            json.dumps(hints, indent=2, ensure_ascii=False), encoding="utf-8")

    return {"notebooks": len(notebooks),
            "cells": sum(len(nb["cells"]) for nb in notebooks),
            "hints": len(hints),
            "files": [(nb["file"], nb.get("lesson_ordinal")) for nb in notebooks]}


def main() -> int:
    ap = argparse.ArgumentParser(description="Index module notebooks; align cells to transcript.")
    ap.add_argument("module_dir")
    a = ap.parse_args()
    res = build(Path(a.module_dir))
    if not res["notebooks"]:
        print("no notebooks in this module's downloads/")
        return 0
    print(f"{res['notebooks']} notebook(s), {res['cells']} cells, {res['hints']} cell hints")
    for f, o in res["files"]:
        print(f"  {f}  -> lesson {o if o else '?'}")
    hp = Path(a.module_dir) / "downloads" / "cell_hints.json"
    if hp.exists():
        for h in json.loads(hp.read_text(encoding="utf-8"))[:12]:
            mins, secs = divmod(int(h["t"]), 60)
            print(f"  ~{mins}:{secs:02d}  L{h['ordinal']:02d}  {h['notebook'][:28]:28s} "
                  f"cell {h['cell_index']:2d}  x{h['score']}  {h['first_line'][:48]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
