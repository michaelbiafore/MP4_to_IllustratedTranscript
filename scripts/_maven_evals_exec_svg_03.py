"""Inline SVG figures for revision _03 of
Output/Maven_Evals_Course_STELLA_LIU/00_Executive_Summary_AI_Evals_And_Analytics_03.md

Revision 01 answered COMMENTS_FirstPass.md (three figures), revision 02 answered
COMMENTS_SecondPass.md (judge_anatomy). Revision 03 answers Comments_ThirdPass.md and
**adds** one: control_loop, which redraws the whole framework as a control structure so it
can be set beside STPA. The other six are reproduced unaltered.

Writes seven self-contained SVGs into scratch/maven_evals_exec_03/ :

    venn_three_layers.svg   evals / product / business metrics, and the translation gap
    venn_judge.svg          human evaluation / LLM-as-a-judge / annotation
    venn_testing.svg        traditional software testing / AI evals, and what was borrowed
    is_isnot.svg            twelve lexicon terms as is-a / is-not-a rows
    stage_gates.svg         the six stages, and what each one cannot prove
    judge_anatomy.svg       evaluator + rubric + test set + gate, and what fails without each
    control_loop.svg        the framework as a control loop, with Ashby's four conditions

Palette matches Refs/formatted_transcript_style.html (emerald #059669) and
Refs/ccarp_strategy_boxes.html (indigo, amber, red, cyan, violet, teal).

Run:  PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_maven_evals_exec_svg.py
"""

import os

OUT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "scratch", "maven_evals_exec_03")
os.makedirs(OUT, exist_ok=True)

FONT = "-apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
ACCENT = "#059669"
INK = "#0f172a"
DIM = "#52606d"
SOFT = "#f5f7fa"
BORDER = "#e2e8f0"
AMBER = "#d97706"
AMBER_BG = "#fffbeb"
RED = "#dc2626"
RED_BG = "#fef2f2"
INDIGO = "#4338ca"
INDIGO_BG = "#eef2ff"
CYAN = "#0891b2"
CYAN_BG = "#ecfeff"
VIOLET = "#7c3aed"
VIOLET_BG = "#faf5ff"
TEAL = "#0f766e"
TEAL_BG = "#f0fdfa"
EM_BG = "#ecfdf5"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def rich(s):
    """Escape, rendering the markers ~1~ and ~2~ as true typographic subscripts.

    Revision 01 writes *benchmark* with a sense subscript everywhere, figures
    included, so figure text needs a subscript that no font has to supply as a
    glyph. `baseline-shift="sub"` does not accumulate across tspans, so the run
    that follows it needs no reset.
    """
    out, i = "", 0
    while i < len(s):
        if s[i] == "~" and i + 2 < len(s) and s[i + 1] in "12" and s[i + 2] == "~":
            out += ('<tspan baseline-shift="sub" font-size="0.70em">'
                    + s[i + 1] + '</tspan>')
            i += 3
        else:
            out += esc(s[i])
            i += 1
    return out


def vis(s):
    """The string as it will LOOK: a ~1~ marker occupies one character, not three.

    wrap() measures a line in characters, so it has to measure the rendered width.
    """
    return s.replace("~1~", "1").replace("~2~", "2")


def head(w, h, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="100%" role="img" aria-label="{esc(title)}" '
        f'style="max-width:{w}px;display:block;margin:1.6rem auto 0.6rem;">\n'
        f'<title>{esc(title)}</title>\n'
        f'<style>\n'
        f'.f{{font-family:{FONT};}}\n'
        f'.t{{font-weight:700;fill:{INK};}}\n'
        f'.s{{fill:{DIM};}}\n'
        f'.w{{fill:#ffffff;font-weight:700;}}\n'
        f'</style>\n'
        f'<rect x="0" y="0" width="{w}" height="{h}" fill="#ffffff"/>\n'
    )


def txt(x, y, s, size=13, cls="t", anchor="middle", weight=None, fill=None,
        italic=False):
    st = f"font-size:{size}px"
    if weight:
        st += f";font-weight:{weight}"
    if fill:
        st += f";fill:{fill}"
    if italic:
        st += ";font-style:italic"
    return (f'<text class="f {cls}" x="{x}" y="{y}" text-anchor="{anchor}" '
            f'style="{st}">{rich(s)}</text>\n')


def box(x, y, w, h, fill, stroke, rx=8, sw=1.2):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>\n')


