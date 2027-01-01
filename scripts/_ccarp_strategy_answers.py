"""Build the keyed revisions of the CCAR-P study plan from revision 01.

Two revisions, one body of answer prose, so the two can never drift apart:

  rev 02  each answer key sits in an `::: {.box .key}` directly beneath the quiz
          it answers. Convenient, and dangerous — an answer you have just read
          feels exactly like an answer you knew.
  rev 03  the body carries only a link under each quiz; every key is collected in
          an appendix at the end. Built for two windows: the plan in one, the
          appendix in the other, so a key is never seen by accident.

Revision 01 is never modified, so the quiz-only version keeps its own file and its
own build chain (see Notes/InterimSummary_CCAR-P.md, "The phase-5 chain").

Answer prose lives in scratch/_ccarp_answers_p1.md and _ccarp_answers_p3.md, split
into blocks by a line of the form `@@ <key>`; KEYS below maps each key to the
`{.lbl}` line of the quiz it answers, that quiz's section id, and the title its
appendix entry takes. Fails loudly on a missing or duplicated label, so it can be
re-run after an edit to either file.

Run:  PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_ccarp_strategy_answers.py [02|03|04|05|06|07|08|all] [--src base.md]
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMATTED = os.path.join(ROOT, "Output", "Formatted")
STEM = "CCAR-P_Strategy_3PassesOver7Domains_%s.md"
SRC = os.path.join(FORMATTED, STEM % "01")
ANSWERS = [os.path.join(ROOT, "scratch", "_ccarp_answers_p1.md"),
           os.path.join(ROOT, "scratch", "_ccarp_answers_p3.md")]

DOMAINS = {
    1: "Solution Design and Architecture",
    2: "Claude Models, Prompting and Context Engineering",
    3: "Integration",
    4: "Evaluation, Testing and Optimization",
    5: "Governance, Safety and Risk Management",
    6: "Stakeholder Communication and Lifecycle Management",
    7: "Developer Productivity and Operational Enablement",
}

# key -> (label line of the quiz, the quiz's section id, appendix title, appendix box label)
KEYS = {}
for _d, _name in DOMAINS.items():
    KEYS["p1d%d" % _d] = ("[PASS-1 EXIT TEST — DOMAIN %d]{.lbl}" % _d, "p1-d%d" % _d,
                          "Pass 1 · Domain %d — %s" % (_d, _name), "ANSWER KEY")
    KEYS["p3d%d" % _d] = ("[PASS-3 EXIT TEST — DOMAIN %d]{.lbl}" % _d, "p3-d%d" % _d,
                          "Pass 3 · Domain %d — %s" % (_d, _name), "ANSWER KEY")
KEYS["p2d7drill"] = ("[PASS-2 DRILL — DOMAIN 7]{.lbl}", "p2-d7",
                     "Pass 2 · Domain 7 — the drill in a scratch repository",
                     "WHAT YOU SHOULD OBSERVE")

# The order the appendix prints, in three groups.
GROUPS = [
    ("keys-pass-1", "Keys · Pass 1 — the seven exit tests",
     "*The vocabulary gate. If a key tells you something you could not have said, the re-read it "
     "asks for is a pass-1 re-read, not an exam-technique problem.*",
     ["p1d%d" % d for d in range(1, 8)]),
    ("keys-pass-2", "Keys · Pass 2 — the one drill with a fixed answer",
     "*The pass-2 drills for Domains 1 to 6 are exercises against **your own delivered system** — "
     "its pillar, its stages, its controls, its missing reversal condition — and nobody can key "
     "those but you. Their text is the marking scheme: every blank you cannot fill from a "
     "measurement is the gap, and that is the finding the drill exists to produce. The Domain 7 "
     "drill is the exception, because it runs in a scratch repository and resolves the same way "
     "for everybody.*",
     ["p2d7drill"]),
    ("keys-pass-3", "Keys · Pass 3 — the seven exit tests",
     "*The discrimination gate, and the one [§6](#gate) scores: **every pair separated in one "
     "sentence without using the other half**. Each key below is written to that rule, so you can "
     "mark yourself against it literally.*",
     ["p3d%d" % d for d in range(1, 8)]),
]

HEADER_ANCHOR = "**Written:** 11 December 2026.\\\n"

REVISION_LINE = {
    "02": (
        "**Revision:** **02** — identical to revision 01 in every section, plus a worked "
        "**answer key** printed beneath each of the fourteen exit tests and the one pass-2 drill "
        "whose outcomes do not depend on your own system. For the version that keeps the keys out "
        "of sight until you ask for them, use revision 03.\\\n"
    ),
    "03": (
        "**Revision:** **03** — identical to revision 01 in every section, plus a link under each "
        "quiz and an [appendix of answer keys](#answer-keys) at the end: fourteen exit tests and "
        "the one pass-2 drill whose outcomes do not depend on your own system. Built to be read in "
        "**two windows**. Revision 02 holds the same keys printed inline, if you prefer that.\\\n"
    ),
    "05": (
        "**Revision:** **05** — revision 03's shape, which is the shape to read: a link under "
        "each quiz and an [appendix of answer keys](#answer-keys) at the end, built for **two "
        "windows** so a key is never in front of you by accident. This revision rewrites the "
        "**prose** of revision 04 throughout: wherever a sentence hid its actor behind a passive "
        "verb, it now names who does what to what. It also makes the **connectives** rigorous: "
        "**→** now marks only a consequence or one step of an ordered sequence, **⇒** marks a "
        "conditional rule, and [the convention is stated](#notation) in §1. The study content "
        "itself does not move. "
        "Revisions 01 to 04 stay exactly as this project built them.\\\n"
    ),
    "08": (
        "**Revision:** **08** — revision 05's shape, which is the shape to read: a link under "
        "each quiz and an [appendix of answer keys](#answer-keys) at the end, built for **two "
        "windows**. It is revision 07 in every section, with one change carried through the "
        "whole document: **the prose no longer lets an instrument stand in for the person who "
        "acts.** A number does not ship a release, a scorecard does not decide, a metric does not "
        "speak, a paper does not ask and a contract does not say. Each of those now names the "
        "actual subject — usually **you** — because this is a test, and on a test the reader needs "
        "precision rather than figures of speech. Two substantive repairs came out of the same "
        "pass: *go / no-go* is restored to the evaluation course's own three-way **go / iterate / "
        "no-go** and [reconciled](#evals-vocab) with the rule that no point estimate carries a "
        "release decision, and a *dependency ceiling* is now **what the weakest service can "
        "actually deliver** rather than what it *allows*, which is a capability, not a permission. "
        "Revisions 01 to 07 stay exactly as this project built them.\
"
    ),
    "07": (
        "**Revision:** **07** — revision 05's shape, which is the shape to read: a link under "
        "each quiz and an [appendix of answer keys](#answer-keys) at the end, built for **two "
        "windows**. This revision folds in a **thirteenth source and the first whole course on "
        "evaluation** in this corpus — *AI Evals Certification* (Stella Liu and Amy Chen, Maven), "
        "transcribed in `Output/Maven_Evals_Course_STELLA_LIU/`. It is the only source here that "
        "teaches Domain 4 as a **procedure** rather than as a set of conclusions, so it lands in "
        "four places: [the second vocabulary](#evals-vocab) it uses for the same ideas (pass 1), "
        "[the procedure itself](#d4-procedure) — how many test cases, how many metrics, how to "
        "build and tune a judge, what to monitor after release (pass 2), nine new look-alike pairs "
        "and a second deeper-cut box (pass 3), and new boxes for **Domain 5** (a policy is not a "
        "control until a scenario tests it) and **Domain 6** (the translation gap), with glossary "
        "rows and master-pairs rows for everything added. "
        "Revisions 01 to 06 stay exactly as this project built them.\
"
    ),
    "06": (
        "**Revision:** **06** — revision 05's shape, which is the shape to read: a link under "
        "each quiz and an [appendix of answer keys](#answer-keys) at the end, built for **two "
        "windows**. What moves here is **Pass 1 · Domain 4**, rewritten for precision after a "
        "reader's line-by-line review. The section now closes with a [Key Terms](#kt-d4) table "
        "that defines every term it leans on and gives each one a worked instance from "
        "ShopAssist. *Single number* becomes **point estimate** wherever the claim is that a "
        "measurement needs its spread; *accuracy per task* becomes **accuracy stratified by "
        "task**; a *code grader* becomes a **code-based grader** and a *model grader* an "
        "**LLM-based grader** throughout the document, because *model grader* can be read as "
        "*a grader of models*. And the four pieces the 7 December update added — "
        "[the four judge habits](#judge-habits), [the three retrieval shapes](#retrieval-shapes), "
        "**change rate** and [contextual retrieval](#contextual-retrieval) — each get a full "
        "definition with examples in place of a clause. "
        "Revisions 01 to 05 stay exactly as this project built them.\\\n"
    ),
    "04": (
        "**Revision:** **04** — revision 03's shape, which is the shape to read: a link under "
        "each quiz and an [appendix of answer keys](#answer-keys) at the end, built for **two "
        "windows** so a key is never in front of you by accident. The content moves on from "
        "revision 03 in the glossary — **Priority Tier** and `service_tier` are now defined, "
        "and Domain 2's vocabulary table names the tier beside Message Batches and Fast mode. "
        "Revisions 01 to 03 are left exactly as they were built on 17 December 2026.\\\n"
    ),
}

HOW_TO_02 = """
::: {.box .key .loud}
[HOW TO USE THE ANSWER KEYS IN THIS REVISION]{.lbl}
**Answer aloud first, then read.** The keys are placed directly beneath their tests because that is
where they are convenient, which is also what makes them dangerous: an answer you have just read
feels exactly like an answer you knew, and the exit tests only work as gates while you are still
able to fail them. Cover the key, answer the whole test out loud, and only then uncover it. *If you
would rather not have to trust yourself with that, **revision 03** of this document moves every key
into an appendix and leaves a link in its place.*

