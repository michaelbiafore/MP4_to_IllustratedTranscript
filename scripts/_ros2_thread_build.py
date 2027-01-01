#!/usr/bin/env python3
"""
Build Output/Formatted/ROS2_Arduino_Raspberry_Pi_FORMATTED_TRANSCRIPT.md from the
wiki inbox thread.

The source is a Q&A transcript carrying eight ASCII block diagrams inside ```text
fences. Those must survive byte-for-byte, so the body is copied through unchanged
and only the headings are rewritten - never retyped by hand.

What this adds to the source:
  - a house-style header block
  - a generated Table of Contents (from HEADINGS, so it cannot drift)
  - an explicit {#id} on every heading, because pandoc's auto_identifiers drops
    leading digits ("### 1. The basic architectural map" would become #the-basic-...)
  - Key Takeaways, Glossary and Sources, read from the sidecar file

Run from the repository root; re-runnable.
"""
from __future__ import annotations

import pathlib
import re
import sys

SRC = pathlib.Path(
    "A:/_Wikis/Robotics/inbox/Robotics Thread  ROS 2, Arduino, Raspberry Pi (v1).md")
SIDECAR = pathlib.Path("scratch/ros2_thread/back_matter.md")
OUT = pathlib.Path(
    "Output/Formatted/ROS2_Arduino_Raspberry_Pi_FORMATTED_TRANSCRIPT.md")

TITLE = "ROS 2, Arduino and Raspberry Pi: How the Pieces Relate"

# Source heading text -> (new heading text, anchor id).
# H3/H4 text is kept verbatim; only the two H2 families gain a descriptive tail,
# because "Query 1" alone is useless in a Table of Contents.
HEADINGS: list[tuple[str, str, str]] = [
    ("## Query 1", "Query 1 — What belongs in this neighborhood", "query-1"),
    ("## Response 1", "Response 1 — Three different layers", "response-1"),
    ("### 1. The basic architectural map",
     "1. The basic architectural map", "r1-map"),
    ("### 2. What ROS 2 actually is",
     "2. What ROS 2 actually is", "r1-what-ros2-is"),
    ("### 3. Raspberry Pi versus Arduino",
     "3. Raspberry Pi versus Arduino", "r1-pi-vs-arduino"),
    ("### 4. How the embedded controller connects to ROS 2",
     "4. How the embedded controller connects to ROS 2", "r1-connecting"),
    ("#### A. Ordinary firmware plus a bridge",
     "A. Ordinary firmware plus a bridge", "r1-bridge"),
    ("#### B. micro-ROS", "B. micro-ROS", "r1-micro-ros"),
    ("### 5. Other names that belong in this neighborhood",
     "5. Other names that belong in this neighborhood", "r1-other-names"),
    ("### 6. Do you need all of these?",
     "6. Do you need all of these?", "r1-need-all"),

    ("## Query 2", "Query 2 — Is a Raspberry Pi really a computer", "query-2"),
    ("## Response 2", "Response 2 — Yes, it is physical hardware", "response-2"),
    ("### What you physically get", "What you physically get", "r2-physical"),
    ("### The names that are easy to conflate",
     "The names that are easy to conflate", "r2-names"),
    ('### About "Motorola 8600"', 'About "Motorola 8600"', "r2-motorola"),

    ("## Query 3", "Query 3 — Concrete examples, please", "query-3"),
    ("## Response 3", "Response 3 — Three worked arrangements", "response-3"),
    ("### Example 1: A wheeled robot with a Raspberry Pi and Arduino",
     "Example 1: A wheeled robot with a Raspberry Pi and Arduino", "r3-ex1"),
    ("#### Physical arrangement", "Physical arrangement", "r3-ex1-physical"),
    ("#### What executes where", "What executes where", "r3-ex1-where"),
    ("#### What happens when the robot moves",
     "What happens when the robot moves", "r3-ex1-moves"),
    ("### Example 2: Your laptop replaces the Raspberry Pi",
     "Example 2: Your laptop replaces the Raspberry Pi", "r3-ex2"),
    ("### Example 3: Some sensors connect directly to the Pi",
     "Example 3: Some sensors connect directly to the Pi", "r3-ex3"),
    ("### The distinction that ties it together",
     "The distinction that ties it together", "r3-ties"),

    ("## Query 4", "Query 4 — Compile the thread", "query-4"),
    ("## Response 4", "Response 4 — This document", "response-4"),
]

