#!/usr/bin/env python3
"""Build the portable reveal.js deck for the CCAR-P course pilot episode."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _mp4fw_deck_common import b64img, build_html, figure_slide, slide  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "Input" / "CCAR-P_PeaceOfCode_00_20261021_163500_figs_filtered"
USED = set()


def fig(n):
    USED.add(n)
    return b64img(sorted(FIGS.glob(f"*_screen_{n:03d}.jpg"))[0])


S = []

S.append(slide("""        <h1>Claude Certified Architect Professional</h1>
        <div class="subtitle">Episode 00 &mdash; the pilot: what the exam is, and what the course will be</div>
        <div class="authors">Peace of Code</div>
        <div class="source">CCAR-P course launch &middot; ~30 min</div>""", "title"))

S.append(slide("""        <div class="center">
          <div class="bignum gold">14%</div>
          <p class="center">of the most senior Claude certification is <strong>talking to humans</strong></p>
          <p class="center"><small>Not models. Not the SDK. Not the APIs. Stakeholder communication.</small></p>
        </div>"""))

S.append(figure_slide(
    "The question the exam really asks",
    fig(1),
    "$175, production-level, 17 episodes across 7 domains &mdash; and the shift from &lsquo;can you design it?&rsquo; to &lsquo;can you OWN it?&rsquo;",
    "The episode's framing slide on stakeholder communication"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;This is the exam that asks whether you can
          <strong>own a Claude-powered system end to end</strong> &mdash; from the business problem
          that starts it, through the architecture you design, to the awkward meetings
          you have with your stakeholders.&rdquo;</div>
          <div class="attrib">2:15</div>
        </div>"""))

S.append(figure_slide(
    "What this pilot covers",
    fig(2),
    "Not technical content &mdash; a map of the whole journey, so nobody gets lost over 17 episodes.",
    "The agenda slide for the pilot episode"))

S.append(figure_slide(
    "The four Claude certifications",
    fig(3),
    "CCAR-P ($175) above CCAR-F and CCDV-F ($125 each), with CCAO-F ($99) for business users. All Pearson VUE, 120 minutes, 720/1000 to pass, 12-month validity, no prerequisites.",
    "The Claude certification landscape slide"))

S.append(slide("""        <div class="center">
          <div class="bignum">63</div>
          <p class="center">questions in <strong>120 minutes</strong> &mdash; about 1:54 each</p>
          <p class="center"><small>7 domains &middot; 38 objectives &middot; $175 per attempt &middot; 720/1000 scaled pass</small></p>
        </div>"""))

S.append(figure_slide(
    "CCAR-P by the numbers",
    fig(4),
    "Exam Guide v1.0, effective July 2026 &mdash; and the warning in red: no official practice exam exists for CCAR-P.",
    "The CCAR-P by the Numbers slide"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;These are not trivia-based questions. They are production scenarios
          with multiple defensible options, and <strong>the constraint buried in the stem
          is what decides the answer</strong>.&rdquo;</div>
          <div class="attrib">7:09</div>
        </div>"""))

S.append(slide("""        <h2>Two things worth knowing early</h2>
        <div class="grid2">
          <div class="card good"><h3>You are told how many to pick</h3><p>Every multiple-response item says &ldquo;select two&rdquo; or &ldquo;select three&rdquo;. You never go in blind on the count.</p></div>
          <div class="card warn"><h3>There is no official practice exam</h3><p>Unlike the three foundation certifications, Anthropic has published no sample questions for CCAR-P.</p></div>
        </div>
        <p><small>First credentials were issued the week of 10 July 2026 &mdash; the exam is live now.</small></p>"""))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;Foundations asks: <strong>can you design it?</strong><br/>
          Professional asks: <strong>can you own it?</strong>&rdquo;</div>
          <div class="attrib">The mental model for the whole exam, 9:54</div>
        </div>"""))

S.append(figure_slide(
    "Foundations versus Professional",
    fig(5),
    "60 scenario-based items across 5 domains at $125, versus 63 standalone items across 7 domains at $175. Neither is a prerequisite for the other.",
    "The head-to-head comparison slide"))

