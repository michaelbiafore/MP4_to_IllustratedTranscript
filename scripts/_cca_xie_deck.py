#!/usr/bin/env python3
"""Build the portable reveal.js deck for Chance Xie's CCA-F exam walkthrough."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _mp4fw_deck_common import b64img, build_html, figure_slide, slide  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "Input" / "20261021_030334_figs_filtered"
USED = set()


def fig(n):
    USED.add(n)
    return b64img(sorted(FIGS.glob(f"*_screen_{n:03d}.jpg"))[0])


S = []

S.append(slide("""        <h1>How I Passed the Claude Architect Exam</h1>
        <div class="subtitle">In two days of studying &mdash; and what it actually takes</div>
        <div class="authors">Chance Xie &middot; Nextworks</div>
        <div class="source">Claude Certified Architect &ndash; Foundations (CCA-F) &middot; ~16 min</div>""", "title"))

S.append(slide("""        <div class="center">
          <div class="bignum good">743</div>
          <p class="center">out of 1000 &mdash; after roughly <strong>20 hours</strong> of study</p>
          <p class="center"><small>Passing score: 720</small></p>
        </div>"""))

S.append(figure_slide(
    "The credential",
    fig(1),
    "Anthropic&rsquo;s FOUNDATIONS seal &mdash; valid May 13 2026 to Nov 13 2026, verifiable at verify.skilljar.com.",
    "Chance Xie's Claude Certified Architect - Foundations certificate"))

S.append(figure_slide(
    "Three things to cover",
    fig(2),
    "Why the certification matters, what the exam actually contains, and the study guide Xie used &mdash; and handed to ten colleagues who all passed.",
    "The three-part agenda card"))

S.append(slide("""        <h2>Why this one matters</h2>
        <ul>
          <li>The <strong>first official AI certification from a frontier model lab</strong></li>
          <li>A signal of real expertise in <strong>implementing</strong> AI systems, not just talking about them</li>
          <li>The first step to becoming an official <strong>Claude implementation partner</strong></li>
          <li>Studying for it teaches real-world AI design and architecture methodology</li>
        </ul>"""))

S.append(figure_slide(
    "What the certification claims to prove",
    fig(3),
    "&ldquo;Informed decisions about tradeoffs when implementing real-world solutions with Claude&rdquo; &mdash; across Claude Code, the Agent SDK, the Claude API and MCP.",
    "The introduction page of the official exam guide"))

S.append(figure_slide(
    "Who the exam is written for",
    fig(4),
    "A solution architect with hands-on Agent SDK, CLAUDE.md, MCP, structured-output and context-window experience.",
    "Target Candidate Description from the official exam guide"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;The official Anthropic study guide, practice exam, and courses &mdash;
          while they are very useful &mdash; by themselves are <strong>not enough</strong> to pass this exam.&rdquo;</div>
          <div class="attrib">Chance Xie, 0:50</div>
        </div>"""))

S.append(slide("""        <h2>The five domains</h2>
        <div class="grid2">
          <div class="card"><h3>27% &mdash; Agentic Architecture &amp; Orchestration</h3></div>
          <div class="card"><h3>20% &mdash; Claude Code Configuration &amp; Workflows</h3></div>
          <div class="card"><h3>20% &mdash; Prompt Engineering &amp; Structured Output</h3></div>
          <div class="card"><h3>18% &mdash; Tool Design &amp; MCP Integration</h3></div>
          <div class="card"><h3>15% &mdash; Context Management &amp; Reliability</h3></div>
        </div>"""))

S.append(figure_slide(
    "The architect profile and the exam anatomy",
    fig(5),
    "6+ months with Claude APIs, Agent SDK, Claude Code and MCP; production focus; escalation and trade-off mindset.",
    "Exam Details slide: The Architect Profile and The Exam Anatomy donut"))