HEADER = """# %s

**Source:** A question-and-answer thread on robotics architecture — four queries and
their responses, compiled 12 December 2026.\\
**Shape:** Transcript. The questions are reproduced as block quotes; the responses are
reproduced as written, including their tables and block diagrams.\\
**Subject:** Where ROS 2, the Raspberry Pi, Arduino-class microcontrollers, micro-ROS and
`ros2_control` sit relative to one another in a robot.\\
**Navigation:** Every section and subsection links back to the
[Table of Contents](#table-of-contents) — click any heading.

> **How to read this.** Nothing in the four responses has been summarised away; the
> wording, the tables and the eight block diagrams are as they were written. Added for
> this edition: the Table of Contents and its heading backlinks, the
> [Key Takeaways](#key-takeaways), the [Glossary](#glossary), and the
> [Sources](#sources).
>
> **On the bracketed citations.** The numbers in the responses — `[1]`, `[2]` and so on —
> are as they appeared in the original answers, and they are **numbered per response**,
> so `[1]` in Response 2 is not `[1]` in Response 1. The original copy of the thread did
> not keep the URLs. [Sources](#sources) lists the works the thread drew on, recovered
> from a sibling export, and says plainly which bracket numbers could be matched to them
> and which could not.
""" % TITLE


def build_toc() -> str:
    """Bulleted H2 -> H3 Table of Contents. H4s are deliberately omitted."""
    lines = ["## Table of Contents", ""]
    for raw, text, anchor in HEADINGS:
        level = raw.count("#", 0, raw.index(" "))
        if level == 2:
            lines.append("- [**%s**](#%s)" % (text, anchor))
        elif level == 3:
            lines.append("  - [%s](#%s)" % (text, anchor))
        # level 4: not listed
    lines += [
        "- [**Key Takeaways**](#key-takeaways)",
        "- [**Glossary**](#glossary)",
        "  - [Acronyms and notation](#acronyms)",
        "  - [Terms of art](#terms-of-art)",
        "- [**Sources**](#sources)",
        "  - [The works cited](#works-cited)",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    if not SRC.exists():
        sys.exit("ERROR: source not found: %s" % SRC)
    if not SIDECAR.exists():
        sys.exit("ERROR: back matter not found: %s" % SIDECAR)

    text = SRC.read_text(encoding="utf-8")

    # --- isolate the body: everything from the first "## Query 1" onward -------
    i = text.index("## Query 1")
    body = text[i:]

    # --- rewrite headings, leaving every other line untouched -----------------
    replaced: set[str] = set()
    out_lines: list[str] = []
    in_fence = False
    for line in body.split("\n"):
        if line.startswith("```"):
            in_fence = not in_fence
            out_lines.append(line)
            continue
        if in_fence or not line.startswith("#"):
            out_lines.append(line)
            continue
        hit = next((h for h in HEADINGS if line.strip() == h[0]), None)
        if hit is None:
            sys.exit("ERROR: unmapped heading in source: %r" % line)
        raw, newtext, anchor = hit
        hashes = raw[:raw.index(" ")]
        out_lines.append("%s %s {#%s}" % (hashes, newtext, anchor))
        replaced.add(raw)
        continue
    missing = [h[0] for h in HEADINGS if h[0] not in replaced]
    if missing:
        sys.exit("ERROR: mapped headings never seen in source: %s" % missing)

    body = "\n".join(out_lines).rstrip() + "\n"

    doc = HEADER + "\n---\n\n" + build_toc() + "\n---\n\n" + body
    doc += "\n---\n\n" + SIDECAR.read_text(encoding="utf-8").strip() + "\n"

    # --- guards ---------------------------------------------------------------
    lines = doc.split("\n")
    bad = [n + 1 for n, l in enumerate(lines[:-1])
           if l.strip() == "---" and n > 0 and lines[n + 1].strip() != ""]
    if bad:
        sys.exit("ERROR: `---` with no blank line after it at line(s) %s - pandoc "
                 "would swallow the next section as a simple table" % bad)
    if doc.count("```") % 2:
        sys.exit("ERROR: odd number of code fences (%d)" % doc.count("```"))

    src_fences = text.count("```")
    if doc.count("```") != src_fences:
        sys.exit("ERROR: fence count changed: source %d, output %d"
                 % (src_fences, doc.count("```")))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(doc, encoding="utf-8")

    h2 = len([h for h in HEADINGS if h[0].startswith("## ")])
    h3 = len([h for h in HEADINGS if h[0].startswith("### ")])
    h4 = len([h for h in HEADINGS if h[0].startswith("#### ")])
    print("wrote %s (%s bytes)" % (OUT, format(len(doc), ",")))
    print("  headings rewritten: %d  (h2 %d, h3 %d, h4 %d)"
          % (len(HEADINGS), h2, h3, h4))
    print("  code fences preserved: %d blocks" % (src_fences // 2))


if __name__ == "__main__":
    main()
