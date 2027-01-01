#!/usr/bin/env python3
"""Assemble All_Misses_and_NearMiss — every missed question from Tests 1-5, cards only.

Twenty-seven miss cards plus the Test 4 Q44 near miss, spliced out of
Practice_Tests_1+2+3+4+5_01.md and re-laid-out one H2 per test, one H3 per question.
No analysis: this is the revision deck, not the argument.

Usage:  .venv/Scripts/python.exe scripts/_ccarf_all_misses.py
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(r"A:\Packages\_WashRoom\MP4_to_IllustratedTranscript")
OUT = REPO / "Output" / "Formatted"

STEM = "All_Misses_and_NearMiss"
TITLE = "Every Miss, Tests 1–5"
DOC5 = "Practice_Tests_1+2+3+4+5_01.html"

SRC = (OUT / "Practice_Tests_1+2+3+4+5_01.md").read_text(encoding="utf-8")

# Full domain names (in either entity form) collapse to the D-code the Tests 1-3
# cards already use, so one chip vocabulary runs through the whole document.
NAME2D = {}
for d, name in [("D1", "Agentic Architecture & Orchestration"),
                ("D2", "Tool Design & MCP Integration"),
                ("D3", "Claude Code Configuration & Workflows"),
                ("D4", "Prompt Engineering & Structured Output"),
                ("D5", "Context Management & Reliability")]:
    NAME2D[name] = d
    NAME2D[name.replace("&", "&amp;")] = d

# (card id, heading, domain) per test. Headings name the symptom, because that is
# what you scan for; the card carries your answer and the correct one.
TESTS = [
    ("t1", "Test 1 — Full Mock Exam", "55 / 60 (92%)", "course 7139395, quiz 7550119", True, [
        ("t1q2",  "a dimension missing from every report, subagents fine"),
        ("t1q15", "three parallel branches merged at once"),
        ("t1q28", "auditing every tool call"),
        ("t1q31", "bounding an agent's wall-clock time"),
        ("t1q41", "does prompt layer order matter?"),
    ]),
    ("t2", "Test 2 — Scenario Exam", "55 / 60 (92%)", "course 7139395, quiz 7550121", True, [
        ("t2q3",  "early content underweighted in a long context"),
        ("t2q7",  "stale names after a refactor"),
        ("t2q33", "one command, different reports for different users"),
        ("t2q35", "three candidates all pass the tests"),
        ("t2q57", "a convention the agent keeps ignoring"),
    ]),
    ("t3", "Test 3 — Final Simulation", "57 / 60 (95%)", "course 7139395, quiz 7550123", True, [
        ("t3q6",  "two halves of one interface, built in parallel"),
        ("t3q40", "`null` arriving in a boolean field"),
        ("t3q49", "a 3,000-token handoff between stages"),
    ]),
    ("t4", "Test 4 — Kane, Practice Exam 2", "53 / 60 (88%)",
     "course 7321529, quiz 7851751", False, [
        ("t4q19", "when does a nested `CLAUDE.md` load?"),
        ("t4q21", "who executes a tool you declared but never implemented?"),
        ("t4q27", "who returns a tool's result to the model?"),
        ("t4q29", "one noisy finding category poisoning three good ones"),
        ("t4q47", "who enforces `\"format\": \"uri\"` in a `--json-schema`?"),
        ("t4q48", "a re-review that re-posts every earlier finding"),
        ("t4q50", "half-formed caching requirements"),
    ]),
    ("t5", "Test 5 — Kane, Practice Exam 1", "53 / 60 (88%)",
     "course 7321529, quiz 7851749", False, [
        ("t5q3",  "schema-valid extractions, three date formats"),
        ("t5q19", "a required field the source cannot fill"),
        ("t5q24", "three interacting fixes plus one unrelated bug"),
        ("t5q39", "three parallel subagents re-exploring shared code"),
        ("t5q42", "Claude Code writing tests the suite already has"),
        ("t5q44", "\"connect me to a real person, not a bot\""),
        ("t5q50", "a 16-file review with uneven depth"),
    ]),
]
NEAR = ("t4q44-review", "moving `tool_use` extraction to the Message Batches API")

DEGENERATE = (
    "> **Read these three decks with the caveat.** The first course keys answer **B** on 171 of "
    "its 180 questions, so on this deck a deviation from B was wrong by construction and the "
    "score measures a position reflex rather than knowledge. The *questions* are still worth "
    "studying — the authors' explanations are sound — but do not read a miss here as "
    "comparable to a miss on Tests 4 and 5. See "
    f"[the deck caveats]({DOC5}#degenerate).\n"
)

CARDS = {m.group(2): m.group(0) for m in re.finditer(
    r'<div class="qcard ([^"]*)" id="([^"]+)">.*?\n</div>', SRC, flags=re.S)}


def card(cid):
    """Pull one card, re-namespace its id so the heading can own the natural anchor."""
    c = CARDS[cid]
    c = c.replace(f'id="{cid}"', f'id="card-{cid}"', 1)

    def dom(m):
        return f'<span class="qdom">{NAME2D.get(m.group(1), m.group(1))}</span>'
    return re.sub(r'<span class="qdom">([^<]+)</span>', dom, c)


def qnum(cid):
    return "Q" + re.search(r"q(\d+)", cid).group(1)


# --------------------------------------------------------------- assemble body
P = []
A = P.append

A(f"# {TITLE}\n")
A("  \n".join([
    "**Twenty-seven missed questions and one near miss**, every card from five practice "
    "attempts, organised by test and by question",
    "**Courses:** *Anthropic Claude Architect Foundation Practice Exams 2026* (Tests 1–3, "
    "course 7139395) and **Frank Kane & Puria Izady, *Ultimate Anthropic Claude Certified "
    "Architect – Foundations*** (Tests 4–5, course 7321529)",
    "**Attempts:** 2026-11-28 → 2026-12-05 · **273 / 300 (91%)**",
    f"**Analysis:** [Practice Tests 1–5 — Stop, or Supply?]({DOC5}) — why these went wrong, "
    "and what to do about it",
]) + "\n")

A(f"""

