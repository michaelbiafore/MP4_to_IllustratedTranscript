#!/usr/bin/env python3
"""Find every stretch of narration that explicitly promises a view of code.

Why this exists
---------------
The first pass at "Working with the API" curated figures the usual way: dedup the
frames, read the contact sheets, keep what looks interesting.  That produced a
document in which the instructor says

    "So back inside of my notebook, let me show you how we're going to create that
     client, get the model ID, and create a user message."

and then no notebook is shown at all -- a 2.5 minute hole over the exact code
walkthrough the sentence promises.  Curation driven by *what the frames look like*
cannot catch that, because nothing about the surviving frames says a figure is
missing.

So the requirement is inverted.  Two independent sources say where a figure is
mandatory, and a span with no figure over it is a build failure rather than a
judgement call:

* ``skilljar_screentype.py`` -- when a code editor was actually on screen.  This is
  the primary gate: it is measured from the video and cannot be argued with.
* this script -- when the *narration* points at code ("back inside my notebook",
  "this cell", "let's run it"), which also catches the case where the instructor
  discusses code while a slide is up, and the right figure is the notebook listing.

``skilljar_check_codecover.py`` enforces both.

A note on vocabulary
--------------------
``--use-identifiers`` additionally fires on code identifiers harvested from the
lesson notebooks (``boto3``, ``converse_stream``, ``model_id``).  It is off by
default and should usually stay off: on a module that is *itself about an API*,
those words are the ordinary subject of every sentence, and the flag matched 723 of
791 segments -- 98% of the runtime -- which is not a gate, it is noise.

    python scripts/skilljar_codespans.py <module_dir> [--gap 6] [--min-len 4]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# The instructor pointing at something on screen.
#
# NOTE: the word-boundary escape is built from this constant rather than written
# inline. Earlier edits of this file went through a shell heredoc, which turned
# every "\b" into a literal backspace byte (0x08) and silently dropped the match
# count to zero -- the patterns still looked right in an editor.
# ---------------------------------------------------------------------------
B = "\\b"

DEIXIS = [
    # "back inside of my notebook" -- the sentence that started all this.
    B + r"(?:back )?(?:in|inside)(?: of)? (?:my|the|a|our) "
    r"(?:notebook|editor|code|file|terminal|console)" + B,
    B + r"(?:my|the|this|that|a) notebook" + B,
    B + r"jupyter" + B,
    B + r"(?:this|that|the|a|another|new|first|second|last|next|same) cell" + B,
    B + r"run (?:this|that|it|the cell|this cell|all)" + B,
    B + r"(?:i'?m|we'?re|let'?s|i'?ll|we'?ll)" + B + r"[^.]{0,24}" + B
      + r"run (?:this|that|it|the)" + B,
    B + r"when i run" + B,
    B + r"if i run" + B,
    # "running the" alone is too loose -- "US East 1 might not be running the exact
    # model" is about a region, not about something on screen.
    B + r"running (?:this|that|it)" + B,
    B + r"running the (?:cell|code|notebook|script|function|file|loop)" + B,
    B + r"(?:this|that|the following|the above) "
    r"(?:code|function|line|snippet|script)" + B,
    B + r"write (?:out|up)" + B + r"[^.]{0,20}" + B + r"code" + B,
    B + r"(?:type|typing) (?:this|that|it) (?:out|in)" + B,
    B + r"scroll (?:up|down|over|back)" + B,
    B + r"(?:add|adding|added) (?:in )?a new cell" + B,
    B + r"(?:up|down) (?:at|to) the (?:top|bottom)" + B,
]

DEIXIS_RE = [re.compile(p, re.I) for p in DEIXIS]

# Identifiers that are ordinary English words would fire on every sentence.
STOP_IDENTS = {
    "text", "input", "output", "print", "list", "type", "format", "content", "role",
    "user", "message", "messages", "system", "model", "response", "client", "stream",
    "name", "value", "data", "json", "str", "dict", "int", "float", "bool", "none",
    "true", "false", "self", "main", "run", "get", "set", "add", "new", "max", "min",
    "and", "for", "the", "sum", "map", "all", "any", "len", "open", "range", "chat",
    "result", "results", "prompt", "key", "keys", "item", "items", "line", "lines",
    "block", "blocks", "event", "events", "body", "file", "files", "args", "kwargs",
}


def harvest_identifiers(module_dir: Path) -> list[str]:
    """Pull the course's own code vocabulary out of the lesson notebooks."""
    nb_path = module_dir / "downloads" / "notebooks.json"
    if not nb_path.exists():
        return []
    raw: set[str] = set()
    for nb in json.loads(nb_path.read_text(encoding="utf-8")):
        for cell in nb.get("cells", []):
            for key in ("imports", "defs", "names"):
                for tok in cell.get(key, []) or []:
                    raw.add(str(tok))
            for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", cell.get("source", "")):
                raw.add(tok)
    return sorted(t for t in raw if t.lower() not in STOP_IDENTS and len(t) >= 4)


