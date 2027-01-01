#!/usr/bin/env python3
"""Build the portable reveal.js deck for Claude Code in Action.

Uses scripts/_mp4fw_deck_common.py (MP4+WizWhisp Phase 7 contract: reveal.js
v5.1.0 inlined, every image base64, no fragments, transition fade, lightbox).
Every figure in the manifest appears exactly once.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _mp4fw_deck_common import b64img, build_html, figure_slide, slide  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "Input" / "Claude_Code_in_Action_20261020_175350_figs_filtered"
MANIFEST = ROOT / "Input" / "Claude_Code_in_Action_20261020_175350_frames_manifest.json"
OUT_DIR = ROOT / "Output" / "Slides"

man = {m["figure_num"]: m for m in json.loads(MANIFEST.read_text(encoding="utf-8"))}

HEADLINES = {
    1: "Steering long sessions", 2: "Hours, not minutes", 3: "What an agent left behind",
    4: "Two habits", 5: "Plan mode reads first", 6: "Then it asks", 7: "/compact",
    8: "Free up context", 9: "The summary replaces the messages", 10: "Steer the summary",
    11: "/rewind", 12: "Back to a checkpoint", 13: "Five ways back",
    14: "Summarize from here", 15: "Summarize up to here", 16: "/goal and /loop",
    17: "Describe &ldquo;done&rdquo;", 18: "Working toward the condition",
    19: "/loop watches outside state", 20: "Worktrees", 21: "Two agents, one file",
    22: "One tree each", 23: ".worktreeinclude", 24: "/goal, in full",
    25: "A CLAUDE.md Claude follows", 26: "The trap", 27: "Auditing against the file",
    28: "What belongs in it", 29: "Why long files backfire",
    30: "Everything shouting at once", 31: "The hook that actually blocks",
    32: "A deliberate guardrail", 33: "The four locations", 34: "All four load at launch",
    35: "Imports organize; rules scope", 36: "Splitting with @imports",
    37: "code-style.md", 38: "testing.md", 39: "Make the lines land",
    40: "Bans without replacements", 41: "Hedging prose",
    42: "The emphasis budget, spent", 43: "What tight looks like",
    44: "A bug report against the file", 45: "Rebuilt lean",
    46: "Which memory files are live",
    47: "The skill to build first", 48: "The skill on disk", 49: "In practice",
    50: "The refactor that triggers it", 51: "The whole chain",
    52: "The same shape, reused", 53: "More than instructions",
    54: "Scripts and reference, bundled", 55: "Depth, loaded on demand",
    56: "&ldquo;Do not re-derive the steps&rdquo;", 57: "The skill draws the line",
    58: "Which tool for which rule", 59: "Three surfaces", 60: "Firing unprompted",
    61: "What Claude can do alone", 62: "Hands off, overnight", 63: "The six modes",
    64: "All six", 65: "manual", 66: "acceptEdits", 67: "plan and auto",
    68: "dontAsk", 69: "bypassPermissions", 70: "Auto mode", 71: "Waved through",
    72: "Blocked", 73: "Intent vs. correctness", 74: "dontAsk for unattended runs",
    75: "The allow-list, spelled out",
    76: "Rules Claude can&rsquo;t skip", 77: "A policy that held",
    78: "Hooks in settings.json", 79: "The events that matter", 80: "The whole surface",
    81: "The six worth knowing", 82: "permissionDecision", 83: "allow", 84: "deny",
    85: "ask", 86: "defer, and updatedInput", 87: "Exit codes", 88: "0, 1, 2",
    89: "Exit 2 blocks Stop", 90: "Too late to stop the call",
    91: "Events that ignore blocking", 92: "Two patterns worth stealing",
    93: "Guarding Bash", 94: "deny, for the dangerous",
    95: "updatedInput, for the secret", 96: "State across a compact",
    97: "The secret never got through", 98: "Refused outright",
    99: "Work on a schedule", 100: "/schedule", 101: "Plain language, no YAML",
    102: "The same thing on the web", 103: "Nothing to write, nothing to host",
    104: "What a routine bundles", 105: "Created", 106: "Three limits",
    107: "When you need full control", 108: "-p pipes like any tool", 109: "--bare",
    110: "--json-schema", 111: "The whole pipeline", 112: "A clean array back",
    113: "Resume by session ID", 114: "Two scripts, one session", 115: "The Agent SDK",
    116: "Inside your own app",
    117: "Every pull request reviewed", 118: "The managed path", 119: "Turning it on",
    120: "Pick the repos", 121: "Set up", 122: "A finding, inline",
    123: "The finding itself", 124: "The tidy summary", 125: "Fix it locally",
    126: "When you need custom CI", 127: "Claude writes the workflow",
    128: "/install-github-app", 129: "Pick a repository", 130: "The app&rsquo;s permissions",
    131: "Every input", 132: "@claude, on a PR", 133: "Interactive mode",
    134: "The daily rollup", 135: "Watchable, like any workflow",
    136: "Where the tuning lives",
    137: "Trust a run you didn&rsquo;t watch", 138: "The gate, firing",
    139: "Verify more when you watched less", 140: "Check the current lists",
    141: "The loop closed itself", 142: "Don&rsquo;t skim the change",
    143: "What the summary didn&rsquo;t say", 144: "Make the tests the gate",
    145: "Two hooks", 146: "Stop", 147: "Stop and PostToolUse",
    148: "A cheap second opinion", 149: "Cold eyes",
    150: "Share your setup", 151: "One marketplace, once",
    152: "What it will install", 153: "Installed", 154: "Installing a plugin",
    155: "Add a marketplace", 156: "Read before you install", 157: "Discover",
    158: "What it added", 159: "Two tracks", 160: "The community list",
    161: "How components combine", 162: "Hooks stack", 163: "A hook from a plugin",
    164: "The &ldquo;agent&rdquo; key", 165: "The promoted sub-agent",
    166: "Everything it added, with costs", 167: "One skill&rsquo;s cost",
    168: "Authoring your own", 169: "Manifest and conventions", 170: "What&rsquo;s inside",
    171: "plugin.json", 172: "Namespaced",
}


def esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def fig(n: int) -> str:
    m = man[n]
    cap = f"Figure {n} &middot; {m['timestamp']} &mdash; {esc(m['caption_hint'])}"
    return figure_slide(HEADLINES[n], b64img(FIGS / m["filename"]), cap,
                        f"Figure {n}: {esc(m['caption_hint'])[:140]}")


def section(kicker: str, title: str, sub: str) -> str:
    return slide(
        f'        <div class="title">\n'
        f'          <div class="kicker">{kicker}</div>\n'
        f"          <h1>{title}</h1>\n"
        f'          <div class="subtitle">{sub}</div>\n'
        f"        </div>", "title")


def big(num: str, label: str, sub: str) -> str:
    return slide(
        f'        <div class="title">\n'
        f'          <h1 style="font-size:4.6em;margin:0;">{num}</h1>\n'
        f'          <div class="subtitle" style="font-size:1.25em;">{label}</div>\n'
        f'          <div class="authors" style="font-size:.6em;margin-top:.9em;">{sub}</div>\n'
        f"        </div>", "title")


def quote(text: str, attrib: str) -> str:
    return slide(
        f'        <div class="quote">{text}</div>\n'
        f'        <div class="attrib">{attrib}</div>')


def bullets(head: str, items: list[str]) -> str:
    li = "\n".join(f"          <li>{i}</li>" for i in items)
    return slide(f"        <h2>{head}</h2>\n        <ul>\n{li}\n        </ul>")


S: list[str] = []

S.append(slide(
    '        <div class="title">\n'
    '          <div class="kicker">Claude Code in Action</div>\n'
    "          <h1>Steering, Guardrails<br/>and Automation</h1>\n"
    '          <div class="subtitle">Nine lessons, 27 minutes, 172 screens</div>\n'
    '          <div class="authors">Anthropic&rsquo;s <em>Claude Code in Action</em> course<br/>'
    "On-screen artifacts by Lewis Menelaws</div>\n"
    '          <div class="source">From a 13m30s 2&times; screen-capture of nine consecutive '
    "lessons, merged with the written companion text</div>\n"
    "        </div>", "title"))

S.append(bullets("Where this goes", [
    "<strong>Steer</strong> a long session &mdash; plan, compact, rewind, goal, worktrees",
    "<strong>Write</strong> a CLAUDE.md that is actually followed",
    "<strong>Package</strong> repeated procedures as verification skills",
    "<strong>Decide once</strong> what Claude may run, with permission modes",
    "<strong>Enforce</strong> the rules that matter, with hooks",
    "<strong>Hand off</strong> the work &mdash; routines, headless, GitHub Actions",
    "<strong>Verify</strong> what you did not watch, and <strong>share</strong> the setup",
]))

# ---------------------------------------------------------------- Lesson 1
S.append(section("Lesson 1", "Steering Long Sessions",
                 "Scope the work before Claude starts &middot; steer it while it runs"))
S += [fig(n) for n in range(1, 7)]
S.append(quote("It&rsquo;s much faster to iterate over a plan than it is "
               "to simply hope for the best.", "On reading the plan before you run it"))
S += [fig(n) for n in range(7, 11)]
S.append(bullets("Compact is a steering wheel", [
    "It summarizes the conversation, makes the summary the new context, and "
    "<strong>deletes the old messages</strong>",
    "The risk: something important gets dropped and Claude drifts",
    "So never run <code>/compact</code> bare &mdash; append what to keep",
    "<code>/compact Focus on the --version flag implementation</code>",
]))
S += [fig(n) for n in range(11, 16)]
S.append(bullets("Every prompt is a checkpoint", [
    "Double-tap <strong>escape</strong> on an empty prompt to open the rewind menu",
    "Restore <strong>code</strong>, <strong>conversation</strong>, or both",
    "<strong>Summarize from here</strong> &mdash; compress the side conversation you just had",
    "<strong>Summarize up to here</strong> &mdash; compress the long setup, keep the implementation",
]))
S += [fig(n) for n in range(16, 20)]
S.append(bullets("goal and loop", [
    "<code>/goal</code> sets a completion condition and keeps working across turns "
    "until a fast evaluator confirms it",
    "The evaluator <strong>only reads the transcript</strong> &mdash; so the condition "
    "must be checkable from output Claude actually produces",
    "<code>/goal clear</code> cancels it",
    "<code>/loop</code> re-runs a prompt on an interval to watch external state; "
    "escape stops it",
]))
S += [fig(n) for n in range(20, 25)]
S.append(bullets("Steering, in five moves", [
    "Scope your work first, then steer",
    "Direct your compaction so the summary keeps what matters",
    "Use the rewind menu to course correct",
    "Set a goal when you can describe <em>done</em> better than the steps",
    "Run parallel work in worktrees",
]))

# ---------------------------------------------------------------- Lesson 2
S.append(section("Lesson 2", "A CLAUDE.md That Follows",
                 "Guidance, not enforced configuration"))
S += [fig(n) for n in range(25, 33)]
S.append(quote("That&rsquo;s not a bug in Claude. It&rsquo;s how the file works.",
               "Every line competes with every other line for attention"))
S.append(big("4", "locations, all loaded at launch",
             "Managed policy &middot; User &middot; Project &middot; Local &mdash; "
             "nothing gets dropped, and org policy is always in play"))
S += [fig(n) for n in range(33, 40)]
S.append(bullets("Phrasing is what makes a rule stick", [
    "<strong>Be specific and checkable.</strong> Not &ldquo;follow best practices&rdquo; &mdash; "
    "&ldquo;put new API routes in <code>src/api/handlers</code>, one per file&rdquo;",
    "<strong>Name the replacement.</strong> Not &ldquo;don&rsquo;t use default exports&rdquo; &mdash; "
    "&ldquo;use named exports, not default exports&rdquo;",
    "<strong>Emphasis is a budget.</strong> Spend IMPORTANT on two or three rules; "
    "if everything shouts, nothing stands out",
    "<strong>Imports organize, they don&rsquo;t shrink.</strong> "
    "<code>@path/to/file.md</code> expands inline at launch",
]))
S += [fig(n) for n in range(40, 47)]
S.append(quote("The leaner the file, the more of it Claude follows.",
               "Treat CLAUDE.md like production code &mdash; if you can&rsquo;t justify a line, delete it"))

# ---------------------------------------------------------------- Lesson 3
S.append(section("Lesson 3", "Verification Skills",
                 "If there is one skill worth building first, this is it"))
S += [fig(n) for n in range(47, 53)]
S.append(bullets("The chain, once the description matches", [
    "Runs the test suite",
    "Reads the diff",
    "Checks that no test was weakened just to make things pass",
    "Reports pass or fail, with the evidence attached",
    "<strong>&mdash; and none of it depends on you remembering to ask</strong>",
]))
S.append(quote("Done isn&rsquo;t &ldquo;the code looks right.&rdquo; Done is the gates "
               "being run and observed, with the results stated explicitly.",
               "Why a green test run is not enough on its own"))
S += [fig(n) for n in range(53, 61)]

# ---------------------------------------------------------------- Lesson 4
S.append(section("Lesson 4", "Permission Modes",
                 "Decide once what Claude may run without asking"))
S += [fig(n) for n in range(61, 64)]
S.append(big("6", "permission modes",
             "manual &middot; acceptEdits &middot; plan &middot; auto &middot; dontAsk &middot; "
             "bypassPermissions &mdash; shift-tab cycles the everyday four"))
S += [fig(n) for n in range(64, 73)]
S.append(quote("The classifier waves it through, because broken isn&rsquo;t dangerous.",
               "Auto mode guards intent, never correctness"))
S.append(bullets("So pair the two", [
    "<strong>Auto mode</strong> watches what Claude is <em>trying to do</em>, before each action",
    "<strong>A stop hook</strong> confirms the code actually <em>runs</em>, after Claude finishes",
    "One guards intent, the other guards correctness",
    "<strong>dontAsk</strong> for anything unattended &mdash; CI, scheduled jobs, overnight batches",
    "<strong>bypassPermissions</strong> only inside an isolated container or VM",
]))
S += [fig(n) for n in range(73, 76)]

# ---------------------------------------------------------------- Lesson 5
S.append(section("Lesson 5", "Hooks",
                 "Deterministic code at a fixed point in the loop"))
S.append(quote("It turns a rule from &ldquo;Claude usually listens&rdquo; "
               "into &ldquo;Claude can&rsquo;t skip it.&rdquo;",
               "The whole pitch for hooks"))
S += [fig(n) for n in range(76, 80)]
S.append(big("~30", "hook events in a session",
             "You will reach for six: PreToolUse &middot; PostToolUse &middot; Stop &middot; "
             "Pre/PostCompact &middot; InstructionsLoaded &middot; SessionStart"))
S += [fig(n) for n in range(80, 87)]
S.append(bullets("Talking back from PreToolUse", [
    "Print JSON, exit 0, and set <code>permissionDecision</code>",
    "<code>allow</code> &mdash; let the call through",
    "<code>deny</code> &mdash; stop the call",
    "<code>ask</code> &mdash; hand it back to the user",
    "<code>defer</code> &mdash; only for non-interactive <code>-p</code> runs",
    "<code>updatedInput</code> rewrites the call instead of blocking it &mdash; but it "
    "<strong>replaces the whole input object</strong>, so echo back what you aren&rsquo;t changing",
]))
S += [fig(n) for n in range(87, 89)]
S.append(big("2", "is the blocking exit code",
             "0 succeeds &middot; <strong>1 feels like an error but does not block</strong> &middot; "
             "2 blocks and feeds stderr back to Claude &mdash; and can even block Stop"))
S += [fig(n) for n in range(89, 93)]
S.append(quote("The command still ran. The work still got done. "
               "But the secret never made it through.",
               "Redacting with updatedInput, instead of denying"))
S += [fig(n) for n in range(93, 99)]

# ---------------------------------------------------------------- Lesson 6
S.append(section("Lesson 6", "Routines and Headless Mode",
                 "A spectrum, from building nothing to building it all"))
S.append(bullets("The spectrum", [
    "<strong>Routines</strong> &mdash; a saved prompt, repo and connectors, run on "
    "Anthropic&rsquo;s infrastructure",
    "<strong>Headless mode</strong> (<code>-p</code>) &mdash; Claude Code as a one-shot "
    "shell tool inside your own pipeline",
    "<strong><code>--bare</code></strong> &mdash; deterministic mode, for CI that needs "
    "the same result every run",
    "<strong>The Agent SDK</strong> &mdash; Claude Code as a library inside your own product",
]))
S += [fig(n) for n in range(99, 106)]
S.append(big("1 / hour", "is as often as a routine can run",
             "Research preview &middot; a fresh clone of your default branch each run &middot; "
             "pushes only to <code>claude/</code>-prefixed branches"))
S += [fig(n) for n in range(106, 117)]
S.append(quote("Start with routines. Drop down the spectrum only when the job "
               "actually needs the extra control.", "Which one to reach for"))

# ---------------------------------------------------------------- Lesson 7
S.append(section("Lesson 7", "GitHub Actions and Code Review",
                 "The pull request is where the busywork lives"))
S += [fig(n) for n in range(117, 125)]
S.append(quote("It never approves or blocks the PR. The judgment call stays with a human.",
               "What the managed Code Review service will not do"))
S.append(bullets("Managed service, or the action?", [
    "<strong>Code Review</strong> &mdash; Anthropic-hosted, posts ranked inline findings by "
    "severity, analyzes the diff against the <em>full</em> codebase",
    "No approve, no block, <strong>no managed autofix</strong> &mdash; apply findings locally "
    "with <code>/code-review --fix</code>",
    "<strong>The action</strong> (<code>anthropics/claude-code-action@v1</code>) is for when "
    "the job is more than review",
    "<code>/install-github-app</code> to set it up &mdash; repo admin required",
]))
S += [fig(n) for n in range(125, 137)]

# ---------------------------------------------------------------- Lesson 8
S.append(section("Lesson 8", "Verifying Unsupervised Runs",
                 "Verify in proportion to the rope you gave the run"))
S += [fig(n) for n in range(137, 144)]
S.append(quote("A clean write-up is not proof of clean code.",
               "Start with the diff, not with Claude&rsquo;s summary of it"))
S += [fig(n) for n in range(144, 150)]
S.append(bullets("Make the check as serious as the run was unsupervised", [
    "Read the diff yourself &mdash; <code>/code-review</code>, then <code>git diff</code>",
    "Turn the tests into a hook that <strong>gates the turn</strong> (exit 2)",
    "Verify headless runs by their JSON result and exit code",
    "Get a <strong>cold second opinion</strong> from a fresh sub-agent on anything that matters",
]))

# ---------------------------------------------------------------- Lesson 9
S.append(section("Lesson 9", "Plugins",
                 "One installable unit &mdash; and one you should read first"))
S += [fig(n) for n in range(150, 157)]
S.append(quote("That&rsquo;s not a reason to avoid plugins. It&rsquo;s a reason to look first.",
               "A plugin runs code on your machine, with your privileges"))
S += [fig(n) for n in range(157, 169)]
S.append(bullets("Packaging your own", [
    "Same <code>.claude</code> shape you already use &mdash; one folder per skill, one "
    "markdown file per sub-agent under <code>agents</code>",
    "<code>hooks/hooks.json</code> and <code>.mcp.json</code> at the plugin root",
    "An optional manifest at <code>.claude-plugin/plugin.json</code>",
    "<strong>Name is the only required field</strong>, and it namespaces everything as "
    "<code>company-name:skill-name</code>",
]))
S += [fig(n) for n in range(169, 173)]

# ---------------------------------------------------------------- Close
S.append(bullets("The through-line", [
    "<strong>CLAUDE.md</strong> for conventions &mdash; guidance Claude usually follows",
    "<strong>Skills</strong> for procedures tied to a task &mdash; loaded only when needed",
    "<strong>Hooks</strong> for rules that must not be skippable &mdash; code that actually runs",
    "<strong>Permission modes</strong> to decide once what runs without you",
    "<strong>Routines, headless and the action</strong> to hand the work off entirely",
    "<strong>Verification</strong> in proportion to how little you watched",
]))
S.append(quote("Do that, and &ldquo;Claude did it while I wasn&rsquo;t looking&rdquo; "
               "no longer takes faith.", "Lesson 8, on unsupervised runs"))
S.append(slide(
    '        <div class="title">\n'
    "          <h1>Sources</h1>\n"
    '          <div class="authors" style="font-size:.62em;">'
    "<code>Claude_Code_in_Action_20261020_175350.mp4</code> &mdash; 13m&nbsp;30s at "
    "1920&times;1080, a 2&times; capture of nine consecutive lessons.<br/>"
    "Audio slowed to 1&times; with <code>atempo</code>, then transcribed with "
    "faster-whisper <code>large-v3-turbo</code>; frames sampled at one per second of content.<br/><br/>"
    "Merged with the written companion <code>Claude_Code_in_Action_Text.md</code>. "
    "172 figures, each used once.</div>\n"
    "        </div>", "title"))

OUT = OUT_DIR / f"Claude_Code_In_Action_{len(S)}_SLIDES.html"
build_html("Claude Code in Action", S,
           "Claude Code in Action &middot; 9 lessons &middot; 172 figures", OUT)