S.append(slide("""        <h2>Why standalone items are harder</h2>
        <ul>
          <li>Foundations gives you <strong>one detailed scenario</strong> and several questions about it &mdash; context to lean on</li>
          <li>Professional gives you <strong>63 independent scenarios</strong></li>
          <li>Every question drops you cold into a production situation and expects the right call</li>
        </ul>
        <p><small>&ldquo;Can you own it &mdash; build it, run it, defend it, measure it, explain it to someone who
        doesn&rsquo;t even speak API, and fix it when it breaks at midnight.&rdquo;</small></p>"""))

S.append(slide("""        <div class="center">
          <div class="bignum warn">35%</div>
          <p class="center">of the exam is <strong>territory Foundations never touches</strong></p>
          <p class="center"><small>Three domains that exist only at the professional level</small></p>
        </div>"""))

S.append(figure_slide(
    "The three Professional-only domains",
    fig(6),
    "Governance, Safety &amp; Risk (14%) &middot; Stakeholder Communication &amp; Lifecycle (14%) &middot; Developer Productivity &amp; Enablement (7%).",
    "The three professional-only domains slide"))

S.append(slide("""        <h2>What each of the three actually tests</h2>
        <div class="grid3">
          <div class="card"><h3>Governance 14%</h3><p>Guardrails, GDPR, HIPAA, FedRAMP, human-in-the-loop validation, bias, fairness, transparency. <strong>Is your system safe to run &mdash; and can you prove it?</strong></p></div>
          <div class="card gold"><h3>Stakeholder 14%</h3><p>Requirements gathering, communicating trade-offs, feedback loops, SLA expectations, architecture documentation, discovery through iteration.</p></div>
          <div class="card"><h3>Enablement 7%</h3><p>Configuring Claude Code for teams, AI-assisted tooling, debugging, operational support. <strong>Can you scale your knowledge to a team?</strong></p></div>
        </div>"""))

S.append(slide("""        <div class="center">
          <div class="bignum gold">9</div>
          <p class="center">questions where <strong>the right answer is not a technical choice at all</strong></p>
          <p class="center"><small>&ldquo;This is the one that actually shocked me.&rdquo;</small></p>
        </div>"""))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;If you have been heads-down in code your whole career and never had to present
          a trade-off or metrics to non-technical stakeholders, those nine questions are going to feel
          <strong>very different from the rest of the exam</strong>.&rdquo;</div>
          <div class="attrib">14:08 &mdash; which is why two full episodes are dedicated to domains 5 and 6</div>
        </div>"""))

S.append(slide("""        <div class="center">
          <div class="bignum warn">0</div>
          <p class="center">marks for getting <strong>2 of 3</strong> right on a multiple-response item</p>
          <p class="center"><small>All or nothing. No partial credit.</small></p>
        </div>"""))

S.append(figure_slide(
    "The scoring trap",
    fig(7),
    "Multiple-response items are combination locks &mdash; get every tumbler right or the lock stays shut.",
    "The Scoring Trap - All or Nothing slide"))

S.append(slide("""        <h2>What that does to your strategy</h2>
        <div class="grid2">
          <div class="card warn"><h3>Elimination breaks down</h3><p>On a select-three with six options, narrowing to four is not enough &mdash; you need all three exactly.</p></div>
          <div class="card warn"><h3>An extra guess costs you</h3><p>Guessing the last slot has <strong>negative expected value</strong>: a wrong pick forfeits the two you were sure of.</p></div>
          <div class="card good"><h3>But never leave a blank</h3><p>There is no penalty for attempting, and a blank is a guaranteed zero.</p></div>
          <div class="card good"><h3>Judge each option alone</h3><p>Treat every option as its own true/false question before committing.</p></div>
        </div>"""))

S.append(figure_slide(
    "The seven domains, by weight",
    fig(8),
    "Integration 19% &middot; Solution Design 17% &middot; Evaluation 16% &mdash; together 52% of the exam. Then Governance 14%, Stakeholders 14%, Models &amp; Prompting 13%, Developer Productivity 7%.",
    "The Seven Domains exam map slide"))

S.append(slide("""        <div class="center">
          <div class="bignum">19%</div>
          <p class="center"><strong>Integration</strong> is the single heaviest domain</p>
          <p class="center"><small>8 objectives: RAG pipelines, connection protocols, authentication, observability,
          capability bloat, progressive discovery vs monolithic context</small></p>
        </div>"""))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;This is the domain where architects who&rsquo;ve only done design
          but <strong>never wired things up in production</strong> are going to struggle.&rdquo;</div>
          <div class="attrib">On Integration at 19%, 17:17</div>
        </div>"""))

