#!/usr/bin/env python3
"""Deck for Dwarkesh Patel's video essay 'Recursive Self-Improvement Has Started'."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _mp4fw_deck_common import b64img, build_html, figure_slide, slide  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "Input" / "RSI_Dwarkesh_20261113_152829_figs_filtered"
NFIGS = 64
USED = set()


def fig(n):
    USED.add(n)
    return b64img(sorted(FIGS.glob(f"*_screen_{n:03d}.jpg"))[0])


S = []

# --- Title -----------------------------------------------------------
S.append(slide("""        <h1>Recursive Self-Improvement<br/>Has Started</h1>
        <div class="subtitle">Why automated AI research may be two years &mdash; or two months &mdash; away</div>
        <div class="authors">Dwarkesh Patel &middot; video essay</div>
        <div class="source">44 minutes &middot; November 2026</div>""", "title"))

S.append(slide("""        <div class="center">
          <div class="kicker">The update</div>
          <p class="quote">&ldquo;If you had asked me earlier this year how far away we are from
          superintelligence, I'd probably have said at least a better part of a decade.&rdquo;</p>
          <p class="quote">&ldquo;But over the last three months, I've updated my views a ton.&rdquo;</p>
        </div>"""))

S.append(slide("""        <h2>The claim</h2>
        <div class="grid3">
          <div class="card"><h3>A couple of years</h3><p>Possibly a couple of <strong>months</strong> &mdash; until AIs are as good as the best humans at AI research.</p></div>
          <div class="card gold"><h3>One compressed year</h3><p>Automating AI research compresses so much progress into a single year that everything shifts.</p></div>
          <div class="card good"><h3>By 2030</h3><p>Plausibly as early as next year: AIs at least as good as the best human experts in <strong>every</strong> field.</p></div>
        </div>
        <p class="small" style="margin-top:1em">&ldquo;I know this is a wild claim, and it's one that I myself didn't believe even a couple months ago.&rdquo;</p>"""))

# --- Glimmers of RSI --------------------------------------------------
S.append(slide("""        <div class="center">
          <div class="kicker">Part one</div>
          <h2>Glimmers of RSI</h2>
          <p>AI is <strong>already</strong> dramatically speeding up AI progress at the frontier.</p>
        </div>"""))

S.append(figure_slide(
    "METR, embedded inside Anthropic for three months",
    fig(1),
    "Benchmark capability of Anthropic's frontier models by the date most staff could use each one. The trend bends upward after Sonnet 4.5.",
    "METR assessment of Anthropic's rate of AI progress"))

S.append(slide("""        <div class="center">
          <div class="bignum">2&times;</div>
          <p>Anthropic's rate of AI progress on well-scoped tasks, versus a year ago.</p>
          <p class="quote">&ldquo;A majority of this acceleration today is likely attributable to
          Anthropic's extensive use of AI to do R&amp;D.&rdquo;</p>
          <div class="attrib">METR, independent assessment, November 2026</div>
        </div>"""))

S.append(figure_slide(
    "Coding agents inside OpenAI",
    fig(2),
    "Daily dollars per researcher at the 90th percentile, valued at API prices: about $1,000 a day in May 2026, more than $7,000 a day by August.",
    "OpenAI coding agent spend per researcher"))

S.append(slide("""        <div class="center">
          <div class="bignum gold">$1k &rarr; $7k</div>
          <p>Per researcher, per day, in internal coding agents &mdash; in a single summer.</p>
        </div>"""))

S.append(figure_slide(
    "Claude's share of Anthropic's own R&D",
    fig(3),
    "Monthly share of model R&D tasks rated on Epoch AI's automation scale. The 'AI leads' band goes 1% (March) to more than 26% (August).",
    "Claude's share of Anthropic R&D work"))

S.append(slide("""        <div class="center">
          <div class="bignum">26%</div>
          <p>of Anthropic's AI R&amp;D work is now <strong>led</strong> by Claude.</p>
          <p class="small">Up from under 1% in February 2026.</p>
        </div>"""))

# --- Math is a preview -----------------------------------------------
S.append(figure_slide(
    "",
    fig(4),
    "The chapter card: math is the leading indicator for what happens to AI research.",
    "Chapter card: Math is a preview of what will happen to AI research"))

S.append(slide("""        <h2>What happened in mathematics</h2>
        <p>Hundreds of results that top mathematicians spent <strong>decades</strong> on are now
        being churned out as side quests to hype up future model releases.</p>
        <p class="quote">&ldquo;Current AIs are slicing through well-scoped problems in maths like a
        hot knife through butter.&rdquo;</p>"""))

S.append(figure_slide(
    "OpenAI's mathematics manuscript collection",
    fig(5),
    "42 open problems. Nearly every line is struck through.",
    "List of open math problems, most struck through"))

S.append(figure_slide(
    "Fortune, July 2026",
    fig(6),
    "“Mathematicians grapple with a very rapid and very unsettling change as AI cracks yet another century-old problem.”",
    "Fortune headline about AI cracking a century-old problem"))

S.append(figure_slide(
    "Quanta Magazine",
    fig(7),
    "“Why the Legendary Erdős Problems Are Falling to AI.”",
    "Quanta headline on Erdos problems falling to AI"))

S.append(figure_slide(
    "Science, October 2026",
    fig(8),
    "“AI edges closer to solving the Riemann hypothesis, one of math's hardest problems.”",
    "Science headline on the Riemann hypothesis"))

S.append(slide("""        <div class="center">
          <div class="kicker">Four years</div>
          <h2>From broken arithmetic to a Millennium Prize</h2>
        </div>"""))

S.append(figure_slide(
    "2023 &mdash; couldn't reliably add four-digit numbers",
    fig(9),
    "GPT-4 evaluating 7 × 4 + 8 × 8 as 88. “The model produced the number 88 which is the wrong answer.”",
    "GPT-4 arithmetic failure example"))

S.append(figure_slide(
    "2024 &mdash; 12% of a high-school competition",
    fig(10),
    "On the 2024 AIME exams, GPT-4o solved on average 1.8 of 15 problems.",
    "AIME result for GPT-4o"))

S.append(figure_slide(
    "2025 &mdash; gold medal at the IMO",
    fig(11),
    "Gemini with Deep Think officially achieves gold-medal standard at the International Mathematical Olympiad.",
    "Google DeepMind IMO gold announcement"))

S.append(figure_slide(
    "2026 &mdash; niche open problems start falling",
    fig(12),
    "Terence Tao's wiki of AI contributions: Erdős problems struck through one by one, each tagged with the model that closed it.",
    "Erdos problems solved by named models"))

S.append(figure_slide(
    "A month ago &mdash; a Millennium Prize problem",
    fig(13),
    "OpenAI, 8 September 2026: a solution to the Navier–Stokes existence and smoothness problem, with a Lean-formalized proof.",
    "OpenAI Navier-Stokes Millennium Prize announcement"))

S.append(figure_slide(
    "88 hours",
    fig(14),
    "The agents reached their resolution about 88 hours after launch. Lean formalization and verification took a further 17 hours via GPT-6 Astra.",
    "Timeline of the Navier-Stokes solution"))

S.append(slide("""        <div class="center">
          <div class="bignum gold">88 h</div>
          <p>From agent launch to a resolved Millennium Prize problem.</p>
          <p class="small">+17 hours for Lean formalization and verification.</p>
        </div>"""))

S.append(figure_slide(
    "The line he reaches for",
    fig(15),
    "“And there is one sure thing about the fall of gods: they do not fall a little; they crash and shatter.” — East of Eden, John Steinbeck",
    "East of Eden quotation card"))

S.append(figure_slide(
    "The honest caveat &mdash; and its flip side",
    fig(16),
    "Toby Ord: AI is automating proof, but there is little evidence it can ask powerful questions or find profound new fields.",
    "Toby Ord essay Where We Stand"))

S.append(slide("""        <h2>The same sentence, turned around</h2>
        <p class="quote">&ldquo;Current AI systems have solved a Millennium Prize problem &mdash;
        all <strong>without</strong> the ability to ask powerful questions or find profound new
        fields of mathematical inquiry.&rdquo;</p>"""))

S.append(slide("""        <h2>In AI research the priorities are reversed</h2>
        <div class="grid2">
          <div class="card"><h3>Mathematics</h3><p>Values new <strong>theory</strong>: topology, group theory, the Cartesian grid. Grinding conjectures is a sideshow.</p></div>
          <div class="card gold"><h3>AI research</h3><p>Values what empirically makes training more efficient or models smarter. Theory for its own sake barely matters.</p></div>
        </div>
        <p class="small" style="margin-top:1em">Fifteen years of deep learning progress has not required much new theory anyway.</p>"""))

S.append(figure_slide(
    "What “grinding a conjecture” looks like now",
    fig(17),
    "OpenAI, May 2026: an internal model disproved a central conjecture in discrete geometry.",
    "OpenAI discrete geometry announcement"))

S.append(figure_slide(
    "The planar unit distance problem, open since 1946",
    fig(18),
    "The model disproved the long-standing 'square grid' optimality belief; external mathematicians checked the proof.",
    "Unit distance problem article body"))

# --- The transformer --------------------------------------------------
S.append(slide("""        <div class="center">
          <div class="kicker">The case study</div>
          <h2>The transformer could have been<br/>invented two years earlier</h2>
        </div>"""))

S.append(figure_slide(
    "The 2017 paper",
    fig(19),
    "“Attention Is All You Need” — arguably the biggest ML breakthrough since AlexNet.",
    "Attention Is All You Need paper"))

S.append(figure_slide(
    "Two years earlier, on colah's blog",
    fig(20),
    "Chris Olah's “Understanding LSTM Networks,” posted 27 August 2015.",
    "Understanding LSTM Networks blog post"))

S.append(figure_slide(
    "And in its conclusion",
    fig(21),
    "“It's natural to wonder: is there another big step? A common opinion among researchers is: Yes! There is a next step and it's attention!”",
    "Highlighted conclusion of the LSTM post"))

S.append(figure_slide(
    "Chris Olah, looking back",
    fig(22),
    "“The transformer architecture was a natural combination of many ideas (attention, residual networks) which had independently been effective, taken to quite aggressive lengths.”",
    "Nielsen and Olah tweet exchange"))

S.append(figure_slide(
    "Every core piece was already published",
    fig(23),
    "Attention (Sep 2014), Adam (Dec 2014), residual connections (Dec 2015), layer norm (Jul 2016) — the transformer lands June 2017.",
    "Timeline of the transformer's core pieces"))

S.append(slide("""        <h2>So why didn't anyone build it sooner?</h2>
        <ul>
          <li>It only beat the state of the art once <strong>half a dozen</strong> extra tweaks were combined just right.</li>
          <li>All of them were already in the literature.</li>
          <li>It took great taste &mdash; and <strong>tons and tons of small experiments</strong>.</li>
        </ul>
        <p class="quote" style="margin-top:.8em">Persistently matching dozens of combinations of known ideas is
        exactly what AIs have proven disproportionately good at.</p>"""))

S.append(slide("""        <div class="center">
          <p class="quote">&ldquo;Even the transformer is the kind of thing that <strong>Claude 7</strong>
          could have invented &mdash; if Chris Olah asked it to try really hard to get this attention
          thing to work better.&rdquo;</p>
        </div>"""))

# --- Timelines --------------------------------------------------------
S.append(slide("""        <div class="center">
          <div class="kicker">Timelines</div>
          <div class="bignum">2028</div>
          <p>Median year automated researchers match the <strong>very best</strong> humans at AI research.</p>
          <p class="small">Assuming labs go full steam ahead and are not slowed down by themselves or a government.</p>
        </div>"""))

S.append(figure_slide(
    "Every verifiable domain follows the same curve",
    fig(24),
    "Competitive programming: GPT-4 in 2023 was worse than 95% of humans; by the AtCoder World Tour Finals in July 2026, better than every human finalist.",
    "Competitive programming rating, AI vs humans"))

S.append(figure_slide(
    "The full distribution",
    fig(25),
    "Median 2028, 25th percentile 2027, 75th percentile 2032.",
    "Forecast distribution for matching the best ML researchers"))

S.append(slide("""        <div class="center">
          <div class="bignum warn">25%</div>
          <p>chance it doesn't happen until <strong>after 2032</strong>.</p>
          <p class="small">Some parts of AI research may simply stay hard to automate.</p>
        </div>"""))

S.append(figure_slide(
    "Others are more aggressive",
    fig(26),
    "The AI Futures Project, 10 November 2026: “Looks like the intelligence explosion will happen in 2027 after all.”",
    "AI Futures Project timelines update"))

S.append(figure_slide(
    "Their forecast",
    fig(27),
    "All of the authors now expect a Superhuman AI Researcher in 2027, and give 35–65% that AI automating all white-collar work arrives before 2028.",
    "Highlighted AI Futures forecast text"))

S.append(figure_slide(
    "The naive extrapolation of METR",
    fig(28),
    "If acceleration from AI is smooth: double today, again in 6 months, then 3 months, then 6 weeks — about 32× the prior rate within a year.",
    "Speed-up in overall AI capabilities chart"))

S.append(figure_slide(
    "Ajeya Cotra on Planned Obsolescence",
    fig(29),
    "“AI is dramatically accelerating AI research right now.”",
    "Planned Obsolescence blog post"))

S.append(figure_slide(
    "The sentence that follows",
    fig(30),
    "Taken at face value, smooth acceleration “naively implies that we would reach extreme superintelligence within a year.”",
    "Highlighted Cotra passage"))

S.append(slide("""        <div class="center">
          <p class="quote">&ldquo;We should not be surprised and we should be ready for a world in
          which we get to this milestone <strong>next year</strong>.&rdquo;</p>
        </div>"""))

# --- Three multipliers ------------------------------------------------
S.append(figure_slide(
    "",
    fig(31),
    "Chapter card: what changes the moment AI matches the best researchers.",
    "Chapter card: Automating the best researchers would speed up AI progress a lot"))

S.append(slide("""        <h2>Three multipliers</h2>
        <div class="grid3">
          <div class="card"><h3>Faster</h3><p>~10&times; human speed, around the clock &mdash; roughly <strong>50&times;</strong> the work per calendar week.</p></div>
          <div class="card gold"><h3>Smarter</h3><p>Every one of them at the level of a lab's top researchers.</p></div>
          <div class="card good"><h3>More</h3><p>Orders of magnitude more of them, working in parallel.</p></div>
        </div>"""))

S.append(slide("""        <div class="center">
          <div class="bignum">50&times;</div>
          <p>the work per calendar week, per automated researcher.</p>
          <p class="small">Still bottlenecked by experiment compute &mdash; so expect steep diminishing returns, not a 50&times; speed-up.</p>
        </div>"""))

S.append(slide("""        <div class="center">
          <div class="bignum gold">80%</div>
          <p>of a frontier lab's algorithmic progress is driven by its <strong>50 top researchers</strong>.</p>
        </div>"""))

S.append(figure_slide(
    "Which is why they cost what they cost",
    fig(32),
    "Bloomberg Law: Meta poached Apple's Ruoming Pang with a pay package over $200 million.",
    "Bloomberg Law article on a $200M pay package"))

S.append(figure_slide(
    "Why parallelism works here",
    fig(33),
    "Day 11 of a swarm of Claudes formalizing Fermat's Last Theorem: 29,511 statements, 29,511 proved, fanned out into independently checkable branches.",
    "Fermat's Last Theorem formalization graph"))

S.append(slide("""        <h2>Closer to a theorem than to a novel</h2>
        <div class="grid2">
          <div class="card warn"><h3>Writing a novel</h3><p>A swarm of agents won't beat one agent by much. No modular subtasks, no local verifier.</p></div>
          <div class="card good"><h3>AI research</h3><p>Dozens of teams already work independently: data filtering, RL environments, attention kernels. Each stream has its own proxy.</p></div>
        </div>
        <p class="small" style="margin-top:1em">&ldquo;Having 100,000 collaborators doesn't mean you'll go 100,000 times faster. Probably not even 100 times faster. But it's implausible that you wouldn't be going at least a couple times faster.&rdquo;</p>"""))

# --- Singularity or spark --------------------------------------------
S.append(figure_slide(
    "",
    fig(34),
    "Chapter card: the question that matters more than the initial pace.",
    "Chapter card: We might get a singularity or a spark"))

S.append(slide("""        <h2>Two competing trends</h2>
        <div class="grid2">
          <div class="card good"><h3>RSI pushes up</h3><p>Automated researchers keep getting faster, smarter and more plentiful.</p></div>
          <div class="card warn"><h3>Ideas get harder</h3><p>The swarm eats the easy ideas. This already happens today.</p></div>
        </div>"""))

S.append(figure_slide(
    "The cost of standing still",
    fig(35),
    "OpenAI's research inputs as a multiple of late 2022: compute spend 3.7× a year, staff 2.3× a year — just to hold the rate of progress steady.",
    "OpenAI research inputs bar chart"))

S.append(figure_slide(
    "Scenario A: software-only singularity",
    fig(36),
    "Without any new compute, the swarm makes smarter versions of itself until, within months, capabilities scrape the physical limits of current chips.",
    "Software-only singularity chart"))

S.append(figure_slide(
    "Scenario B: a spark",
    fig(37),
    "Three to six years of progress in one calendar year — a GPT-3.5 to GPT-6 Astra jump in 12 months — then a compute-bound plateau.",
    "Spark scenario chart with 12-month band"))

S.append(slide("""        <div class="center">
          <div class="bignum">50 / 50</div>
          <p>Dwarkesh's split between the <strong>spark</strong> and the
          <strong>software-only singularity</strong>.</p>
          <p class="small">&ldquo;If pressed, I think it's basically a coin toss.&rdquo;</p>
        </div>"""))

S.append(slide("""        <h2>Even the mild scenario feels insane</h2>
        <div class="grid2">
          <div class="card"><h3>GPT-3.5</h3><p>A passable limerick. A trivial Python autocomplete. Mostly a useless toy.</p></div>
          <div class="card gold"><h3>GPT-6 Astra</h3><p>Whole video games from scratch, and so many Fields-Medal-worthy contributions that we are desensitized.</p></div>
        </div>
        <p class="small" style="margin-top:1em">That is the gap the spark compresses into twelve months.</p>"""))

S.append(figure_slide(
    "Built with GPT-6 Astra",
    fig(38),
    "“Afterlight: A World Worth Repairing” — a complete game, generated.",
    "Screenshot of a game built with GPT-6 Astra"))

S.append(slide("""        <h2>What one more jump that big would buy</h2>
        <ul>
          <li>Better than <strong>NVIDIA</strong> at the next generation of AI accelerators.</li>
          <li>More money than <strong>Citadel and Jane Street</strong>, given equal market access.</li>
          <li>Better than the rest of humanity at finding a <strong>room-temperature superconductor</strong>, given a remote lab.</li>
        </ul>
        <p class="small" style="margin-top:.8em">&ldquo;Vastly superhuman in domains that are even slightly verifiable.&rdquo;</p>"""))

# --- Meta-learner -----------------------------------------------------
S.append(figure_slide(
    "",
    fig(39),
    "Chapter card: the answer to “how can a data-center mind beat decades of real-world experience?”",
    "Chapter card: Superintelligence will be a really good meta-learner"))

S.append(slide("""        <h2>The objection</h2>
        <p>We make AI smarter by RLing it on things gradeable <strong>inside a data center</strong>:
        do the unit tests pass, did it solve the math problem.</p>
        <p>But building a business, winning a court case, trading profitably, winning an election &mdash;
        those rollouts need the real world.</p>
        <p class="quote">The claim is not that every answer gets baked into the weights. It is that
        scaled RL buys the ability to <strong>ramp up fast in a new context</strong>.</p>"""))

S.append(figure_slide(
    "Training worlds, not just datasets",
    fig(40),
    "Year 241 of a simulated economy of millions of AIs, where an agent has to co-found and grow a company through centuries of corporate competition.",
    "Isometric simulated city animation at Year 241"))

S.append(figure_slide(
    "Backtesting all of history",
    fig(41),
    "Given a corpus that stops at 1700, can the model derive general relativity? Given every newspaper up to 1962, can it call the Cuban Missile Crisis?",
    "Principia 1687 and Einstein 1916 on a timeline"))

S.append(figure_slide(
    "Evolution's crude verifier built a general-purpose learner",
    fig(42),
    "Graded only on 'did your genes pass on?', optimizing for hunting and tribal standing — and it produced minds that write biographies and build semiconductors.",
    "Evolution vs AI training diagram"))

S.append(slide("""        <h2>So why expect transfer?</h2>
        <ul>
          <li>At a <strong>millionth</strong> of the coming RL scale we already see it: point Claude Code at an unseen repo and it orients itself.</li>
          <li>Models have clearly improved at things with nothing to do with code or math.</li>
          <li>Labs are <strong>deliberately</strong> optimizing for transfer &mdash; held-out hard tasks &mdash; which blind evolution never did.</li>
        </ul>"""))

S.append(slide("""        <div class="center">
          <div class="kicker">Ramp-up</div>
          <h2>Experience is measured in years, not decades</h2>
        </div>"""))

S.append(figure_slide(
    "Napoleon, by 27",
    fig(43),
    "Victory after victory against far larger armies from the other great powers of Europe.",
    "Painting of a Napoleonic battle"))

S.append(figure_slide(
    "Rockefeller, by 25",
    fig(44),
    "Two years after entering the oil business, running one of the world's largest refineries.",
    "Photograph of the Rockefeller & Andrews building"))

S.append(figure_slide(
    "The domain he mastered",
    fig(45),
    "The oil fields of the 1860s — learned in a couple of years, not decades.",
    "Historical photograph of an oil field"))

S.append(slide("""        <h2>And an AI ramps up faster still</h2>
        <ul>
          <li><strong>First morning:</strong> read every email, Slack message and document the company ever produced.</li>
          <li><strong>End of day one:</strong> copies of it have interviewed every employee and major client, in parallel.</li>
          <li><strong>Still blocked by:</strong> feedback that only arrives after months of serial time.</li>
        </ul>
        <p class="small" style="margin-top:.8em">Top human performance in all domains within <strong>months</strong> of deployment &mdash; 2028 or 2029 in the median scenario.</p>"""))

S.append(figure_slide(
    "And the fire keeps burning",
    fig(46),
    "Global AI compute in H100-equivalents: roughly 3× a year for half a decade, even without help from AIs.",
    "Global AI compute bar chart"))

S.append(slide("""        <div class="center">
          <p class="quote">Either way the endpoint is the same &mdash; months for the singularity,
          years for the spark: <strong>a superintelligence that is to us what we are to chimps.</strong></p>
        </div>"""))

# --- Appendix ---------------------------------------------------------
S.append(slide("""        <div class="center">
          <div class="kicker">Appendix</div>
          <h2>Why AI research is verifiable</h2>
        </div>"""))

S.append(slide("""        <h2>Start with the deepest open problem</h2>
        <p><strong>Sample efficiency</strong> and <strong>online learning</strong> are two sides of one
        question: how to learn from real-world data quickly.</p>
        <p>It is measurable in every form &mdash; data to reach a pre-training loss, tasks to reach an RL
        score, feedback to reach a performance level in-context.</p>
        <p class="quote">&ldquo;AI's equivalent of a Millennium Prize problem.&rdquo; And mathematics has
        already shown what happens to those, as long as they are verifiable.</p>"""))

S.append(figure_slide(
    "All three buckets have proxies",
    fig(47),
    "Pre-training, post-training and inference efficiency: AIs are directly RL'ed on these in training, and automated swarms hill-climb them during RSI.",
    "Verifiable proxies diagram"))

S.append(slide("""        <h2>Verifiability is worth two things</h2>
        <div class="grid2">
          <div class="card"><h3>Train against it</h3><p>Thousands of rounds of practice on the specific parts of AI research.</p></div>
          <div class="card good"><h3>Merge in parallel</h3><p>Each agent checks its own score on a leaderboard before merging &mdash; so a swarm doesn't trip over itself.</p></div>
        </div>"""))

S.append(figure_slide(
    "Pre-training: the NanoGPT speedrun",
    fig(48),
    "Modded-NanoGPT: a collaborative, competitive search for the fastest algorithm to hit 3.28 cross-entropy loss on FineWeb with 8 H100s.",
    "Modded-NanoGPT repository"))

S.append(figure_slide(
    "What the speedrun has achieved",
    fig(49),
    "Under 40 seconds on 8×H100 (the llm.c GPT-2 replication needed 45 minutes) and under 330M tokens (versus 10B).",
    "NanoGPT speedrun results"))

S.append(slide("""        <div class="center">
          <div class="bignum good">45 min &rarr; 40 s</div>
          <p>Same target performance. Community hill-climbing on one verifiable number.</p>
        </div>"""))

S.append(slide("""        <h2>Even research taste is trainable</h2>
        <p>Build an RL environment where GPT-7 must predict whether an improvement found at
        <strong>100M parameters</strong> still holds at <strong>10B</strong>.</p>
        <p class="small">More expensive to RL on than the NanoGPT speedrun &mdash; but not difficult with
        frontier-lab compute.</p>"""))

S.append(figure_slide(
    "Where a lab's compute goes",
    fig(50),
    "A base model at the centre, ringed by RL rollouts and then by experiments.",
    "Concentric circles diagram of base model, RL rollouts, experiments"))

S.append(figure_slide(
    "What a better base model buys",
    fig(51),
    "The same-quality model shrinks, so the same compute now supports a far larger population of automated researchers.",
    "Shrunken base model and 64 automated researchers"))

S.append(slide("""        <h2>And it tightens the loop itself</h2>
        <p>No more three-month runs spread across campuses: by the time a giant run finished, a model
        started a week later would already have obsoleted it.</p>
        <p class="quote">&ldquo;If you launch a spaceship to Alpha Centauri with today's technology, it
        would probably be overtaken in transit by one launched a century from now.&rdquo;</p>"""))

S.append(figure_slide(
    "We are far from the limits of pre-training",
    fig(52),
    "Magic's 2026 model matches leading open-weight models like DeepSeek V4 Pro with ~50× less compute — about half of what GPT-3 cost, or ~$500,000 today.",
    "Pretraining efficiency curve"))

S.append(slide("""        <h2>Post-training: three proxies</h2>
        <div class="grid3">
          <div class="card"><h3>Cheaper RL</h3><p>Less compute, data or time to RL on a new set of environments. All three measurable.</p></div>
          <div class="card gold"><h3>Learning on the fly</h3><p>Drop the model into an environment it never trained on. How fast does it figure the game out?</p></div>
          <div class="card good"><h3>R&amp;D capability</h3><p>Measure it directly &mdash; and every benchmark is also an RL environment.</p></div>
        </div>"""))

S.append(figure_slide(
    "Measuring learning itself",
    fig(53),
    "ByteDance Seed's EdgeBench: an ultra-long-horizon benchmark built to measure learning from real-world environments, with 12-hour-plus tasks.",
    "EdgeBench announcement page"))

S.append(figure_slide(
    "Measuring AI R&D directly",
    fig(54),
    "Anthropic's CoBench v2 — about 500 real problems its own researchers solved this year. Scores run from 15.6% to 62.8%.",
    "CoBench v2 score bar chart"))

S.append(slide("""        <h2>Inference efficiency is the easiest of all</h2>
        <p>GPU utilization. KV cache size per token. Total FLOPs in a forward pass. Latency.</p>
        <p class="quote">All three buckets together <strong>are</strong> algorithmic progress &mdash; and
        AI training happens inside a data center, which is exactly where these things can be tested.</p>"""))

# --- Objections -------------------------------------------------------
S.append(slide("""        <div class="center">
          <div class="kicker">Objections</div>
          <h2>The bottlenecks are real.<br/>The neck of the bottle is wide.</h2>
        </div>"""))

S.append(slide("""        <h2>1. Continual learning</h2>
        <p class="quote">&ldquo;Somehow this automated researcher is going to figure out the algorithm
        for AGI &hellip; while not having the basic learning capabilities that children have. I find
        this super implausible.&rdquo;</p>
        <div class="attrib">Dwarkesh, December 2025 &mdash; the view he has now partly abandoned</div>"""))

S.append(slide("""        <h2>Why he changed his mind</h2>
        <div class="grid2">
          <div class="card"><h3>It may just get solved</h3><p>Scaling in-context learning may be enough &mdash; sessions effectively months long. No weight-updating breakthrough required.</p></div>
          <div class="card gold"><h3>Or solved by amnesiacs</h3><p>Online learning has clean verifiable proxies. The models cracking Millennium Prize problems have no long-term memory either.</p></div>
        </div>
        <p class="small" style="margin-top:1em">&ldquo;It's like watching somebody do cartwheels down the track and still keep pace with Usain Bolt.&rdquo;</p>"""))

