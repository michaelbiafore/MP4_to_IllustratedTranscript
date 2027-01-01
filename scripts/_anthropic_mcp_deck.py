# -*- coding: utf-8 -*-
"""Build the portable reveal.js deck for the Anthropic MCP course recording.

Naked-Presenter treatment: one idea per slide, big numbers as anchors, verbatim
quotes, and every one of the 73 curated screenshots from the manifest.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _mp4fw_deck_common import b64img, slide, figure_slide, build_html  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "Input" / "Anthropic_MCP_20261019_174925_figs_filtered"
MANIFEST = ROOT / "Input" / "Anthropic_MCP_20261019_174925_frames_manifest.json"
OUT = ROOT / "Output" / "Slides"

man = json.loads(MANIFEST.read_text(encoding="utf-8"))
F = {e["figure_num"]: e for e in man}


def fig(n, headline, caption=None, style=""):
    """Figure slide for manifest figure n."""
    e = F[n]
    cap = caption if caption is not None else e["caption_hint"]
    return figure_slide(headline, b64img(FIGS / e["filename"]), cap,
                        f"Figure {n}: {e['caption_hint'][:120]}", style)


S = []

# ---------------------------------------------------------------- title
S.append(slide("""        <h1>Model Context Protocol</h1>
        <div class="subtitle">Tools, Resources and Prompts &mdash; and who controls each</div>
        <div class="authors">Steven Greider &middot; Anthropic<br/>
          <em>Introduction to Model Context Protocol</em></div>
        <div class="source">Course walkthrough &middot; ~1h 14m &middot; 73 screenshots</div>""", "title"))

S.append(slide("""        <div class="center">
          <h2>The promise</h2>
          <p class="center" style="font-size:1.25em">Give Claude context and tools<br/>
          <strong>without writing a pile of tedious code</strong></p>
        </div>"""))

S.append(fig(1, "What the course covers"))
S.append(fig(2, "What you need"))
S.append(fig(3, ""))

# ---------------------------------------------------------------- the problem
S.append(slide("""        <div class="center"><h2>Start with the problem</h2>
        <p>You want a chat app over a user's GitHub data.</p></div>"""))
S.append(fig(4, "The diagram you see everywhere"))
S.append(fig(5, "The sample app"))
S.append(fig(6, "Without MCP, you write the tools"))

S.append(slide("""        <div class="center">
          <div class="bignum warn">Every tool</div>
          <p style="margin-top:.5em">repositories &middot; pull requests &middot; issues &middot; projects &hellip;</p>
          <p><strong>you</strong> write, test and maintain</p>
        </div>"""))

S.append(fig(7, "That does not scale"))

S.append(slide("""        <blockquote style="border-left:5px solid var(--accent); padding-left:.8em">
          MCP shifts the burden of defining and running tools from your server
          to something else called an <strong>MCP server</strong>.
        </blockquote>"""))

S.append(fig(8, "The core idea"))
S.append(fig(9, "A server wraps an outside service"))

# ---------------------------------------------------------------- common questions
S.append(slide("""        <h2>Three questions everyone asks</h2>
        <ul>
          <li><strong>Who writes MCP servers?</strong> Anyone &mdash; often the service provider itself.</li>
          <li><strong>Why not just call the API?</strong> Then you author the schema and the function again.</li>
          <li><strong>Isn't this just tool use?</strong> They're complementary. MCP is about <em>who does the work</em>.</li>
        </ul>"""))

S.append(fig(10, "Answered on one slide"))

# ---------------------------------------------------------------- client
S.append(slide("""        <div class="center"><h2>The client</h2>
        <p>Your access point to every tool a server provides</p></div>"""))
S.append(fig(11, "The MCP client"))

S.append(slide("""        <div class="center">
          <h2>Transport agnostic</h2>
          <p class="center">standard&nbsp;I/O &middot; HTTP &middot; WebSockets</p>
          <p><em>Most common today: the server running locally, over stdio.</em></p>
        </div>"""))

S.append(fig(12, "Standard I/O"))
S.append(fig(13, "&hellip; or WebSockets"))

S.append(slide("""        <h2>Four messages carry the work</h2>
        <div class="grid2">
          <div><h3>ListToolsRequest</h3><p class="small">&ldquo;What tools do you have?&rdquo;</p></div>
          <div><h3>ListToolsResult</h3><p class="small">&ldquo;Here they are.&rdquo;</p></div>
          <div><h3>CallToolRequest</h3><p class="small">&ldquo;Run this one, with these arguments.&rdquo;</p></div>
          <div><h3>CallToolResult</h3><p class="small">&ldquo;Here is what it returned.&rdquo;</p></div>
        </div>"""))

