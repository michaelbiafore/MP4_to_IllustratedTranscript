#!/usr/bin/env python3
"""
Turn one completed Udemy practice-test attempt into a formatted, portable HTML report.

Usage:
    .venv/Scripts/python.exe scripts/udemy_quiz_report.py <result-url> [--out-dir Output/Formatted]

where <result-url> is the page Udemy shows after you finish a practice test, e.g.
    https://www.udemy.com/course/{slug}/learn/quiz/{quiz_id}/result/{attempt_id}

Three API calls carry everything (measured 2026-11-28 against the live site):

  GET /api-2.0/users/me/subscribed-courses/{cid}/quizzes/{qid}/user-attempted-quizzes/{aid}/
        → results_summary: per-domain correct/incorrect tallies, elapsed time, pass mark
  GET /api-2.0/quizzes/{qid}/assessments/?version={v}
        → the 60 questions: prompt, options, correct_response, per-option feedback
  GET /api-2.0/users/me/subscribed-courses/{cid}/user-attempted-quizzes/{aid}/assessment-answers/
        → what the user actually picked, plus score (1.0 / 0.0) per question

Note the third URL: the answers endpoint has **no** `/quizzes/{qid}/` segment. The
obvious `.../quizzes/{qid}/user-attempted-quizzes/{aid}/assessment-answers/` is a 404,
and `completed_assessments` on the attempt object is empty once an attempt is finished,
so neither is a route to the user's responses.

Emits Markdown + emerald-themed portable HTML (house style:
Notes/FormattedTranscript_Style.md) — every question as a colour-coded card, the misses
pulled to the front.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import udemy_auth as ua  # noqa: E402

API = "https://www.udemy.com/api-2.0"
RESULT_URL_RE = re.compile(
    r"udemy\.com/course/(?P<slug>[^/]+)/learn/quiz/(?P<quiz>\d+)/result/(?P<attempt>\d+)"
)


# ---------------------------------------------------------------------------
# Fetch
# ---------------------------------------------------------------------------

def fetch(result_url: str) -> dict:
    m = RESULT_URL_RE.search(result_url)
    if not m:
        raise SystemExit(f"Not a Udemy quiz-result URL: {result_url}")
    slug, qid, aid = m["slug"], int(m["quiz"]), int(m["attempt"])

    sess = ua.make_session(ua.resolve_cookie_path())
    if not ua.session_is_authenticated(sess):
        raise SystemExit("Udemy cookies are stale — re-export from Cookie-Editor.")

    course = _get(sess, f"{API}/courses/{slug}/", {"fields[course]": "id,title,url"})
    cid = course["id"]

    attempt = _get(
        sess,
        f"{API}/users/me/subscribed-courses/{cid}/quizzes/{qid}/user-attempted-quizzes/{aid}/",
        {"fields[user_attempted_quiz]": "@all"},
    )
    quiz = _get(
        sess,
        f"{API}/users/me/subscribed-courses/{cid}/quizzes/{qid}/",
        {"draft": "false", "fields[quiz]": "@all"},
    )
    assessments = _get(
        sess,
        f"{API}/quizzes/{qid}/assessments/",
        {
            "version": attempt.get("version", 1),
            "page_size": 250,
            "fields[assessment]": "id,assessment_type,prompt,correct_response,"
                                  "section,question_plain,related_lectures",
        },
    )["results"]
    answers = _get(
        sess,
        f"{API}/users/me/subscribed-courses/{cid}/user-attempted-quizzes/{aid}/assessment-answers/",
        {
            "fields[user_answers_assessment]": "id,response,assessment,is_marked_for_review,score",
            "fields[assessment]": "id",
            "page_size": 250,
        },
    )["results"]

    return {
        "course": course, "quiz": quiz, "attempt": attempt,
        "assessments": assessments, "answers": answers,
        "slug": slug, "course_id": cid, "quiz_id": qid, "attempt_id": aid,
    }


def _get(sess, url: str, params: dict) -> dict:
    r = sess.get(url, params=params, timeout=60)
    if r.status_code != 200:
        raise SystemExit(f"{r.status_code} from {url}\n{r.text[:400]}")
    return r.json()


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------

LETTERS = "abcdefghijklmnopqrstuvwxyz"


def clean(s: str) -> str:
    """Udemy double-escapes: &#x27; etc. in otherwise tag-free text. Unescape once."""
    return html.unescape(s or "").strip()


def esc(s: str) -> str:
    return html.escape(s, quote=False)