def wrap(s, n):
    """Greedy word wrap to lines of at most n *rendered* characters."""
    out, cur = [], ""
    for word in s.split():
        if cur and len(vis(cur)) + 1 + len(vis(word)) > n:
            out.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        out.append(cur)
    return out


def block(x, y, s, n, size=10.6, lead=14, cls="t", anchor="start",
          weight=500, fill=None, italic=False):
    """Wrapped paragraph; returns (svg, y_after)."""
    out = ""
    for i, line in enumerate(wrap(s, n)):
        out += txt(x, y + i * lead, line, size, cls=cls, anchor=anchor,
                   weight=weight, fill=fill, italic=italic)
    return out, y + len(wrap(s, n)) * lead


def title_pair(w, title, sub):
    s = txt(w / 2, 34, title, 19, weight=700)
    s += txt(w / 2, 57, sub, 12.5, cls="s", italic=True)
    return s


# ------------------------------------------------------- 1. three layers Venn
def _three_circles(c1, c2, c3):
    """A(330,280) B(550,280) C(440,430), r=185 — geometry shared by both Venns."""
    f1, s1 = c1
    f2, s2 = c2
    f3, s3 = c3
    return (
        f'<circle cx="330" cy="280" r="185" fill="{f1}" fill-opacity="0.72" '
        f'stroke="{s1}" stroke-width="2"/>\n'
        f'<circle cx="550" cy="280" r="185" fill="{f2}" fill-opacity="0.66" '
        f'stroke="{s2}" stroke-width="2"/>\n'
        f'<circle cx="440" cy="430" r="185" fill="{f3}" fill-opacity="0.60" '
        f'stroke="{s3}" stroke-width="2"/>\n')


def venn_three_layers():
    W, H = 880, 668
    s = head(W, H, "Evals, product and business metrics as a Venn diagram, "
                   "with the translation gap named")
    s += title_pair(
        W, "Three layers of metric, and the gap between the first and the third",
        "Teams master the evals circle, reach product once live, and never enter "
        "business — the only circle leadership reads")

    s += _three_circles((EM_BG, ACCENT), (INDIGO_BG, INDIGO), (AMBER_BG, AMBER))

    s += txt(252, 182, "LAYER 1 · EVALS", 13.5, weight=800, fill=ACCENT)
    s += txt(252, 202, "What the system does", 12, cls="s")
    s += txt(252, 222, "faithfulness, precision@k,", 10.5, cls="s", italic=True)
    s += txt(252, 238, "tone alignment", 10.5, cls="s", italic=True)

    s += txt(628, 182, "LAYER 2 · PRODUCT", 13.5, weight=800, fill=INDIGO)
    s += txt(628, 202, "What users do with it", 12, cls="s")
    s += txt(628, 222, "resolution rate, escalation", 10.5, cls="s", italic=True)
    s += txt(628, 238, "rate, engagement depth", 10.5, cls="s", italic=True)

    s += txt(440, 498, "LAYER 3 · BUSINESS", 13.5, weight=800, fill=AMBER)
    s += txt(440, 518, "What it saves or earns", 12, cls="s")
    s += txt(440, 538, "hours saved for teaching assistants,", 10.5,
             cls="s", italic=True)
    s += txt(440, 554, "student retention, course completion", 10.5,
             cls="s", italic=True)

    s += txt(440, 164, "CARRIED ACROSS", 10, weight=800, fill=INK)
    s += txt(440, 182, "an eval metric", 11, weight=700)
    s += txt(440, 198, "kept running live", 11, weight=700)
    s += txt(440, 215, "(early warning)", 10, cls="s", italic=True)

    s += txt(322, 364, "THE TRANSLATION", 10.5, weight=800, fill=RED)
    s += txt(322, 380, "GAP", 10.5, weight=800, fill=RED)
    s += txt(322, 400, "most teams put", 10.5, weight=700)
    s += txt(322, 416, "nothing here", 10.5, weight=700)

    s += txt(556, 364, "conversation depth", 10.5, weight=700)
    s += txt(556, 380, "→ retention", 10.5, weight=700)
    s += txt(556, 400, "a leading indicator", 10, cls="s", italic=True)
    s += txt(556, 416, "predicting a lagging one", 10, cls="s", italic=True)

    s += txt(440, 310, "THE RELEASE NARRATIVE", 10.5, weight=800, fill=ACCENT)
    s += txt(440, 330, "all three layers,", 11, weight=700)
    s += txt(440, 346, "one dashboard,", 11, weight=700)
    s += txt(440, 362, "every ship", 11, weight=700)

    s += txt(W / 2, 640,
             "Stella Liu calls the left-to-bottom gap the translation gap: "
             "evals describe behaviour, the business counts money.",
             11, cls="s", italic=True)
    return W, H, s


