# -*- coding: utf-8 -*-
"""English reconstructions of the Chinese on-screen figures from the Yuting demo.

Applies the /cn-figures-to-eng technique: read the Chinese figure, capture its
structure and text as data, re-emit it as portable inline SVG (system fonts,
polygon arrowheads, no <defs>, no external refs).

Usage:
    python scripts/_yuting_figs.py preview   -> writes _yuting_preview.html
    import _yuting_figs; _yuting_figs.FIGS["arch"]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _flywheel_figs import (  # noqa: E402
    FONT, INK, SUB, LINE, PAL, esc, wrap_px, txt, rrect, arrow, svg_open, header,
    fig_flow, fig_table,
)

import _flywheel_figs as _FF  # noqa: E402


def _header_wrap(w, title, subtitle=None, y=38):
    """Drop-in replacement for the library header that wraps long subtitles.

    The stock version emits the subtitle as one unwrapped line, which runs off
    the edge of the frame for anything longer than the figure is wide.
    """
    s = txt(w / 2, y, title, 21, INK, "700", "middle")
    yy = y
    if subtitle:
        for i, ln in enumerate(wrap_px(subtitle, w - 90, 13.5)):
            s += txt(w / 2, y + 24 + i * 19, ln, 13.5, SUB, "normal", "middle")
            yy = y + 24 + i * 19
    return s, yy + 22


_FF.header = _header_wrap
header = _header_wrap


# --------------------------------------------------------------------- custom
def with_note(svg, note, size=12.4):
    """Append a wrapped footnote to a finished figure, growing its canvas to fit.

    The library's own `note=` argument emits one unwrapped line, which overflows
    the frame for anything longer than the figure is wide.
    """
    import re
    m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg)
    W, H = float(m.group(1)), float(m.group(2))
    lines = wrap_px(note, W - 88, size)
    newH = H + len(lines) * 17 + 14
    svg = svg.replace(f'viewBox="0 0 {m.group(1)} {m.group(2)}"',
                      f'viewBox="0 0 {m.group(1)} {newH:.1f}"', 1)
    svg = svg.replace(f'max-width:{m.group(1)}px', f'max-width:{m.group(1)}px', 1)
    svg = re.sub(r'(<rect x="1.0" y="1.0" width="[\d.]+" height=")[\d.]+(")',
                 lambda mm: mm.group(1) + f"{newH-2:.1f}" + mm.group(2), svg, count=1)
    y = H - 4
    out = []
    for ln in lines:
        out.append(txt(W / 2, y, ln, size, SUB, "normal", "middle"))
        y += 17
    return svg.replace("</svg>", "".join(out) + "</svg>")


def _NOTE_WRAP(svg):
    """Pull the library's single-line footnote back out and re-emit it wrapped."""
    import re
    m = re.search(r'(<text x="[\d.]+" y="[\d.]+"[^>]*font-size="12\.8"[^>]*'
                  r'text-anchor="middle">)(.*?)(</text>)(</svg>)', svg, re.S)
    if not m:
        return svg
    note = (m.group(2).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">"))
    svg = svg[:m.start()] + "</svg>"
    return with_note(svg, note)