# Some courses store prompts and explanations as plain text; others (e.g. Frank Kane's
# CCAR-F deck) embed real HTML. Render the markup authors actually use for formatting and
# escape everything else, so a literal `<example>` in a prompt-engineering question still
# shows up as text rather than vanishing into the DOM.
RICH_TAGS = {"p", "br", "b", "i", "em", "strong", "code", "a", "ul", "ol", "li"}
TAG_RE = re.compile(r'<(/?)([a-zA-Z][a-zA-Z0-9]*)((?:[^<>"]|"[^"]*")*)>')
HREF_RE = re.compile(r'href\s*=\s*"(https?://[^"]*)"', re.I)


def _tag(m: re.Match) -> str:
    """Re-emit an allowed tag, stripped of every attribute but a http(s) href."""
    close, name, attrs = m.group(1), m.group(2).lower(), m.group(3)
    if name == "a" and not close:
        href = HREF_RE.search(attrs)
        return f'<a href="{esc(href.group(1))}">' if href else "<a>"
    return f"<{close}{name}>"


def rich(text: str) -> str:
    """Escape text, keeping only the inline markup in RICH_TAGS."""
    out, pos = [], 0
    for m in TAG_RE.finditer(text):
        out.append(esc(text[pos:m.start()]))
        out.append(_tag(m) if m.group(2).lower() in RICH_TAGS else esc(m.group(0)))
        pos = m.end()
    out.append(esc(text[pos:]))
    return "".join(out)


def paras(text: str) -> str:
    # Authors who ship their own <p> blocks already define the paragraphing; splitting
    # those on newlines would wrap one <p> inside another.
    if re.search(r"<p[ >]", text, re.I):
        return rich(text)
    out = []
    for block in [b.strip() for b in text.split("\n") if b.strip()]:
        out.append(f"<p>{rich(block)}</p>")
    return "".join(out)


def domain_key(section: str) -> str:
    """'D1 – Agentic Architecture & Orchestration (27%)' → 'D1'."""
    m = re.match(r"\s*(D\d+)", section or "")
    return m.group(1) if m else (section or "Other")