S.append(figure_slide(
    "17 episodes, mapped proportionally",
    fig(9),
    "Integration three episodes, Solution Design three, Evaluation three, Governance two, Stakeholders two, Enablement one, plus a capstone. Lecture and live diagramming &mdash; not a build-along.",
    "The course structure proportion map"))

S.append(figure_slide(
    "The Cut-To Protocol",
    fig(10),
    "Announce the concept &rarr; 30-second recap &rarr; cut to existing footage &rarr; return and extend it to professional level. Roughly 40% new, 30% cut-and-extend, 30% fresh redo.",
    "The Cut-To Protocol slide"))

S.append(slide("""        <h2>Why reuse 33 episodes</h2>
        <ul>
          <li>Two complete series already published: <strong>20+ CCA-F episodes</strong> and <strong>13+ CCDV-F episodes</strong></li>
          <li>About <strong>35% of what CCAR-P tests is foundation-level knowledge</strong> &mdash; agentic loops, multi-agent patterns, MCP basics, model selection</li>
          <li>The footage is cut <em>into</em> the episode, never linked out &mdash; so the experience stays seamless</li>
          <li>Returning students can skip it; new ones never have to leave the video</li>
        </ul>"""))

S.append(figure_slide(
    "Who this course is for",
    fig(11),
    "The righteous path and the redirection path &mdash; stated plainly, so you pick the right series rather than waste time on the wrong one.",
    "The Who This Course Is For slide"))

S.append(slide("""        <h2>No prerequisite &mdash; but a recommendation</h2>
        <div class="grid2">
          <div class="card good"><h3>Nothing blocks you</h3><p>You can sit Professional without passing Foundations first.</p></div>
          <div class="card"><h3>Anthropic recommends</h3><p><strong>3+ years</strong> of architectural experience and <strong>6+ months</strong> of production Claude/LLM work.</p></div>
        </div>
        <p><small>The Cut-To moments tell you exactly which earlier episode fills any gap you find.</small></p>"""))

S.append(figure_slide(
    "Retake rules and logistics",
    fig(12),
    "14 / 30 / 90-day escalating waits, max 4 attempts per rolling 12 months at $175 each. Renew on time and it is free and non-proctored; let it lapse and you pay full price for the full exam.",
    "The Retake Rules and Exam Logistics slide"))

S.append(slide("""        <div class="center">
          <div class="bignum warn">$175</div>
          <p class="center">per attempt &mdash; and the waits <strong>escalate</strong> to stop you brute-forcing it</p>
          <p class="center"><small>Renewal, done on time, is free and non-proctored. Letting it lapse is not.</small></p>
        </div>"""))

S.append(figure_slide(
    "A worked example",
    fig(13),
    "Priya: 8 months of Claude experience, designs multi-agent systems, presents to CTOs, manages implementation handoffs. Answer: CCAR-P.",
    "The Which Cert Is Right for You scenario slide"))

S.append(figure_slide(
    "Key takeaways",
    fig(14),
    "The five facts to carry into episode one.",
    "The Key Takeaways slide"))

S.append(slide("""        <div class="center">
          <div class="quote">&ldquo;Let&rsquo;s make this accessible to a larger audience
          and just <strong>build it brick by brick</strong>.&rdquo;</div>
          <div class="attrib">30:15</div>
        </div>"""))

missing = sorted(set(range(1, 15)) - USED)
assert not missing, f"figures not used: {missing}"

build_html(
    "Claude Certified Architect Professional - Pilot",
    S,
    "Peace of Code &middot; CCAR-P course &middot; Episode 00",
    ROOT / "Output" / "Slides" / f"Claude_Certified_Architect_Professional_Pilot_{len(S)}_SLIDES.html",
)
