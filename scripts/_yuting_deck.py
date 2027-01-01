# -*- coding: utf-8 -*-
"""Build the portable reveal.js deck for the Yuting demo.

Naked-Presenter treatment of the same material as the formatted transcript:
one idea per slide, big numbers as anchors, verbatim quotes, and every curated
screenshot plus every English figure reconstruction.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _mp4fw_deck_common import b64img, slide, figure_slide, build_html  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "Input" / "Yuting_Demo_20261015_182534_figs_filtered"
ENGFIGS = ROOT / "Input" / "Yuting_Demo_20261015_182534_engfigs"

S = {p.name.split("_screen_")[1][:3]: p for p in SHOTS.glob("*.jpg")}


def shot(num):
    return b64img(S[f"{num:03d}"])


def fig(name):
    return b64img(ENGFIGS / f"{name}.png")


def big(num, label, cls="", sub=""):
    extra = f'\n        <p class="small center">{sub}</p>' if sub else ""
    return slide(
        f'        <div class="bignum {cls} center">{num}</div>\n'
        f'        <h3 class="center">{label}</h3>{extra}', "center")


def quote(text, who=""):
    cite = f'\n        <p class="small">— {who}</p>' if who else ""
    return slide(f'        <div class="quote">{text}</div>{cite}')


SLIDES = [
    slide("""        <h1>Building a Self-Learning AI Research System</h1>
        <p class="subtitle">A buy-side research stack that absorbs, evolves, and is meant to produce ideas</p>
        <p class="authors">Yuting Huang — Dymon Asia Capital (Singapore)<br/>
        demonstrated to Jay Luo · 2026-10-15</p>
        <p class="source">50 minutes · 30 figures · translated from Mandarin</p>""", "title"),

    quote("A system that keeps absorbing knowledge, learns how each stock "
          "&ldquo;evolves&rdquo;, and ends up producing investment ideas.", "the stated end goal"),

    figure_slide("Four steps, one loop", fig("loop"),
                 "Absorb → evolve → output → feed back. The status on each card is the honest one.",
                 "The four-step loop"),

    quote("Not a pile of separate report tools — a <strong>closed loop</strong>. "
          "The per-stock knowledge base is the system&rsquo;s memory, the research skills are its "
          "learning actions, and ideas are its output."),

    figure_slide("", fig("arch"),
                 "Five layers, bottom up — with runtime, memory, enforcement hooks and the security "
                 "boundary cutting across all of them.", "Architecture map",
                 img_style="max-height:84vh"),

    big("47", "stocks already have a knowledge file",
        sub="Most of them are still a zero-token skeleton"),

    figure_slide("", fig("panels"), "Seven panels behind one front door, shared with the PM over SSO.",
                 "The local panels", img_style="max-height:78vh"),

    figure_slide("Several hundred research emails a day", shot(10),
                 "The sell-side dashboard: every email split into individual views, grouped by stock "
                 "and theme, rescanned every 15 minutes.", "Sell-side Topic Dashboard"),

    big("4,591", "research emails in five weeks", sub="broken into 9,885 separate views"),

    figure_slide("", shot(11),
                 "755 names the street is positive on against 160 it is negative on — with how many "
                 "houses said it.", "Stock roll-up"),

    figure_slide("Ninety accounts, read for you", shot(12),
                 "X Watchlist, bucketed by who the poster is: founders, researchers, VCs, supply-chain "
                 "watchers.", "X Watchlist"),

    figure_slide("", shot(13),
                 "855 posts with content, split into fact, opinion and market colour, condensed into "
                 "dated bullets with a link back to each original.", "The X digest"),

    figure_slide("", shot(14),
                 "Every sell-side call pulled out of the inbox into one agenda, in the right timezone.",
                 "Call Recorder"),

    big("1,161", "calls in the library", "gold", sub="1,132 of them new since the last scan"),

    quote("Who has time to sit through every single call? Nobody.", "Jay"),

    figure_slide("", shot(15),
                 "Forward PE, short interest against float, days to cover — every covered name, "
                 "extremes flagged automatically.", "Valuation panel"),

    figure_slide("", shot(16),
                 "One name at a time: NVDA&rsquo;s forward PE against its own ten-year history.",
                 "NVDA forward PE"),

    quote("Bloomberg publishes a number today — say it&rsquo;s 2. Three weeks later they change it to 2.2. "
          "From then on you only ever see 2.2. But if you&rsquo;re doing a post-mortem, "
          "<strong>the 2 is what matters</strong> — because what came out on the day was 2.", "Jay, on point-in-time data"),

    figure_slide("One console, two people", shot(17),
                 "AI Desk: the PM sends tasks into the same place the researcher does. Results land in "
                 "Obsidian and in the asker&rsquo;s inbox.", "AI Desk"),

    figure_slide("", shot(18),
                 "&ldquo;Why has Kirin been outperforming Asahi so much lately?&rdquo; — with the tool "
                 "log, the relationship edges it wrote back, and the files it produced.", "A finished task"),

    big("$126.82", "for one comparative question", "gold", sub="22 minutes, end to end"),

    figure_slide("", shot(19),
                 "Every covered name and the suppliers, customers, competitors and comparables research "
                 "has attached to it.", "The relationship graph"),

    figure_slide("", shot(20),
                 "Filtered to Marvell: each edge carries a strength, a source — FactSet, research, or "
                 "written by hand — and the sentence that justifies it.", "Marvell's neighbourhood"),

    big("188 nodes · 716 edges", "in the Marvell view",
        sub="15,415 nodes and 34,043 edges in the full database"),

    figure_slide("", shot(21),
                 "One knowledge file per stock, generated as a zero-token skeleton and filled in by the "
                 "research skills.", "JNJ_knowledge"),

    figure_slide("", fig("ksections"),
                 "The fixed sections every knowledge file has — and which skill is allowed to write each one.",
                 "K0 to K15"),

    figure_slide("", shot(22),
                 "Current narrative, and the driver table: what has moved this stock before, how often, "
                 "by how much, and what to watch now.", "K3 and K4"),

    figure_slide("", shot(23),
                 "Number anchors: the forward PE against its own five-year mean and band, with every "
                 "consensus set written out underneath and sourced.", "K6"),

    figure_slide("", shot(24),
                 "The catalyst calendar — each dated event with the bar to judge it against.", "K8"),

    quote("The ideal setup is for it to be like a real analyst&rsquo;s impression of a stock, "
          "held in their head — and for every interaction to settle back into it automatically.", "Yuting"),

    figure_slide("", shot(25),
                 "The initiating-coverage deliverable: twelve chapters with a clickable table of "
                 "contents, written into the vault rather than a chat window.", "Initiation"),

    figure_slide("", shot(26),
                 "The earnings preview — opening with a glossary and the provenance of every consensus "
                 "number it uses.", "Morgan Stanley 3Q26 preview"),

    figure_slide("", fig("scenario"),
                 "The bars were written before the print. The last column is simply where each number landed.",
                 "Actual against the pre-call scenario", img_style="max-height:78vh"),

    figure_slide("", shot(28),
                 "The third pass, after the call: a one-line verdict, the pre-call base case carried over "
                 "verbatim, and what the call changed.", "Post-call review"),

    figure_slide("", shot(29),
                 "An overnight sweep: take what is in each knowledge file, search the whole web, and flag "
                 "what could move those names.", "Letting it look for its own patterns"),

    slide('        <h2 class="center">Four constraints</h2>\n'
          '        <p class="center small">One, two and four are resource problems.<br/>'
          'Three decides how well the system can actually learn.</p>', "center"),

    figure_slide("", fig("limits"), "Yuting&rsquo;s own framing of what is in the way.",
                 "The four constraints", img_style="max-height:80vh"),

    big("3", "initiations a day", "warn", sub="against a fifty-name coverage list — PDFs burn the token budget"),

    quote("The difficulty is not &ldquo;right or wrong&rdquo;, it is <strong>what got left out</strong>. "
          "The output is usually all fact and every sentence is correct, yet it drifts from right because "
          "something is missing, not because something is wrong.", "Yuting"),

    quote("The number of reports I can seriously read in a day is limited — "
          "that is the ceiling on how fast the whole system learns.", "Yuting"),

    quote("This is not about saving money or saving time. Saving Ben&rsquo;s workflow a bit of time — "
          "honestly, that&rsquo;s not super interesting. "
          "<strong>Go for the big one.</strong>", "Jay"),

    slide("""        <h2 class="center">What was asked for</h2>
        <div class="grid3">
          <div><h3>A proposal</h3><p class="small">Written as a wish list, with the firm&rsquo;s current
          limitations disregarded — then work backwards from it.</p></div>
          <div><h3>Compute, not a Mac</h3><p class="small">State the requirement as compute and tokens;
          hardware preference is an assumption, not the ask.</p></div>
          <div><h3>Shared plumbing</h3><p class="small">One Markdown layer for broker reports, one firm-wide
          way to record calls — built once, used by every pod.</p></div>
        </div>""", "center"),

    slide('        <h1 class="center">An AI-native super-pod</h1>\n'
          '        <p class="center small">Yuting&rsquo;s own label for what she is building</p>', "center"),
]

if __name__ == "__main__":
    out = ROOT / "Output" / "Slides" / f"Building_A_Self_Learning_Research_AI_{len(SLIDES)}_SLIDES.html"
    build_html("Building a Self-Learning AI Research System", SLIDES,
               "Yuting Huang · Dymon Asia Capital (Singapore) · 2026-10-15", out)