S.append(slide("""        <div class="center">
          <div class="bignum">60</div>
          <p class="center">questions in <strong>120 minutes</strong> &mdash; about 2 minutes each</p>
          <p class="center"><small>4 of 6 production scenarios, ~15 questions each &middot; pass at 720/1000</small></p>
        </div>"""))

S.append(figure_slide(
    "The six production scenarios",
    fig(6),
    "Four of these six appear on any given sitting: Customer Support Resolution, Code Generation, Multi-Agent Research, Developer Productivity, CI/CD Integration, Structured Data Extraction.",
    "The 6 Production Scenarios slide"))

S.append(figure_slide(
    "The exam as the platform states it",
    fig(7),
    "4 randomly selected scenarios &middot; 15 questions each &middot; 60 total &middot; passing score 720 &middot; 90-minute practice limit, with explanations after each answer.",
    "The Certification Assessment panel on the Anthropic Academy practice exam"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;SAT-style comprehension questions that require you to recall
          very specific technical facts&hellip; It&rsquo;s a combination of critical thinking
          as much as the technical knowledge itself. And that&rsquo;s what makes this exam so difficult.&rdquo;</div>
          <div class="attrib">On what the questions feel like, 2:53</div>
        </div>"""))

S.append(figure_slide(
    "Practice question 1 &mdash; Claude Code in CI/CD",
    fig(8),
    "A PR modifies 14 files; a single-pass review gives inconsistent, contradictory feedback. How do you restructure it?",
    "Practice question 1 of 60, the CI/CD scenario"))

S.append(figure_slide(
    "Four defensible-looking options",
    fig(9),
    "Xie picks B &mdash; focused per-file passes plus a separate integration pass &mdash; over a bigger model, three repeat passes, or forcing smaller PRs.",
    "The four answer options for question 1 with B selected"))

S.append(figure_slide(
    "The answer: decompose, don&rsquo;t upgrade",
    fig(10),
    "Focused per-file passes address attention dilution at its root; the integration pass then handles cross-file data-flow dependencies.",
    "The correct answer and explanation for question 1"))

S.append(figure_slide(
    "Practice question 2 &mdash; failing PDFs in a multi-agent pipeline",
    fig(11),
    "Every exception terminates the subagent and dumps the decision on the coordinator.",
    "The multi-agent research scenario question"))

S.append(figure_slide(
    "The answer: push recovery down",
    fig(12),
    "Local recovery inside the subagent, escalating only what it cannot resolve &mdash; not a dedicated error agent, not coordinator pre-validation, and certainly not reporting failure as success.",
    "The correct answer and explanation for question 2"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;Implementing local recovery for transient failures within the subagent
          follows the principle of <strong>handling errors at the lowest level capable of resolving them</strong>.&rdquo;</div>
          <div class="attrib">The exam&rsquo;s own explanation, 6:54</div>
        </div>"""))

S.append(figure_slide(
    "Practice question 3 &mdash; the agent that skips verification",
    fig(13),
    "In 12% of cases the agent calls lookup_order on the customer&rsquo;s stated name alone &mdash; misidentified accounts, incorrect refunds.",
    "The customer support resolution agent scenario"))

S.append(slide("""        <h2>Why a prompt fix loses</h2>
        <div class="grid2">
          <div class="card warn"><h3>Strengthen the system prompt</h3><p>A small instruction gets lost in a large prompt.</p></div>
          <div class="card warn"><h3>Add a routing classifier</h3><p>Solves a problem nobody has here.</p></div>
          <div class="card warn"><h3>Add few-shot examples</h3><p>Good practice &mdash; but not deterministic.</p></div>
          <div class="card good"><h3>Programmatic prerequisite</h3><p>Block the tools until <strong>get_customer</strong> returns a verified ID.</p></div>
        </div>"""))

S.append(figure_slide(
    "A guarantee, not a nudge",
    fig(14),
    "&ldquo;A deterministic guarantee that the required sequence is followed&hellip; it removes the possibility of the agent skipping verification, regardless of LLM behavior.&rdquo;",
    "The correct answer and explanation for question 3"))