def ident_patterns(idents: list[str]) -> list[re.Pattern]:
    """Spoken form of an identifier: underscores and camelCase become optional gaps."""
    pats = []
    for tok in idents:
        parts = [p for p in re.split(r"[_\W]+", tok) if p]
        if len(parts) == 1:
            parts = [p for p in re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", tok) if p]
        if not parts:
            continue
        body = r"[\s_\-]*".join(re.escape(p) for p in parts)
        pats.append(re.compile(B + body + B, re.I))
    return pats


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("--gap", type=float, default=6.0,
                    help="merge hits separated by at most this many seconds")
    ap.add_argument("--min-len", type=float, default=4.0,
                    help="pad spans shorter than this, so a one-liner still needs a figure")
    ap.add_argument("--use-identifiers", action="store_true",
                    help="also fire on course code identifiers; very noisy on a course "
                         "that is itself about an API (98%% of this module matched)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    mod = Path(a.module_dir)
    timeline = json.loads((mod / "module_timeline.json").read_text(encoding="utf-8"))

    ident_res = ident_patterns(harvest_identifiers(mod)) if a.use_identifiers else []
    if a.use_identifiers:
        print(f"code vocabulary from notebooks: {len(ident_res)} identifiers")

    hits = []
    n_seg = 0
    for L in timeline["timeline"]:
        # module_timeline.json segment times are ALREADY on the module ladder
        # (built with --timestamps module); adding offset_s again double-counts it.
        for seg in L["segments"]:
            n_seg += 1
            text = seg["text"]
            why = None
            for rx in DEIXIS_RE:
                if rx.search(text):
                    why = "deixis"
                    break
            if why is None:
                for rx in ident_res:
                    if rx.search(text):
                        why = "ident"
                        break
            if why:
                hits.append({
                    "lesson": L["ordinal"], "lesson_title": L["title"],
                    "t0": seg["t"],
                    "t1": seg.get("end", seg["t"] + 4.0),
                    "text": text, "why": why,
                })

    hits.sort(key=lambda h: h["t0"])
    spans: list[dict] = []
    for h in hits:
        if spans and h["lesson"] == spans[-1]["lesson"] and h["t0"] - spans[-1]["t1"] <= a.gap:
            s = spans[-1]
            s["t1"] = max(s["t1"], h["t1"])
            s["texts"].append(h["text"])
        else:
            spans.append({
                "lesson": h["lesson"], "lesson_title": h["lesson_title"],
                "t0": h["t0"], "t1": h["t1"], "texts": [h["text"]],
            })

    for s in spans:
        if s["t1"] - s["t0"] < a.min_len:
            s["t1"] = s["t0"] + a.min_len
        s["t0"] = round(s["t0"], 2)
        s["t1"] = round(s["t1"], 2)
        s["dur"] = round(s["t1"] - s["t0"], 2)

    out = Path(a.out) if a.out else mod / "code_spans.json"
    out.write_text(json.dumps(spans, indent=1), encoding="utf-8")

    covered = sum(s["dur"] for s in spans)
    total = timeline["total_duration_s"]
    print(f"{n_seg} segments -> {len(hits)} code-bearing -> {len(spans)} spans")
    print(f"{covered/60:.1f} min of {total/60:.1f} min ({100*covered/total:.0f}%) "
          f"of narration explicitly points at code")
    print(f"-> {out}")
    for s in spans[:14]:
        print(f"  L{s['lesson']:02d} {s['t0']/60:6.2f}-{s['t1']/60:6.2f}min "
              f"({s['dur']:5.1f}s) {s['texts'][0][:64]}")
    if len(spans) > 14:
        print(f"  ... {len(spans)-14} more")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