# ------------------------------------------------------------ 2. judge Venn
def venn_judge():
    W, H = 880, 712
    s = head(W, H, "Human evaluation, LLM-as-a-judge and annotation as a Venn "
                   "diagram, with each pair's shared element named")
    s += title_pair(
        W, "Three activities teams confuse, and exactly what each pair shares",
        "Left to right is the order of work: a human scores first, a judge "
        "scales that scoring second — and annotation is not in the sequence")

    s += _three_circles((EM_BG, ACCENT), (VIOLET_BG, VIOLET), (CYAN_BG, CYAN))

    s += txt(252, 158, "FIRST", 9.5, weight=800, fill=DIM)
    s += txt(252, 182, "HUMAN EVALUATION", 13, weight=800, fill=ACCENT)
    s += txt(252, 202, "A reviewer applies", 12, cls="s")
    s += txt(252, 219, "the rubric", 12, cls="s")
    s += txt(252, 239, "pointwise · pairwise · listwise", 10.5, cls="s",
             italic=True)

    s += txt(628, 158, "THEN, AT SCALE", 9.5, weight=800, fill=DIM)
    s += txt(628, 182, "LLM-AS-A-JUDGE", 13, weight=800, fill=VIOLET)
    s += txt(628, 202, "A model applies", 12, cls="s")
    s += txt(628, 219, "the same rubric", 12, cls="s")
    s += txt(628, 239, "cheap · fast · low temperature", 10.5, cls="s",
             italic=True)

    s += txt(440, 476, "NOT A STEP IN THAT SEQUENCE", 9.5, weight=800,
             fill=DIM)
    s += txt(440, 498, "ANNOTATION", 13, weight=800, fill=CYAN)
    s += txt(440, 518, "A person labels data to train a model on it",
             12, cls="s")
    s += txt(440, 538, "feeds DPO and RLHF reward models,", 10.5, cls="s",
             italic=True)
    s += txt(440, 554, "never a release decision", 10.5, cls="s", italic=True)

    s += txt(440, 170, "THE SKELETON", 10, weight=800, fill=INK)
    s += txt(440, 190, "a rubric and", 11, weight=700)
    s += txt(440, 206, "a test set", 11, weight=700)

    s += txt(322, 368, "the same data,", 10.5, weight=700)
    s += txt(322, 384, "opposite purpose", 10.5, weight=700)
    s += txt(322, 404, "pairwise choices", 10, cls="s", italic=True)
    s += txt(322, 420, "also feed DPO", 10, cls="s", italic=True)

    s += txt(556, 368, "a model, not a human,", 10.5, weight=700)
    s += txt(556, 384, "made the labels", 10.5, weight=700)
    s += txt(556, 404, "→ a silver set until", 10, cls="s", italic=True)
    s += txt(556, 420, "a reviewer approves it", 10, cls="s", italic=True)

    s += txt(440, 312, "WHOEVER WRITES", 10.5, weight=800, fill=ACCENT)
    s += txt(440, 328, "THE RUBRIC", 10.5, weight=800, fill=ACCENT)
    s += txt(440, 348, "defines success", 11, weight=700)
    s += txt(440, 364, "for the system", 11, weight=700)

    s += txt(W / 2, 640,
             "A judge needs no new method — it needs the rubric and the test set "
             "that human evaluation already demanded.",
             11, weight=700)
    s += txt(W / 2, 664,
             "Evaluation measures a system; annotation builds training data — and "
             "the two can consume byte-identical files.",
             10.5, cls="s", italic=True)
    s += txt(W / 2, 686,
             "Golden and silver grade a test set's review status. They are not "
             "other names for these activities: a judge scores, a silver set is data.",
             10.5, cls="s", italic=True)
    return W, H, s


