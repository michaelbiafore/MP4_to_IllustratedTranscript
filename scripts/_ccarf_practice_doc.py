#!/usr/bin/env python3
"""Assemble Practice_Tests_1+2+3+4_01 from Document 3 plus the Test 4 analysis.

Splices: hand-written Test 4 analysis, Test 4's generated question cards (re-namespaced
t4*), Document 3's carried-forward conceptual sections, its thirteen cards and its full
Test 3 review, then builds portable HTML with both pandoc -H headers per
Notes/FormattedTranscript_Style.md + the quiz-report CSS.
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(r"A:\Packages\_WashRoom\MP4_to_IllustratedTranscript")
OUT = REPO / "Output" / "Formatted"
SCR = REPO / "Notes" / "ccarf_sources"

DOC3 = (OUT / "Practice_Tests_1+2+3_01.md").read_text(encoding="utf-8")
T4 = (OUT / "Practice_Test_4_Kane_CCARF_ATTEMPT_REVIEW.md").read_text(encoding="utf-8")
STEM = "Practice_Tests_1+2+3+4_04"  # bump for a new version

DOMAINS = [
    ("D1", "Agentic Architecture & Orchestration", "27%"),
    ("D2", "Tool Design & MCP Integration", "20%"),
    ("D3", "Claude Code Configuration & Workflows", "20%"),
    ("D4", "Prompt Engineering & Structured Output", "18%"),
    ("D5", "Context Management & Reliability", "15%"),
]
NAME2D = {n: d for d, n, _ in DOMAINS}


def lines(text, a, b):
    """1-indexed inclusive line slice."""
    return "\n".join(text.split("\n")[a - 1:b])


# ---------------------------------------------------------------- Test 4 cards
def t4_cards():
    """Split the generated Test 4 review into {'q19': card, 'q19-review': card, ...}."""
    out = {}
    for m in re.finditer(r'<div class="qcard [^"]*" id="(q\d+(?:-review)?)">.*?\n</div>',
                         T4, flags=re.S):
        out[m.group(1)] = m.group(0)
    assert len(out) == 67, f"expected 67 Test 4 cards (7 misses + 60 review), got {len(out)}"
    return out


def fix_card(card):
    """Re-namespace ids to t4*, shorten the domain tag, apply house vocabulary."""
    card = re.sub(r'id="(q\d+(?:-review)?)"', r'id="t4\1"', card)
    card = card.replace('<span class="tag wrong">You chose this</span>',
                        '<span class="tag wrong">Your answer</span>')

    def dom(m):
        return f'<span class="qdom">{NAME2D.get(m.group(1), m.group(1))}</span>'
    card = re.sub(r'<span class="qdom">([^<]+)</span>', dom, card)
    return card


CARDS = t4_cards()
MISSES = [19, 21, 27, 29, 47, 48, 50]

# Test 4 questions grouped by domain, in canonical order, from the generated review.
BY_DOMAIN = {d: [] for d, _, _ in DOMAINS}
for m in re.finditer(r'### ([^\n{]+) \{#[^}]+\}\n(.*?)(?=\n### |\n## |\Z)',
                     T4.split("## Full Question Review")[1], flags=re.S):
    name, body = m.group(1).strip(), m.group(2)
    d = NAME2D[name]
    BY_DOMAIN[d] = [int(x) for x in re.findall(r'id="q(\d+)-review"', body)]
assert sum(len(v) for v in BY_DOMAIN.values()) == 60

# --------------------------------------------------------------- assemble body
P = []
A = P.append

A("# Practice Tests 1, 2, 3 & 4 — Who Runs This?\n")
# Two trailing spaces are markdown's hard line break — the house style's frontmatter idiom.
A("  \n".join([
    "**Courses:** *Anthropic Claude Architect Foundation Practice Exams 2026* (Tests 1–3, "
    "course 7139395) and **Frank Kane & Puria Izady, *Ultimate Anthropic Claude Certified "
    "Architect – Foundations*** (Test 4 = *Practice Exam 2*, course 7321529)",
    "**Attempts:** four, 240 questions, completed 2026-11-28 → **2026-12-04**",
    "**Combined score:** **220 / 240 (92%)** — passed all four",
    "**Source:** each attempt's own Udemy API records — questions, correct answers, "
    "your answers, and the authors' explanations",
]) + "\n")

A("""