S.append(slide("""        <h2>2. Finding the right verifiable proxies</h2>
        <p>Before 2018 nobody would have built a next-token-prediction speedrun. Won't each new
        paradigm need a proxy we can't know in advance?</p>
        <div class="grid2" style="margin-top:.6em">
          <div class="card"><h3>History says no</h3><p>The transformer was invented to beat <strong>existing</strong> translation benchmarks; reasoning models to beat existing coding and math ones.</p></div>
          <div class="card good"><h3>Outer loops are easy</h3><p>How many Millennium Prize problems does it solve? Train on pre-1905 data &mdash; how long to general relativity?</p></div>
        </div>"""))

S.append(slide("""        <h2>3. Data</h2>
        <p>Data really is a dominant input &mdash; and during RSI, the AIs will be the ones compiling it.</p>
        <p class="quote">Producing better pre-training and post-training data is <strong>itself</strong>
        an ML research problem with a held-out-loss verifier.</p>"""))

S.append(figure_slide(
    "Data beats models, 3 to 1",
    fig(55),
    "Han & Patel: over six years, more than three times the algorithmic progress came from data improvements than from model improvements — about 12× less compute for the same score.",
    "Better data vs better models chart"))

S.append(figure_slide(
    "DeepSeek's latest post-training report",
    fig(56),
    "DeepSeek-V4.1-Flash: Pushing the Limits of KV Cache Compression, September 2026.",
    "DeepSeek V4.1-Flash paper cover"))

