#!/usr/bin/env python3
"""Deck for Anthropic's 'Building with the Claude API' course introduction (lessons 1-3)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _mp4fw_deck_common import b64img, build_html, figure_slide, slide  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "Input" / "Anthropic_API_01_20261021_172036_figs_filtered"
USED = set()


def fig(n):
    USED.add(n)
    return b64img(sorted(FIGS.glob(f"*_screen_{n:03d}.jpg"))[0])


S = []

S.append(slide("""        <h1>Building with the Claude API</h1>
        <div class="subtitle">Course introduction &mdash; models, and the full lifecycle of a request</div>
        <div class="authors">Steven Greiter &middot; member of technical staff, Anthropic</div>
        <div class="source">Anthropic partner course &middot; lessons 1&ndash;3 &middot; ~12 min</div>""", "title"))

S.append(figure_slide(
    "What the course covers",
    fig(1),
    "Models &rarr; API access &rarr; prompt evaluations and engineering &rarr; tool use &rarr; RAG &rarr; MCP &rarr; Claude Code and Computer Use &rarr; workflows and agents.",
    "Course goals slide"))

S.append(figure_slide(
    "What you need before starting",
    fig(2),
    "Basic Python, an environment that runs notebooks, and an Anthropic account or API key.",
    "What you need slide"))

S.append(figure_slide(
    "How to succeed",
    fig(3),
    "Write the code alongside the videos, watch at 1.5&ndash;2.0x, expand the examples &mdash; and ask Claude when you get stuck.",
    "How to succeed slide"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;Watching someone else author code isn&rsquo;t really enough to absorb it.&rdquo;</div>
          <div class="attrib">Steven Greiter, 1:33</div>
        </div>"""))

S.append(slide("""        <div class="center">
          <div class="bignum">3</div>
          <p class="center">model families, <strong>one set of core capabilities</strong></p>
          <p class="center"><small>Opus, Sonnet and Haiku all do text, code and image analysis.
          They differ only in what they are optimized for.</small></p>
        </div>"""))

S.append(slide("""        <h2>The three optimizations</h2>
        <div class="grid3">
          <div class="card gold"><h3>Opus</h3><p>Highest intelligence. Supports reasoning. Works autonomously on multi-step projects for hours. <strong>Moderate latency, higher cost.</strong></p></div>
          <div class="card good"><h3>Sonnet</h3><p>The sweet spot. Strong coding, fast generation, precise edits to complex code bases without breaking what exists.</p></div>
          <div class="card"><h3>Haiku</h3><p>Fastest and cheapest, moderate intelligence &mdash; and <strong>no reasoning support</strong>. For real-time, user-facing apps.</p></div>
        </div>"""))

S.append(figure_slide(
    "The model family, side by side",
    fig(4),
    "Description, cost, comparative latency, reasoning support, and what each is best used for.",
    "Claude model family comparison table"))

S.append(figure_slide(
    "One spectrum, two ends",
    fig(5),
    "Intelligence on the left, cost and speed on the right. Sonnet sits deliberately in the middle.",
    "Picking the right model spectrum slide"))

S.append(slide("""        <h2>How to choose</h2>
        <ul>
          <li>Intelligence is the priority &mdash; complex task, strong reasoning &rarr; <strong>Opus</strong></li>
          <li>Speed is the priority &mdash; real-time interaction, high-volume processing &rarr; <strong>Haiku</strong></li>
          <li>You need balance, which is most applications &rarr; <strong>Sonnet</strong></li>
        </ul>"""))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;Many teams don&rsquo;t just pick one model and stick with it&hellip;
          Haiku for user-facing interactions, Sonnet for your main business logic,
          and <strong>Opus for the really complex tasks</strong> that need deeper reasoning.&rdquo;</div>
          <div class="attrib">Steven Greiter, 5:49</div>
        </div>"""))

S.append(figure_slide(
    "The question behind the whole lesson",
    fig(6),
    "A user types &ldquo;What is quantum computing?&rdquo; and an answer appears. Everything that follows is what happens in between.",
    "The chat example slide"))

S.append(figure_slide(
    "Five steps, end to end",
    fig(7),
    "App &rarr; your server &rarr; the Anthropic API via an SDK &rarr; and back again.",
    "The request path diagram"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;You should <strong>not</strong> attempt to access the Anthropic API
          directly from a web or mobile app.&rdquo;</div>
          <div class="attrib">Because every request carries a secret API key, 7:24</div>
        </div>"""))