> **What Document 4 adds.** Documents 1–3 carried a caveat that undercut everything in them: the
> first course keys answer **B** on 171 of 180 questions, so the score measured a position reflex
> rather than knowledge, and every flattering statistic was confounded. **Test 4 is from a
> different course by a different author, and its answer key is sound** — B 20, C 18, D 6, A 5,
> plus eleven multi-select questions. Blind B-picking scores 33% on it. The attempt scored **88%,
> with 11 of 11 on multi-select**. That makes this the first real measurement in four attempts, and
> it answers the open question: the knowledge is real. It also produces a new finding. Nine
> questions re-ask the structural error of Documents 1–3 and [eight are right](#nine-seams) — the
> seam repair took. The seven that remain are almost all one thing, and it is not a reasoning
> failure: **five of seven are the boundary between what the platform does for you and what you
> must do yourself.**
""")

A("@@TOC@@")

A("---\n")
A((SCR / "t4_analysis.md").read_text(encoding="utf-8").strip() + "\n")
for n in MISSES:
    A(fix_card(CARDS[f"q{n}"]) + "\n")
# The Q21 sequence diagram section slots in after the Q21 discussion it explains.
an2 = (SCR / "t4_analysis2.md").read_text(encoding="utf-8").strip()
q21 = (SCR / "q21_section.md").read_text(encoding="utf-8").strip().replace(
    "@@Q21SVG@@", (SCR / "q21_sequence.svg").read_text(encoding="utf-8").strip())
marker = "### Q47 — the same shape, one layer up {#q47}"
assert marker in an2, "Q47 heading moved; the diagram would land in the wrong place"
an2 = an2.replace(marker, q21 + "\n\n" + marker, 1)

# The recap crosswalk closes the per-miss analysis, so it sits after the judgement
# misses and before the twenty-miss synthesis.
recap = (SCR / "recap_section.md").read_text(encoding="utf-8").strip()
course = (SCR / "course_section.md").read_text(encoding="utf-8").strip()
tw = "## The Twenty Misses {#twenty}"
assert tw in an2, "Twenty Misses heading moved; the crosswalks would land in the wrong place"
an2 = an2.replace(tw, recap + "\n\n---\n\n" + course + "\n\n---\n\n" + tw, 1)
A(an2 + "\n")

# ---- Document 3's carried conceptual analysis (verbatim) --------------------
A("---\n")
A("""## Carried Forward from Document 3 {#archive}

The four sections below are reproduced unchanged from
[Document 3](Practice_Tests_1+2+3_01.html). They were written to explain Test 3's three
deviations, and [finding 6](#nine-seams) is the verdict on them: the error they diagnose has been
repaired, and Test 4 contains no question of this shape to re-test the framework itself. They are
kept because the vocabulary — precondition, postcondition, frame, seam — is what
[the design-time checklist](#design-time-checklist) is written in, and because
[Repairs, Not Preconditions](#repairs-not-preconditions) is still a live finding, narrowed by
[what Test 4 settles](#settles-1-3).
""")
A(lines(DOC3, 350, 686).strip() + "\n")

# ---- Procedure, caveats, takeaways -----------------------------------------
A("---\n")
A((SCR / "t4_analysis3.md").read_text(encoding="utf-8").strip() + "\n")

# ---- Full question review: Test 4 ------------------------------------------
A("---\n")
A("""## Full Question Review: Test 4 {#fqr-t4}

All sixty questions of Kane's *Practice Exam 2* in the deck's canonical order, grouped by exam
domain, with your answer, the correct answer and the author's explanation. The seven misses repeat
here in place so each domain reads as a whole. Remember that the "SCENARIO:" preamble is
[boilerplate rotated independently of the question](#t4-caveats) — the question starts at
"QUESTION:".
""")
for d, name, pct in DOMAINS:
    A(f"### {d} – {name} ({pct}) {{#t4-{d.lower()}}}\n")
    for n in BY_DOMAIN[d]:
        A(fix_card(CARDS[f"q{n}-review"]) + "\n")

# ---- Thirteen cards + Test 3 full review, carried --------------------------
A("---\n")
A("""## The Thirteen Cards of Tests 1–3 {#thirteen-cards}

Full cards for the thirteen misses of the first course, carried from
[Document 3](Practice_Tests_1+2+3_01.html#thirteen) so this document stands alone. Tests 1 and 2's
ten also have their full-deck context in
[Document 1](Practice_Tests_1+2_02.html#questions-missed); all sixty of Test 3's questions follow
in [its full review](#fqr-t3). Read these against
[the twenty misses](#twenty) and remember that on these three decks a deviation from **B** was
[wrong by construction](#degenerate).
""")
"""Doc 3 split these: the ten Tests 1-2 cards sit under its #thirteen heading, while
Test 3's three live in its #new-cards block. Pull all thirteen by id so the order
matches the twenty-misses table and nothing is dropped."""
THIRTEEN = ["t1q2", "t1q15", "t1q28", "t1q31", "t1q41",
            "t2q3", "t2q7", "t2q33", "t2q35", "t2q57",
            "t3q6", "t3q40", "t3q49"]
doc3_cards = {m.group(1): m.group(0) for m in re.finditer(
    r'<div class="qcard [^"]*" id="([a-z0-9-]+)">.*?\n</div>', DOC3, flags=re.S)}
for cid in THIRTEEN:
    A(doc3_cards[cid] + "\n")

A("---\n")
A(lines(DOC3, 873, 1310).strip().replace(
    "## Full Question Review: Test 3 {#fqr-t3}",
    "## Full Question Review: Test 3 {#fqr-t3}", 1) + "\n")

# ---- References + Glossary -------------------------------------------------
A("---\n")
A("""## References {#references}

### New in Document 4 {#refs-d4}

The boundary that [five of seven misses](#five-of-seven) sit on is documented, and these are the
pages that settle each row of [the division-of-labour table](#division-table). Nothing here is in
the local corpus.

**The client/server line — [Q21](#t4q21), [Q27](#t4q27)**

- [Tool use overview](https://docs.anthropic.com/en/docs/agents-and-tools/tool-use/overview) —
  the three fields of a tool definition, and the sentence that resolves [Q21](#t4q21): client
  tools are executed by *your* application, Anthropic-provided **server tools** are the only ones
  that run on Anthropic infrastructure.
- [How to implement tool use](https://docs.anthropic.com/en/docs/agents-and-tools/tool-use/implement-tool-use)
  and [Handle tool calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)
  — the `tool_use` → `tool_result` round trip, `tool_use_id` matching, and the two ordering rules
  worth memorising: the `tool_result` message must immediately follow the assistant message that
  requested the tool, and inside that user message all `tool_result` blocks must precede any text
  or the request is rejected with a 400. Parallel calls return **all** their results in a
  **single** user message.
- [The agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop) — the same cycle as the
  Agent SDK automates it, which is [Q45](#t4q45-review).
- **Structured outputs**, the modern alternative to tool-as-schema flagged under
  [Q21](#t4q21): `output_config: {format: {…}}` on `messages.create()`, or `client.messages.parse()`
  for automatic validation; `strict: true` on a tool definition (with
  `additionalProperties: false` and `required`) when a tool really is the right shape. The older
  `output_format` parameter is deprecated.

**Claude Code's own boundary — [Q19](#t4q19), [Q47](#t4q47), [Q48](#t4q48)**

- [Manage Claude's memory](https://code.claude.com/docs/en/memory) — the two-part loading strategy
  behind [Q19](#t4q19): cwd and ancestors at launch, subdirectories on access. Read it with
  [Context window](https://code.claude.com/docs/en/context-window) for why lazy loading is the
  design choice, and use `/memory` and `/context` to see what a session actually loaded.
- [CLI reference](https://docs.anthropic.com/en/docs/claude-code/cli-usage) and
  [headless mode](https://code.claude.com/docs/en/headless) — `-p`, `--output-format json` and
  `--json-schema`, and the two-layer contract of [Q47](#t4q47): structure is guaranteed and
  re-prompted, semantics are the caller's.
- [Agent Skills](https://code.claude.com/docs/en/skills) — dynamic context injection with a `!`
  prefix, which is the whole of [Q48](#t4q48); and
  [Code Review](https://code.claude.com/docs/en/code-review) for re-review behaviour.
- [Claude Code Best Practices](https://code.claude.com/docs/en/best-practices) and
  [Tools reference](https://code.claude.com/docs/en/tools-reference) — the interview workflow and
  `AskUserQuestion`, which is [Q50](#t4q50).

**On [Q29](#t4q29)** — [Be clear and direct](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/be-clear-and-direct)
and the [prompt engineering overview](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/overview):
precision comes from explicit, testable criteria, not from intensity of wording. The trust argument
itself is the exam's, and it is the part worth keeping.

""")
A(lines(DOC3, 1335, 1401).strip() + "\n")

A("---\n")
A("""## Glossary {#glossary}

Terms introduced by Document 4 come first. Everything carried over from the earlier documents —
*seam*, *stage*, *window*, *chokepoint*, *competition model*, *requisite variety*, *goal
condition*, *UCA*, *object*, *morphism*, *free monoid*, *Kleisli category*, *lens* — is defined in
[Document 1's glossary](Practice_Tests_1+2_02.html#glossary) and
[Document 2's glossary](Practice_Tests_1+2+AISTPA_02.html#glossary).

### Acronyms {#glossary-acronyms}

| Acronym | Stands for | In one line |
|---|---|---|
| **CCAR-F** | Claude Certified Architect – Foundations | The Anthropic certification all four practice decks target. |
| **CLI** | Command-Line Interface | Here, the `claude` command; `claude -p` is its non-interactive print mode. See [Q47](#t4q47). |
| **DbC** | Design by Contract | Meyer's discipline of attaching preconditions, postconditions and invariants to every component, agreed before implementation. See [Meyer](#meyer). |
| **JSON** | JavaScript Object Notation | The serialisation format of every structured output in this document. |
| **MCP** | Model Context Protocol | The protocol by which external tool servers expose tools to a Claude client. Exam domain D2. |
| **SDK** | Software Development Kit | Here the Anthropic SDK (the API client) or the Claude Agent SDK (Claude Code as a library) — two different products. |
| **URI / URL** | Uniform Resource Identifier / Locator | `"format": "uri"` is the JSON Schema annotation at the centre of [Q47](#t4q47). |

### Terms of art, new in Document 4 {#glossary-d4}

| Term | What it means here |
|---|---|
| **Boundary** | The dividing line between work the platform performs and work the caller must perform. Distinct from a **seam**, which lies between two units *you* built. [Five of seven Test 4 misses](#five-of-seven) are boundary errors; the thirteen earlier misses were seam errors. |
| **Client tool** | Any tool you define yourself in the `tools` parameter. The API emits a request to call it and **never executes it**; your application does, if the workflow calls for it. Contrast **server tool**. |
| **Dynamic context injection** | A line in a Claude Code skill prefixed with `!`, which runs as a shell command before Claude sees the prompt and has its output inserted inline. The mechanism [Q48](#t4q48) needed. |
| **Extraction pattern** | Declaring a tool purely as an output schema and reading the `tool_use.input` object as the deliverable, without executing anything or returning a `tool_result`. Valid only for a single turn. See [Q21](#t4q21). |
| **Interview pattern** | Inverting a session's direction so Claude asks the questions, surfacing design decisions the developer has not yet made. The technique for *undecided* requirements, as opposed to undocumented or unreliable ones. See [Q50](#t4q50). |
| **Lazy loading** | Including a memory file's content only when work touches the directory it governs. Claude Code's behaviour for a `CLAUDE.md` *below* the launch directory, and the one implicit load in an otherwise explicit system. See [Q19](#t4q19). |
| **Server tool** | An Anthropic-provided tool — `web_search`, `web_fetch`, code execution — that runs on Anthropic's infrastructure, with its result block arriving in the same response and no round trip. The real exception that [fired wrongly on Q27](#q27-vs-q45). |
| **Stateless** | The property that the model knows only what is in the current request's messages array. Why the conversation history is the only channel through which a tool's result can reach it. |
| **Structured output** | A response constrained to a schema via `output_config.format`, or validated by `client.messages.parse()`. The current answer to the job [Q21](#t4q21) does with a tool definition. |
| **`tool_result`** | The content block, carried in a new **user** message with a `tool_use_id` matching the original `tool_use` block's `id`, by which a caller returns a tool's output to the model. The subject of [Q27](#t4q27) and [Q45](#t4q45-review). |
| **Trust as a shared asset** | The exam's argument in [Q29](#t4q29): developers hold one credibility judgement for a whole tool, so a single low-precision output category degrades the categories that are accurate. |

### Terms of art, carried from Document 3 {#glossary-terms}
""")
A(lines(DOC3, 1419, 1435).strip() + "\n")

md = "\n".join(P)

# --------------------------------------------------------------- generate TOC
toc = ["## Table of Contents {#table-of-contents}\n"]
for lvl, head, hid in re.findall(r"^(#{2,3}) (.+?) \{#([^}]+)\}\s*$", md, flags=re.M):
    if hid == "table-of-contents":
        continue
    toc.append(("- " if len(lvl) == 2 else "    - ") + f"[{head}](#{hid})")
md = md.replace("@@TOC@@", "\n".join(toc) + "\n")

# --------------------------------------------------- house-vocabulary guard
md = re.sub(r"the one the author scores as\s+correct", "the correct answer", md)
bad = [m for m in re.finditer(
    r"You chose this|chosen answer|answer chosen|option chosen|author scores", md)]
assert not bad, f"forbidden vocabulary survives: {[m.group(0) for m in bad]}"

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
    "--metadata", "title=Practice Tests 1, 2, 3 & 4 — Who Runs This?",
    "-o", html_path.name,
], cwd=OUT, check=True)
subprocess.run([sys.executable, str(REPO / "scripts/heading_backlinks.py"), str(html_path)],
               check=True)
css.unlink()
print(f"[html] {html_path}  ({html_path.stat().st_size // 1024} KB)")