S.append(fig(14, "Listing the tools"))
S.append(fig(15, "Calling one"))

S.append(slide("""        <div class="center"><h2>The whole round trip</h2>
        <p>user &rarr; our server &rarr; client &rarr; MCP server &rarr; GitHub &rarr; Claude &rarr; user</p></div>"""))
S.append(fig(16, "The end-to-end flow", style="max-height:62vh"))

# ---------------------------------------------------------------- project
S.append(slide("""        <div class="center"><h2>Now build one</h2>
        <p>A CLI chatbot over a set of in-memory documents</p></div>"""))
S.append(fig(17, "The project"))
S.append(fig(18, "Two tools to start"))

S.append(slide("""        <blockquote style="border-left:5px solid var(--warn); padding-left:.8em">
          Normally a project implements <strong>either</strong> a client <strong>or</strong> a server.
          This one does both &mdash; just so you see both sides.
        </blockquote>"""))

S.append(fig(19, "Read this before you start"))
S.append(fig(20, "The starter README"))
S.append(fig(21, "The project layout"))
S.append(fig(22, "It already chats"))

# ---------------------------------------------------------------- tools
S.append(slide("""        <div class="center"><h2>Primitive 1 &mdash; Tools</h2>
        <p class="small">Model-controlled</p></div>"""))
S.append(fig(23, "The server as it ships"))

S.append(slide("""        <div class="center">
          <div class="bignum good">1 line</div>
          <p><code>mcp = FastMCP("DocumentMCP")</code></p>
          <p class="small">and a decorator turns a Python function into a tool</p>
        </div>"""))

S.append(fig(24, "The Python SDK"))
S.append(fig(25, "The first tool"))
S.append(fig(26, "Both tools"))

S.append(slide("""        <blockquote style="border-left:5px solid var(--accent); padding-left:.8em">
          Defining tools with this MCP Python SDK is a lot easier
          than writing out the schema definition manually.
        </blockquote>"""))

# ---------------------------------------------------------------- inspector
S.append(slide("""        <div class="center"><h2>Test it without an app</h2>
        <p><code>mcp dev mcp_server.py</code></p></div>"""))
S.append(fig(27, "The inspector starts"))
S.append(fig(28, "Your tools, listed"))
S.append(fig(29, "Invoke one by hand"))
S.append(fig(30, "Success"))
S.append(fig(31, "Testing the edit tool"))
S.append(fig(32, "Verifying the edit"))

# ---------------------------------------------------------------- client impl
S.append(slide("""        <div class="center"><h2>Now the client</h2>
        <p>A thin wrapper around a <strong>client session</strong></p></div>"""))
S.append(fig(33, "The MCPClient class"))
S.append(fig(34, "Why the class exists"))
S.append(fig(35, "What's left to implement"))
S.append(fig(36, "Where the client is used", style="max-height:62vh"))
S.append(fig(37, "Two methods, two lines each"))
S.append(fig(38, "A tiny test harness"))
S.append(fig(39, "Ask for the tools"))
S.append(fig(40, "The schema Claude will see"))

S.append(slide("""        <div class="center">
          <h2>First end-to-end run</h2>
          <p>&ldquo;What is the contents of the report.pdf document?&rdquo;</p>
          <p class="small">Claude picks the tool on its own</p>
        </div>"""))
S.append(fig(41, "It works"))

# ---------------------------------------------------------------- resources
S.append(slide("""        <div class="center"><h2>Primitive 2 &mdash; Resources</h2>
        <p class="small">App-controlled</p></div>"""))
S.append(fig(42, "The next feature: @mentions"))
S.append(fig(43, "What gets sent to Claude"))
S.append(fig(44, "Two needs from the server"))

S.append(slide("""        <h2>Resources</h2>
        <ul>
          <li>Expose <strong>data</strong> from the server to the client</li>
          <li>Like <strong>GET handlers</strong> in an HTTP server</li>
          <li>One resource per distinct <strong>read operation</strong></li>
          <li>A <code>mime_type</code> tells the client how to read the result</li>
        </ul>"""))

S.append(fig(45, "The primitive"))
S.append(fig(46, "ReadResourceRequest / Result", style="max-height:60vh"))