**What a key contains.** The answer, the reason it is the answer, and — where the exam has a
near-miss ready — the option that sounds right and what beats it. A key is longer than your answer
needs to be: at roughly **100 seconds an item** you will never say this much on the day. Judge
yourself on whether you named **the deciding detail**, not on whether you matched the wording.

**What has no key, and why.** The **pass-2 drills for Domains 1 to 6** are exercises against *your
own delivered system* — its pillar, its stages, its controls, its missing reversal condition — and
nobody can key those but you. Their text is the marking scheme: **every blank you cannot fill from a
measurement is the gap**, and that is the finding the drill exists to produce. The **Domain 7 drill**
is the exception, because it runs in a scratch repository and resolves the same way for everybody, so
its expected observations *are* keyed. The **readiness gate** in [§6](#gate) is deliberately
unkeyed as well: tests 2 and 4 there send you back to the pass-3 keys, and tests 1, 3, 5 and 6 are
scored on evidence, not on recall.
:::
"""

HOW_TO_03 = """
::: {.box .key .loud}
[THE ANSWER KEYS, AND HOW THIS REVISION EXPECTS TO BE READ]{.lbl}
**Open this file twice.** The plan in one window, the [appendix of answer keys](#answer-keys) in
the other. Each quiz carries a link to its key and nothing else, so **a key is never in front of you
by accident** — which is the whole point: an answer you have just read feels exactly like an answer
you knew, and these tests only work as gates while you are still able to fail them. Answer the whole
test **aloud**, then follow the link.

**What a key contains.** The answer, the reason it is the answer, and — where the exam has a
near-miss ready — the option that sounds right and what beats it. A key is longer than your answer
needs to be: at roughly **100 seconds an item** you will never say this much on the day. Judge
yourself on whether you named **the deciding detail**, not on whether you matched the wording.

**What has no key, and why.** The **pass-2 drills for Domains 1 to 6** are exercises against *your
own delivered system*, and nobody can key those but you — their text is the marking scheme, and
every blank you cannot fill from a measurement is the gap. The **Domain 7 drill** is keyed, because
it runs in a scratch repository and resolves the same way for everybody. The **readiness gate** in
[§6](#gate) is unkeyed by design: its test 2 sends you to the pass-3 keys, and its other tests are
scored on evidence, not on recall.
:::
"""

APPENDIX_HEAD = """
## Appendix — The Answer Keys {#answer-keys}

*Every key in the document, collected. Keep this open in a second window beside the plan: each quiz
links to its key here, and each key links back to the section the quiz closes. Nothing in this
appendix is new material — a key that tells you something you have not met before means the pass it
belongs to is not finished.*

::: {.box .key .loud}
[BEFORE YOU READ ANY OF THESE]{.lbl}
**Answer the whole test aloud, first, from memory.** A half-answered test marked against a full key
produces the most expensive feeling in exam preparation — recognition mistaken for recall. The
pass-3 keys in particular are written to the gate's own rule (**separate each pair in one sentence
without using the other half**), so mark yourself literally: if your sentence needed the other half,
it did not count.

**And mark forward, not back.** A miss belongs in [§8, the master pairs table](#master-pairs), as a
new row in your own words — *a miss becomes a row, not a re-read.*
:::
"""


def load_blocks():
    blocks = {}
    for path in ANSWERS:
        if not os.path.exists(path):
            sys.exit("missing answer file: " + path)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        for chunk in re.split(r"^@@ +", text, flags=re.M)[1:]:
            name, _, body = chunk.partition("\n")
            name = name.strip()
            if name in blocks:
                sys.exit("duplicate answer block: " + name)
            body = body.strip("\n")
            if not body.startswith("::: {.box .key}"):
                sys.exit("block %s does not open with a .key box" % name)
            if not body.endswith(":::"):
                sys.exit("block %s does not close its box" % name)
            blocks[name] = body
    missing = set(KEYS) - set(blocks)
    if missing:
        sys.exit("no answer block for: %s" % ", ".join(sorted(missing)))
    extra = set(blocks) - set(KEYS)
    if extra:
        sys.exit("answer block with no target label: %s" % ", ".join(sorted(extra)))
    return blocks


def find_box(lines, label):
    """Return (label index, closing ::: index) for the fenced div carrying `label`."""
    hits = [i for i, l in enumerate(lines) if l == label]
    if len(hits) != 1:
        sys.exit("label found %d times (expected 1): %s" % (len(hits), label))
    i = hits[0]
    for j in range(i + 1, len(lines)):
        if lines[j] == ":::":
            return i, j
    sys.exit("no closing ::: after label: " + label)


def insert_after_box(lines, label, payload):
    _, close = find_box(lines, label)
    return lines[:close + 1] + ["", payload] + lines[close + 1:]


def insert_inside_box(lines, label, payload):
    _, close = find_box(lines, label)
    return lines[:close] + ["", payload] + lines[close:]


def short_label(block, text):
    """Swap a key box's own long label for a short one (the appendix heading names it)."""
    lines = block.split("\n")
    if not re.match(r"^\[[A-Z].*\]\{\.lbl\}", lines[1]):
        sys.exit("second line of a key block is not a label: " + lines[1][:60])
    lines[1] = "[%s]{.lbl}" % text
    return "\n".join(lines)


def patch_header(doc, rev):
    if doc.count(HEADER_ANCHOR) != 1:
        sys.exit("header anchor not found exactly once")
    return doc.replace(HEADER_ANCHOR, HEADER_ANCHOR + REVISION_LINE[rev], 1)


def patch_intro(doc, note):
    anchor = "\n\n---\n\n## Table of Contents"
    if doc.count(anchor) != 1:
        sys.exit("table-of-contents anchor not found exactly once")
    return doc.replace(anchor, "\n" + note + "\n---\n\n## Table of Contents", 1)


def patch_toc(doc):
    anchor = "- [Glossary](#glossary)\n"
    if doc.count(anchor) != 1:
        sys.exit("TOC glossary line not found exactly once")
    extra = anchor + "- [Appendix — The Answer Keys](#answer-keys)\n"
    for gid, title, _blurb, _members in GROUPS:
        extra += "  - [%s](#%s)\n" % (title, gid)
    return doc.replace(anchor, extra, 1)


def build_02(doc, blocks):
    lines = doc.split("\n")
    for key in sorted(KEYS):
        lines = insert_after_box(lines, KEYS[key][0], blocks[key])
    doc = "\n".join(lines)
    doc = patch_header(doc, "02")
    return patch_intro(doc, HOW_TO_02)


def build_03(doc, blocks, rev="03"):
    lines = doc.split("\n")
    for key, (label, _sec, title, _lbl) in KEYS.items():
        verb = ("When you have run all four steps" if key == "p2d7drill"
                else "When you have answered every question aloud")
        lines = insert_inside_box(
            lines, label,
            "*%s:* **[the answer key for this %s →](#key-%s)**" % (
                verb, "drill" if key == "p2d7drill" else "test", key))
    doc = "\n".join(lines)

    parts = [APPENDIX_HEAD.rstrip("\n")]
    for gid, title, blurb, members in GROUPS:
        parts.append("### %s {#%s}" % (title, gid))
        parts.append(blurb)
        for key in members:
            _label, sec, ktitle, klbl = KEYS[key]
            parts.append("#### %s {#key-%s}" % (ktitle, key))
            parts.append("[↑ Back to the %s](#%s)" % (
                "drill" if key == "p2d7drill" else "test", sec))
            parts.append(short_label(blocks[key], klbl))
    appendix = "\n\n".join(parts) + "\n"

    doc = doc.rstrip("\n") + "\n\n---\n\n" + appendix
    doc = patch_header(doc, rev)
    doc = patch_intro(doc, HOW_TO_03)
    return patch_toc(doc)


def write(doc, rev):
    # The two pandoc guards the assemble step applies.
    lines = doc.split("\n")
    bad = [i + 1 for i, l in enumerate(lines[:-1])
           if l.strip() == "---" and lines[i + 1].strip() != ""]
    if bad:
        sys.exit("`---` not followed by a blank line at lines: %s" % bad)

    out = os.path.join(FORMATTED, STEM % rev)
    with open(out, "w", encoding="utf-8") as f:
        f.write(doc)
    print("wrote", out)
    print("  bytes:", len(doc.encode("utf-8")),
          " boxes:", len(re.findall(r"^::: \{\.box", doc, re.M)),
          " closers:", len(re.findall(r"^:::$", doc, re.M)),
          " labels:", len(re.findall(r"\{\.lbl\}", doc)),
          " keys:", len(KEYS))


def main():
    argv = sys.argv[1:]
    base = SRC
    if "--src" in argv:
        i = argv.index("--src")
        base = os.path.abspath(argv[i + 1])
        del argv[i:i + 2]
    which = argv[0] if argv else "all"
    if which not in ("02", "03", "04", "05", "06", "07", "08", "all"):
        sys.exit("usage: _ccarp_strategy_answers.py [02|03|04|05|06|07|08|all] [--src base.md]")
    if which in ("04", "05", "06", "07", "08") and base == SRC:
        sys.exit("revision %s needs its own assembled base: pass --src" % which)

    with open(base, encoding="utf-8") as f:
        src = f.read()
    blocks = load_blocks()

    if which in ("02", "all"):
        write(build_02(src, blocks), "02")
    if which in ("03", "all"):
        write(build_03(src, blocks), "03")
    if which in ("04", "05", "06", "07", "08"):
        write(build_03(src, blocks, which), which)


if __name__ == "__main__":
    main()