# -------------------------------------------------------- 3. testing Venn
def venn_testing():
    W, H = 880, 620
    s = head(W, H, "Traditional software testing and AI evals as a two-circle "
                   "Venn diagram, with the borrowed methods in the overlap")
    s += title_pair(
        W, "What AI evals borrowed, and the boundary Stella Liu draws",
        "Use software testing for logic bugs; use AI evals for model behaviour")

    s += ('<circle cx="345" cy="310" r="210" fill="#eef2ff" fill-opacity="0.66" '
          'stroke="#4338ca" stroke-width="2"/>\n')
    s += ('<circle cx="535" cy="310" r="210" fill="#ecfdf5" fill-opacity="0.70" '
          'stroke="#059669" stroke-width="2"/>\n')

    s += txt(252, 196, "SOFTWARE TESTING", 13, weight=800, fill=INDIGO)
    for i, line in enumerate([
            "same input → same output",
            "bugs in code logic",
            "unit and integration tests",
            "a deterministic assertion",
            "it passes or it fails"]):
        s += txt(240, 232 + i * 22, line, 11, cls="s")

    s += txt(636, 196, "AI EVALS", 13, weight=800, fill=ACCENT)
    for i, line in enumerate([
            "same input → varying output",
            "model behaviour, not code",
            "quality over a distribution",
            "no single correct answer",
            "scored, never asserted"]):
        s += txt(636, 232 + i * 22, line, 11, cls="s")

    s += txt(440, 222, "BORROWED WHOLE", 10.5, weight=800, fill=INK)
    for i, line in enumerate([
            "scenario-based testing",
            "the operational profile",
            "regression inside CI/CD",
            "pass/fail gates",
            "test-set version control"]):
        s += txt(440, 254 + i * 22, line, 10.5, weight=700)

    s += txt(440, 566,
             "A failure that reproduces on every run is a code bug ⇒ "
             "send it to software testing, not to an evaluator.",
             12, weight=700)
    s += txt(440, 588,
             "The two circles share method; they do not share subject matter.",
             11.5, cls="s", italic=True)
    return W, H, s