def anchor(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "section"


def card(n: int, a: dict, picked: list[str], correct: bool, anchor_id: str = "") -> str:
    p = a["prompt"]
    right = set(a["correct_response"])
    mine = set(picked)
    cls = "qcard ok" if correct else "qcard bad"
    badge = ("<span class=\"badge ok\">Correct</span>" if correct
             else "<span class=\"badge bad\">Incorrect</span>")

    opts = []
    for i, text in enumerate(p["answers"]):
        letter = LETTERS[i]
        flags, tags = [], []
        if letter in right:
            flags.append("right")
            tags.append('<span class="tag right">Correct answer</span>')
        if letter in mine:
            flags.append("mine")
            tags.append('<span class="tag mine">Your answer</span>'
                        if letter in right else
                        '<span class="tag wrong">You chose this</span>')
        opts.append(
            f'<li class="{" ".join(flags)}">'
            f'<span class="ltr">{letter.upper()}</span>'
            f'<span class="otxt">{esc(clean(text))}{"".join(tags)}</span></li>'
        )

    # Udemy stores a per-option feedback list plus a question-level explanation; they
    # agree about half the time, so show the option feedback only when it adds something.
    explanation = clean(p.get("explanation", ""))
    fb_idx = LETTERS.index(sorted(right)[0]) if right else None
    fb = clean(p["feedbacks"][fb_idx]) if fb_idx is not None and fb_idx < len(p["feedbacks"]) else ""
    why = [explanation] if explanation else []
    if fb and fb != explanation:
        why.append(fb)

    why_html = ""
    if why:
        why_html = ('<div class="why"><span class="whyhdr">Why</span>'
                    + "".join(paras(w) for w in why) + "</div>")

    return (
        f'<div class="{cls}" id="{anchor_id or f"q{n}"}">\n'
        f'  <div class="qhead"><span class="qnum">Q{n}</span>{badge}'
        f'<span class="qdom">{esc(domain_key(a["section"]))}</span></div>\n'
        f'  <div class="qbody">{paras(clean(p["question"]))}</div>\n'
        f'  <ol class="opts">{"".join(opts)}</ol>\n'
        f'  {why_html}\n'
        f'</div>'
    )


def first_sentence(text: str, limit: int = 220) -> str:
    """Lead sentence of an explanation — the lesson, minus the scenario recap."""
    s = re.split(r"(?<=[.!?])\s+", text.strip())
    out = s[0] if s else text
    if len(out) > limit:
        out = out[: limit - 1].rsplit(" ", 1)[0] + "…"
    return out


def mirror_headings(md: str, out: list[str]) -> None:
    """Echo an inserted section's own `## X {#id}` / `### X {#id}` lines into the TOC."""
    for lvl, head, hid in re.findall(r"^(#{2,3}) (.+?) \{#([^}]+)\}\s*$", md, flags=re.M):
        out.append(("- " if len(lvl) == 2 else "    - ") + f"[{head}](#{hid})")


def build_markdown(data: dict, takeaways: dict[str, str] | None = None,
                   analysis: str = "", appendix: str = "") -> tuple[str, str]:
    quiz, attempt = data["quiz"], data["attempt"]
    summary = attempt["results_summary"]
    assessments = data["assessments"]
    by_id = {a["id"]: a for a in assessments}
    picks = {a["assessment"]["id"]: a for a in data["answers"]}

    # Canonical order = the assessment list order; number questions 1..N from it.
    numbered = []
    for n, a in enumerate(assessments, 1):
        ans = picks.get(a["id"], {})
        picked = ans.get("response", []) or []
        numbered.append((n, a, picked, ans.get("score") == 1.0))

    missed = [row for row in numbered if not row[3]]
    title = f'{data["course"]["title"]} — {clean(quiz["title"])}'
    short = clean(quiz["title"])

    mm, ss = divmod(int(summary.get("elapsed", 0)), 60)
    limit_m = int(summary.get("duration", 0)) // 60
    pct = round(100 * summary["correct"] / summary["total"])

    L: list[str] = []
    L.append(f"# {short} — Attempt Review\n")
    L.append(f"**Course:** {data['course']['title']}  ")
    L.append(f"**Attempt:** #{summary.get('index', 1)} — completed "
             f"{attempt['completion_time'][:10]}  ")
    L.append(f"**Score:** {summary['correct']} / {summary['total']} ({pct}%) — "
             f"**{'PASSED' if summary.get('passed') else 'did not pass'}** "
             f"against a {summary['pass_percent']}% pass mark  ")
    L.append(f"**Time:** {mm}m {ss:02d}s of the {limit_m}-minute limit  ")
    L.append(f"**Source:** Udemy practice test, pulled from the attempt's own API records\n")
    L.append("> Every question from the attempt, in the course's canonical order, with the "
             "option you picked, the correct option, and the author's explanation. "
             "The five you missed are reproduced first, in full, under "
             "[Questions You Missed](#questions-you-missed).\n")

    L.append("## Table of Contents {#table-of-contents}\n")
    L.append("- [Score Summary](#score-summary)")
    L.append("- [Questions You Missed](#questions-you-missed)")
    for n, *_ in missed:
        L.append(f"    - [Q{n}](#q{n})")
    # The analysis file supplies its own `## Heading {#id}` / `### Heading {#id}` lines;
    # mirror them so it is reachable from the map like every other section.
    mirror_headings(analysis, L)
    L.append("- [Full Question Review](#full-question-review)")
    doms = []
    for a in assessments:
        d = (domain_key(a["section"]), clean(a["section"]))
        if d not in doms:
            doms.append(d)
    for key, name in doms:
        L.append(f"    - [{name}](#{anchor(key)})")
    L.append("- [Key Takeaways](#key-takeaways)")
    mirror_headings(appendix, L)
    L.append("")

    # ---- Score summary -----------------------------------------------------
    L.append("---\n")
    L.append("## Score Summary {#score-summary}\n")
    L.append("| | |")
    L.append("|---|---|")
    L.append(f"| **Correct** | {summary['correct']} |")
    L.append(f"| **Incorrect** | {summary['incorrect']} |")
    L.append(f"| **Skipped / unanswered** | {summary['skipped']} / {summary['unanswered']} |")
    L.append(f"| **Result** | {pct}% against a {summary['pass_percent']}% pass mark — "
             f"**{'pass' if summary.get('passed') else 'fail'}** |")
    L.append(f"| **Time used** | {mm}m {ss:02d}s of {limit_m}m |")
    L.append("")
    L.append("### By exam domain {#by-exam-domain}\n")
    L.append("| Domain | Correct | Incorrect | Score |")
    L.append("|---|---|---|---|")
    for s in summary["sections"]:
        r = s["results"]
        dpct = round(100 * r["correct"] / r["total"])
        L.append(f"| {clean(s['name'])} | {r['correct']} / {r['total']} | "
                 f"{r['incorrect']} | {dpct}% |")
    L.append("")

    # ---- Misses ------------------------------------------------------------
    L.append("---\n")
    L.append("## Questions You Missed {#questions-you-missed}\n")
    if missed:
        L.append(f"{len(missed)} of {summary['total']}. "
                 "Each card shows the option you chose and the one the author scores as "
                 "correct.\n")
        for n, a, picked, ok in missed:
            L.append(card(n, a, picked, ok) + "\n")
    else:
        L.append("None — a clean sweep.\n")

    # ---- Analysis ----------------------------------------------------------
    # Hand-written, so it sits between the misses it discusses and the full review.
    if analysis:
        L.append("---\n")
        L.append(analysis.strip() + "\n")

    # ---- Everything --------------------------------------------------------
    L.append("---\n")
    L.append("## Full Question Review {#full-question-review}\n")
    L.append("All questions in order, grouped by exam domain. Missed questions repeat here "
             "in place so each domain reads as a whole.\n")
    for key, name in doms:
        L.append(f"### {name} {{#{anchor(key)}}}\n")
        for n, a, picked, ok in numbered:
            if domain_key(a["section"]) != key:
                continue
            L.append(card(n, a, picked, ok, anchor_id=f"q{n}-review") + "\n")

    # ---- Takeaways ---------------------------------------------------------
    L.append("---\n")
    L.append("## Key Takeaways {#key-takeaways}\n")
    if missed:
        L.append("One line per miss — the principle the question was actually testing.\n")
        L.append("| Question | Domain | The lesson |")
        L.append("|------|------|" + "-" * 70 + "|")
        for n, a, _picked, _ok in missed:
            lesson = (takeaways or {}).get(str(n)) or first_sentence(
                clean(a["prompt"].get("explanation", "")))
            L.append(f"| [Q{n}](#q{n}) | {domain_key(a['section'])} | {lesson} |")
        L.append("")
    weakest = sorted(
        summary["sections"],
        key=lambda s: s["results"]["correct"] / s["results"]["total"],
    )
    worst = [clean(s["name"]) for s in weakest if s["results"]["incorrect"]]
    if worst:
        L.append(f"**Where the gaps are:** {'; '.join(worst)}. "
                 "Everything else came back clean.\n")

    # ---- Appendix ----------------------------------------------------------
    # Reference matter (glossary and the like) belongs after the takeaways, not before.
    if appendix:
        L.append("---\n")
        L.append(appendix.strip() + "\n")

    return title, "\n".join(L)


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

QUIZ_CSS = """<style>
  /* Quiz-report additions, layered over the emerald transcript theme. */
  :root { --ok: #059669; --bad: #dc2626; --ok-soft: #ecfdf5; --bad-soft: #fef2f2; }
  .qcard { border: 1px solid var(--border); border-left: 5px solid var(--ok);
           border-radius: 8px; padding: 1.1rem 1.3rem 0.9rem; margin: 1.5rem 0;
           background: #fff; box-shadow: 0 2px 10px rgba(15,23,42,0.05); }
  .qcard.bad { border-left-color: var(--bad); }
  .qhead { display: flex; align-items: center; gap: .6rem; margin-bottom: .6rem;
           flex-wrap: wrap; }
  .qnum { font-weight: 700; color: #0f172a; font-size: 1.05rem; }
  .qdom { margin-left: auto; font-size: .78rem; letter-spacing: .04em;
          color: var(--text-dim); font-weight: 600; }
  .badge { font-size: .72rem; font-weight: 700; letter-spacing: .05em;
           text-transform: uppercase; padding: .18rem .55rem; border-radius: 999px;
           color: #fff; }
  .badge.ok { background: var(--ok); }
  .badge.bad { background: var(--bad); }
  .qbody p { margin: .45rem 0; }
  .qbody p:first-child { font-weight: 600; color: #0f172a; }
  ol.opts { list-style: none; margin: .9rem 0 .4rem; padding: 0; }
  ol.opts li { display: flex; gap: .7rem; align-items: baseline;
               padding: .55rem .7rem; margin: .3rem 0; border-radius: 6px;
               border: 1px solid transparent; }
  ol.opts li.right { background: var(--ok-soft); border-color: #a7f3d0; }
  ol.opts li.mine:not(.right) { background: var(--bad-soft); border-color: #fecaca; }
  .ltr { font-weight: 700; color: var(--text-dim); min-width: 1.1rem; }
  ol.opts li.right .ltr { color: var(--ok); }
  ol.opts li.mine:not(.right) .ltr { color: var(--bad); }
  .otxt { flex: 1; }
  .tag { display: inline-block; margin-left: .5rem; font-size: .68rem; font-weight: 700;
         letter-spacing: .04em; text-transform: uppercase; padding: .1rem .45rem;
         border-radius: 4px; vertical-align: .08em; white-space: nowrap; }
  .tag.right { background: var(--ok); color: #fff; }
  .tag.mine  { background: #d1fae5; color: #065f46; }
  .tag.wrong { background: var(--bad); color: #fff; }
  .why { background: var(--bg-soft); border-radius: 6px; padding: .7rem .9rem;
         margin-top: .7rem; font-size: .95rem; }
  .why p { margin: .35rem 0; }
  .whyhdr { display: block; font-size: .7rem; font-weight: 700; letter-spacing: .08em;
            text-transform: uppercase; color: var(--ok); margin-bottom: .2rem; }
  #key-takeaways ~ table td { vertical-align: top; }
  /* The emerald theme styles no <pre>, so pandoc's own `code{white-space:pre-wrap}`
     wins and wraps ASCII diagrams out of alignment. Pin it back to `pre` and let the
     block scroll instead of reflowing. */
  pre { background: var(--bg-soft); border: 1px solid var(--border); border-radius: 6px;
        padding: .8rem 1rem; margin: 1rem 0; overflow-x: auto; }
  pre code { white-space: pre; background: none; border: 0; padding: 0;
             font-family: "SF Mono", "Fira Code", Consolas, monospace;
             font-size: .85rem; line-height: 1.5; color: var(--text); }
  @media print { .qcard { break-inside: avoid; box-shadow: none; } }
</style>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("result_url")
    ap.add_argument("--out-dir", default="Output/Formatted")
    ap.add_argument("--stem", help="Output filename stem (default: derived from the quiz title)")
    ap.add_argument("--raw", help="Also dump the raw API payloads to this JSON path")
    ap.add_argument("--takeaways", help="JSON {question number: one-line lesson} overriding "
                                        "the auto-extracted lead sentence in Key Takeaways")
    ap.add_argument("--appendix", action="append", default=[],
                    metavar="FILE.md",
                    help="Markdown file appended after Key Takeaways (glossary, references); "
                         "its headings are mirrored into the Table of Contents. Repeatable.")
    ap.add_argument("--analysis", action="append", default=[],
                    metavar="FILE.md",
                    help="Markdown file inserted as its own section between the misses and the "
                         "full review; its '## X {#id}' headings are mirrored into the Table of "
                         "Contents. Repeatable — sections appear in the order given.")
    args = ap.parse_args()

    repo = Path(__file__).resolve().parent.parent
    data = fetch(args.result_url)
    if args.raw:
        Path(args.raw).write_text(json.dumps(data, indent=1), encoding="utf-8")

    takeaways = (json.loads(Path(args.takeaways).read_text(encoding="utf-8"))
                 if args.takeaways else None)
    analysis = "\n\n".join(Path(f).read_text(encoding="utf-8").strip()
                           for f in args.analysis)
    appendix = "\n\n".join(Path(f).read_text(encoding="utf-8").strip()
                           for f in args.appendix)
    title, md = build_markdown(data, takeaways, analysis, appendix)
    stem = args.stem or (
        re.sub(r"_+", "_",
               re.sub(r"[^A-Za-z0-9]+", "_", clean(data["quiz"]["title"])).strip("_"))
        + "_ATTEMPT_REVIEW"
    )

    out_dir = (repo / args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / f"{stem}.md"
    html_path = out_dir / f"{stem}.html"
    md_path.write_text(md, encoding="utf-8")

    css_path = out_dir / "_quiz_report_style.html"
    css_path.write_text(QUIZ_CSS, encoding="utf-8")

    cmd = [
        "pandoc", "-f", "markdown-implicit_figures", md_path.name,
        "-s", "--embed-resources",
        "-H", str((repo / "Refs/formatted_transcript_style.html").resolve()),
        "-H", css_path.name,
        "--metadata", f"title={title}",
        "-o", html_path.name,
    ]
    subprocess.run(cmd, cwd=out_dir, check=True)
    subprocess.run([sys.executable, str(repo / "scripts/heading_backlinks.py"), str(html_path)],
                   check=True)
    css_path.unlink()

    print(f"[md]   {md_path}")
    print(f"[html] {html_path}  ({html_path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