S.append(figure_slide(
    "No new algorithms at all",
    fig(57),
    "“Systematic improvements in the scale, diversity, and verifiability of synthesized data and environments account for essentially all of the observed gains.”",
    "Highlighted DeepSeek post-training passage"))

S.append(figure_slide(
    "And the loop closes",
    fig(58),
    "“Using difficulty and correctness as reward signals, we iteratively train the model to construct better tasks.”",
    "Highlighted DeepSeek passage on self-constructed tasks"))

S.append(slide("""        <h2>4. Experiments</h2>
        <p>Math needs pen and paper. AI research needs <strong>compute and time</strong> &mdash; and the
        more agents there are, the thinner each slice of the experiment pie.</p>"""))

S.append(figure_slide(
    "The pie is growing faster than the swarm",
    fig(59),
    "OpenAI's projected compute by the end of 2027, if it keeps quadrupling every year.",
    "Grid of blocks representing OpenAI's 2027 compute"))

S.append(figure_slide(
    "One block",
    fig(60),
    "A GPT-3-sized training run — what each of 10,000 agents could afford to run every single day.",
    "A single block labelled GPT-3-sized training run"))

S.append(figure_slide(
    "For scale",
    fig(61),
    "The transformer paper's final 2017 model: three days on eight P100s, about $50 to rent today, roughly 1/10,000 of GPT-3's training compute.",
    "Block labelled the Transformer paper's final model"))