# ------------------------------------------------------ 4. is-a / is-not-a
def is_isnot():
    """Thirteen boundaries.

    Revision 01 changes six of the twelve rows of revision 00 and adds one:

      * benchmark splits into its two senses, each carrying its subscript, because
        the course writes one word for both and the confusion between them is one
        of the errors it warns about;
      * the error-taxonomy row introduces MECE where the acronym is first needed;
      * the sniff-test row says that *sniff test* and *qualitative evaluation*
        name one activity;
      * the LLM-as-a-judge row denies the synonymy with *silver test set*;
      * the tracing row gives the OpenTelemetry correspondence and marks it as
        this document's, not the course's;
      * the experiment row says which baseline, and where it was set;
      * the analytics row stops calling analytics a "test".

    Row heights are now computed per row: the longest cell runs to four lines and
    a fixed 60px row clipped it.
    """
    rows = [
        ("AI eval",
         "a systematic test and measurement that produces evidence "
         "for a go / iterate / no-go decision",
         "a number reported after the product has already shipped"),
        ("Benchmark~1~",
         "the test set a product is actually run against — the sense "
         "inside the course's own definition of AI evals",
         "a public ranking dataset; the course writes one word for both "
         "senses, so this document subscripts them"),
        ("Benchmark~2~ score",
         "a measurement of a frontier model on a public dataset published "
         "for ranking models",
         "a measurement of your product, which wraps that model in "
         "prompts, retrieval and other agents"),
        ("Error taxonomy",
         "a mutually exclusive, collectively exhaustive (MECE) dictionary "
         "of the ways your product fails",
         "a bug list or a backlog; it names why a failure happened, "
         "not when"),
        ("Sniff test",
         "the qualitative-evaluation stage under its other name: a "
         "human-in-the-loop screening pass, two days or less, that names "
         "the failure modes",
         "a comprehensive test; scope creep is its stated failure mode"),
        ("Test set",
         "a fixed, curated sample whose distribution matches the "
         "operational profile — benchmark~1~ above",
         "a pile of generated rows that happens to be large"),
        ("Golden test set",
         "the subset a subject-matter expert read and approved",
         "the LLM-extracted draft — that is a silver test set"),
        ("LLM-as-a-judge",
         "rubric-based scoring with the human reviewer swapped out "
         "for a model",
         "a silver test set: that is generated test data, and a judge is a "
         "scorer. Nor a way to avoid writing the rubric, nor a substitute "
         "for human validation"),
        ("Tracing",
         "a developer's step-by-step view of one request: latency, tokens, "
         "cost, intermediate calls ∼ an OpenTelemetry trace, though the "
         "course never uses that word",
         "a quality or safety measurement — nobody reads a thousand "
         "traces to reach a verdict"),
        ("Experiment / pilot",
         "a controlled release to beta users, measured against the baseline "
         "named at scoping: the status quo the product replaces",
         "production; beta users behave differently from real ones"),
        ("Analytics",
         "continuous measurement of what real users do with a shipped "
         "product, and of what it saves or earns",
         "a test of anything, and not the pre-release measurement of "
         "whether you built the product right — that is evaluation"),
        ("Simulated user",
         "a persona and a set of instructions that you wrote, running "
         "as a system prompt",
         "a real user; simulated ones are cooperative and real ones "
         "are not"),
        ("Guardrail",
         "a concrete test scenario with a pass/fail outcome and a trace "
         "you can read",
         "a paragraph in a policy document"),
    ]
    W = 880
    top = 112
    LEAD = 14.5
    COLS = ((224, 42), (554, 43))        # x, characters per line

    # Height each row needs, from whichever of its two cells wraps furthest.
    heights = []
    for _term, is_, isnot in rows:
        n = max(len(wrap(is_, COLS[0][1])), len(wrap(isnot, COLS[1][1])))
        heights.append(max(60, n * LEAD + 28))

    H = int(round(top + sum(heights) + 56))
    s = head(W, H, "Thirteen terms from the course lexicon, each with what it is "
                   "and what it is not, including both senses of benchmark")
    s += title_pair(
        W, "The lexicon, as thirteen boundaries",
        "Each row states what the term denotes, then the thing readers most "
        "often substitute for it")

    s += box(10, 80, 196, 28, SOFT, BORDER, rx=6)
    s += txt(108, 99, "TERM", 11, weight=800, fill=DIM)
    s += box(212, 80, 324, 28, EM_BG, ACCENT, rx=6)
    s += txt(374, 99, "IS", 11, weight=800, fill=ACCENT)
    s += box(542, 80, 328, 28, RED_BG, RED, rx=6)
    s += txt(706, 99, "IS NOT", 11, weight=800, fill=RED)

    y = top
    for i, (term, is_, isnot) in enumerate(rows):
        rh = heights[i]
        bh = rh - 6                       # the 6px is the gap to the next row
        shade = "#ffffff" if i % 2 else SOFT
        s += box(10, y, 196, bh, shade, BORDER, rx=6)
        s += ('<rect x="10" y="%s" width="5" height="%s" rx="2.5" fill="%s"/>\n'
              % (y, bh, ACCENT))
        s += txt(26, y + bh / 2 + 5, term, 12, anchor="start", weight=700)
        s += box(212, y, 324, bh, "#f7fdfa", BORDER, rx=6)
        s += box(542, y, 328, bh, "#fffafa", BORDER, rx=6)
        for (col_x, chars), text in zip(COLS, (is_, isnot)):
            lines = wrap(text, chars)
            first = y + bh / 2 - 2 - (len(lines) - 1) * (LEAD / 2)
            for j, line in enumerate(lines):
                s += txt(col_x, first + j * LEAD, line, 10.4, anchor="start",
                         weight=500)
        y += rh

    s += txt(W / 2, H - 22,
             "Every row restates a distinction the course draws explicitly, "
             "except the one marked ∼, which is this document's.",
             11, cls="s", italic=True)
    return W, H, s


