#!/usr/bin/env python3
"""
Report correction rules that never fire, and mis-hearings that survive into a document.

A mis-written pattern fails silently: the document builds, verify passes, and the
mis-heard term ships -- while the intro blockquote tells the reader it was corrected.
`\\bDP\\s?B?[AV]AL\\b` is the case that prompted this. It requires "DPBAAL", so it never
matched the "DPBAL" it was written for, and eight occurrences shipped.

Two checks:

* **dead rules** -- the pattern fires on no raw transcript. The rules are replayed in
  file order, each against the output of the ones before it, because that is what
  `skilljar_build_doc.clean` does; a rule keyed on text an earlier rule rewrote is
  correct and must not be reported. A rule containing a newline is also flagged, since
  corrections are applied per paragraph and can never span one.
* **survivors** -- a rule's own `says` string still appears in the built document,
  outside the intro blockquote that quotes it on purpose.

Only this course's documents are scanned, taken from the catalog's file stems, so a
rule like `emails -> evals` is not reported against an unrelated transcript that is
genuinely about email.

Usage:
    python scripts/check_corrections.py <course_root> [--built Output/Formatted]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def compiled(rule: dict) -> re.Pattern:
    pat = rule["find"] if rule.get("regex") else re.escape(rule["find"])
    return re.compile(pat, 0 if rule.get("case") else re.I)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("course_root")
    ap.add_argument("--built", default="Output/Formatted")
    ap.add_argument("--catalog", default="catalog.json")
    a = ap.parse_args()

    root = Path(a.course_root)
    rules = json.loads((root / "corrections.json").read_text(encoding="utf-8"))
    pats = [compiled(r) for r in rules]
    raws = {p.parent.name: p.read_text(encoding="utf-8", errors="replace")
            for p in sorted(root.glob("*/module_RAW_TRANSCRIPT.txt"))}
    if not raws:
        print("no module_RAW_TRANSCRIPT.txt found", file=sys.stderr)
        return 2

    # Replay the rules in order, exactly as the build does, and count what each fires on.
    hits = [0] * len(rules)
    for text in raws.values():
        for i, (r, rx) in enumerate(zip(rules, pats)):
            text, n = rx.subn(r["replace"], text)
            hits[i] += n

    multiline = [i for i, r in enumerate(rules) if "\\n" in r["find"] or "\n" in r["find"]]
    dead = [i for i, n in enumerate(hits) if n == 0]

    rc = 0
    if multiline:
        rc = 1
        print(f"{len(multiline)} rule(s) span a newline and can never fire "
              f"(corrections are applied per paragraph):")
        for i in multiline:
            print(f"  {rules[i]['find']!r}")
        print()
    if dead:
        rc = 1
        print(f"{len(dead)} rule(s) fire on nothing:")
        for i in dead:
            print(f"  {rules[i]['find']!r} -> {rules[i]['replace']!r}"
                  + ("   [declared to the reader]" if rules[i].get("declare") else ""))
        print()

    stems = set()
    cat = root / a.catalog
    if cat.exists():
        for d in json.loads(cat.read_text(encoding="utf-8")).get("documents", []):
            stems.add(d["file_stem"])

    survivors = 0
    for md in sorted(Path(a.built).glob("*_FORMATTED_TRANSCRIPT.md")):
        if stems and md.name[: -len("_FORMATTED_TRANSCRIPT.md")] not in stems:
            continue
        text = md.read_text(encoding="utf-8", errors="replace")
        # The intro blockquote quotes every says-string on purpose, so drop it by name
        # rather than relying on it sitting above the first "## " heading.
        body = re.sub(r"(?m)^> This is a lightly cleaned.*$", "", text)
        body = body.split("\n## ", 1)[-1]
        bad = []
        for r in rules:
            says = r.get("says")
            if not says or re.search(r"[\\…/]", says):
                continue                            # only simple literals are testable
            if says.lower() in r["replace"].lower():
                continue                            # the fix contains the phrase it fixes
            # A case-sensitive rule must be checked case-sensitively, or "EVALS"
            # matches the "evals" it was corrected to and reports a false survivor.
            if re.search(r"\b" + re.escape(says) + r"\b", body,
                         0 if r.get("case") else re.I):
                bad.append(f"{says!r} -> {r['replace']!r}")
        if bad:
            survivors += len(bad)
            rc = 1
            print(f"{md.name}: {len(bad)} declared correction(s) did not take:")
            for b in bad:
                print(f"    {b}")

    if not survivors:
        print(f"no declared correction survives in any of "
              f"{len([m for m in Path(a.built).glob('*_FORMATTED_TRANSCRIPT.md') if not stems or m.name[:-len('_FORMATTED_TRANSCRIPT.md')] in stems])} "
              f"document(s) of this course")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
