#!/usr/bin/env python3
"""Deck for the Prompt Engineering module of Anthropic's 'Building with the Claude API' course."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _mp4fw_deck_common import b64img, build_html, figure_slide, slide  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "Input" / "Anthropic_API_04_PromptEng_20261021_200303_figs_filtered"
NFIGS = 41
USED = set()


def fig(n):
    USED.add(n)
    return b64img(sorted(FIGS.glob(f"*_screen_{n:03d}.jpg"))[0])


S = []

S.append(slide("""        <h1>Prompt Engineering</h1>
        <div class="subtitle">Four techniques, measured one at a time against an eval score</div>
        <div class="authors">Steven Greiter &middot; member of technical staff, Anthropic</div>
        <div class="source">Anthropic partner course &middot; &ldquo;Building with the Claude API&rdquo; &middot; ~36 min</div>""", "title"))

S.append(figure_slide(
    "Where this module picks up",
    fig(1),
    "Evaluation measures a prompt. Engineering improves it: being clear, being specific, output formatting, XML tags, multishot.",
    "The evaluation-to-engineering handoff slide"))

S.append(figure_slide(
    "The loop the whole module runs",
    fig(2),
    "Set a goal, write a bad prompt, eval it, apply one technique, re-eval. Repeat.",
    "The module structure slide"))

# --- The goal ---------------------------------------------------------
S.append(figure_slide(
    "The goal",
    fig(3),
    "A one-day meal plan for an athlete, from their height, weight, goal and dietary restrictions.",
    "The goal slide"))

S.append(figure_slide(
    "What &ldquo;good&rdquo; looks like",
    fig(4),
    "Inputs in, and out comes a caloric total, a macronutrient breakdown, and timed meals with exact portions.",
    "The sample input to ideal output slide"))

S.append(figure_slide(
    "A reusable eval harness",
    fig(5),
    "PromptEvaluator wraps dataset generation and model grading, and takes a max_concurrent_tasks argument.",
    "The 001_prompting notebook"))

S.append(slide("""        <h2>Two dials, and a warning on each</h2>
        <div class="grid2">
          <div class="card warn"><h3>max_concurrent_tasks</h3><p>Speeds evals up dramatically &mdash; and
          hits rate limits fast. The instructor uses 50. <strong>Start at 3</strong>, drop to 1 on errors.</p></div>
          <div class="card warn"><h3>num_cases</h3><p>Real evals want hundreds. While you are iterating on
          a prompt, <strong>leave it at 2 or 3</strong> so every run is quick.</p></div>
        </div>"""))

S.append(figure_slide(
    "Generating the dataset",
    fig(6),
    "A task description, a spec of the four prompt inputs, an output file, and a case count.",
    "The generate_dataset call"))

S.append(figure_slide(
    "...which comes back like this",
    fig(7),
    "Prompt inputs, solution criteria, a task description and a scenario label, per record.",
    "The generated dataset.json"))

S.append(figure_slide(
    "The deliberately terrible v1",
    fig(8),
    "&ldquo;What should this person eat?&rdquo; plus four interpolated values.",
    "The naive first prompt"))

S.append(figure_slide(
    "extra_criteria",
    fig(9),
    "A string handed to the model grader: the output should include a caloric total, macros, and timed meals with portions.",
    "The eval call with extra_criteria"))

S.append(slide("""        <div class="center">
          <div class="bignum warn">2.32</div>
          <h2>the baseline</h2>
          <p><small>Deliberately low &mdash; the instructor is running a weak model behind the scenes so the
          improvements are exaggerated. Yours will start higher.</small></p>
        </div>"""))

S.append(figure_slide(
    "Fifty cases graded",
    fig(10),
    "Average score: 2.32.",
    "The first evaluation result"))

S.append(figure_slide(
    "Every run writes a report",
    fig(11),
    "output.html lands beside the notebook: a row per test case with inputs, output, score and the grader's reasoning.",
    "The prompt evaluation report"))

# --- Technique 1 ------------------------------------------------------
S.append(slide("""        <div class="center">
          <div class="kicker">Technique one</div>
          <h1>Be clear and direct</h1>
          <p><small>It is a rule about <strong>the first line</strong> of your prompt.</small></p>
        </div>"""))

S.append(figure_slide(
    "Clear, and direct",
    fig(12),
    "Simple language and an explicit task; an instruction rather than a question, led by an action verb.",
    "The be-clear-and-direct slide"))

S.append(figure_slide(
    "Applied",
    fig(13),
    "&ldquo;Generate a one-day meal plan for an athlete that meets their dietary restrictions.&rdquo;",
    "The improved opening line"))

S.append(slide("""        <div class="center">
          <div class="bignum">2.32 &rarr; 3.92</div>
          <h2>one rewritten line</h2>
        </div>"""))

S.append(figure_slide(
    "Measured",
    fig(14),
    "Average score: 3.92. Definitely an improvement &mdash; still not great.",
    "The score after being clear and direct"))

# --- Technique 2 ------------------------------------------------------
S.append(slide("""        <div class="center">
          <div class="kicker">Technique two</div>
          <h1>Be specific</h1>
          <p><small>List guidelines, or list steps.</small></p>
        </div>"""))

S.append(figure_slide(
    "Guidelines close the space down",
    fig(15),
    "Without them, Claude can go in an infinite number of directions &mdash; length, cast, structure.",
    "The be-specific slide"))

S.append(figure_slide(
    "Two kinds of guideline",
    fig(16),
    "Left: qualities the output should have. Right: steps the model should follow to get there.",
    "The guideline types slide"))

S.append(figure_slide(
    "Qualities, in the notebook",
    fig(17),
    "Six lines about calories, macros, timing, restrictions, gram portions and budget.",
    "The guidelines pasted into the prompt"))

S.append(slide("""        <div class="center">
          <div class="bignum good">3.92 &rarr; 7.86</div>
          <h2>the biggest single win in the module</h2>
          <p><small>&ldquo;Just by adding in a little bit of guidance, and telling Claude precisely what
          things we want to see inside the output.&rdquo;</small></p>
        </div>"""))

S.append(figure_slide(
    "Measured",
    fig(18),
    "Average score: 7.86.",
    "The score after adding guidelines"))

S.append(figure_slide(
    "The other variant &mdash; steps",
    fig(19),
    "Calculate, figure out, plan, choose, set, adjust. A procedure instead of a specification.",
    "The steps variant of the prompt"))

S.append(figure_slide(
    "Slightly worse, here",
    fig(20),
    "7.3. Still far above 3.92, but qualities beat steps for this task &mdash; so he reverts.",
    "The score for the steps variant"))

S.append(figure_slide(
    "When steps are the right tool",
    fig(21),
    "Troubleshooting, decision making, critical thinking &mdash; anywhere you need to force a wider view.",
    "The when-to-provide-steps slide"))

# --- Technique 3 ------------------------------------------------------
S.append(slide("""        <div class="center">
          <div class="kicker">Technique three</div>
          <h1>Provide structure</h1>
          <p><small>XML tags as delimiters.</small></p>
        </div>"""))

S.append(figure_slide(
    "Twenty pages, no delimiters",
    fig(22),
    "When you dump a lot of content into a prompt, Claude has to guess where one thing ends and the next begins.",
    "The providing-structure slide"))

S.append(figure_slide(
    "Wrap it",
    fig(23),
    "There is no official &lt;sales_records&gt; tag. A made-up but descriptive name is the whole point.",
    "The prompt with sales_records tags"))

S.append(figure_slide(
    "The exaggerated case",
    fig(24),
    "Two blobs of code under &ldquo;debug my code using the provided documentation&rdquo; &mdash; versus &lt;my_code&gt; and &lt;docs&gt;.",
    "The my_code and docs example"))

S.append(figure_slide(
    "Applied",
    fig(25),
    "&lt;athlete_information&gt; around the interpolated block, even though the content is short.",
    "The prompt with athlete_information tags"))

S.append(figure_slide(
    "7.3 &rarr; 7.94",
    fig(26),
    "A gain on a prompt that barely needed delimiting at all.",
    "The score after adding XML tags"))

# --- Technique 4 ------------------------------------------------------
S.append(slide("""        <div class="center">
          <div class="kicker">Technique four</div>
          <h1>Provide examples</h1>
          <p><small>One-shot and multi-shot prompting &mdash; &ldquo;probably one of the most effective
          that you&rsquo;re going to find.&rdquo;</small></p>
        </div>"""))

S.append(figure_slide(
    "The problem an example solves",
    fig(27),
    "&ldquo;The best movie I've seen since Plan 9 From Outer Space&rdquo; &mdash; a famously bad film, so the tweet is sarcastic.",
    "The provide-examples slide"))

S.append(figure_slide(
    "One shot",
    fig(28),
    "&lt;sample_input&gt; &ldquo;Great game tonight!&rdquo; &rarr; &lt;ideal_output&gt; &ldquo;Positive&rdquo;. Examples go in XML tags too.",
    "A single example added to the prompt"))

S.append(figure_slide(
    "Multi-shot, aimed at the corner case",
    fig(29),
    "&ldquo;Be especially careful with tweets that contain sarcasm&rdquo; &mdash; then show exactly that.",
    "The sarcasm corner-case example"))

S.append(slide("""        <h2>Examples are also how you teach a <em>format</em></h2>
        <div class="center">
          <div class="quote">If you ever need to generate a complex JSON object, provide a sample input and
          an example output. Now Claude has the exact structure it is going for.</div>
        </div>"""))

S.append(figure_slide(
    "Where to get a good example",
    fig(30),
    "Your own eval report. Scroll for the highest-scoring row and steal it.",
    "Mining the report for a perfect score"))

S.append(figure_slide(
    "Pasted in",
    fig(31),
    "&ldquo;Here is an example with a sample input and an ideal output&rdquo;, then the tagged pair.",
    "The example added to the meal-plan prompt"))

S.append(figure_slide(
    "The optional step worth taking",
    fig(32),
    "Paste the grader's own reasoning after &lt;/ideal_output&gt; so Claude knows <em>why</em> it was ideal.",
    "The reasoning appended after the ideal output"))

S.append(figure_slide(
    "7.94 &rarr; 7.96",
    fig(33),
    "A small gain on a prompt that was already strong &mdash; the technique pays off hardest on corner cases and formats.",
    "The score after adding the example"))

# --- Exercise ---------------------------------------------------------
S.append(slide("""        <div class="center">
          <div class="kicker">Exercise</div>
          <h1>Extract topics into a JSON array</h1>
          <p><small>One paragraph of a scholarly article in; a JSON array of strings out.</small></p>
        </div>"""))

S.append(figure_slide(
    "The exercise notebook",
    fig(34),
    "A new dataset: passages of text, one &ldquo;content&rdquo; input, topics as a JSON array of strings.",
    "The 003_exercise dataset generation"))

S.append(figure_slide(
    "The starter prompt",
    fig(35),
    "&ldquo;What topics are in here?&rdquo; &mdash; and extra criteria demanding a bare JSON array.",
    "The deliberately poor starter prompt"))

S.append(figure_slide(
    "Read the reasoning, not just the score",
    fig(36),
    "2.8 / 10, 0% pass rate &mdash; and every row complains about the same thing: it isn't a JSON array.",
    "The exercise baseline report"))

S.append(figure_slide(
    "Being simple and direct",
    fig(37),
    "&ldquo;Extract key topics mentioned from a passage of text from a scholarly journal into a JSON array of strings.&rdquo;",
    "The improved first line"))

S.append(slide("""        <div class="center">
          <div class="bignum good">2.8 &rarr; 9.5</div>
          <h2>one line, again</h2>
          <p><small>Before any XML tags. Before any steps.</small></p>
        </div>"""))

S.append(figure_slide(
    "Measured",
    fig(38),
    "Average score: 9.5 &mdash; &ldquo;kind of shocking&rdquo;.",
    "The score after the direct rewrite"))

S.append(figure_slide(
    "Structure, for good measure",
    fig(39),
    "&lt;text&gt; tags, named to echo &ldquo;a passage of text&rdquo; in the first line.",
    "The content wrapped in text tags"))

S.append(figure_slide(
    "And steps",
    fig(40),
    "Examine, identify, add to an array, respond with the array and nothing else.",
    "The four steps added to the prompt"))

S.append(figure_slide(
    "9.5",
    fig(41),
    "&ldquo;A pretty strong prompt &mdash; I would definitely trust it to extract a list of topics from an article.&rdquo;",
    "The final exercise score"))

S.append(slide("""        <h2>The four techniques, in order of payoff here</h2>
        <div class="grid2">
          <div class="card good"><h3>Be specific &mdash; qualities</h3><p>3.92 &rarr; 7.86. List what the
          output must contain.</p></div>
          <div class="card good"><h3>Be clear and direct</h3><p>2.32 &rarr; 3.92 here; 2.8 &rarr; 9.5 in the
          exercise. The first line does the work.</p></div>
          <div class="card"><h3>Structure with XML tags</h3><p>7.3 &rarr; 7.94, on content that barely
          needed delimiting.</p></div>
          <div class="card"><h3>Provide examples</h3><p>7.94 &rarr; 7.96 here &mdash; but the technique of
          choice for corner cases and complex formats.</p></div>
        </div>
        <p><small>Every number came from re-running the eval. That is the actual lesson.</small></p>"""))

missing = sorted(set(range(1, NFIGS + 1)) - USED)
assert not missing, f"figures not used: {missing}"

build_html(
    "Prompt Engineering - Building with the Claude API",
    S,
    "Steven Greiter &middot; Anthropic &middot; Building with the Claude API",
    ROOT / "Output" / "Slides" / f"Building_With_The_Claude_API_Prompt_Engineering_{len(S)}_SLIDES.html",
)
