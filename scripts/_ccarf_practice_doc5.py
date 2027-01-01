#!/usr/bin/env python3
"""Assemble Practice_Tests_1+2+3+4+5_01 from Document 4 plus the Test 5 analysis.

Takes Document 4's markdown as the base, replaces the aggregate sections that five
attempts invalidate (score summary, by-domain, clock), splices in the Test 5 material
(cards, findings, course crosswalk, the fourteen-miss table, the expanded revision plan,
deck caveats, takeaways) and the full Test 5 question review re-namespaced t5*, then
builds portable HTML with both pandoc -H headers per Notes/FormattedTranscript_Style.md
plus the quiz-report CSS.

Usage:  .venv/Scripts/python.exe scripts/_ccarf_practice_doc5.py
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(r"A:\Packages\_WashRoom\MP4_to_IllustratedTranscript")
OUT = REPO / "Output" / "Formatted"
SCR = REPO / "Notes" / "ccarf_sources"

STEM = "Practice_Tests_1+2+3+4+5_01"  # bump for a new version
TITLE = "Practice Tests 1–5 — Stop, or Supply?"

DOC4 = (OUT / "Practice_Tests_1+2+3+4_04.md").read_text(encoding="utf-8")
T5 = (OUT / "Practice_Test_5_Kane_CCARF_ATTEMPT_REVIEW.md").read_text(encoding="utf-8")

DOMAINS = [
    ("D1", "Agentic Architecture & Orchestration", "27%"),
    ("D2", "Tool Design & MCP Integration", "20%"),
    ("D3", "Claude Code Configuration & Workflows", "20%"),
    ("D4", "Prompt Engineering & Structured Output", "18%"),
    ("D5", "Context Management & Reliability", "15%"),
]
NAME2D = {n: d for d, n, _ in DOMAINS}
MISSES = [3, 19, 24, 39, 42, 44, 50]

src = lambda n: (SCR / n).read_text(encoding="utf-8").strip()


# ---------------------------------------------------------------- Test 5 cards
def t5_cards():
    """Split the generated Test 5 review into {'q3': card, 'q3-review': card, ...}."""
    out = {}
    for m in re.finditer(r'<div class="qcard [^"]*" id="(q\d+(?:-review)?)">.*?\n</div>',
                         T5, flags=re.S):
        out[m.group(1)] = m.group(0)
    assert len(out) == 67, f"expected 67 Test 5 cards (7 misses + 60 review), got {len(out)}"
    return out


def fix_card(card):
    """Re-namespace ids to t5*, shorten the domain tag, apply house vocabulary."""
    card = re.sub(r'id="(q\d+(?:-review)?)"', r'id="t5\1"', card)
    card = card.replace('<span class="tag wrong">You chose this</span>',
                        '<span class="tag wrong">Your answer</span>')

    def dom(m):
        return f'<span class="qdom">{NAME2D.get(m.group(1), m.group(1))}</span>'
    return re.sub(r'<span class="qdom">([^<]+)</span>', dom, card)


CARDS = t5_cards()

# Test 5 questions grouped by domain, in canonical order, from the generated review.
BY_DOMAIN = {d: [] for d, _, _ in DOMAINS}
for m in re.finditer(r'### ([^\n{]+) \{#[^}]+\}\n(.*?)(?=\n### |\n## |\Z)',
                     T5.split("## Full Question Review")[1], flags=re.S):
    name, body = m.group(1).strip(), m.group(2)
    BY_DOMAIN[NAME2D[name]] = [int(x) for x in re.findall(r'id="q(\d+)-review"', body)]
assert sum(len(v) for v in BY_DOMAIN.values()) == 60


# ------------------------------------------------- surgery on Document 4's text
def cut(text, start, end, repl=""):
    """Replace the span from the line `start` up to (not including) `end`."""
    i = text.index(start)
    j = text.index(end, i + len(start))
    return text[:i] + repl + text[j:]


d4 = DOC4

# Drop Document 4's H1, frontmatter, its "what Document 4 adds" box and its TOC; the
# new document supplies its own and the TOC is regenerated from the assembled body.
d4 = d4[d4.index("## Combined Score Summary {#score-summary}"):]

# The three aggregate sections are superseded: five attempts change every figure in
# them. #first-measurement in between is Test-4-specific and still true, so it stays.
d4 = cut(d4, "## Combined Score Summary {#score-summary}",
         "### Test 4 is the first deck that measures anything {#first-measurement}")
d4 = cut(d4, "### By exam domain {#by-domain}", "---\n\n## The Seven New Misses")

# Document 4's own "Seven New Misses" heading needs disambiguating from Test 5's.
d4 = d4.replace("## The Seven New Misses {#new-misses}",
                "## The Seven Misses of Test 4 {#new-misses}", 1)

# Re-anchor Document 4's revision plan; Document 5's takes #course-revision.
old_plan = "### The revised revision plan {#course-revision}"
assert old_plan in d4
d4 = d4.replace(old_plan, "### The revision plan as of Document 4 {#course-revision-d4}", 1)
d4 = d4.replace(
    "This supersedes [the recap-only plan](#recap-revision), which was built on incomplete "
    "information.",
    "This superseded [the recap-only plan](#recap-revision), which was built on incomplete "
    "information. It is itself superseded by [Document 5's plan](#course-revision), which covers "
    "all fourteen misses of both sound decks; it is kept here because three of its four items are "
    "now **complete**, and the record of what was prescribed and then retested is the evidence "
    "for that.", 1)

# Test 5's deck caveats join Document 4's in the Deck Caveats section.
d4 = d4.replace("---\n\n## Key Takeaways {#key-takeaways}",
                src("t5_caveats.md") + "\n\n---\n\n## Key Takeaways — Document 4 "
                "{#key-takeaways}", 1)

# Document 5's takeaways precede Document 4's.
d4 = d4.replace("## Key Takeaways — Document 4 {#key-takeaways}",
                src("t5_takeaways.md") + "\n\n---\n\n## Key Takeaways — Document 4 "
                "{#key-takeaways}", 1)

# --------------------------------------------------------------- assemble body
P = []
A = P.append

A(f"# {TITLE}\n")
# Two trailing spaces are markdown's hard line break — the house style's frontmatter idiom.
A("  \n".join([
    "**Courses:** *Anthropic Claude Architect Foundation Practice Exams 2026* (Tests 1–3, "
    "course 7139395) and **Frank Kane & Puria Izady, *Ultimate Anthropic Claude Certified "
    "Architect – Foundations*** (Test 4 = *Practice Exam 2*, **Test 5 = *Practice Exam 1***, "
    "course 7321529)",
    "**Attempts:** five, 300 questions, completed 2026-11-28 → **2026-12-05**",
    "**Combined score:** **273 / 300 (91%)** — passed all five",
    "**Source:** each attempt's own Udemy API records — questions, correct answers, "
    "your answers, and the authors' explanations",
]) + "\n")

A("""