S.append(slide("""        <div class="center">
          <div class="bignum gold">10,000</div>
          <p>agents, each able to run a <strong>GPT-3-sized training run every day</strong>, by end of 2027.</p>
          <p class="small">&ldquo;You wouldn't want to write a check to this neolab?&rdquo;</p>
        </div>"""))

S.append(slide("""        <h2>Today's compute habits tell us nothing</h2>
        <p>Research today is deliberately wasteful with compute, because <strong>researcher time</strong>
        is the scarce resource &mdash; top researchers are paid hundreds of millions a year.</p>
        <div class="grid2" style="margin-top:.6em">
          <div class="card"><h3>Trade labor for compute</h3><p>Read every rollout transcript. Pause and rebuild a broken environment. Run crazy numbers of small-scale ablations.</p></div>
          <div class="card gold"><h3>Think for subjective decades</h3><p>Spend decades of subjective time designing one pooled experiment &mdash; and decades more analyzing it.</p></div>
        </div>"""))

S.append(figure_slide(
    "Better science from small experiments",
    fig(62),
    "The GPT-4 paper predicted the final model's loss from models trained with 10,000× less compute.",
    "Predicting GPT-4 from much smaller models"))

S.append(figure_slide(
    "How many more μP-like discoveries are there?",
    fig(63),
    "Tensor Programs V: Tuning Large Neural Networks via Zero-Shot Hyperparameter Transfer.",
    "Tensor Programs V paper"))