S.append(slide("""        <div class="center">
          <div class="bignum warn">1</div>
          <p class="center">attempt every <strong>six months</strong></p>
          <p class="center"><small>Which is why Xie warns against the two-day plan unless you already know AI systems</small></p>
        </div>"""))

S.append(figure_slide(
    "The guide, and its one critical rule",
    fig(15),
    "&ldquo;Do not register, do not click Start Exam, and do not install the proctoring software until you have actually finished prepping.&rdquo;",
    "The Ultimate Anthropic CCA Exam Guide, section 1"))

S.append(figure_slide(
    "The two-day battle plan",
    fig(16),
    "Day 1: all four SkillJar courses plus the study guide PDF, ~10 hrs. Day 2: practice questions, retake to ~54/60, then the real exam, ~10 hrs.",
    "The 2-Day Battle Plan table"))

S.append(slide("""        <h2>Phase 1 &mdash; the four required courses</h2>
        <ul>
          <li><strong>Claude Code in Action</strong> &mdash; heaviest weight on the exam</li>
          <li><strong>Introduction to Model Context Protocol</strong> &mdash; click the quiz, don&rsquo;t rewatch</li>
          <li><strong>Introduction to Agent Skills</strong></li>
          <li><strong>Building with the Claude API</strong> &mdash; the long one, ~6 hours</li>
        </ul>
        <p><small>Roughly 8 hours total. Watch the videos; the notebooks are optional.</small></p>"""))

S.append(figure_slide(
    "Course 1 &mdash; Claude Code in Action",
    fig(17),
    "21 of 21 lessons complete. The shortest of the four, and the one the exam leans on hardest.",
    "The Anthropic Academy page for Claude Code in Action"))

S.append(figure_slide(
    "Course 4 &mdash; Building with the Claude API",
    fig(18),
    "Tool schemas, tool results, multi-turn tool conversations, fine-grained tool calling, then the whole RAG and agentic-search block.",
    "The Building with the Claude API curriculum"))

S.append(figure_slide(
    "Video, notes, notebook &mdash; pick one",
    fig(19),
    "Every lesson ships all three, and they carry the same content. Xie did all the notebooks and says they were not needed.",
    "The Code based grading lesson with its video and Jupyter notebook"))

S.append(figure_slide(
    "Why the MCP course is a duplicate",
    fig(20),
    "The standalone MCP course uses the exact same lectures as the MCP section of Building with the Claude API.",
    "The Model Context Protocol section of the Building with the Claude API curriculum"))

S.append(figure_slide(
    "The four courses, as Xie lists them",
    fig(21),
    "From his own study guide &mdash; with the warning &lsquo;Do not rewatch&rsquo; beside the MCP course.",
    "The four required courses in the Nextworks exam guide"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;A lot of the course material really isn&rsquo;t on the exam&hellip;
          But it is 100% necessary foundation knowledge to understand at a high level.
          <strong>Just don&rsquo;t spend too much time on it.</strong>&rdquo;</div>
          <div class="attrib">Chance Xie, 11:28</div>
        </div>"""))

S.append(figure_slide(
    "Phase 2 &mdash; the official study guide",
    fig(22),
    "Domain 1, Task Statement 1.1: design and implement agentic loops for autonomous task execution &mdash; each statement listing what you must know.",
    "The official exam guide PDF at Domain 1"))

S.append(figure_slide(
    "Where the exam&rsquo;s facts actually live",
    fig(23),
    "CLAUDE.md hierarchy and @import, plan mode vs direct execution, structured output via tool_use, batch processing, context-window optimization &mdash; then the out-of-scope list.",
    "Page 38 of the official exam guide, the micro-fact layer"))

S.append(figure_slide(
    "Step 2 &mdash; CertSafari for question style",
    fig(24),
    "614 AI-generated practice questions built from the study guide. Do 50&ndash;80 before touching the official practice exam.",
    "The CertSafari practice question set for CCA-F"))

S.append(figure_slide(
    "Tracking where you actually stand",
    fig(25),
    "Coverage, mastery and performance per domain &mdash; plus saved questions and study notes, so weak domains surface before exam day.",
    "The CertSafari progress dashboard"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;Deciphering the questions is actually <strong>half the battle</strong>
          &mdash; and the other half is the facts.&rdquo;</div>
          <div class="attrib">On why question style matters as much as content, 13:26</div>
        </div>"""))