def fig_metrics(title, subtitle, tiles, nav, W=980):
    """Headline-number strip: the document's masthead + six metric tiles + nav row."""
    head, y0 = header(W, title, subtitle)
    pad, gap = 30, 14
    cols = 3
    rows = (len(tiles) + cols - 1) // cols
    cw = (W - 2 * pad - gap * (cols - 1)) / cols
    ch = 92
    navl = wrap_px(nav, W - 2 * pad, 12.6)
    H = y0 + rows * (ch + gap) + 14 + len(navl) * 19 + 16
    body = [svg_open(W, H, title), head]
    for i, (big, small) in enumerate(tiles):
        r, c = divmod(i, cols)
        x = pad + c * (cw + gap)
        y = y0 + r * (ch + gap)
        body.append(rrect(x, y, cw, ch, "#f8fafc", "#e2e8f0", rx=10, sw=1.5))
        body.append(txt(x + 16, y + 40, big, 27, PAL["emerald"][2], "700"))
        yy = y + 62
        for ln in wrap_px(small, cw - 24, 12.6):
            body.append(txt(x + 16, yy, ln, 12.4, SUB))
            yy += 17
    y = y0 + rows * (ch + gap) + 12
    body.append(f'<line x1="{pad}" y1="{y:.1f}" x2="{W-pad}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
    y += 20
    for ln in navl:
        body.append(txt(W / 2, y, ln, 12.4, "#475569", "600", "middle"))
        y += 19
    body.append("</svg>")
    return "".join(body)


def fig_stack(title, subtitle, layers, side, W=1000):
    """Bottom-up layered architecture: labelled bands of chips, plus a side column."""
    head, y0 = header(W, title, subtitle)
    pad = 26
    lw = 232                      # layer-label gutter
    side_w = 250
    main_w = W - 2 * pad - side_w - 18
    chip_h, chip_gap, cpad = 30, 9, 14

    def lay_chips(chips, avail):
        """Greedy wrap of chips into rows; returns list of rows of (label, note, w)."""
        rows, cur, curw = [], [], 0
        for label, note in chips:
            w = len(label) * 8.1 + (len(note) * 6.1 if note else 0) + 28
            if cur and curw + w + chip_gap > avail:
                rows.append(cur)
                cur, curw = [], 0
            cur.append((label, note, w))
            curw += w + chip_gap
        if cur:
            rows.append(cur)
        return rows

    avail = main_w - lw - cpad
    laid, heights = [], []
    for L in layers:
        rows = lay_chips(L["chips"], avail)
        laid.append(rows)
        heights.append(max(66, len(rows) * (chip_h + chip_gap) - chip_gap + 2 * cpad))

    arrow_gap = 30
    main_h = sum(heights) + arrow_gap * (len(layers) - 1)

    # side column cards
    side_cards = []
    for s in side:
        lines = []
        for b in s["bullets"]:
            lines.extend([(j == 0, ln) for j, ln in enumerate(wrap_px(b, side_w - 42, 12.2))])
        side_cards.append((s["head"], lines, 34 + len(lines) * 17 + 16))
    side_h = sum(c[2] for c in side_cards) + 14 * (len(side_cards) - 1)

    H = y0 + max(main_h, side_h) + 24
    body = [svg_open(W, H, title), head]

    y = y0
    for i, L in enumerate(layers):
        f, st, tc = PAL[L["color"]]
        h = heights[i]
        body.append(rrect(pad, y, main_w, h, "#ffffff", "#e2e8f0", rx=12, sw=1.5))
        body.append(rrect(pad, y, lw, h, f, f, rx=12, sw=0))
        body.append(f'<rect x="{pad+lw-12}" y="{y:.1f}" width="12" height="{h:.1f}" fill="{f}"/>')
        body.append(txt(pad + 16, y + 30, L["name"], 15, tc, "700"))
        body.append(txt(pad + 16, y + 50, L["sub"], 12, SUB))
        cx, cy = pad + lw + cpad, y + cpad
        for row in laid[i]:
            x = cx
            for label, note, w in row:
                body.append(rrect(x, cy, w, chip_h, "#f8fafc", "#dbe2ea", rx=8, sw=1.2))
                body.append(txt(x + 13, cy + 20, label, 12.6, INK, "600"))
                if note:
                    body.append(txt(x + 13 + len(label) * 8.1 + 7, cy + 20, note, 11.2, SUB))
                x += w + chip_gap
            cy += chip_h + chip_gap
        if i < len(layers) - 1:
            ax = pad + main_w / 2
            body.append(arrow(ax, y + h + arrow_gap - 5, ax, y + h + 5, LINE, w=2.4, hl=9))
            if L.get("edge"):
                body.append(txt(ax + 12, y + h + arrow_gap / 2 + 4, L["edge"], 11.5, SUB))
        y += h + arrow_gap

    sx = pad + main_w + 18
    sy = y0
    for headtxt, lines, hh in side_cards:
        body.append(rrect(sx, sy, side_w, hh, "#fcfcfd", "#e2e8f0", rx=12, sw=1.5))
        body.append(txt(sx + 16, sy + 26, headtxt, 13.5, INK, "700"))
        ly = sy + 48
        for first, ln in lines:
            if first:
                body.append(f'<circle cx="{sx+20}" cy="{ly-4}" r="2.2" fill="{PAL["emerald"][1]}"/>')
            body.append(txt(sx + 30, ly, ln, 12.1, "#334155"))
            ly += 17
        sy += hh + 14
    body.append("</svg>")
    return "".join(body)


def fig_chiprow(title, subtitle, groups, note=None, W=980):
    """A labelled list of short chips in rows (used for the knowledge.md sections)."""
    head, y0 = header(W, title, subtitle)
    pad, gap, h = 30, 10, 36
    rows, cur, curw = [], [], 0
    avail = W - 2 * pad
    for g in groups:
        w = len(g) * 7.0 + 26
        if cur and curw + w + gap > avail:
            rows.append(cur)
            cur, curw = [], 0
        cur.append((g, w))
        curw += w + gap
    if cur:
        rows.append(cur)
    H = y0 + len(rows) * (h + gap) + (34 if note else 10)
    body = [svg_open(W, H, title), head]
    y = y0
    for row in rows:
        x = pad
        for g, w in row:
            body.append(rrect(x, y, w, h, PAL["emerald"][0], PAL["emerald"][1], rx=9, sw=1.3))
            body.append(txt(x + 13, y + 23, g, 12.6, PAL["emerald"][2], "600"))
            x += w + gap
        y += h + gap
    if note:
        for ln in wrap_px(note, W - 60, 12.4):
            body.append(txt(W / 2, y + 14, ln, 12.4, SUB, "normal", "middle"))
            y += 17
    body.append("</svg>")
    return "".join(body)


# =========================================================== the ten figures
FIGS = {}

FIGS["masthead"] = fig_metrics(
    "AI research system: one that teaches itself and produces ideas",
    "Yuting Huang - Dymon Asia Capital (Singapore) - buy-side tech research - as of 2026-10-14",
    [
        ("47", "stocks that already have a _knowledge.md"),
        ("14", "coverage sectors (vault archive layer)"),
        ("15,415 / 34,043", "relationship-graph nodes / edges (kb.db)"),
        ("7", "local panels online (ports 8790-8799)"),
        ("~35", "projects under ~/repos"),
        ("15+", "self-built research skills"),
    ],
    "1 Goal: a self-teaching AI  -  2 Architecture map  -  3 Data sources  -  4 Research-skill pipeline  "
    "-  5 Per-stock knowledge base (stock-kb)  -  6 Panels  -  7 AI runtime and memory  -  "
    "8 Governance rules  -  9 Where it stands and what is next  -  10 Current limits",
)

FIGS["loop"] = fig_flow(
    "01 The goal: a research AI that teaches itself",
    "\"A system that keeps absorbing knowledge, learns how each stock 'evolves', and ends up producing investment ideas.\"",
    [
        {"num": 1, "tag": "Absorb", "color": "blue",
         "head": "Take the information in",
         "bullets": ["Sell side, conference calls, email, X, Bloomberg, FactSet, company disclosure - all of it comes in",
                     "Every piece of research writes its conclusion back into that stock's knowledge.md",
                     "Inter-company relationships are written into the relationship graph"],
         "foot": "running"},
        {"num": 2, "tag": "Evolve", "color": "emerald",
         "head": "Learn how the stock evolves",
         "bullets": ["Record how the narrative, the drivers, the valuation and management's promises change",
                     "Score each call at T+5 / T+20 against what the price actually did",
                     "Learn which information actually matters for this stock"],
         "foot": "partly built"},
        {"num": 3, "tag": "Output", "color": "amber",
         "head": "Produce ideas",
         "bullets": ["Compare the knowledge structure against what the market expects, and look for the gap",
                     "Which driver is changing with no price reaction; which narrative is about to turn",
                     "Form long and short ideas that can be tracked"],
         "foot": "to be built"},
        {"num": 4, "tag": "Feedback", "color": "purple",
         "head": "Feed the result back",
         "bullets": ["Wins and losses are written back into the knowledge base",
                     "Driver weights and source reliability get corrected",
                     "This correction loop is what \"self-teaching\" means"]},
    ],
    note="Not a pile of separate report tools - a closed loop. The per-stock knowledge base is the system's memory, "
         "the research skills are its learning actions, and ideas are its output.",
    W=1180, gap=34,
)

FIGS["questions"] = fig_flow(
    "The three questions the system has to answer",
    None,
    [
        {"tag": "Absorb", "color": "blue",
         "head": "What state is this stock in right now?",
         "bullets": ["Narrative, drivers, number anchors, valuation, catalysts, management promises",
                     "One page a human can read - and a machine can read too (<TICKER>_knowledge.md)"]},
        {"tag": "Evolve", "color": "emerald",
         "head": "How much does new information matter, and was the call right?",
         "bullets": ["Score every headline for relevance, direction and magnitude against each related stock",
                     "Reconcile against the actual move afterwards; keep a hit rate per driver and per source",
                     "Use that hit rate to re-calibrate the knowledge structure"]},
        {"tag": "Output", "color": "amber",
         "head": "Where is the opportunity?",
         "bullets": ["Hunt for expectation gaps and transmission chains across coverage and the relationship graph",
                     "Output ideas with the argument, the counter-case and the metric to track"]},
    ],
    arrows=False, W=1180, gap=28,
)

FIGS["arch"] = fig_stack(
    "02 Architecture map",
    "Five layers, bottom up: first-party sources -> collection tools -> local data -> AI research layer -> knowledge base and delivery. "
    "The right-hand column runs through all five.",
    [
        {"name": "Delivery layer", "sub": "where a human reads it", "color": "amber", "edge": "",
         "chips": [("Obsidian vault", "YH - Tech"), ("Workbench 8790", "panel portal"),
                   ("[AI report] email", "to self"), ("AI Desk 8799", "Ben assigns tasks"),
                   ("relationship-graph.html", "")]},
        {"name": "Per-stock knowledge base", "sub": "stock-kb - the system's memory", "color": "emerald",
         "edge": "write-back",
         "chips": [("<TICKER>_knowledge.md", "K0-K15"), ("kb.db", "relationship graph"),
                   ("kb.add", "record a relationship on the spot"), ("impact", "routing prototype"),
                   ("write-back hook", "gate")]},
        {"name": "AI research layer", "sub": "skills + agents", "color": "blue", "edge": "",
         "chips": [("initiating-coverage v2", ""), ("earnings-preview", ""),
                   ("earnings-review V1/V2/V3", ""), ("investor-day-preview / event-review", ""),
                   ("stock-move-review", ""), ("thesis-stress-test", ""),
                   ("company-one-pager", ""), ("bbg-earnings-scorecard", "")]},
        {"name": "Local data layer", "sub": "SQLite + files", "color": "purple", "edge": "",
         "chips": [("dashboard.db", "email / gstocks"), ("valuation.db", "Fwd PE 10y"),
                   ("rating_events", "rating backtest"), ("kb.db", ""),
                   ("Data/By Company/<T>", "research md, models, transcripts"),
                   ("db-inventory", "register")]},
        {"name": "Collection layer", "sub": "scripts first, browser shell as a fallback", "color": "teal",
         "edge": "",
         "chips": [("alphasense-crawler", ""), ("broker-models", "GS/UBS/MS/Citi"),
                   ("visible-alpha-downloader", ""), ("xbbg / bbg-automation", ""),
                   ("bbg-headlines", ""), ("dbgate-client", "FactSet"), ("crawl4ai-local", ""),
                   ("Outlook COM", ""), ("call-recorder", ""), ("mp4-transcript", "")]},
        {"name": "First-party sources", "sub": "external", "color": "gray", "edge": "",
         "chips": [("Bloomberg Terminal + BBG MCP", ""), ("AlphaSense", ""),
                   ("sell-side portals + Visible Alpha", ""), ("FactSet", "dbgate-fds"),
                   ("Dymon MCP", "bank feed / X / sentiment"), ("Outlook email", ""),
                   ("Alpha Pai", ""), ("SEC EDGAR / IR sites", "")]},
    ],
    [
        {"head": "AI runtime layer",
         "bullets": ["Claude Code (desktop + terminal agents)",
                     "Codex (panel back end, gpt-6-luna, low effort)",
                     "Background jobs in parallel, at most 7 agents"]},
        {"head": "Shared memory",
         "bullets": ["L3 rules: SOUL / USER / COMMUNICATION / WORKSPACE",
                     "Fact notes + MEMORY.md routing table",
                     "axioms decision principles (G01 = the top-level goal)",
                     "ai_heartbeat: daily watch / weekly reflection"]},
        {"head": "Enforcement",
         "bullets": ["knowledge write-back Stop hook",
                     "relationship-reminder hook",
                     "check_gate.py review-checklist gate",
                     "Scheduled jobs (Fwd PE, DB inventory, Call Recorder, AI Desk keepalive, move-explainer snapshot)"]},
        {"head": "Security boundary",
         "bullets": ["Keys go through DPAPI, never into config",
                     "Outbound actions are opt-in plus confirmation",
                     "Reports stay local; no artifacts are sent out"]},
    ],
    W=1240,
)

FIGS["sources"] = _NOTE_WRAP(fig_table(
    "03 Data sources and collection",
    "Rule of thumb: take the cheapest route that does not change the conclusion - official API > page XHR > "
    "background request reusing the login > browser automation. Portal scraping runs inside an already-logged-in "
    "Chrome (CDP 9222); captchas and press-and-hold go to a human.",
    ["Source", "What is taken from it"],
    [
        ["AlphaSense", "Sell-side research, event transcripts, chart search, Gen Search"],
        ["Bloomberg", "BEst consensus, PIT history, guidance, short interest, news"],
        ["Sell-side portals", "GS / UBS / MS / Citi analyst Excel models"],
        ["Visible Alpha", "Consensus broken out by broker, preview Excel"],
        ["FactSet", "Estimates, actuals, supply chain, fundamentals"],
        ["Dymon MCP", "Full-text bank feed (JPM/MS/UBS/Nomura/Macquarie), R&S PDFs, sentiment, X"],
        ["Email", "Sell-side morning notes, comments, meeting invitations"],
        ["Alpha Pai", "A-share research and Chinese-language minutes; US-stock minutes and roadshows"],
        ["Web pages", "IR pages, original media text"],
        ["Audio / video", "Meeting recordings, conference calls, YouTube"],
    ],
    weights=[1, 3.4], W=1060, first_color=PAL["emerald"][2],
    note="Default is to query every source. Email, Bloomberg, Dymon MCP, dbgate and AlphaSense are all checked before "
         "a conclusion is given; a quick answer is only shorter, never thinner. A source that could not be reached is "
         "named in the reply.",
))

FIGS["pipeline"] = _NOTE_WRAP(fig_flow(
    "04 The research-skill pipeline",
    "Each skill is a reusable SOP in ~/.claude/skills/ (master copy in ~/repos/scripts/) with one data source, "
    "one evidence-tagging convention, one output path and one write-back requirement - strung around the life cycle of a single stock.",
    [
        {"tag": "Build a position", "color": "blue", "head": "initiating-coverage v2",
         "bullets": ["11-chapter depth", "company-one-pager (chapters 1/2/9/11)"]},
        {"tag": "Before results", "color": "emerald", "head": "earnings-preview",
         "bullets": ["Key debate with evidence for and against", "VA consensus", "Bull / Base / Bear bars"]},
        {"tag": "After results", "color": "amber", "head": "earnings-review, three passes",
         "bullets": ["V1 within seconds of the IR release", "V2 after the call", "V3 the complete version",
                     "Every pass goes out as an email"]},
        {"tag": "Events", "color": "purple", "head": "investor-day-preview, company-event-review",
         "bullets": ["Event map + BEst, before and after the event"]},
        {"tag": "Moves", "color": "teal", "head": "stock-move-review",
         "bullets": ["Layered attribution of the move", "Full cause checklist as a gate"]},
    ],
    note="Shared output standard: Simplified Chinese, a \"core conclusion\" at the top, a script-generated table of "
         "contents for long reports; every sentence carries a clickable source and any \"market expectation\" must name "
         "the sell-side house it came from; reports to Company/<sector>/<TICKER>, working data to Data/By Company/<TICKER>; "
         "finish by writing back knowledge.md, recording relationships and adding the name to Coverage.",
    W=1240, gap=26,
))

FIGS["stockkb"] = _NOTE_WRAP(fig_flow(
    "05 The per-stock knowledge base (stock-kb)",
    "~/repos/stock-kb - plan in PLAN.md v0.1 - rendered into the vault at Investment research/_KB/. Three layers:",
    [
        {"tag": "J1 Routing", "color": "blue", "head": "Zero-token routing",
         "bullets": ["Aliases / cashtags / gstocks / the relationship graph narrow a headline to candidates (ticker, signal)"],
         "foot": "impact prototype"},
        {"tag": "J2 Judgement", "color": "emerald", "head": "Read the stock's own file",
         "bullets": ["Condensed K3/K4/K6/K7/K8 sections", "Output relevance, driver, direction, magnitude, confidence"],
         "foot": "planned"},
        {"tag": "D Database", "color": "purple", "head": "kb.db",
         "bullets": ["Relationship graph already built", "mentions / impact_log / catalysts tables"],
         "foot": "partly built"},
        {"tag": "K Knowledge", "color": "amber", "head": "One <TICKER>_knowledge.md per stock",
         "bullets": ["Fixed K0-K15 section structure"], "foot": "47 stocks"},
        {"tag": "J4 Validation", "color": "teal", "head": "Score it afterwards",
         "bullets": ["Reconcile against the real move at T+5 / T+20", "Keep a hit rate"], "foot": "planned"},
    ],
    note="Where the relationships come from: coverage groupings, raw FactSet supply-chain JSON, and edges found by hand "
         "during research. Write-back is guaranteed by hooks, not by remembering: knowledge_tracker.py logs what was "
         "written this session, knowledge_gate.py stops a report whose knowledge file is newer than the report and asks "
         "for the write-back, relation_reminder.py prompts for relationships when a research file is saved.",
    arrows=True, W=1240, gap=24,
))

FIGS["ksections"] = fig_chiprow(
    "The fixed sections of a knowledge.md",
    "Skeleton generated with a zero-token script; every section says which skill is allowed to write it back",
    ["K0 Header frontmatter", "K1 Company on a page + relationship table", "K2 Entity dictionary (routing keys)",
     "K3 Current narrative", "K4 Share-price drivers", "K5 Valuation + forward PE chart",
     "K6-K9 Number anchors / catalysts / promises / sell-side disagreement",
     "K10-K14 Sources, local-database index, history", "K15 Research method"],
    note="Sections still to be built say which skill will fill them - they are never padded out by hand.",
    W=1120,
)

FIGS["panels"] = _NOTE_WRAP(fig_table(
    "06 The local panels",
    "All under ~/repos/, surfaced through one iframe portal at Workbench 8790; 8790 is shared with Ben over SSO.",
    ["Port", "Panel", "What it is for", "Status"],
    [
        ["8790", "Workbench", "The front door opened every day: one page switches between all the panels below, so no port numbers to remember. Also how Ben reaches the tool set.", "online"],
        ["8791", "Sell-side Dashboard", "See what every house is saying right now: several hundred research emails a day grouped by stock and by theme, with abstracts, scanned in a few minutes instead of opened one by one.", "online"],
        ["8795", "X Watchlist", "Watch what a named list of X accounts says about covered stocks - market mood and first-hand signal, without scrolling the feed.", "online"],
        ["8765", "Call Recorder", "Manage sell-side calls and roadshows: one table of everything coming up, sorted into the right timezone, tick the ones to attend and registration is arranged, minutes come back afterwards.", "online"],
        ["8797", "Coverage Tracker", "Which stocks are covered, which sector each sits in, how far the research has got on each; every skill reads it to decide where a report goes.", "online"],
        ["8798", "Fwd PE Dashboard", "Is it expensive or cheap: each stock's forward PE against its own 10-year mean and range, and which percentile it is in now.", "online"],
        ["8799", "AI Desk", "The research assistant Ben uses: he asks or assigns a task directly, the AI mails the result to his own inbox, without going through Yuting.", "online"],
        ["8787", "ELS AI console", "Web research chat: talk to the AI about research in the browser and let it call the local data connections.", "not running"],
    ],
    weights=[0.5, 1.4, 5.2, 0.7], W=1200, first_color=PAL["emerald"][2],
    note="Also on the command line: move-explainer (mx explain TICKER DATE - market -> sector -> peers -> single-stock "
         "residual attribution), rating-backtest (rating-event backtest library), narrative-backtest, and db-inventory "
         "(the register of every local database, rebuilt at 08:00 and 18:00 daily).",
))

FIGS["scenario"] = fig_table(
    "Actual numbers mapped onto the pre-call scenario (Morgan Stanley 3Q26)",
    "English reconstruction of the table on screen at 21:10. The Bull / Base / Bear bars were set before the print; "
    "the last column is simply which bar the actual number landed in.",
    ["Line", "Pre-call scenario bars (from the preview)", "Actual", "Landed in"],
    [
        ["Diluted EPS", "Bull >= $3.25  |  Base $3.00-$3.25  |  Bear < $3.00", "$3.03", "Base"],
        ["Net revenue", "Bull >= $20,800  |  Base $20,000-$20,800  |  Bear < $20,000", "$20,338", "Base"],
        ["Equity trading", "Bull >= $5,800  |  Base $5,300-$5,800  |  Bear < $5,300", "$5,799", "Base"],
        ["FICC trading", "Bull >= $2,100  |  Base $1,900-$2,100  |  Bear < $1,900", "$2,011", "Base"],
        ["ISG other", "Base >= -$150  |  Bear < -$150", "$60", "Base"],
        ["ISG investment banking total", "Bull >= $2,350", "$2,159", "Base"],
        ["Advisory", "Bull >= $850", "$887", "Bull"],
        ["ECM underwriting", "Base >= $500  |  Bear < $500", "$525", "Base"],
        ["WM pre-tax margin (calculated)", "Bull >= 31.5%  |  Base 30.0-31.5%  |  Bear < 30.0%", "30.4%", "Base"],
        ["WM net new assets", "Bull >= $110.0  |  Base $80.0-$110.0  |  Bear < $80.0", "$232.4", "Bull"],
        ["Fee-based flows", "Bull >= $45.0  |  Base $35.0-$45.0  |  Bear < $35.0", "$80.5", "Bull"],
    ],
    weights=[1.5, 3.4, 0.8, 0.8], W=1160, first_color=PAL["emerald"][2],
)

FIGS["limits"] = _NOTE_WRAP(fig_flow(
    "10 Where it is limited today",
    "Four bottlenecks. (1), (2) and (4) are resource and data problems - money and an interface relieve them. "
    "(3) decides how well the system can actually learn.",
    [
        {"num": 1, "tag": "Compute and sandbox", "color": "red",
         "head": "Everything runs on one laptop",
         "bullets": ["Every task runs on my own company machine (AVD SE-AVD-468, Windows, no admin rights)",
                     "Research tasks are heavy: parallel agents, browser automation, PDF parsing, local transcription "
                     "and seven resident panels all at once - they fight each other for resources, and with my own day-to-day work",
                     "What is needed is a separate sandbox, ideally a Mac: tasks run inside it without disturbing the machine "
                     "in front of me, and a failure does not spill onto the host",
                     "Windows is the weaker fit for this kind of workflow - paths, encodings, shells and process management "
                     "all have traps; much of the tool chain is smoother on Mac/Unix"]},
        {"num": 2, "tag": "Token cost and speed", "color": "amber",
         "head": "The base has to be built before it can evolve",
         "bullets": ["The right order is: build a complete knowledge base for every stock first, then study the \"evolution\" on top of that base",
                     "Without enough stocks and enough time depth, there is nothing to learn from about what information really matters",
                     "But building a complete knowledge base is expensive and slow: it needs a large volume of sell-side reports, "
                     "transcripts and data",
                     "Of the 47 stocks today most are still a zero-token skeleton; only the handful that have been through an "
                     "initiation / preview / review are genuinely filled in",
                     "To cover every stock, the per-stock build cost has to come down or the token budget has to go up sharply"]},
        {"num": 3, "tag": "Taste and structure", "color": "purple",
         "head": "Where to improve still has to come from me",
         "bullets": ["Deciding where the system should change needs my taste and my thinking, and that cannot be handed to the AI yet",
                     "The number of reports I can seriously read in a day is limited - that is the ceiling on how fast the whole system learns",
                     "The difficulty is not \"right or wrong\", it is what got left out: the output is usually all fact and every "
                     "single sentence is correct, yet it drifts from \"right\" because something is missing, not because something is wrong",
                     "So I have to work out what the right answer is myself first, then go back and find why it produced the one it did: "
                     "a missing source, a missing driver, a missing angle, or a method that was wrong to begin with",
                     "That step requires judgement first, and the AI cannot do it today"]},
        {"num": 4, "tag": "Data", "color": "blue",
         "head": "Sell-side reports are not machine readable",
         "bullets": ["Sell-side research is one of the most important inputs, but what arrives is basically a PDF - "
                     "no machine-readable structured version with body text, tables, forecast numbers and chart data served separately",
                     "So it has to be pulled out by PDF parsing: tables come out misaligned, numbers inside charts depend on OCR "
                     "or are simply lost, footnotes and page numbers do not line up, and the same number is defined differently "
                     "across two reports",
                     "The result: reading one report is both token-expensive and lossy, and the numbers that come out still need "
                     "a human to check them - which feeds straight back into (2)",
                     "If a machine-readable broker report were available (from the brokers or an aggregator's structured feed), "
                     "the cost and the accuracy of this whole absorb-the-knowledge step would improve markedly"]},
    ],
    orient="h", arrows=False, W=1340, gap=22,
))


if __name__ == "__main__":
    out = ["<!doctype html><meta charset=utf-8><style>body{background:#f1f5f9;margin:0;padding:24px;"
           "font-family:system-ui,sans-serif}</style>"]
    for k, v in FIGS.items():
        out.append(f"<h3 style='max-width:1200px;margin:28px auto 4px'>{k}</h3>{v}")
    open("_yuting_preview.html", "w", encoding="utf-8").write("".join(out))
    print(f"{len(FIGS)} figures -> _yuting_preview.html")
