#!/usr/bin/env python3
"""Deck for the hands-on lessons of Anthropic's 'Building with the Claude API' course."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _mp4fw_deck_common import b64img, build_html, figure_slide, slide  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "Input" / "Anthropic_API_02_20261021_173038_figs_filtered"
USED = set()


def fig(n):
    USED.add(n)
    return b64img(sorted(FIGS.glob(f"*_screen_{n:03d}.jpg"))[0])


S = []

S.append(slide("""        <h1>Building with the Claude API</h1>
        <div class="subtitle">Requests, conversations, system prompts, temperature, streaming and output control</div>
        <div class="authors">Steven Greiter &middot; member of technical staff, Anthropic</div>
        <div class="source">Anthropic partner course &middot; the hands-on lessons &middot; ~55 min</div>""", "title"))

# --- Making a request -------------------------------------------------
S.append(figure_slide(
    "Four steps to a first request",
    fig(1),
    "Install the SDK and python-dotenv, store the key in .env, create a client, make a request.",
    "The four setup steps slide"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;The whole reason we put the key in a <strong>.env</strong> file
          is so we can ignore it in version control &mdash; so we do not accidentally commit it
          and push it to some public repository where anyone can see it.&rdquo;</div>
          <div class="attrib">Steven Greiter, 1:33</div>
        </div>"""))

S.append(figure_slide(
    "The setup, in a notebook",
    fig(2),
    "pip install, load_dotenv(), an Anthropic() client, and a model string.",
    "Notebook after the first three setup steps"))

S.append(figure_slide(
    "The create function",
    fig(3),
    "Three required keyword arguments: model, max_tokens, and messages.",
    "The create function annotated"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;Claude doesn&rsquo;t try to <em>target</em> your number of max tokens&hellip;
          You should really view max_tokens as a <strong>safety mechanism</strong>
          to ensure that you&rsquo;re not generating too much text.&rdquo;</div>
          <div class="attrib">Steven Greiter, 3:06</div>
        </div>"""))

S.append(figure_slide(
    "Two kinds of message",
    fig(4),
    "A user message is text a person wrote. An assistant message is text the model produced.",
    "User and assistant message types"))

S.append(figure_slide(
    "What actually comes back",
    fig(5),
    "A TextBlock of content, the model, role, stop_reason, and a Usage record &mdash; 16 tokens in, 47 out.",
    "The raw Message object"))

S.append(figure_slide(
    "The one line you usually want",
    fig(6),
    "message.content[0].text &mdash; the answer, without the envelope.",
    "Extracting the text from the response"))

# --- Multi-turn -------------------------------------------------------
S.append(figure_slide(
    "A conversation is a growing list",
    fig(7),
    "Ask, answer, follow up, answer again.",
    "A four-message conversation in the chat UI"))

S.append(slide("""        <div class="center">
          <div class="bignum warn">0</div>
          <p class="center">messages are stored by the API <strong>or</strong> by Claude</p>
          <p class="center"><small>Not what you send. Not what comes back.</small></p>
        </div>"""))

S.append(figure_slide(
    "The constraint that shapes everything",
    fig(8),
    "To have a conversation you must maintain the list yourself and resend it with every follow-up.",
    "The Anthropic API and Claude do not store any messages"))

S.append(figure_slide(
    "What statelessness looks like",
    fig(9),
    "Asked &ldquo;write another sentence&rdquo; with no history attached, the model answers about a vibrant sunset.",
    "The failure caused by sending no history"))

S.append(figure_slide(
    "The fix: resend the whole conversation",
    fig(10),
    "Append each reply and each new question to the same list, and send the entire list every time.",
    "The Messages In Request diagram"))

S.append(slide("""        <h2>Three helpers for the rest of the course</h2>
        <div class="grid3">
          <div class="card"><h3>add_user_message</h3><p>Append {role: user, content: text}.</p></div>
          <div class="card"><h3>add_assistant_message</h3><p>Append {role: assistant, content: text}.</p></div>
          <div class="card good"><h3>chat(messages)</h3><p>Call the API and return message.content[0].text.</p></div>
        </div>"""))

S.append(figure_slide(
    "The helper functions",
    fig(11),
    "Reused in every lesson that follows.",
    "The three helper functions in the notebook"))

S.append(figure_slide(
    "The history, accumulating",
    fig(12),
    "Alternating user and assistant dictionaries &mdash; exactly what the API expects next time.",
    "The accumulated messages list"))

# --- Chat exercise ----------------------------------------------------
S.append(figure_slide(
    "Exercise: build a chat bot",
    fig(13),
    "input() &rarr; append &rarr; call the API &rarr; append the answer &rarr; print &rarr; repeat.",
    "The chat bot exercise brief"))

S.append(figure_slide(
    "The solution",
    fig(14),
    "A while True loop over the three helpers.",
    "The completed chat bot loop"))

S.append(figure_slide(
    "Memory, working",
    fig(15),
    "&ldquo;What&rsquo;s 1+1?&rdquo; &rarr; 2. &ldquo;And 2 more?&rdquo; &rarr; 2 + 2 = 4, built on its own previous answer.",
    "The chat bot running with conversation history"))

# --- System prompts ---------------------------------------------------
S.append(figure_slide(
    "The math tutor problem",
    fig(16),
    "Give hints and walk through a solution. Do not hand over the answer or point at a calculator.",
    "The math tutor system prompt specification"))

S.append(figure_slide(
    "System prompts",
    fig(17),
    "A plain string, passed as the separate <code>system</code> keyword argument &mdash; not as a message.",
    "The system prompts slide"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;The first line of a system prompt will usually <strong>assign Claude a role</strong>&hellip;
          This will encourage Claude to respond in the same way that a real math tutor would.&rdquo;</div>
          <div class="attrib">Steven Greiter, 21:41</div>
        </div>"""))