> **What this document is.** Cards only — the question, every option, your answer, the correct
> answer and the author's explanation. No argument, no crosswalk and no revision plan; those live
> in [the analysis document]({DOC5}), whose [revision plan]({DOC5}#course-revision) is the thing
> to read next. Each card is reproduced exactly as it appears there, and the question anchors
> match, so `#t4q21` means the same thing in both files.
""")

A("@@TOC@@")

A("---\n")
A("## At a Glance {#at-a-glance}\n")
A("| Test | Deck | Score | Misses |")
A("|---|---|---|---|")
for pre, name, score, ident, degen, qs in TESTS:
    links = " · ".join(f"[{qnum(c)}](#{c})" for c, _ in qs)
    A(f"| **{name.split(' — ')[0]}** | {name.split(' — ')[1]} | {score} | {links} |")
A(f"| *Test 4* | *near miss* | — | [{qnum(NEAR[0])}](#{NEAR[0]}) |")
A("")
A("""**Twenty-seven misses in 300 questions.** Nine sit in D3 (Claude Code Configuration &
Workflows), the weakest domain; one sits in D2 (Tool Design & MCP Integration), the strongest.
Tests 1–3 carry thirteen of the twenty-seven but measure nothing — see the note under each of
those three sections.
""")

for pre, name, score, ident, degen, qs in TESTS:
    A("---\n")
    A(f"## {name} {{#{pre}}}\n")
    A(f"**{score}** · {ident} · **{len(qs)} missed**\n")
    if degen:
        A(DEGENERATE)
    for cid, desc in qs:
        A(f"### {qnum(cid)} — {desc} {{#{cid}}}\n")
        A(card(cid) + "\n")

# ---- the near miss ---------------------------------------------------------
A("---\n")
A("""## The Near Miss {#near-miss}

One card here is **green**. Test 4's Q44 was answered correctly and scored 1.0, and it is in this
document because you nominated it:

> "Q44 is a 'near miss' in test 4. Upon closer inspection I was lucky to get that correct, given
> how little I understood of the 'single turn extraction tool, tool_use' trick."

It earns its place on the evidence as well as the self-report. **Q44 is the one question in either
Kane deck that contains all three ideas that went wrong elsewhere** — the extraction pattern
([T4 Q21](#t4q21)), the `tool_result` round trip ([T4 Q27](#t4q27)), and the client/server
execution boundary ([T4 Q21](#t4q21), [T4 Q27](#t4q27), [T4 Q47](#t4q47)). Its own explanation
states both rules outright: *the `tool_use` input is the deliverable… no `tool_result` goes back*,
and *the API never executes user-defined tools on your behalf on any path, batched or
synchronous.* Treat it as a miss for teaching purposes.
""")
A(f"### {qnum(NEAR[0])} — {NEAR[1]} {{#{NEAR[0]}}}\n")
A(card(NEAR[0]) + "\n")

# ---- the revision plan, lifted whole from the analysis document's source ----
# Sliced rather than retyped so the two documents cannot drift apart. Its own
# '###'/'####' levels drop one rank to sit under this document's new H2.
PLAN = (REPO / "Notes" / "ccarf_sources" / "t5_course_section.md").read_text(encoding="utf-8")
plan = PLAN[PLAN.index("### Ten subsections carry all fourteen {#fourteen-subsections}"):]
plan = plan.replace("### The revised revision plan {#course-revision}\n", "", 1)
plan = re.sub(r"^#### ", "### ", plan, flags=re.M)
# Drop the superseding note (whole paragraph): in this document there is no
# Document 4 plan above it for the new one to supersede.
plan, n_cut = re.subn(r"This supersedes \[Document 4's plan\][^\n]*(?:\n[^\n]+)*\n\n",
                      "", plan)
assert n_cut == 1, f"superseding note not found to cut (matched {n_cut})"

A("---\n")
A(f"""## Revision Plan {{#revision-plan}}

Lifted unchanged from [the analysis document]({DOC5}#course-revision), where the reasoning behind
each item is set out.

**It covers the fourteen misses of Tests 4 and 5 only** — not the thirteen above them. On the
first course's three decks a deviation from **B** was wrong by construction, so those misses
cannot be read as errors of knowledge and there is nothing in them to revise *against*. Study
those cards for their explanations; plan your time against these fourteen.
""")
A(plan.strip() + "\n")

# Lecture link targets used by the plan. L02dep / L05par / L12trig arrive with the
# slice; the rest are defined in Document 4 and have to come along.
A("""
[L02loop]: Udemy_CCARF_Training_02_What_You_Are_Running_And_How_An_Agent_FORMATTED_TRANSCRIPT.html#the-four-steps-of-the-loop
[L03schema]: Udemy_CCARF_Training_03_Designing_Tools_And_Designing_Their_Failures_FORMATTED_TRANSCRIPT.html#a-schema-that-does-not-invite-invention
[L07load]: Udemy_CCARF_Training_07_Configuring_Claude_Code_Memory_Rules_And_Skills_FORMATTED_TRANSCRIPT.html#when-a-rule-actually-loads
[L08ask]: Udemy_CCARF_Training_08_Working_With_Claude_Code_In_Session_And_In_FORMATTED_TRANSCRIPT.html#make-claude-ask-before-it-builds
[L08out]: Udemy_CCARF_Training_08_Working_With_Claude_Code_In_Session_And_In_FORMATTED_TRANSCRIPT.html#output-a-script-can-parse
[L09crit]: Udemy_CCARF_Training_09_Prompting_For_Precision_FORMATTED_TRANSCRIPT.html#criteria-the-model-can-apply
[L10schema]: Udemy_CCARF_Training_10_Configuring_The_Claude_API_Structured_Output_And_Batches_FORMATTED_TRANSCRIPT.html#extraction-through-a-schema-and-what-guarantees-it
""")

# ---- the procedure: Document 4's reading rules, audited against Test 5 ------
A("---\n")
A((REPO / "Notes" / "ccarf_sources" / "t5_procedure.md").read_text(encoding="utf-8").strip()
  + "\n")

# ---- the two reference artefacts the procedure keeps pointing at -----------
A("---\n")
A((REPO / "Notes" / "ccarf_sources" / "t5_boundary.md").read_text(encoding="utf-8").strip()
  + "\n")

md = "\n".join(P)

# ------------------------------------- redirect the plan's cross-references
# The plan links freely into the analysis document. Question anchors resolve here
# too and stay local; everything else has to point back at the source.
local = set(re.findall(r"\{#([^}]+)\}", md)) | {"table-of-contents"}
md = re.sub(r"\]\(#([a-z0-9][^)]*)\)",
            lambda m: f"]({DOC5}#{m.group(1)})" if m.group(1) not in local else m.group(0),
            md)

# --------------------------------------------------------------- generate TOC
toc = ["## Table of Contents {#table-of-contents}\n"]
for lvl, head, hid in re.findall(r"^(#{2,3}) (.+?) \{#([^}]+)\}\s*$", md, flags=re.M):
    if hid == "table-of-contents":
        continue
    toc.append(("- " if len(lvl) == 2 else "    - ") + f"[{head}](#{hid})")
md = md.replace("@@TOC@@", "\n".join(toc) + "\n")

# --------------------------------------------------- guards (house style)
bad = [m.group(0) for m in re.finditer(
    r"You chose this|chosen answer|answer chosen|option chosen|author scores", md)]
assert not bad, f"forbidden vocabulary survives: {bad}"

ids = re.findall(r"\{#([^}]+)\}", md) + re.findall(r'<div class="qcard[^"]*" id="([^"]+)"', md)
dupes = {i for i in ids if ids.count(i) > 1}
assert not dupes, f"duplicate anchors: {sorted(dupes)}"

targets = set(ids) | {"table-of-contents"}
dangling = sorted({m for m in re.findall(r"\]\(#([a-z0-9][^)]*)\)", md) if m not in targets})
assert not dangling, f"dangling internal links: {dangling}"

n = md.count('<div class="qcard')
assert n == 28, f"expected 28 cards, got {n}"

md_path = OUT / f"{STEM}.md"
md_path.write_text(md, encoding="utf-8")
print(f"[md]   {md_path}  ({len(md.splitlines())} lines, {len(md)//1024} KB, {n} cards)")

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