S.append(figure_slide(
    "The μP result",
    fig(64),
    "Under standard practice the optimal learning rate shifts as width grows from 128 to 8192; under μP the optimum stays stable — so tuning transfers from a 100× smaller model.",
    "muP figure: optimum shifts versus optimum stable"))

S.append(slide("""        <div class="center">
          <p class="quote">&ldquo;The gods above must work from the same principles as the ants below.&rdquo;</p>
          <div class="attrib">An AI researcher, on learning from extremely small neural networks</div>
        </div>"""))

S.append(slide("""        <div class="center">
          <div class="kicker">Where this leaves us</div>
          <h2>Recursive self-improvement has started</h2>
          <p class="small">2&times; progress at Anthropic already &middot; median 2028 for automated researchers
          &middot; 50/50 spark or singularity &middot; the bottlenecks are real but the neck is wide</p>
        </div>""", "title"))

missing = sorted(set(range(1, NFIGS + 1)) - USED)
if missing:
    raise SystemExit(f"figures not used: {missing}")

build_html(
    "Recursive Self-Improvement Has Started",
    S,
    "Dwarkesh Patel &middot; Recursive Self-Improvement Has Started &middot; Nov 2026",
    ROOT / "Output" / "Slides" / f"Recursive_Self_Improvement_Has_Started_{len(S)}_SLIDES.html",
)