# ---------------------------------------------------------- 5. stage gates
def stage_gates():
    rows = [
        ("1 · Scoping", ACCENT, EM_BG,
         "the team wrote down what the product must do, what it must not do, "
         "the baseline it will be compared against, and who may halt the rollout",
         "that any of it can be built, or that the constraints are complete"),
        ("2 · Qualitative", ACCENT, EM_BG,
         "these failure modes exist, and a subject-matter expert can name why "
         "each one happened",
         "how often any of them happens — fifty cases measure nothing"),
        ("3 · Quantitative", INDIGO, INDIGO_BG,
         "the system clears a stated threshold on the test set you built",
         "that your test set resembles production traffic"),
        ("4 · Experiment", INDIGO, INDIGO_BG,
         "beta users behaved a certain way against the baseline named "
         "at scoping",
         "that real users will behave that way after launch"),
        ("5 · Monitoring", AMBER, AMBER_BG,
         "a turn-level metric crossed a threshold within minutes; a session- "
         "or user-level one only once enough units have closed",
         "why it moved — that needs the traces, and in production there "
         "are no labels"),
        ("6 · Analytics", AMBER, AMBER_BG,
         "what users actually do, and what the product saves or earns",
         "anything about a cohort your pre-processing excluded before the "
         "data reached you"),
    ]
    W = 880
    RH = 86
    top = 116
    H = top + len(rows) * RH + 54
    s = head(W, H, "The six stages of the framework, and what each one proves "
                   "and cannot prove")
    s += title_pair(
        W, "Six stages, and the claim each one cannot support",
        "Every stage answers a different question; the right-hand column is what "
        "the next stage exists to cover")

    s += box(10, 84, 206, 26, SOFT, BORDER, rx=6)
    s += txt(113, 102, "STAGE", 10.5, weight=800, fill=DIM)
    s += box(222, 84, 320, 26, EM_BG, ACCENT, rx=6)
    s += txt(382, 102, "WHAT CLEARING IT PROVES", 10.5, weight=800, fill=ACCENT)
    s += box(548, 84, 322, 26, RED_BG, RED, rx=6)
    s += txt(709, 102, "WHAT IT STILL DOES NOT PROVE", 10.5, weight=800, fill=RED)

    for i, (name, col, bg, proves, not_) in enumerate(rows):
        y = top + i * RH
        s += box(10, y, 206, RH - 8, bg, BORDER, rx=6)
        s += ('<rect x="10" y="%d" width="5" height="%d" rx="2.5" fill="%s"/>\n'
              % (y, RH - 8, col))
        s += txt(28, y + (RH - 8) / 2 + 5, name, 12.5, anchor="start",
                 weight=700, fill=col)
        s += box(222, y, 320, RH - 8, "#f7fdfa", BORDER, rx=6)
        s += box(548, y, 322, RH - 8, "#fffafa", BORDER, rx=6)
        for col_x, text, chars in ((234, proves, 41), (560, not_, 42)):
            lines = wrap(text, chars)
            start = y + (RH - 8) / 2 - 2 - (len(lines) - 1) * 7.25
            for j, line in enumerate(lines):
                s += txt(col_x, start + j * 14.5, line, 10.4, anchor="start",
                         weight=500)
    s += txt(W / 2, H - 20,
             "Deploy sits between stage 4 and stage 5; the course calls stages "
             "1–4 offline evals and stages 5–6 online.",
             11, cls="s", italic=True)
    return W, H, s


# -------------------------------------------------------- 6. judge anatomy
def judge_anatomy():
    cols = [
        ("EVALUATOR", ACCENT, EM_BG,
         "The model that applies the rubric.",
         "Cheap, fast, strong at following instructions, and configured for "
         "low randomness.",
         "A reasoning-heavy model scores slowly, costs more and behaves less "
         "predictably."),
        ("RUBRIC", INDIGO, INDIGO_BG,
         "The scoring prompt: criteria, step-by-step instructions, a scale with "
         "concrete descriptions, an output format, and a required reason.",
         "One quality dimension only — faithfulness, or tone, or "
         "helpfulness — never several at once. A non-expert must be able "
         "to apply it consistently.",
         "Vague criteria widen the spread of scores, so the test set you need "
         "gets bigger."),
        ("TEST SET", VIOLET, VIOLET_BG,
         "The cases the metric runs on.",
         "Human-reviewed (golden, not silver). Distributed like the "
         "operational profile for the headline score — plus guardrail and "
         "edge cases, scored separately.",
         "An unrepresentative set can score 0.95 and predict nothing about "
         "production."),
        ("PASS/FAIL GATE", AMBER, AMBER_BG,
         "The threshold the score is compared against.",
         "Stated in the product requirements document (PRD) as a service "
         "level objective (SLO).",
         "Without it you hold a number, not a decision."),
    ]
    W, H = 880, 572
    s = head(W, H, "The four components of an LLM-as-a-judge metric and what "
                   "fails when each one is weak")
    s += title_pair(
        W, "A judge metric has four parts, and each one fails differently",
        "metric = evaluator + rubric + test set + pass/fail gate")

    cw, gap, x0, top = 201, 16, 14, 84
    for i, (name, col, bg, what, must, fails) in enumerate(cols):
        x = x0 + i * (cw + gap)
        s += box(x, top, cw, 32, col, col, rx=7)
        s += txt(x + cw / 2, top + 22, name, 12, cls="w")
        s += box(x, top + 38, cw, 352, bg, BORDER, rx=7)
        y = top + 64
        s += txt(x + 12, y, "WHAT IT IS", 9, anchor="start", weight=800, fill=col)
        chunk, y = block(x + 12, y + 18, what, 28, size=10.4, lead=14.5)
        s += chunk
        y += 14
        s += txt(x + 12, y, "WHAT IT MUST SATISFY", 9, anchor="start",
                 weight=800, fill=col)
        chunk, y = block(x + 12, y + 18, must, 28, size=10.4, lead=14.5)
        s += chunk
        y += 14
        s += txt(x + 12, y, "WHAT FAILS WITHOUT IT", 9, anchor="start",
                 weight=800, fill=RED)
        chunk, y = block(x + 12, y + 18, fails, 28, size=10.4, lead=14.5,
                         fill=RED)
        s += chunk
    s += txt(W / 2, 508,
             "Evaluation-driven development needs only the first three — "
             "it reads direction, not a threshold.",
             11.5, weight=700)
    s += txt(W / 2, 530,
             "A release decision needs all four.", 11.5, weight=700)
    s += txt(W / 2, 556,
             "Stella Liu's own counter-example packs several dimensions into one "
             "rubric and hands it to a slow reasoning model: both columns fail at "
             "once.",
             10.5, cls="s", italic=True)
    return W, H, s