S.append(slide("""        <div class="center">
          <div class="bignum warn">&frac13;</div>
          <p class="center">The official practice exam is about <strong>a third easier</strong> than the real one</p>
          <p class="center"><small>So retake it until you hit 54/60 &mdash; 90%</small></p>
        </div>"""))

S.append(figure_slide(
    "The full study sequence",
    fig(26),
    "Study guide in detail &rarr; 50&ndash;80 CertSafari questions &rarr; full official practice exam &rarr; retake to ~54/60 &rarr; notes pass &rarr; ClaudeCertificationGuide.",
    "Steps 1 to 6 of the study sequence"))

S.append(figure_slide(
    "Step 6 &mdash; the common traps",
    fig(27),
    "claudecertificationguide.com breaks the five domains into 30 weighted task statements.",
    "The Exam Domains page on claudecertificationguide.com"))

S.append(figure_slide(
    "Domain 1, broken into five task statements",
    fig(28),
    "Agentic Loops &middot; Multi-Agent Orchestration &middot; Subagent Invocation and Context Passing &middot; Workflow Enforcement and Handoff &middot; Agent SDK Hooks.",
    "Domain 1 task statements on claudecertificationguide.com"))

S.append(figure_slide(
    "The kind of detail that decides a question",
    fig(29),
    "The stop_reason field is the only reliable loop-control signal &mdash; anti-pattern 1 is parsing natural-language signals instead.",
    "Agentic Loops key concept and the three anti-patterns"))

S.append(figure_slide(
    "Step 7 &mdash; the mock exam",
    fig(30),
    "The CyberSkill mock mirrors the real format: one proctored session, 60 questions, 120 minutes, no breaks or external resources.",
    "The CyberSkill 'Why CCAF is a partner-only credential' page"))

S.append(figure_slide(
    "The partner path behind the credential",
    fig(31),
    "Send 10 colleagues through the CPN Learning Path, submit the completion form, Anthropic validates in ~5 business days, then your organisation is cleared for CCAF.",
    "The CPN Learning Path steps"))

S.append(figure_slide(
    "Exam day",
    fig(32),
    "Laptop charged &middot; quiet room &middot; webcam working &middot; ID ready &middot; stable connection &middot; proctoring software pre-installed &middot; no phone &middot; every other app closed.",
    "The final study steps and the day-of checklist"))

S.append(slide("""        <h2>What actually passes this exam</h2>
        <div class="grid2">
          <div class="card"><h3>Courses build the floor</h3><p>~8 hours, necessary but not sufficient.</p></div>
          <div class="card"><h3>The study guide carries the facts</h3><p>The micro-technical detail the questions turn on.</p></div>
          <div class="card"><h3>Practice builds the reading</h3><p>Half the battle is decoding the scenario.</p></div>
          <div class="card gold"><h3>Deterministic beats probabilistic</h3><p>The recurring answer pattern across all three worked questions.</p></div>
        </div>"""))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;Good luck on the exam, and I hope you pass. I know you will.&rdquo;</div>
          <div class="attrib">Chance Xie, 15:44</div>
        </div>"""))

missing = sorted(set(range(1, 33)) - USED)
assert not missing, f"figures not used: {missing}"

build_html(
    "How I Passed the Claude Architect Exam",
    S,
    "Chance Xie &middot; Nextworks &middot; CCA-F walkthrough",
    ROOT / "Output" / "Slides" / f"How_I_Passed_The_Claude_Architect_Exam_{len(S)}_SLIDES.html",
)