> **What Document 5 adds.** Test 5 is the second deck in this corpus whose answer key can be
> trusted, and the first chance to test a prescription rather than write one. It does three
> things. It **replicates the measurement** — 53/60 again, on a key where blind B-picking scores
> 25% rather than 33%, answered 20% faster. It **closes Document 4's headline finding**: the
> *who runs this* boundary spanned four verbs, Test 5 asks about three of them in seven questions,
> and [all seven are right](#t5-boundary-closed) — [the division-of-labour table](#division-table)
> worked. And it **replaces that finding with a narrower one that the table did not cover.** Five
> of the fourteen misses across both sound decks answer a *what should change?* question with a
> mechanism placed **after** the work — a schema constraint, a strict mode, a deduplication pass,
> a confidence score — where the correct answer is an instruction placed **before** it. The
> discrimination is live, not absent: the same attempt chose a `PreToolUse` hook over a prompt
> instruction twice and was right both times. **A gate works when the job is to stop an action. It
> cannot do the job when the thing missing is a value, a scope or a criterion.** That is
> [*Repairs, Not Preconditions*](#repairs-not-preconditions) from Document 3, carried forward
> untested for two documents, finally measured — and the two documents' headline findings have
> [traded places](#repairs-returns).
""")

A("@@TOC@@")

A("---\n")
A(src("t5_score.md") + "\n")

# ---- Test 5: the misses, with cards spliced in ------------------------------
A(src("t5_misses.md").replace(
    "@@T5CARDS@@",
    "\n\n".join(fix_card(CARDS[f"q{n}"]) for n in MISSES)) + "\n")

A("---\n")
A(src("t5_findings.md") + "\n")

A("---\n")
A(src("t5_course_section.md") + "\n")

# ---- Document 4, carried, with the aggregate sections replaced --------------
A("---\n")
A("""## Carried Forward from Document 4 {#d4-archive}

Everything below is [Document 4](Practice_Tests_1+2+3+4_04.html) reproduced in full, with four
changes and no others. Its **score summary**, **by-domain table** and **clock table** are
superseded by [the five-attempt versions above](#score-summary) and have been removed rather than
left to contradict them. Its **revision plan** is re-anchored as
[the plan as of Document 4](#course-revision-d4), kept because three of its four items have since
been retested and passed, and that record is the evidence. Its **key takeaways** are unchanged and
now sit after [Document 5's](#key-takeaways-5). Everything else — the Test 4 analysis, the
boundary argument, the [sequence diagram](#q21-sequence), both crosswalks, the conceptual sections
carried from Document 3, and all 180 question cards — is verbatim.
""")
A(src("t5_domains.md") + "\n")
A("---\n")
A(d4.strip() + "\n")

# ---- Full question review: Test 5 ------------------------------------------
A("---\n")
A("""## Full Question Review: Test 5 {#fqr-t5}

All sixty questions of Kane's *Practice Exam 1* in the deck's canonical order, grouped by exam
domain, with your answer, the correct answer and the author's explanation. The seven misses repeat
here in place so each domain reads as a whole. As on Test 4, the "SCENARIO:" preamble is
[boilerplate rotated independently of the question](#t5-caveats) — the question starts at
"QUESTION:".
""")
for d, name, pct in DOMAINS:
    A(f"### {d} – {name} ({pct}) {{#t5-{d.lower()}}}\n")
    for n in BY_DOMAIN[d]:
        A(fix_card(CARDS[f"q{n}-review"]) + "\n")

md = "\n".join(P)

# --------------------------------------------------------------- generate TOC
toc = ["## Table of Contents {#table-of-contents}\n"]
for lvl, head, hid in re.findall(r"^(#{2,4}) (.+?) \{#([^}]+)\}\s*$", md, flags=re.M):
    if hid == "table-of-contents":
        continue
    toc.append("    " * (len(lvl) - 2) + f"- [{head}](#{hid})")
md = md.replace("@@TOC@@", "\n".join(toc) + "\n")

# --------------------------------------------------- house-vocabulary guard
bad = [m.group(0) for m in re.finditer(
    r"You chose this|chosen answer|answer chosen|option chosen|author scores", md)]
assert not bad, f"forbidden vocabulary survives: {bad}"

# duplicate-anchor guard
ids = re.findall(r"\{#([^}]+)\}", md) + re.findall(r'<div class="qcard[^"]*" id="([^"]+)"', md)
dupes = {i for i in ids if ids.count(i) > 1}
assert not dupes, f"duplicate anchors: {sorted(dupes)}"

# dangling internal links
targets = set(ids) | {"table-of-contents"}
dangling = sorted({m for m in re.findall(r"\]\(#([a-z0-9][^)]*)\)", md) if m not in targets})
assert not dangling, f"dangling internal links: {dangling}"

md_path = OUT / f"{STEM}.md"
md_path.write_text(md, encoding="utf-8")
print(f"[md]   {md_path}  ({len(md.splitlines())} lines, {len(md)//1024} KB)")

# ------------------------------------------------------------------- build
spec = importlib.util.spec_from_file_location("uqr", REPO / "scripts/udemy_quiz_report.py")
uqr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(uqr)
css = OUT / "_quiz_report_style.html"
css.write_text(uqr.QUIZ_CSS, encoding="utf-8")

html_path = OUT / f"{STEM}.html"
subprocess.run([
    "pandoc", "-f", "markdown-implicit_figures", md_path.name, "-s", "--embed-resources",
    "-H", str((REPO / "Refs/formatted_transcript_style.html").resolve()),
    "-H", css.name,
    "--metadata", f"title={TITLE}",
    "-o", html_path.name,
], cwd=OUT, check=True)
subprocess.run([sys.executable, str(REPO / "scripts/heading_backlinks.py"), str(html_path)],
               check=True)
css.unlink()
print(f"[html] {html_path}  ({html_path.stat().st_size // 1024} KB)")