S.append(figure_slide(
    "Why your own server sits in the middle",
    fig(8),
    "The key stays secret only if it never reaches client-side code.",
    "Why requests go through your server"))

S.append(slide("""        <h2>What goes in the request</h2>
        <div class="grid2">
          <div class="card"><h3>API key</h3><p>Identifies your request to Anthropic.</p></div>
          <div class="card"><h3>Model</h3><p>Which model to run.</p></div>
          <div class="card"><h3>Messages</h3><p>The list of role-and-content pairs, including the user's text.</p></div>
          <div class="card"><h3>max_tokens</h3><p>A ceiling on how much the model may generate.</p></div>
        </div>
        <p><small>Official SDKs: Python, TypeScript, JavaScript, Go, Ruby &mdash; or a plain HTTP request.</small></p>"""))

S.append(figure_slide(
    "The request fields",
    fig(9),
    "API key, model, messages and max tokens, as the course diagrams them.",
    "Request fields table"))

S.append(slide("""        <div class="center">
          <div class="bignum">4</div>
          <p class="center">stages inside the model</p>
          <p class="center"><small>Tokenization &rarr; embedding &rarr; contextualization &rarr; generation</small></p>
        </div>"""))

S.append(figure_slide(
    "Stage 1 &mdash; tokenization",
    fig(10),
    "The input is split into tokens: whole words, parts of words, spaces or symbols.",
    "Tokenization stage"))

S.append(figure_slide(
    "Stage 2 &mdash; embedding",
    fig(11),
    "Each token becomes a long list of numbers &mdash; &ldquo;a number-based definition of a given word.&rdquo;",
    "Embedding stage"))

S.append(figure_slide(
    "Why that is not enough",
    fig(12),
    "&ldquo;Quantum&rdquo; has at least four meanings. The embedding carries all of them at once.",
    "Possible meanings of quantum"))

S.append(figure_slide(
    "Stage 3 &mdash; contextualization",
    fig(13),
    "Each embedding is adjusted against its neighbours, highlighting the meaning that fits the sentence.",
    "Contextualization stage"))

S.append(figure_slide(
    "Stage 4 &mdash; generation",
    fig(14),
    "The output layer produces a probability for every possible next token.",
    "Generation stage with next-token probabilities"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;The model doesn&rsquo;t automatically pick the highest probability.
          Instead, it uses a <strong>mix of probability and randomness</strong> to select words,
          which helps create more natural and varied responses.&rdquo;</div>
          <div class="attrib">Steven Greiter, 10:10</div>
        </div>"""))

S.append(figure_slide(
    "Then it does it again",
    fig(15),
    "&ldquo;Quantum&rdquo; is appended and the whole sequence runs through again &mdash; here the 19% token wins over the 30% one.",
    "The generation loop on its second token"))

S.append(slide("""        <h2>Three ways generation ends</h2>
        <div class="grid3">
          <div class="card"><h3>max_tokens</h3><p>The budget you set with the request is exhausted.</p></div>
          <div class="card"><h3>Stop sequence</h3><p>A token matching a sequence you supplied is produced.</p></div>
          <div class="card good"><h3>End of sequence</h3><p>A special signal the model emits when it judges it has reached a natural end.</p></div>
        </div>"""))

S.append(figure_slide(
    "The stop conditions",
    fig(16),
    "Checked after every generated token.",
    "Generation stop conditions"))

S.append(figure_slide(
    "What comes back",
    fig(17),
    "An assistant message with the text, plus usage (input and output token counts) and a stop reason.",
    "The response leg of the round trip"))

S.append(figure_slide(
    "The complete round trip",
    fig(18),
    "And back to the screen, where the user sees an answer appear.",
    "The full request and response flow"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;I don&rsquo;t expect you to memorize any of this just yet.
          The only goal is to start to get you familiar with some common terminology.&rdquo;</div>
          <div class="attrib">Steven Greiter, 11:38</div>
        </div>"""))

missing = sorted(set(range(1, 19)) - USED)
assert not missing, f"figures not used: {missing}"

build_html(
    "Building with the Claude API - Introduction",
    S,
    "Steven Greiter &middot; Anthropic &middot; Building with the Claude API",
    ROOT / "Output" / "Slides" / f"Building_With_The_Claude_API_Introduction_{len(S)}_SLIDES.html",
)
