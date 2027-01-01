#!/usr/bin/env python3
"""Deck for the Prompt Evaluation module of Anthropic's 'Building with the Claude API' course."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _mp4fw_deck_common import b64img, build_html, figure_slide, slide  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "Input" / "Anthropic_API_03_Prompt_Eval_20261021_192711_figs_filtered"
NFIGS = 48
USED = set()


def fig(n):
    USED.add(n)
    return b64img(sorted(FIGS.glob(f"*_screen_{n:03d}.jpg"))[0])


S = []

S.append(slide("""        <h1>Prompt Evaluation</h1>
        <div class="subtitle">Building a custom eval pipeline from scratch in a notebook</div>
        <div class="authors">Steven Greiter &middot; member of technical staff, Anthropic</div>
        <div class="source">Anthropic partner course &middot; &ldquo;Building with the Claude API&rdquo; &middot; ~42 min</div>""", "title"))

# --- Why evaluate -----------------------------------------------------
S.append(figure_slide(
    "Two topics, one goal",
    fig(1),
    "Prompt engineering improves a prompt. Prompt evaluation measures whether the improvement is real.",
    "The module title slide"))

S.append(figure_slide(
    "Three paths after you write a prompt",
    fig(2),
    "Ship it after one test. Patch a corner case. Or score it against a pipeline and iterate.",
    "The three options slide"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;Options one and two are kind of <strong>traps</strong> that all engineers
          fall into &mdash; myself included. We all start writing out prompts that are going to eventually
          be used in serious applications, and we don&rsquo;t really test them enough.&rdquo;</div>
          <div class="attrib">Steven Greiter, 1:14</div>
        </div>"""))

# --- The workflow -----------------------------------------------------
S.append(figure_slide(
    "The eval workflow, end to end",
    fig(3),
    "Draft a prompt &rarr; create an eval dataset &rarr; feed through Claude &rarr; feed through a grader &rarr; change the prompt and repeat.",
    "The five-stage prompt eval workflow"))

S.append(slide("""        <h2>Before stage one, two caveats</h2>
        <div class="grid2">
          <div class="card"><h3>No standard methodology</h3><p>There are many different ways to assemble a
          workflow. Nothing here is set in stone across the industry.</p></div>
          <div class="card"><h3>Plenty of tools exist</h3><p>Many open-source packages and paid options will
          implement this for you &mdash; but you don&rsquo;t need a heavyweight solution to start.</p></div>
        </div>
        <p><small>The point of building it by hand is to see that an eval pipeline is <strong>small</strong>.</small></p>"""))

S.append(figure_slide(
    "Stage 1 &mdash; draft a prompt",
    fig(4),
    "&ldquo;Please answer the user's question: {question}&rdquo;. Is that effective? Nobody knows yet.",
    "The initial prompt draft slide"))

S.append(figure_slide(
    "Stage 2 &mdash; create an eval dataset",
    fig(5),
    "A list of possible inputs. Three here; tens, hundreds or thousands in reality. Write them, or have Claude generate them.",
    "The eval dataset slide"))

S.append(figure_slide(
    "Stage 3 &mdash; feed through Claude",
    fig(6),
    "Each dataset record merged into the prompt, each merged prompt sent to Claude, each response kept.",
    "The feed-through-Claude slide"))

S.append(figure_slide(
    "Stage 4 &mdash; feed through a grader",
    fig(7),
    "Question and answer paired off and scored one at a time: 10, 4 and 9.",
    "The grader slide"))

S.append(figure_slide(
    "One number out the other end",
    fig(8),
    "Average the scores and you have an objective description of how the prompt performed.",
    "The averaged score slide"))

S.append(figure_slide(
    "Stage 5 &mdash; change the prompt and repeat",
    fig(9),
    "v2 appends &ldquo;Answer the question with ample detail&rdquo; and runs the whole pipeline again.",
    "The change-prompt-and-repeat slide"))

S.append(figure_slide(
    "Why any of this is worth the cost",
    fig(10),
    "v1 scored 7.66. v2 scored 8.7. Now the choice between them is evidence, not taste.",
    "The prompt scoring slide"))

# --- The worked example ----------------------------------------------
S.append(figure_slide(
    "The worked example",
    fig(11),
    "A prompt that answers AWS tasks with Python, JSON config, or a regex &mdash; and nothing else.",
    "The goal slide"))

S.append(figure_slide(
    "What the dataset looks like",
    fig(12),
    "An array of JSON objects, each with a &ldquo;task&rdquo; property. Haiku is a good fit for generating them.",
    "The sample dataset slide"))

S.append(figure_slide(
    "The starting notebook",
    fig(13),
    "The same three helpers from the previous module: add_user_message, add_assistant_message, chat.",
    "The notebook helper functions"))

S.append(figure_slide(
    "generate_dataset",
    fig(14),
    "A long generation prompt, a ```json assistant prefill, a ``` stop sequence, and json.loads on the result.",
    "The completed generate_dataset function"))