S.append(figure_slide(
    "The prompt in place",
    fig(18),
    "&ldquo;You are a patient math tutor. Do not directly answer a student&rsquo;s questions. Guide them to a solution step by step.&rdquo;",
    "The patient math tutor system prompt"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;We are <strong>not allowed to pass in a system prompt of None</strong>.&rdquo;</div>
          <div class="attrib">Why the helper needs a params dict rather than a default argument, 25:26</div>
        </div>"""))

S.append(figure_slide(
    "Making the helper reusable",
    fig(19),
    "system=None by default; build a params dict and only insert the key when one was supplied.",
    "chat with an optional system argument"))

S.append(figure_slide(
    "Before: no system prompt",
    fig(20),
    "Docstrings, comments, example usage, test cases &mdash; far more than was asked for.",
    "A verbose answer without a system prompt"))

S.append(figure_slide(
    "After: one role assignment",
    fig(21),
    "&ldquo;You are a Python engineer who writes very concise code&rdquo; &rarr; len(set(s)) &lt; len(s).",
    "A concise answer with a system prompt"))

# --- Temperature ------------------------------------------------------
S.append(figure_slide(
    "How a token gets chosen",
    fig(22),
    "Every candidate gets a selection probability; sampling picks one from that distribution.",
    "The next-token selection diagram"))

S.append(figure_slide(
    "What temperature actually changes",
    fig(23),
    "Low temperature concentrates the mass on the top token. High temperature flattens the distribution.",
    "Temperature changes how likely each token is to be selected"))

S.append(figure_slide(
    "The same distribution at 1.00",
    fig(24),
    "Lower-ranked tokens go from near-zero to live options.",
    "The interactive temperature demo"))

S.append(figure_slide(
    "Which range for which task",
    fig(25),
    "0.0&ndash;0.3 factual and extraction &middot; 0.4&ndash;0.7 summarization and problem solving &middot; 0.8&ndash;1.0 brainstorming and creative work.",
    "Temperature ranges slide"))

S.append(figure_slide(
    "Threading it through the helper",
    fig(26),
    "One more optional parameter in the params dict.",
    "chat with a temperature argument"))

S.append(figure_slide(
    "temperature = 0.0",
    fig(27),
    "Run it three times, get a time-traveller three times.",
    "Deterministic output at temperature zero"))

S.append(figure_slide(
    "temperature = 1.0",
    fig(28),
    "A different idea each run &mdash; eventually.",
    "Varied output at temperature one"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;Just because you dial up the temperature doesn&rsquo;t mean you&rsquo;re always going to get
          dramatically different ideas. <strong>It just increases the chances</strong> of getting a different one.&rdquo;</div>
          <div class="attrib">Steven Greiter, 34:05</div>
        </div>"""))

