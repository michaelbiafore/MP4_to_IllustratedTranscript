#!/usr/bin/env python3
"""House-style emphasis pass: bold product/tool names and code-format literal
identifiers, first occurrence per ## section only.

Notes/FormattedTranscript_Style.md asks for **bold** on tools, commands and product
names and `code` on literal identifiers. Applying that by hand over a 14,000-word
transcript is error-prone, so the vocabulary is curated here and applied mechanically.

Deliberately conservative: it never touches fenced code blocks, headings, figure
lines, blockquotes, tables, TOC links, or text already inside ** ** or ` `, and it
marks each term only once per ## section so the document does not turn into noise.

Usage:
    python scripts/skilljar_emphasis.py <document.md> [--terms terms.json]

The CODE/BOLD lists below are the defaults for an API-flavoured module; pass
--terms with {"code": [...], "bold": [...]} to override per module.
"""
import re
import sys
from pathlib import Path

import json

args = [a for a in sys.argv[1:] if not a.startswith("--")]
DOC = Path(args[0])
_terms = None
if "--terms" in sys.argv:
    _terms = json.loads(Path(sys.argv[sys.argv.index("--terms") + 1]).read_text(encoding="utf-8"))

# `code` for things that are literally typed; ** ** for products and concepts.
CODE = [
    "converse_stream", "contentBlockDelta", "contentBlockStart", "contentBlockStop",
    "messageStart", "messageStop", "boto3", "bedrock-runtime", "us-west-2", "us-east-1",
    "us-east-2", "stop_sequences", "inferenceConfig", "modelId", "json.loads",
    "add_user_message", "add_assistant_message", "EventStream",
]
BOLD = [
    "AWS Bedrock", "Bedrock", "Claude Sonnet", "Claude Haiku", "Claude Opus",
    "inference profile", "system prompt", "stop sequence", "temperature",
    "user message", "assistant message",
]

if _terms:
    CODE = _terms.get("code", CODE)
    BOLD = _terms.get("bold", BOLD)

SKIP_PREFIX = ("#", ">", "|", "!", "    ", "*[", "*Figure")


# `[^\]]+` broke on a heading whose own text contains brackets --
# "- [[Hands-On Demo] Build A Loop](#...)" -- and the emphasis pass then bolded
# terms inside the TOC entry, where they must never appear.
TOC_LINK_RE = re.compile(r"^\s*- \[.+\]\(#")
# "**Source:** ...", "**Runtime:** ..." -- the header block states provenance and must
# not gain emphasis inside a course title.
META_RE = re.compile(r"^\*\*[A-Z][A-Za-z /]+:\*\*")


def protected(line: str) -> bool:
    s = line.strip()
    # TOC entries are links whose text must match its heading -- never mark them up.
    return ((not s) or s.startswith(SKIP_PREFIX) or bool(TOC_LINK_RE.match(line))
            or bool(META_RE.match(s)))


def apply(line: str, term: str, wrap: str, seen: set) -> str:
    if term.lower() in seen:
        return line
    # Split on existing code spans / bold so we never nest markup.
    parts = re.split(r"(`[^`]*`|\*\*[^*]+\*\*)", line)
    pat = re.compile(r"(?<![\w`*])" + re.escape(term) + r"(?![\w`*])",
                     0 if term[0].isupper() else re.I)
    for i, part in enumerate(parts):
        if i % 2:                       # already-marked span
            continue
        m = pat.search(part)
        if m:
            parts[i] = part[:m.start()] + wrap.format(m.group(0)) + part[m.end():]
            seen.add(term.lower())
            break
    return "".join(parts)


text = DOC.read_text(encoding="utf-8")
out, in_code, seen = [], False, set()
counts = {"code": 0, "bold": 0}

for line in text.splitlines():
    if line.startswith("```"):
        in_code = not in_code
        out.append(line)
        continue
    if line.startswith("## "):
        seen = set()                     # emphasis resets each lesson
    if in_code or protected(line):
        out.append(line)
        continue
    before = line
    for term in CODE:
        line = apply(line, term, "`{}`", seen)
    counts["code"] += line != before
    before = line
    for term in BOLD:
        line = apply(line, term, "**{}**", seen)
    counts["bold"] += line != before
    out.append(line)

DOC.write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"emphasis pass: {counts['code']} lines gained code spans, "
      f"{counts['bold']} gained bold")
