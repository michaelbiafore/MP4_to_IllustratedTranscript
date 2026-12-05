# -*- coding: utf-8 -*-
"""Synopses for every section and subsection of Kane's CCAR-F course, sections 2-12.

Keyed by (section number, exact heading text as it appears in the transcript markdown).
Value: (synopsis, [Test-4 question ids this subsection would have answered]).
"""

SYN = {
# ---------------------------------------------------------------- SECTION 02
("02", "Section Overview"): ("""Three ways to run Claude, the four-step agentic loop, and the
choice between a fixed path and the model's own. The operative idea introduced here and tested
everywhere after it: **your code runs the loop**, and `stop_reason` — never a phrase in Claude's
text — decides what it does next.""", []),

("02", "What You Are Actually Running"): ("""The Claude Code CLI, the Agent SDK and the Client SDK
differ in how much of the loop they write for you; with the Client SDK **you write the tool loop
yourself**. Permissions are enforced by Claude Code, not by the model, in the order deny → ask →
allow, so changing the prompt changes what Claude *tries*, never what it is *allowed* to do. Your
own tools travel in the request's `tools` array as name, description and input schema.""", ["Q27"]),

("02", "The Four Steps Of The Loop"): ("""**The title is the mechanism: send, inspect, run the
tools, send the results back — and step three is yours.** *"Claude only asks for the call and your
code does the lookup… Server tools are different because they run on Anthropic side"* — the
caller/server split, stated as a labelled step. The return path is exact: append Claude's response
as an `assistant` message, then the `tool_result` as a **user** message carrying the matching
`tool_use_id`. The API keeps nothing between calls, so the whole history goes back every turn, and
parallel results return together in one message before any text.""", ["Q27"]),

("02", "Stop Reasons, Not Stop Phrases"): ("""Read `stop_reason`, never a word in Claude's text:
`tool_use` means run the tool and continue, `end_turn` means the turn is done. A phrase check, an
any-text check and a turn cap all fail, and `max_tokens`, `pause_turn`, `refusal` and
context-window-exceeded each mean the answer is **incomplete**, not finished. `maxTurns` and
`maxBudgetUSD` are safety limits that say nothing about whether the work is done.""", ["Q27"]),

("02", "A Fixed Path Or The Model's Own Path"): ("""In a workflow your code sets the path; in an
agent the model chooses its own steps. Use prompt chaining when you already know the steps, and an
agent only when nobody can write the steps before the work starts. Start with the simplest thing
that works and add structure only when it clearly helps.""", []),

("02", "Dependency Decides How You Split"): ("""Dependency, not size, decides the split:
independent parts run in parallel, dependent steps run in order. Sectioning runs the independent
parts separately and merges them in your own code — review each file first, then run a cross-file
pass. After two failed corrections, `/clear` and write a better prompt rather than adding a
third.""", []),

("02", "[Hands-On Demo] Build A Loop That Calls A Tool And Feeds The Result Back-Part 1"): ("""Builds
the four-step loop by hand around one `get_order_status` tool, and deliberately sends a
`tool_result` whose `tool_use_id` matches nothing — the API rejects the request before Claude ever
sees it. Worth reading as the concrete form of the loop every later section assumes.""", ["Q27"]),

("02", "[Hands-On Demo] Build A Loop That Calls A Tool And Feeds The Result Back-Part 2"): ("""Runs
it, and makes the structural point: retries, timeouts and an iteration cap sit *around* the four
steps rather than replacing them. When your function fails, set `isError` on the `tool_result` so
Claude knows the lookup did not work. The SDK's tool runner automates exactly this loop.""", []),

("02", "[Hands-On Demo] Split One Big Review Into Three Passes, One Call Each - Part 1"): ("""Replaces
one prompt that asks for bugs, security problems and slow code at once with three calls of one job
each. Sets up the pattern that Section 5 turns into parallel subagents.""", []),

("02", "[Hands-On Demo] Split One Big Review Into Three Passes, One Call Each - Part 2"): ("""Each
pass reports only its own job and **your own code** merges the report and drops repeats — no model
runs in the merge step, so the same inputs give the same report every time. You pay more input
tokens and gain a pass you can add or change without touching the others.""", []),

("02", "Section Recap"): ("""The whole section in one list: three runtimes, permissions enforced
outside the model, the four-step loop, `tool_use`/`tool_result` pairing by id, `stop_reason` over
stop phrases, workflow versus agent, and dependency-driven splitting.""", []),

("02", "Key Takeaways"): ("""The compressed table. Two rows decide exam questions on their own:
**the API is stateless**, so your code resends the whole conversation each turn; and **`tool_use`
and `tool_result` pair by id**, with a mismatched id rejected before Claude sees it.""", ["Q27"]),

# ---------------------------------------------------------------- SECTION 03
("03", "Section Overview"): ("""How to design a tool so the model uses it correctly: the three
fields every definition shares, a schema that does not invite invention, descriptions that decide
selection, one job per tool, `tool_choice`, and two error channels. Design the *failure* as
deliberately as the success.""", []),

("03", "The Shape Every Definition Shares"): ("""Every tool definition — MCP or Claude API — is three
parts and no more: **identity** (`name`), **capability** (`description`) and **invocation** (the
input schema). The API spells it `input_schema`, MCP spells it `inputSchema`. Nothing in a
definition refers to code: it is a description the model reads, which is why a tool can exist
without an implementation. Namespace names by service and put units in parameter names
(`amount_cents`).""", ["Q21"]),

("03", "A Schema That Does Not Invite Invention"): ("""A required field the source cannot fill
invites Claude to make a value up — make it optional or nullable, and give an enum an *unclear* and
an *other* value with a detail field. Then the line that decides a whole family of exam questions:
**"Strict `tool_use` makes sure that the data has the right structure. It doesn't make sure that
the data is right."** A schema catches a missing field or a wrong type; it does not catch errors of
meaning, **so your code checks the meaning**.""", ["Q47"]),

("03", "The Description Decides What Gets Called"): ("""Claude picks a tool by reading its
description, so a short one makes selection unreliable. A good description names the **boundaries**
— when to use this tool and when to use another — not just what the tool does; Anthropic recommends
three or four sentences, more for a complex tool. Fix a wrong tool choice in the description, never
by forcing the call.""", []),

("03", "One Tool, One Job"): ("""Split a tool when its jobs take different inputs and return
different results, and give each a contract; group actions on the same object under one tool with
an action parameter. Build the tool around the agent's task, not around an API endpoint, and return
only the fields the next step needs so the context stays small.""", []),

("03", "Taking The Choice Out Of The Model's Hands"): ("""`tool_choice` has four values — `auto`
(the default whenever tools are supplied), `any`, a named tool, and `none`. Forcing a named tool
guarantees the call and is how an extraction is made to happen, but **a forced call skips
thinking**, so when the model must reason first use `auto` and name the tool in the prompt. Where
forcing does not fit, `auto` plus strict tool use or structured outputs gets you the same
guarantee.""", ["Q21"]),

("03", "Two Error Channels, One Rule"): ("""MCP has two error channels — protocol errors and errors
*inside* the result — and the choice decides whether Claude ever sees the failure. Report a bad
input or a failed API call inside the result with `isError: true` (`is_error` in the Claude API) so
the model can correct itself. **A search that finds nothing is a valid empty result, not an
error.**""", []),

("03", "Errors The Agent Can Act On"): ("""A good error says what went wrong *and what to try
next*. Retry a transient error with the same input, but only when a second run has no extra effect;
correct the input after a validation error; and name the cause, because one error code can have
several. `errorCategory` and `isRetryable` are your own convention, not MCP fields.""", []),

("03", "[Hands-On Demo] Split A Generic Tool Into Three - Part 1"): ("""Takes one `analyze_document`
tool doing three jobs and splits it into three, then sets up a test of which tool the model picks
from short descriptions versus full ones.""", []),

("03", "[Hands-On Demo] Split A Generic Tool Into Three - Part 2"): ("""Runs the comparison: with
one generic tool the name never tells you which job ran, and with three the model's pick becomes
testable in one line of code. Each tool requires only what its job needs, so a verify call always
carries a claim.""", []),

("03", "Section Recap"): ("""The section as a list: three definition parts, namespacing, schemas
that resist invention, descriptions as the selection mechanism, split-versus-group, `tool_choice`,
and the two error channels.""", []),

("03", "Key Takeaways"): ("""The compressed table. The row that travels furthest: **`strict: true`
guarantees schema-valid data, not correct data — check sums in code.**""", ["Q47"]),

# ---------------------------------------------------------------- SECTION 04
("04", "Section Overview"): ("""Bringing tools in from an MCP server and from Claude Code's
built-in set: configuration scope, credentials, discovery, and the Grep/Glob/Read/Write/Edit
distinctions.""", []),

("04", "Project, User, Local Where Configuration Lives"): ("""Scope decides who gets the server:
**local** is the default and is yours alone in one project, **project** puts it in `.mcp.json`
under version control so the whole team gets it, and **user** keeps it on your machine across
projects. Under `-p` and the Agent SDK, project servers load without an approval prompt. When a
command file and a skill share a name, the skill wins.""", []),

("04", "Credentials, Discovery, And Resources"): ("""Write `${VAR}` in `.mcp.json` and keep the real
token on each machine — without a default an unset variable stays in the file as literal text, and
a remote server can receive a credential as empty with no warning. Tool Search loads a tool's full
definition only when it is needed; a resource catalog saves Claude exploratory calls.""", []),

("04", "Grep Or Glob, And When Your Own Tool Wins"): ("""**Grep searches inside files, Glob matches
file names** — the distinction the exam tests directly. Grep returns paths by default with a
content mode for matching lines, and skips what `.gitignore` covers; Glob does not skip them. Your
own MCP tool wins only if its description starts with the words Claude would search for.""", []),

("04", "Read, Write, Edit Whole File Or One Piece"): ("""`Edit` changes one piece, `Write` replaces
the whole file. The `old_string` must match exactly and appear exactly once — when it appears twice
use a longer string with surrounding context or `replace_all`. After a partial view Claude must
read the whole file before writing it.""", []),

("04", "Building A Picture Of Code You Have Never Seen"): ("""Read only what the change needs so the
context stays small: start from one known fact, Grep for the entry point, then follow imports from
file to file. A re-export can hide call sites under another name, so search every exported
name.""", []),

("04", "[Hands On Demo] Add A Server To .mcp.json And Share It - Part 1"): ("""Writes a small MCP
refund server with one tool, deliberately returning bare error codes that the next demo
replaces.""", []),

("04", "[Hands On Demo] Add A Server To .mcp.json And Share It - Part 2"): ("""`claude mcp add` with
project scope writes `.mcp.json`; Claude Code asks for approval, starts the server and reads its
tool list. Commit the file and the whole team gets the same server — the permission mode is the
session's, and the server has no say in it.""", []),

("04", "[Hands-On Demo] Return A Classified Error From The Server You Just Shared - 1"): ("""Replaces
`"Refund failed. ERR_4021."` with a classified error, so the failure carries a category, whether a
retry can help, and a plain-words reason.""", []),

("04", "[Hands-On Demo] Return A Classified Error From The Server You Just Shared - 2"): ("""Same
refusal, different failure: before, the code came back inside a *successful* result and the agent
had to guess; now the result is marked as an error and carries three fields the agent can act
on. The protocol gives you the flag — you design what goes inside it.""", []),

("04", "[Hands-On Demo] Trace One Function Across A Codebase - Part 1"): ("""Sets up the question
every onboarding task is: if I change this function, what breaks? Uses only the built-in search and
read tools.""", []),

("04", "[Hands-On Demo] Trace One Function Across A Codebase - Part 2"): ("""The agent searches,
reads the files the search pointed at, and separates calls from mentions from a name that only
looks the same. Keep one rule: a Grep pattern is a **regular expression**, so escape a dot or a
bracket when you mean the character.""", []),

("04", "Section Recap"): ("""Scope, credentials, discovery, Grep versus Glob, Edit versus Write, and
reading the minimum when exploring unfamiliar code.""", []),

("04", "Key Takeaways"): ("""The compressed table — the two rows most likely to decide a question
are **Grep and Glob are not interchangeable** and **`Edit` versus `Write`** with the
exactly-once rule.""", []),

# ---------------------------------------------------------------- SECTION 05
("05", "Section Overview"): ("""A coordinator splits work across subagents: what a subagent starts
with, how it is defined, why every message goes through the hub, how to run them in parallel
without duplicate output, and what to do when one fails.""", []),

("05", "A Subagent Starts Fresh And Returns One Message"): ("""**A normal subagent does not inherit
the parent's conversation or its tool results, so "its prompt must carry everything."** The worked
example is the shape of a whole class of exam questions: a parent spends ten turns finding a file,
an error and a cause, then writes only *"Fix the failing test"* — and the subagent knows none of
it. A **fork** is the one exception, inheriting the whole conversation. Only the final message
comes back, which is what keeps the parent's context small; ask for it in a structured format with
each finding's source.""", ["Q48"]),

("05", "Defining A Subagent And Naming Its Tools"): ("""An AgentDefinition holds a description, a
system prompt and a tool list; give each subagent only the tools its role needs. Name every tool
**exactly** — a close name is not a match and gives no warning. Claude starts subagents through the
`agent` tool, which a deny rule can block outright.""", []),

("05", "Every Message Goes Through The Coordinator"): ("""Hub-and-spoke is a design choice, not a
platform constraint: the coordinator splits the task, hands out the parts and merges the results,
and a subagent only talks to another directly if you give it a send-message tool. **Subtasks that
are too narrow leave gaps even when every subagent succeeds** — so have the coordinator enumerate
the whole space first, then partition it.""", []),

("05", "Run Them In Parallel Without Duplicate Output"): ("""Several `agent` calls in one response
start their subagents at the same time. Duplicate findings are a **scoping** failure: give each
subagent its own scope and tell it what the others cover. On a re-review, **pass the earlier
findings in** and ask only for new or still-open problems.""", ["Q48"]),

("05", "The Reviewer Needs A Fresh Context"): ("""A reviewer that has seen the reasoning behind the
work cannot judge it — so a normal subagent reviews, and a fork (which inherits the conversation)
does not. Give the reviewer explicit criteria such as a spec, tell it to skip style, and prefer a
check that returns pass or fail.""", []),

("05", "When A Subagent Fails"): ("""**Never report a failure as an empty success**, and never stop
the whole run. A failure report carries the type, what was tried, any partial results, and the
options; fix what you can where the failure happened and escalate only the rest. Mark coverage in
the final report so a reader sees which parts are well supported and where the gaps are.""", []),

("05", "[Hands-On Demo] Build A Coordinator With Two Restricted Subagents - Part 1"): ("""Writes two
subagent definitions — a reader and a refunder — each with its own short tool list.""", []),

("05", "[Hands-On Demo] Build A Coordinator With Two Restricted Subagents - Part 2"): ("""Claude Code
enforces the tool lists; the prompt does not have to. Two rules: write the `tools` line in every
subagent file or it inherits everything, and name an MCP tool by its full
`mcp__server__tool` name.""", []),

("05", "[Hands On Demo] Run Three Subagents In Parallel And Merge The Findings - Part 1"): ("""Turns
Section 2's three sequential review passes into three subagents running at once.""", []),

("05", "[Hands On Demo] Run Three Subagents In Parallel And Merge The Findings - Part 2"): ("""The
coordinator never sees the file — only three short reports, which is what keeps its context small.
Two rules: give each worker its own scope, and **merge in code**, so the same three files always
produce the same report.""", []),

("05", "Section Recap"): ("""Fresh contexts, definitions and tool lists, the hub, parallelism and
scoping, fresh-context review, and failure reporting.""", []),

("05", "Key Takeaways"): ("""The compressed table. The row that generalises furthest: **a subagent
starts empty and returns one message**, so whatever it needs must be written into the prompt the
coordinator sends.""", ["Q48"]),

# ---------------------------------------------------------------- SECTION 06
("06", "Section Overview"): ("""Hooks and session control: why a hook is different in kind from an
instruction, which hook event blocks and which reshapes, and how to continue, resume or fork a
session.""", []),

("06", "A Hook Always Fires, An Instruction Only Asks"): ("""**The title is the rule.** A prompt
instruction can be ignored; a hook runs your own code every time its event fires, so the rule
holds regardless of what the model decides. Command and HTTP handlers decide in code, prompt and
agent handlers ask a model. Set `onFailure` to block so the action stops when the hook itself
fails.""", []),

("06", "PreToolUse Blocks, PostToolUse Reshapes"): ("""**Only `PreToolUse` can stop a call** — and it
can deny one even when an allow rule matches. `PostToolUse` cannot undo anything; it changes what
Claude reads, which makes it the place to normalise results from different tools. A denial should
carry its reason, because the reason is what tells the agent what to do next.""", []),

("06", "Resume, Continue, And The Session ID"): ("""`--continue` opens the most recent session in
this directory; `--resume` opens one specific session by name or session ID. Sessions created with
`-p` or the Agent SDK do not appear in the picker — save the `session_id` from the result message,
which is present after a success *and* after an error. **A resumed session restores the
conversation, not the files**, so tell it which files changed since.""", []),

("06", "Forking, And Knowing When To Start Clean"): ("""A fork starts from a copy of the
conversation with its own id, which is how you try two approaches from one shared analysis — but a
fork copies the conversation, not the files, so give each fork its own folder. Resume while the
tool results are still true; when they are stale, start fresh with a written summary.""", []),

("06", "[Hands-On Demo] Block A Refund Over $500 With A PreToolUse Hook - Part 1"): ("""Builds the
hook that reads the refund amount before the call runs, with an `escalate_to_human` tool as the
alternative path.""", []),

("06", "[Hands-On Demo] Block A Refund Over $500 With A PreToolUse Hook - Part 2"): ("""`/hooks`
shows what actually loaded before you ask Claude anything. The agent not only stopped at the $900
refund but declined to retry and declined to split it — behaviour taken from the **text of the
denial**, not from the prompt. A hook blocks only if it answers in time; check its timeout.""", []),

("06", "Section Recap"): ("""Hooks versus instructions, Pre versus Post, and continue / resume /
fork.""", []),

("06", "Key Takeaways"): ("""The compressed table — **a hook runs, an instruction only asks** is the
row that decides any question about guaranteeing a step.""", []),

# ---------------------------------------------------------------- SECTION 07
("07", "Section Overview"): ("""Where each instruction goes so Claude actually reads it: `CLAUDE.md`
placement, when a scoped rule loads, why a correct instruction still gets ignored, and skills versus
memory files versus commands.""", []),

("07", "Where You Put A CLAUDE.md Decides Who Gets It"): ("""Team standards go in the project
`CLAUDE.md`, personal preferences in your own home-directory file, and **a `CLAUDE.md` in a
subdirectory holds the instructions for that one folder**. An `@path` import organises but saves no
context — the imported file loads with its parent. A teammate who declines the external-import
dialog never sees those standards and is never asked again.""", ["Q19"]),

("07", "When A Rule Actually Loads"): ("""**The title is the question, and the answer is the one
piece of implicit loading in Claude Code.** Files in your start folder and every parent load at
launch; **a subdirectory `CLAUDE.md` below the start folder does not — it loads when Claude reads,
writes or edits a file in that subdirectory**, which is how the monorepo saves context. All loaded
files add up and **no file replaces another**. A `.claude/rules/` file with a `paths` glob behaves
the same way, and after `/compact` both reload on next matching use.""", ["Q19"]),

("07", "Why A Correct Instruction Gets Ignored"): ("""A correct rule in the right file still fails
for three reasons: too much context (keep each `CLAUDE.md` under 200 lines), two rules or two tools
that compete, or a file that never loaded. `CLAUDE.md` is **context, not enforced configuration** —
nothing forces Claude to follow it. `/memory` opens your files and `/context all` shows what
actually loaded at launch.""", ["Q19"]),

("07", "SKILL.md Frontmatter The Same Shape Again"): ("""A skill is a `SKILL.md` whose frontmatter
is the same identity/capability shape as a tool definition: Claude reads the **description** to
decide when to load it. `argument-hint` drives autocomplete, `disable-model-invocation: true`
reserves the skill for a person, and a forked skill runs in the background unless
`background: false` makes the turn wait.""", []),

("07", "Granting Tools And Removing Tools"): ("""Two near-identical names, one real difference:
`allowed-tools` **pre-approves** tools for a turn and removes nothing — Claude can still call every
tool and deny rules still win — while `disallowed-tools` genuinely removes tools from the pool
while the skill is active. Review the `allowed-tools` of any skill you did not write before you run
it.""", []),

("07", "Skill Or CLAUDE.md, Skill Or Command"): ("""Facts Claude needs in **every** session go in
`CLAUDE.md`; a procedure you need only sometimes goes in a **skill**; for new work prefer a skill
over a command file because it can carry supporting files. A personal skill with the same name
overrides the team's for you — so keep a personal variant under a different name — and an
enterprise skill overrides both.""", []),

("07", "[Hands-On Demo] Split A 400-Line CLAUDE.md Into Scoped Rules - Part 1"): ("""Sets up a
before/after project to measure two claims: a long `CLAUDE.md` costs context in every session, and
a rule with a `paths` field loads only on a matching file.""", []),

("07", "[Hands-On Demo] Split A 400-Line CLAUDE.md Into Scoped Rules - Part 2"): ("""`/context all`
shows all 400 lines loaded before a word is typed; after the split only the short file and the
unscoped rule load, the testing rule appears when Claude reads a test file, and the migration rule
never loads at all. **Give every rule that is not needed on every task a `paths` field, then check
what loaded.**""", ["Q19"]),

("07", "Section Recap"): ("""Placement, load timing, why instructions get ignored, skill frontmatter,
tool granting, and the skill/memory/command choice.""", []),

("07", "Key Takeaways"): ("""The compressed table. **When a rule actually loads** is the row that
answers a question outright; **an import saves no context** is the one most often got
backwards.""", ["Q19"]),

# ---------------------------------------------------------------- SECTION 08
("08", "Section Overview"): ("""Claude Code in two settings: a live session with you, and a pipeline
with nobody watching. Plan mode, the interview, headless runs, and output a script can parse.""", []),

("08", "Plan First, Or Just Do It"): ("""Plan mode explores and writes a plan while **editing
nothing until you approve** — so a wrong approach costs one message instead of a code rewrite. Plan
first for large changes, several valid approaches, or architecture decisions; use direct execution
for a one-file fix with clear scope. Note the limit that the exam exploits: plan mode is
**read-only exploration of the code**, so it finds how the system works and cannot find a decision
nobody has made yet.""", ["Q50"]),

("08", "Make Claude Ask Before It Builds"): ("""**The title is the answer, and the worked example is
a caching layer.** *"You want to add a cache… But you haven't decided the details yet… Claude
guesses every detail that you haven't decided"* — so **when you do not know exactly what you want,
ask Claude to interview you**, via the built-in `AskUserQuestion` tool. The example questions are
*"What should happen when the price changes in the database? What should happen when the cache
itself is down?"* — invalidation and failure handling. Interview until Claude could write the spec,
write it to `spec.md`, then build from it in a **fresh** session, tests first.""", ["Q50"]),

("08", "Running Without A Human In The Room"): ("""`-p` runs the task and exits; the CI job reads the
exit code, where 0 is success. Because nobody can answer a prompt, **a `-p` run denies any call
needing approval and keeps going** — the job does not hang, the tests simply never run — so list
what it needs with `--allowed-tools` first. Without `--bare`, a `-p` run loads the same hooks,
skills, MCP servers and project `CLAUDE.md` as an interactive session; with `--bare` it loads none
of them and you pass context by flag.""", ["Q48"]),

("08", "Output A Script Can Parse"): ("""`--output-format json` makes the run return JSON, but the
review itself is still free text in a `result` field; adding `--json-schema` puts a structured
object in `structured_output`. The lecture runs **exactly the exam's scenario** — a pipeline posting
inline PR comments — and insists the script check things for itself: *"before the script uses
structured output, it checks that the field is there."* The schema fixes the shape of the findings;
everything about their **meaning** is the script's job.""", ["Q47"]),

("08", "[Hands-On Demo] Run One Feature Through Plan Mode, Then Execute - Part 1"): ("""Adds partial
refunds to a small project, starting in plan mode with two failing tests already written.""", []),

("08", "[Hands-On Demo] Run One Feature Through Plan Mode, Then Execute - Part 2"): ("""Changing the
plan took one message; after the edit the same change would mean rewriting the code. Watch the
status bar — in plan mode Claude Code blocks edits, and only after approval does it write.""", []),

("08", "Section Recap"): ("""Plan mode versus direct execution, the interview, headless `-p` runs,
and structured output for scripts.""", []),

("08", "Key Takeaways"): ("""The compressed table. **Make Claude interview you** when you do not yet
know what you want — then build from the spec in a fresh session.""", ["Q50"]),

# ---------------------------------------------------------------- SECTION 09
("09", "Section Overview"): ("""Writing prompts that are clear and testable: positive instructions,
criteria the model can apply, severity defined by example, and few-shot examples aimed at the hard
cases.""", []),

("09", "Say What To Do, Not What To Avoid"): ("""Replace a vague instruction with an explicit
criterion the model can **test**, and state the scope you want, because current models read prompts
literally. Apply the **colleague test**: if a colleague would be confused, Claude will be. Give the
reason behind a rule so Claude can handle cases you never listed.""", []),

("09", "Criteria The Model Can Apply"): ("""**The whole of the noisy-category question lives here.**
*"False positives cost more than time. They cost trust"* — developers who learn to ignore one
category soon read the accurate security findings less carefully, so **"one noisy category makes
people doubt the categories that work."** The remedy is stated in full: *"Switch off the noisy
category for a while and keep the categories that work. Then fix the prompt… When its findings are
good again, switch the category back on."* Carries one of only four [**exam tips**](#exam-tips) in the course,
ending *"The guide also prefers these criteria over filtering findings by confidence"* — and note
that the course's own confidence option **drops** the weak findings in a second step rather than
showing scores to developers.""", ["Q29"]),

("09", "Examples Beat More Instructions"): ("""Three to five short, diverse examples, wrapped in
tags and placed **next to** the instruction rather than instead of it, beat more prose. They are
the right tool for a format or a judgement you can already demonstrate — which is also their limit:
an example communicates a decision that has been made, and cannot make one that has not. The tag syntax the narration never writes is in [Prompt Structure Conventions](#prompt-tags).""",
["Q50"]),

("09", "Examples That Teach Judgment"): ("""Pair an acceptable pattern with a real issue that looks
almost the same — a query built from a fixed internal list against one built from user input — so
the model learns where the line is. One finished example fixes the output shape: location, issue,
severity, suggested fix. An example makes the format more consistent; it does not guarantee
it.""", []),

("09", "[Hands-On Demo] Rewrite A Vague Review Prompt Into Explicit Criteria - Part 1"): ("""Builds
the four-part precise review prompt: problems to report, problems to skip, each severity with a code
example, and one example output line.""", []),

("09", "[Hands-On Demo] Rewrite A Vague Review Prompt Into Explicit Criteria - Part 2"): ("""The
vague prompt scored **0 of 43 lines** against the format checker while still looking like a
reasonable review. Write criteria the model can check, fix the shape of each line, and let your own
code count the findings on every run.""", []),

("09", "Section Recap"): ("""Explicit criteria, positive instructions, the confidence/filter option,
severity by example, switching off a noisy category, and how to choose few-shot examples.""", []),

("09", "Key Takeaways"): ("""The compressed table. **"Switch a noisy category off while you fix it,
because false positives cost trust faster than misses do"** is the sentence that decides the
question outright.""", ["Q29"]),

# ---------------------------------------------------------------- SECTION 10
("10", "Section Overview"): ("""Controlling output with API settings rather than prompt wording:
structured outputs and strict tool use, what the guarantee does not cover, retrying well, making an
extraction check itself, and the Message Batches API.""", []),

("10", "Extraction Through A Schema, And What Guarantees It"): ("""**The extraction pattern, with
the objection answered in one sentence: "Your code never runs record_invoice."** A tool definition
is a `name`, a `description` and an input schema; for extraction the input schema lists the fields
you want, and *"the extracted values sit in the input of that block and your code reads them from
there."* Two further corrections worth holding: a normal tool definition **shows** Claude the schema
but does not force it — the guarantee comes from `strict: true` — and JSON outputs
(`output_config.format`) shape the response itself with no tool at all.""", ["Q21", "Q47"]),

("10", "Retry What A Retry Can Fix"): ("""Retry with **error feedback**: send the original document,
the failed extraction and the exact validation errors, because a general "please try again" tells
Claude nothing. A retry fixes a format or structure error; **it cannot add a fact the document does
not hold** — for that, get the right document or send the case to a person. Tell Claude to return
`null` for a missing field *and* allow null in the schema, or the schema wins and Claude
invents.""", []),

("10", "Make The Extraction Check Itself"): ("""*"A schema catches errors in the structure, not
errors in the meaning"* — so build the check into the output: extract `stated_total` **and**
`calculated_total` with a `conflict_detected` flag, and the mismatch becomes a field your code can
read. The same section introduces the review-quality field: add **`detected_pattern`** to each
finding so you can count dismissals per construct, then **"change your review criteria for that one
pattern, and keep the others as they are."**""", ["Q47", "Q29"]),

("10", "What The Message Batches API Trades Away"): ("""Half the standard price, results within 24
hours, and **no latency guarantee** ([exam tip](#tip-batch)) — so use it for work that can wait and keep anything blocking
synchronous. Requests that never ran expire at no cost. A batch **cannot run your own tools**;
server tools run inside it.""", ["Q21"]),

("10", "Running A Batch Well"): ("""Match each result to its request by **`custom_id`, never by
position** — results come back in any order. Resubmit only the failures, fix an invalid request
before resending, and test the prompt on a sample through the normal Messages API before sending
the full batch.""", []),

("10", "[Hands-On Demo] Extract Invoice Data And Catch A Total That Does Not Add Up - 1"): ("""Three
invoices — one clean, one missing a PO number, one whose line items do not sum to the printed
total — extracted through a JSON schema.""", []),

("10", "[Hands-On Demo] Extract Invoice Data And Catch A Total That Does Not Add Up - 2"): ("""The
schema sets the shape of the answer, not the values: the $1,450 invoice whose items come to $1,430
passes validation and is caught only by the script's own sum. Allow null for a value the document
may not have, tell Claude not to guess, and send missing facts to a person.""", ["Q47"]),

("10", "Section Recap"): ("""Structured outputs and strict tool use, retry with error feedback,
self-checking extractions, and the batch trade-off.""", []),

("10", "Key Takeaways"): ("""The compressed table. **"A prompt asks for a shape; a schema enforces
one"** and **"the schema fixes the shape, never the values"** are the two rows that decide most
questions in this domain.""", ["Q21", "Q47"]),

# ---------------------------------------------------------------- SECTION 11
("11", "Section Overview"): ("""What a long session loses and how to keep what matters: context rot,
placement within a long prompt, facts that must survive summarisation, compaction, and state that
outlives the window.""", []),

("11", "What A Long Session Loses"): ("""**Context rot**: accuracy and recall fall as the context
grows, and the answers get worse *before* the window is full. The symptoms are earlier instructions
forgotten and answers turning general where they once named a specific class. Large tool results
are a main cause — they fill the window with fields the task never uses.""", []),

("11", "Where You Put It Changes What Survives"): ("""Put long documents at the **top** of the
prompt and the question at the **end**, each document wrapped in tags with its content and source.
Models omit findings from the **middle** of a long input, so lead an aggregated input with a summary
of the key findings and give each detailed result its own section header. The document-tag syntax is
in [Prompt Structure Conventions](#prompt-tags).""", []),

("11", "Facts That Must Not Be Summarized"): ("""Amounts, dates, order numbers and statuses belong
in a **case-facts block** sent with every prompt and kept **outside** the summarised history ([exam tip](#tip-case-facts)) —
progressive summarising is what turns an exact $140 into "about $80". Carries an explicit exam tip.
Trim each `tool_result` to the fields the task actually uses.""", []),

("11", "Compaction, And What It Costs You"): ("""Compaction replaces the conversation with a summary,
so early instructions can be lost. Run `/compact` **with a focus** to steer what the summary keeps,
guide the automatic pass with a compact-instructions section in `CLAUDE.md`, and note a
`PreCompact` hook can block it. The full transcript stays on disk.""", []),

("11", "State That Outlives The Context"): ("""Knowledge in the context lives for one conversation;
knowledge in a **file** survives. An agent writes key findings to a scratchpad and reads it before
new questions, the memory tool keeps files between sessions, and for crash recovery each agent
exports state often — because work not written down before the crash is gone.""", []),

("11", "Section Recap"): ("""Context rot, placement, the case-facts block, compaction's cost, and
file-backed state.""", []),

("11", "Key Takeaways"): ("""The compressed table — **degradation starts before the window is
full** is the row that reframes every "the agent forgot" question.""", []),

# ---------------------------------------------------------------- SECTION 12
("12", "Section Overview"): ("""When to hand a case to a person and how far to trust the agent's own
output: escalation triggers, asking instead of guessing, calibrating confidence, measuring accuracy
per segment, and keeping the source with the claim.""", []),

("12", "Three Triggers For Sending A Case To A Human"): ("""Exactly three: **a request for a human,
a policy gap or exception, and no meaningful progress** ([exam tip](#tip-escalation))**.** When a customer explicitly asks for a
person, escalate immediately rather than investigating first; when the agent can fix the issue,
acknowledge the frustration and offer the fix. A case does not have to be *complex* to need a
person, and **a self-reported confidence score does not show how complex a case is**.""", []),

("12", "Asking Instead Of Guessing"): ("""When a lookup returns several matches, **ask for another
identifier** and never resolve it with a heuristic such as "the most recent order". Write explicit
escalation criteria into the system prompt with examples of both outcomes, and run any step that may
need a question where a person can actually answer. A hard system limit needs a hook, because a
prompt instruction can fail.""", ["Q50"]),

("12", "Confidence Is Only A Number Until You Calibrate It"): ("""**A model's self-reported
confidence means nothing until it is checked against a labelled validation set** — only then does a
0.9 threshold correspond to a real error rate. Ask for a score **per field** so a reviewer checks
only the uncertain one. Best-of-N verification is the second signal that does not depend on the
model's self-assessment: run the prompt several times and treat differing outputs as a hallucination
flag.""", ["Q29"]),

("12", "Measuring Accuracy Where It Breaks"): ("""One aggregate metric hides a failing segment — 97%
overall can conceal a document type that fails badly. Analyse accuracy **by document type and by
field** before reducing human review, keep stratified random sampling on the high-confidence
extractions so new error patterns surface, and send low-confidence and self-contradictory documents
to reviewers first.""", []),

("12", "Keeping The Source With The Claim"): ("""A summary that drops the claim-to-source mapping
loses the provenance of every claim, so carry document name, section and a date with each finding
through every aggregation step. A quote plus a source per claim makes the output auditable. API
citations return the exact cited text but **do not combine with structured outputs**.""", []),

("12", "Reporting Conflict, And Choosing A Form"): ("""When two credible sources disagree, **report
both values and name both sources** — the subagent annotates the conflict, the coordinator decides
how to reconcile it. Keep well-established and contested findings in separate sections. Choose the
form by content: a table for financial data, prose for news, a structured list for technical
findings.""", []),

("12", "Section Recap"): ("""Escalation triggers, asking over guessing, calibration, per-segment
accuracy, attribution, and conflict reporting.""", []),

("12", "Key Takeaways"): ("""The compressed table — **"a confidence score is only a number"** is the
row that generalises beyond this domain.""", ["Q29"]),
}

# Test-4 misses, for the index and the badges.
MISSES = {
 "Q19": "Nested <code>CLAUDE.md</code> loads lazily, on access",
 "Q21": "A tool definition is an output schema; nothing executes it",
 "Q27": "Your harness returns the <code>tool_result</code> in a user message",
 "Q29": "Switch off a noisy finding category while you fix it",
 "Q47": "<code>format</code> is an annotation; the caller validates meaning",
 "Q48": "A fresh CI run has no prior findings unless you inject them",
 "Q50": "Undecided requirements call for an interview, not examples",
}