S.append(figure_slide(
    "Three test cases out",
    fig(15),
    "An ARN region extractor (Python), a Lambda configuration (JSON), and an S3 bucket-name validator (regex).",
    "The generated dataset printed"))

S.append(figure_slide(
    "Written to disk",
    fig(16),
    "json.dump into dataset.json, so the eval can load it back later.",
    "Saving the dataset to a file"))

# --- The pipeline code ------------------------------------------------
S.append(slide("""        <div class="center">
          <div class="bignum">3</div>
          <h2>functions are the whole pipeline</h2>
          <p><span class="tag">run_prompt</span> <span class="tag">run_test_case</span> <span class="tag">run_eval</span></p>
          <p><small>&ldquo;Believe it or not, this is a vast majority of what an eval pipeline is &mdash;
          with the obvious exception of grading.&rdquo;</small></p>
        </div>"""))

S.append(figure_slide(
    "Stubbed out first",
    fig(17),
    "Merge the prompt and the test case; run it and grade it; loop the dataset and collect the results.",
    "The three function stubs"))

S.append(figure_slide(
    "run_prompt",
    fig(18),
    "An f-string prompt, a user message, a chat call, the raw output returned &mdash; no formatting rules yet.",
    "run_prompt implemented"))

S.append(figure_slide(
    "run_test_case, with a placeholder",
    fig(19),
    "# TODO - Grading, score = 10. The heavy lifting is deferred, and everything else already works.",
    "run_test_case implemented"))

S.append(figure_slide(
    "run_eval",
    fig(20),
    "Loop the dataset, call run_test_case, append, return.",
    "run_eval implemented"))

S.append(figure_slide(
    "The first run",
    fig(21),
    "Load dataset.json, call run_eval. About 31 seconds with Haiku.",
    "Running the eval for the first time"))

S.append(figure_slide(
    "A lot more than we asked for",
    fig(22),
    "The prompt said nothing about format, so Claude wraps every answer in prose.",
    "The raw results printed"))

S.append(figure_slide(
    "...and a score that means nothing",
    fig(23),
    "Still the hard-coded 10. Which is exactly the gap graders have to fill.",
    "The hard-coded score in the results"))

# --- Graders ----------------------------------------------------------
S.append(figure_slide(
    "Three kinds of grader",
    fig(24),
    "Code: programmatic checks. Model: another API call. Human: maximally flexible, slow and tedious.",
    "The graders slide"))

S.append(slide("""        <h2>Whichever grader you use</h2>
        <div class="center">
          <div class="quote">Decide <strong>up front</strong> what your evaluation criteria are &mdash;
          exactly which aspects of the response you are going to focus on.</div>
        </div>
        <p><small>Usually a number from 1 to 10. Not a requirement, but a very common practice.</small></p>"""))

S.append(figure_slide(
    "The criteria for this prompt",
    fig(25),
    "Format, valid syntax, task following.",
    "The evaluation criteria slide"))

S.append(figure_slide(
    "Criteria mapped to graders",
    fig(26),
    "Format and syntax are code's job. Task following needs a model's flexibility.",
    "Criteria split between code and model graders"))

S.append(figure_slide(
    "The model grading prompt",
    fig(27),
    "A role, the task in &lt;task&gt; tags, the solution in &lt;solution&gt; tags, then an output format.",
    "The grade_by_model prompt"))

S.append(figure_slide(
    "Ask for more than a number",
    fig(28),
    "strengths, weaknesses, reasoning, score &mdash; as structured JSON.",
    "The output format section of the grading prompt"))

S.append(slide("""        <div class="center">
          <div class="bignum warn">6</div>
          <h2>what you get if you only ask for a score</h2>
          <p><small>&ldquo;The model kind of assumes, well, could be better, could be worse &mdash; we&rsquo;ll
          give it a six. By asking for reasoning, strengths and weaknesses, you really make it hone in and
          decide upon a more concrete score.&rdquo;</small></p>
        </div>"""))

S.append(figure_slide(
    "grade_by_model, finished",
    fig(29),
    "The same prefill-plus-stop-sequence trick, now used to extract the grader's JSON.",
    "The completed grade_by_model function"))

S.append(figure_slide(
    "Wired into run_test_case",
    fig(30),
    "model_grade[&quot;score&quot;] and model_grade[&quot;reasoning&quot;] replace the hard-coded 10.",
    "run_test_case calling the model grader"))

S.append(figure_slide(
    "Real scores, with reasons",
    fig(31),
    "7 for an inflexible S3 policy, 8 for the IAM username regex, 6 for an ARN pattern that over-captures.",
    "The graded results with reasoning"))