S.append(slide("""        <h2>Two kinds</h2>
        <div class="grid2">
          <div><h3>Direct</h3><p class="small"><code>docs://documents</code><br/>static URI, no parameters</p></div>
          <div><h3>Templated</h3><p class="small"><code>docs://documents/{doc_id}</code><br/>the SDK parses the parameter
          and hands it to your function</p></div>
        </div>"""))

S.append(fig(47, "Direct vs templated"))
S.append(fig(48, "The first resource"))
S.append(fig(49, "Both resources"))
S.append(fig(50, "Resources in the inspector"))
S.append(fig(51, "Static and templated, listed separately"))
S.append(fig(52, "JSON comes back as a string"))
S.append(fig(53, "&hellip; and this one as text/plain"))

S.append(slide("""        <div class="center"><h2>Reading them from the client</h2>
        <p class="small">branch on the MIME type &mdash; parse JSON, or take the text</p></div>"""))
S.append(fig(54, "read_resource"))
S.append(fig(55, "The @ autocomplete"))
S.append(fig(56, "No tool call needed"))

# ---------------------------------------------------------------- prompts
S.append(slide("""        <div class="center"><h2>Primitive 3 &mdash; Prompts</h2>
        <p class="small">User-controlled</p></div>"""))
S.append(fig(57, "The last primitive"))
S.append(fig(58, "The feature: /format"))

S.append(slide("""        <div class="center">
          <h2>But wait</h2>
          <p>A user could already just ask for markdown.</p>
          <p><strong>So what is this feature for?</strong></p>
        </div>"""))

S.append(fig(59, "A good prompt beats an off-hand one"))

S.append(slide("""        <blockquote style="border-left:5px solid var(--accent); padding-left:.8em">
          A user might get an okay result &mdash; but a much better one from a prompt
          the server author <strong>wrote, tested and evaluated</strong>.
        </blockquote>"""))

S.append(fig(60, "The primitive"))
S.append(fig(61, "The prompt itself"))
S.append(fig(62, "The decorator"))
S.append(fig(63, "Listed in the inspector"))
S.append(fig(64, "The messages the client gets"))
S.append(fig(65, "The slash command in the CLI"))
S.append(fig(66, "Claude reads the document"))
S.append(fig(67, "&hellip; and rewrites it as markdown"))
S.append(fig(68, "Including the tables the prompt asked for"))
S.append(fig(69, "Then the assessment"))

# ---------------------------------------------------------------- review
S.append(slide("""        <div class="center"><h2>The question that ties it together</h2>
        <p style="font-size:1.2em"><strong>Who decides when this runs?</strong></p></div>"""))

S.append(slide("""        <h2>Three primitives, three controllers</h2>
        <div class="grid3">
          <div><h3>Tools</h3><p class="small"><strong>Model</strong>-controlled.<br/>Claude decides.</p></div>
          <div><h3>Resources</h3><p class="small"><strong>App</strong>-controlled.<br/>Your code decides.</p></div>
          <div><h3>Prompts</h3><p class="small"><strong>User</strong>-controlled.<br/>The user decides.</p></div>
        </div>"""))

S.append(fig(70, "The summary slide", style="max-height:62vh"))

S.append(slide("""        <div class="center"><h2>All three, in Claude.ai</h2></div>"""))
S.append(fig(71, "Prompts: the user starts a workflow"))
S.append(fig(72, "Tools: the model decides to run code"))

S.append(slide("""        <div class="center">
          <h2>The rule of thumb</h2>
          <p style="font-size:1.15em">Tools serve your <strong>model</strong>.</p>
          <p style="font-size:1.15em">Resources serve your <strong>app</strong>.</p>
          <p style="font-size:1.15em">Prompts serve your <strong>users</strong>.</p>
        </div>"""))

S.append(fig(73, "Choosing the right primitive"))

S.append(slide("""        <div class="center title">
          <h1>Tools &middot; Resources &middot; Prompts</h1>
          <div class="subtitle">Model-controlled &middot; App-controlled &middot; User-controlled</div>
          <div class="source">Introduction to Model Context Protocol &middot; Anthropic</div>
        </div>"""))

n = len(S)
out = OUT / f"Getting_Started_With_Model_Context_Protocol_{n}_SLIDES.html"
build_html("Getting Started With Model Context Protocol", S,
           "Introduction to Model Context Protocol &middot; Steven Greider, Anthropic", out)
used = sorted(int(k) for k in F)
print(f"figures available: {len(used)}   referenced: {sum(1 for s in S if 'img class=\"shot\"' in s)}")