# --- Streaming --------------------------------------------------------
S.append(figure_slide(
    "Without streaming",
    fig(29),
    "One blocking round trip: send, wait, receive the complete message.",
    "The non-streaming request flow"))

S.append(slide("""        <div class="center">
          <div class="bignum warn">10&ndash;30s</div>
          <p class="center">of a user staring at a spinner</p>
        </div>"""))

S.append(figure_slide(
    "The cost of waiting",
    fig(30),
    "Long enough that most users expect to have seen something by now.",
    "The 10 to 30 second generation delay"))

S.append(figure_slide(
    "With streaming enabled",
    fig(31),
    "An immediate acknowledgement, then a sequence of events &mdash; all part of one request.",
    "The streaming request flow"))

S.append(figure_slide(
    "The raw events",
    fig(32),
    "Delta after delta carrying TextDelta fragments, closing with a stop_reason and a stop event.",
    "Raw stream events in the notebook"))

S.append(figure_slide(
    "What each event type means",
    fig(33),
    "MessageStart, ContentBlockStart, ContentBlockDelta, ContentBlockStop, MessageDelta, MessageStop.",
    "The common stream event types table"))

S.append(figure_slide(
    "Only one of them carries text",
    fig(34),
    "The ContentBlockDelta events in the middle. Everything around them is structure.",
    "Which stream events contain the generated text"))

S.append(figure_slide(
    "The convenience API",
    fig(35),
    "client.messages.stream() as a context manager, iterating stream.text_stream &mdash; no stream=True needed.",
    "The streaming context manager"))

S.append(figure_slide(
    "And the whole message too",
    fig(36),
    "stream.get_final_message() reassembles everything, for the database record.",
    "stream.get_final_message in the notebook"))

# --- Controlling output ----------------------------------------------
S.append(figure_slide(
    "When commentary breaks the product",
    fig(37),
    "A generated EventBridge rule dropped straight into a copy-all code panel.",
    "The EventBridge Rule Generator demo"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;This is an example where we really <strong>don&rsquo;t want Claude to be that helpful</strong>
          and explain its work. We want just some very particular data and nothing else.&rdquo;</div>
          <div class="attrib">Steven Greiter, 45:05</div>
        </div>"""))

S.append(figure_slide(
    "Not just a JSON problem",
    fig(38),
    "JSON, a bulleted list, Python for data analysis &mdash; the same header-and-footer habit appears.",
    "We want only the content we asked for"))

S.append(figure_slide(
    "Two techniques, combined",
    fig(39),
    "Prefill a partial assistant message so Claude continues from it; set a stop sequence so it halts at the closing fence.",
    "The prefilling and stop sequence diagram"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;Start with this, end with that,
          and just <strong>give us everything in between</strong>.&rdquo;</div>
          <div class="attrib">The mental model for prefilling plus stop sequences, 49:11</div>
        </div>"""))

S.append(figure_slide(
    "The result parses directly",
    fig(40),
    "json.loads(text.strip()) returns a real Python dictionary &mdash; no fences to strip.",
    "The parsed JSON output"))

S.append(figure_slide(
    "Closing exercise",
    fig(41),
    "Three AWS CLI commands in one response, using only prefilling and stop sequences &mdash; no prompt edits.",
    "The closing exercise brief"))

S.append(figure_slide(
    "The solution",
    fig(42),
    "Prefill with ```bash (not just the backticks) and stop on ``` &mdash; three bare commands, no comments.",
    "The exercise solution"))

S.append(slide("""        <h2>Two failures the backtick prefill alone leaves</h2>
        <div class="grid2">
          <div class="card warn"><h3>One command, not three</h3><p>Claude wants to open three separate markdown blocks.</p></div>
          <div class="card warn"><h3>Bash comments creep in</h3><p>Once it is in a bash block, it starts annotating.</p></div>
        </div>
        <p><small>Both fixed by a <strong>prose prefill</strong> &mdash; &ldquo;Here are all three commands in a single block
        without any comments:&rdquo; &mdash; because prefilling is not limited to punctuation.</small></p>"""))

missing = sorted(set(range(1, 43)) - USED)
assert not missing, f"figures not used: {missing}"

build_html(
    "Building with the Claude API - Hands On",
    S,
    "Steven Greiter &middot; Anthropic &middot; Building with the Claude API",
    ROOT / "Output" / "Slides" / f"Building_With_The_Claude_API_Hands_On_{len(S)}_SLIDES.html",
)