S.append(figure_slide(
    "The first honest number",
    fig(32),
    "Average score: 7.33.",
    "The averaged model-grader score"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;Yeah, it&rsquo;s being graded by a model that might be a little bit
          capricious sometimes&hellip; but at least we have a score that we can start to focus on
          and try to increase.&rdquo;</div>
          <div class="attrib">Steven Greiter, 28:44</div>
        </div>"""))

# --- Code grader ------------------------------------------------------
S.append(figure_slide(
    "Validating syntax by parsing it",
    fig(33),
    "json.loads, ast.parse, re.compile. Parses &rarr; 10. Raises &rarr; 0.",
    "The three validators slide"))

S.append(figure_slide(
    "Which validator, though?",
    fig(34),
    "The dataset has to say. Every test case needs a &ldquo;format&rdquo; key.",
    "dataset.json gaining a format key"))

S.append(figure_slide(
    "Four things to change",
    fig(35),
    "Add the validators, format the dataset, tighten the prompt, merge the scores.",
    "The four-item checklist slide"))

S.append(figure_slide(
    "1 &mdash; the validators",
    fig(36),
    "Each one tries to parse and returns 10, or catches the error and returns 0.",
    "The validator functions in the notebook"))

S.append(figure_slide(
    "...and the dispatcher",
    fig(37),
    "grade_syntax reads test_case[&quot;format&quot;] and routes to the right validator.",
    "The grade_syntax dispatcher"))

S.append(figure_slide(
    "2 &mdash; format in the dataset prompt",
    fig(38),
    "Edit the generator, not the file, so the trick still works at a thousand test cases.",
    "generate_dataset gaining a format key"))

S.append(figure_slide(
    "...regenerated",
    fig(39),
    "json for the S3 bucket policy, python for the EC2 tag validator, regex for the ARN pattern.",
    "The regenerated dataset with formats"))

S.append(figure_slide(
    "3 &mdash; tighten the draft prompt",
    fig(40),
    "&ldquo;Respond only with Python, JSON, or a plain Regex&rdquo; &mdash; plus a ```code prefill when the language varies.",
    "The tightened draft prompt"))

S.append(slide("""        <h2>The <code>```code</code> cheat</h2>
        <div class="center">
          <div class="quote">You normally prefill <strong>```json</strong> or <strong>```python</strong>.
          But here we don&rsquo;t know the language ahead of time &mdash; so prefill the generic
          <strong>```code</strong> and let Claude pick.</div>
        </div>"""))

S.append(figure_slide(
    "4 &mdash; merge the two scores",
    fig(41),
    "score = (model_score + syntax_score) / 2.",
    "The merged scoring code"))

S.append(figure_slide(
    "8.166",
    fig(42),
    "Is that good? Nobody knows. That is the point &mdash; it is a baseline to beat.",
    "The merged average score"))

# --- Exercise ---------------------------------------------------------
S.append(figure_slide(
    "Exercise &mdash; tell the grader what good looks like",
    fig(43),
    "Two steps: solution criteria in the dataset, solution criteria in the grading prompt.",
    "The exercise brief slide"))

S.append(figure_slide(
    "Step 1 &mdash; ask for solution criteria",
    fig(44),
    "One more key in the generator's example output.",
    "solution_criteria added to generate_dataset"))

S.append(figure_slide(
    "...which the dataset now carries",
    fig(45),
    "&ldquo;Matches valid S3 bucket naming conventions, prevents special characters, enforces length constraints.&rdquo;",
    "The dataset with solution criteria"))

S.append(figure_slide(
    "Step 2 &mdash; feed them to the grader",
    fig(46),
    "Wrapped in &lt;criteria&gt; tags &mdash; a preview of the XML technique in the next module.",
    "grade_by_model with criteria tags"))

S.append(figure_slide(
    "8.166 &rarr; 8.833",
    fig(47),
    "The same prompt, the same dataset. Only the grader got smarter.",
    "The improved average score"))

S.append(figure_slide(
    "And the reasoning got sharper",
    fig(48),
    "A 9.0 with specific praise and a specific reservation about S3 naming edge cases.",
    "The detailed results with richer reasoning"))

S.append(slide("""        <h2>What to take away</h2>
        <div class="grid2">
          <div class="card good"><h3>An eval is three functions</h3><p>Merge, run and grade, loop. Everything
          hard lives in the grader.</p></div>
          <div class="card good"><h3>Code grades what code can</h3><p>Parse it. If it parses, 10. If it
          raises, 0.</p></div>
          <div class="card"><h3>Make the model justify itself</h3><p>Strengths, weaknesses and reasoning
          &mdash; or you get a 6 every time.</p></div>
          <div class="card"><h3>Scores are only relative</h3><p>8.166 means nothing alone. It means
          everything next to 8.833.</p></div>
        </div>"""))

missing = sorted(set(range(1, NFIGS + 1)) - USED)
assert not missing, f"figures not used: {missing}"

build_html(
    "Prompt Evaluation - Building with the Claude API",
    S,
    "Steven Greiter &middot; Anthropic &middot; Building with the Claude API",
    ROOT / "Output" / "Slides" / f"Building_With_The_Claude_API_Prompt_Evaluation_{len(S)}_SLIDES.html",
)