# ------------------------------------------------- 7. the framework as a loop
def control_loop():
    """Stella Liu's framework drawn as a hierarchical control structure.

    Every label inside the loop is a component the course names; the loop itself and
    the four numbered conditions are STPA's. Drawn so [section 12](#frameworks) can
    point at parts of it, and so the two weak arrows are visible rather than argued.
    """
    W, H = 880, 700
    s = head(W, H, "Stella Liu's evaluation framework drawn as a control loop, with "
                   "Ashby's four conditions numbered and her components filled in")
    s += title_pair(
        W, "The same framework, drawn as a control loop",
        "Every label inside is a component the course names; the loop and the four "
        "numbered conditions come from STPA")

    # ---- (1) the goal, entering from the left
    s += box(14, 104, 196, 150, EM_BG, ACCENT, rx=8)
    s += txt(28, 126, "1 · GOAL", 10.5, anchor="start", weight=800, fill=ACCENT)
    chunk, _ = block(28, 146, "What the product must do, what it must not do, who may "
                              "halt it, and the threshold that decides.", 25,
                     size=10.2, lead=13.5)
    s += chunk
    s += txt(28, 224, "set at SCOPING", 9.5, anchor="start", weight=800, fill=DIM)
    s += txt(28, 240, "stage 1 of 6", 9.5, anchor="start", weight=800, fill=DIM)
    s += ('<path d="M 210 179 L 262 179" stroke="%s" stroke-width="2.4" fill="none" '
          'marker-end="url(#ah)"/>\n' % ACCENT)

    # ---- the controller
    s += box(266, 92, 418, 174, "#ffffff", INK, rx=9, sw=2)
    s += txt(475, 114, "CONTROLLER · THE EVALUATION TEAM AND ITS VETO HOLDERS",
             10, weight=800, fill=INK)
    s += box(280, 126, 390, 52, SOFT, BORDER, rx=6)
    s += txt(292, 144, "CONTROL ALGORITHM", 9, anchor="start", weight=800, fill=DIM)
    s += txt(292, 162, "the release procedure: go / iterate / no-go",
             10.4, anchor="start", weight=500)
    s += box(280, 186, 390, 68, INDIGO_BG, BORDER, rx=6)
    s += txt(292, 204, "3 · PROCESS MODEL", 9, anchor="start", weight=800, fill=INDIGO)
    s += txt(292, 222, "the error taxonomy · the test set ·", 10.4,
             anchor="start", weight=500)
    s += txt(292, 236, "the operational profile", 10.4, anchor="start", weight=500)

    # ---- (2) the control path, down the left of the loop
    s += ('<path d="M 330 266 L 330 452" stroke="%s" stroke-width="2.4" fill="none" '
          'marker-end="url(#ahA)"/>\n' % AMBER)
    s += txt(344, 300, "2 · ACTION", 10.5, anchor="start", weight=800, fill=AMBER)
    s += txt(344, 318, "the actuators", 9.5, anchor="start", italic=True, cls="s")
    for i, line in enumerate(["ship · iterate · no-go",
                              "roll back",
                              "escalate to a human",
                              "change prompt, retriever,",
                              "model or topology"]):
        s += txt(344, 340 + i * 15, line, 10.2, anchor="start", weight=500)

    # ---- (4) the feedback path, up the right of the loop
    s += ('<path d="M 620 452 L 620 266" stroke="%s" stroke-width="2.4" fill="none" '
          'marker-end="url(#ahV)"/>\n' % VIOLET)
    s += txt(634, 300, "4 · OBSERVABILITY", 10.5, anchor="start", weight=800, fill=VIOLET)
    s += txt(634, 318, "the sensors", 9.5, anchor="start", italic=True, cls="s")
    for i, line in enumerate(["evals · product · business",
                              "metrics, at three layers",
                              "traces and spans",
                              "thumbs-down, regenerations",
                              "the judge, sampled"]):
        s += txt(634, 340 + i * 15, line, 10.2, anchor="start", weight=500)

    # ---- the controlled process
    s += box(266, 456, 418, 76, AMBER_BG, AMBER, rx=9, sw=2)
    s += txt(475, 482, "CONTROLLED PROCESS", 10, weight=800, fill=AMBER)
    s += txt(475, 504, "the AI product, serving real users", 12.5, weight=700)
    s += txt(475, 522, "no ground truth, no labels, no clear event boundaries",
             10, cls="s", italic=True)

    # ---- disturbances
    s += box(700, 456, 166, 76, RED_BG, RED, rx=8)
    s += txt(783, 478, "DISTURBANCES", 9.5, weight=800, fill=RED)
    for i, line in enumerate(["user behaviour shifts",
                              "models drift",
                              "new intents arrive"]):
        s += txt(783, 496 + i * 14, line, 9.8, weight=500)
    s += ('<path d="M 698 494 L 690 494" stroke="%s" stroke-width="2" fill="none" '
          'marker-end="url(#ah3)"/>\n' % RED)

    # ---- the verdict strip
    s += box(14, 556, 852, 92, SOFT, BORDER, rx=8)
    s += txt(440, 578, "WHERE THE COURSE IS STRONG, AND WHERE IT IS THIN",
             10, weight=800, fill=DIM)
    for i, (cond, verdict, colour) in enumerate([
            ("1 · GOAL", "strong — a whole stage, with named veto holders", ACCENT),
            ("3 · PROCESS MODEL", "strong — the taxonomy is built from data, not assumed",
             INDIGO),
            ("4 · OBSERVABILITY", "strong — three layers, granularity, leading vs lagging",
             VIOLET),
            ("2 · ACTION", "thin — four control actions, all at release boundaries", RED)]):
        y = 598 + i * 15
        s += txt(150, y, cond, 9.8, anchor="end", weight=800, fill=colour)
        s += txt(162, y, verdict, 9.8, anchor="start", weight=500)

    s += txt(W / 2, 672,
             "Three of the four conditions are richly specified. The fourth is the "
             "one that makes a controller a controller: an evaluation that cannot "
             "act on what it sees is a sensor.",
             11, cls="s", italic=True)

    # arrowheads, defined once
    defs = ('<defs>'
            '<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
            'markerHeight="7" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" '
            'fill="%s"/></marker>'
            '<marker id="ahA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
            'markerHeight="7" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" '
            'fill="%s"/></marker>'
            '<marker id="ahV" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
            'markerHeight="7" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" '
            'fill="%s"/></marker>'
            '<marker id="ah3" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
            'markerHeight="7" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" '
            'fill="%s"/></marker>'
            '</defs>\n' % (ACCENT, AMBER, VIOLET, RED))
    return W, H, s.replace('<rect x="0" y="0"', defs + '<rect x="0" y="0"', 1)


FIGS = {
    "venn_three_layers": venn_three_layers,
    "venn_judge": venn_judge,
    "venn_testing": venn_testing,
    "is_isnot": is_isnot,
    "stage_gates": stage_gates,
    "judge_anatomy": judge_anatomy,
    "control_loop": control_loop,
}

if __name__ == "__main__":
    for name, fn in FIGS.items():
        w, h, body = fn()
        path = os.path.join(OUT, name + ".svg")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body + "</svg>\n")
        print(f"{path}  {w}x{h}")
