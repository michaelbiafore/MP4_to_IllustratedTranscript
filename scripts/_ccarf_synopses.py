#!/usr/bin/env python3
"""Build Kane_Subsection_Synopses_01 — every section and subsection of the eleven
CCAR-F lecture transcripts, each with an operative synopsis.

Headings and their anchors are read from the sources themselves (fence-aware for the
markdown, so Section 7's 41 embedded CLAUDE.md headings are not mistaken for subsections),
so every link is to an id that actually exists.
"""
import glob
import html as H
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(r"A:\Packages\_WashRoom\MP4_to_IllustratedTranscript")
OUT = REPO / "Output" / "Formatted"
SCR = REPO / "Notes" / "ccarf_sources"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ccarf_syn_data import SYN, MISSES  # noqa: E402

STEM = "Kane_Subsection_Synopses_02"  # bump for a new version
DROP = {"Table of Contents", "Course Downloads", "Resources"}
SECTIONS = ["02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12"]


def norm(s):
    """Compare heading text across sources: pandoc smart-quotes the HTML, the markdown is plain."""
    s = H.unescape(s)
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'),
                 ("—", "-"), ("–", "-")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


def inventory():
    """[(num, title, filename, [(heading, anchor), ...]), ...] from the real sources."""
    out = []
    for p in sorted(glob.glob(str(OUT / "Udemy_CCARF_Training_*.md"))):
        num = Path(p).name.split("Training_")[1][:2]
        if num not in SECTIONS:
            continue
        lines = Path(p).read_text(encoding="utf-8").split("\n")
        fence, heads = False, []
        for ln in lines:
            if ln.startswith("```"):
                fence = not fence
                continue
            if ln.startswith("## ") and not fence:
                heads.append(ln[3:].strip())
        hp = Path(p).with_suffix(".html")
        pairs = {norm(t): i for i, t in
                 re.findall(r'<h2 id="([^"]+)"[^>]*>(.*?)</h2>', hp.read_text(encoding="utf-8"), re.S)}
        title = re.sub(r"^.*?CCAR-F Training:\s*", "", lines[0][2:]).strip()
        rows = []
        for h in heads:
            if h in DROP:
                continue
            a = pairs.get(norm(h))
            assert a, f"no anchor for {num} :: {h}"
            rows.append((h, a))
        out.append((num, title, hp.name, rows))
    return out


INV = inventory()

# every heading must have a synopsis, and every synopsis must match a heading
have = {(n, h) for n, _, _, rows in INV for h, _ in rows}
missing = sorted(have - set(SYN))
extra = sorted(set(SYN) - have)
assert not missing, f"no synopsis written for: {missing}"
assert not extra, f"synopsis for a heading that does not exist: {extra}"

CSS = """<style>
  .qflag { display:inline-block; margin-left:.45rem; padding:.08rem .42rem; border-radius:4px;
           background:#fee2e2; color:#991b1b; font-size:.66rem; font-weight:700;
           letter-spacing:.05em; vertical-align:.14em; white-space:nowrap;
           font-family:-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; }
  h3 .qflag { background:#fecaca; }
  .syn { margin:.1rem 0 1.5rem; padding-left:.95rem; border-left:3px solid #d1fae5; }
  .syn p { margin:.35rem 0; }
  .src { font-size:.78rem; color:#52606d; margin-top:.3rem; }
  .src a { font-family:"SF Mono","Fira Code",Consolas,monospace; font-size:.76rem; }
  h3 { margin-top:1.9rem; }
  .lede { background:#f5f7fa; border:1px solid #e2e8f0; border-radius:8px;
          padding:.9rem 1.2rem; margin:1.2rem 0; }
  /* pandoc's own code{white-space:pre-wrap} would reflow the tag blocks */
  pre { background:#f5f7fa; border:1px solid #e2e8f0; border-radius:6px;
        padding:.8rem 1rem; margin:1rem 0; overflow-x:auto; }
  pre code { white-space:pre; background:none; border:0; padding:0;
             font-family:"SF Mono","Fira Code",Consolas,monospace;
             font-size:.85rem; line-height:1.55; }
</style>
"""


def badges(qs):
    return "".join(f'<span class="qflag">{q}</span>' for q in qs)


P = []
A = P.append

A("# Kane CCAR-F — Subsection Synopses\n")
A("  \n".join([
    "**Source:** the eleven lecture transcripts of **Frank Kane & Puria Izady, "
    "*Ultimate Anthropic Claude Certified Architect – Foundations*** (course 7321529), "
    "Sections 2–12",
    f"**Coverage:** every section and subsection — **{sum(len(r) for _,_,_,r in INV)} headings** "
    "across 11 lectures, each with a 1–4 sentence synopsis, plus [the four exam tips](#exam-tips) "
    "the narration flags by name",
    "**Companion to:** [Practice Tests 1, 2, 3 & 4 — Who Runs This?]"
    "(Practice_Tests_1+2+3+4_04.html), whose seven Test 4 misses set the standard for what a "
    "synopsis has to capture",
]) + "\n")

A("""
> **Why this exists.** Grading the seven Test 4 misses against the full course turned up a
> pattern: **the answer is often the subsection title.** [Q19](#m-q19) is answered by a lecture
> called *When A Rule Actually Loads*; [Q50](#m-q50) by one called *Make Claude Ask Before It
> Builds*; [Q27](#m-q27) by *The Four Steps Of The Loop*. The titles are propositions, not topic
> labels, and six of the seven misses were decisively covered by the subsection they name. This
> document is the whole course rebuilt as that index — every heading, in order, with the operative
> rule underneath it rather than a description of the material.
""")

A("@@TOC@@")

A("---\n")
A("""## How To Read This {#how-to-read}

Each synopsis states **the rule that would decide a question**, not what the subsection is about.
Where a title is itself the answer, the synopsis says so. Quotations are verbatim from the
transcripts, and every heading links to the exact place it comes from.

A red badge marks a subsection that bears on one of the seven questions missed in Test 4 — the
standard this document was written against:

| | What it decides | In the analysis |
|---|---|---|""")
for q, d in MISSES.items():
    A(f"| <span class=\"qflag\">{q}</span> | {d} | "
      f"[the card](Practice_Tests_1+2+3+4_04.html#t4{q.lower()}) · "
      f"[the crosswalk](Practice_Tests_1+2+3+4_04.html#course-{q.lower()}) |")
A("""
**A caution carried from the crosswalk.** These transcripts are auto-captioned and a few key terms
are mangled — *cache invalidation* is rendered **"cash in validation"**, *Grep* as *Grab*,
*few-shot* as *few short*. Searching for the right word can miss the one passage that matters, which
is a further reason to navigate by title.
""")

A("---\n")
A((SCR / "examtips_section.md").read_text(encoding="utf-8").strip() + "\n")

A("---\n")
A(r"""## Prompt Structure Conventions {#prompt-tags}

The course teaches two XML-tag conventions — one in
[§9 Examples Beat More Instructions](#s09-examples-beat-more-instructions), one in
[§11 Where You Put It Changes What Survives](#s11-where-you-put-it-changes-what-survives) — and
**narrates both without ever writing the syntax**. Section 9 says *"You put each example in a tag
called Example. Then you put the whole set in a tag called Examples"*; Section 11 says *"You wrap
each document in document tags. Inside, one tag holds the content and another tag holds the
source."* Across all eleven transcripts there is exactly **one** literal tag, in Section 9's demo
file. This section supplies what the narration leaves out.

### Examples {#tags-examples}

Plain XML-style tags: angle brackets, a matching close tag, singular tag per item inside a plural
wrapper. The one verbatim instance in the course, from the `strict-review` skill in
[§9's demo](#s09-hands-on-demo-rewrite-a-vague-review-prompt-into-explicit-criteria---part-1):

```
Here is one finished line:

<example>
LOW | BUG | parse_date | Returns None for every date in December, because the month check stops at 11.
</example>
```

With more than one, wrap the set:

```
<examples>
  <example>
  …first example…
  </example>
  <example>
  …second example…
  </example>
</examples>
```

The demo uses a bare `<example>` with no wrapper because it shows a single example; the wrapper
earns its place when there are several and the boundary of the set would otherwise be ambiguous.

### Documents {#tags-documents}

Section 11's long-input pattern nests a source and a content tag inside each document, so a
citation can survive aggregation — the mechanism behind
[§12 Keeping The Source With The Claim](#s12-keeping-the-source-with-the-claim):

```
<documents>
  <document index="1">
    <source>q3-report.pdf</source>
    <document_content>…the full text…</document_content>
  </document>
</documents>
```

Attributes such as `index="1"` are allowed and are also just text; they give the model a stable
handle to refer back to.

### Nothing parses these {#tags-are-text}

**The angle brackets are literal characters in the prompt.** The Messages API does not parse them,
strip them, or treat `<example>` as a keyword — the string reaches the model exactly as
*"Review the file"* does. They work because Claude was trained on a great deal of XML-structured
prompt text, so it reliably uses that structure to tell a sample output from an instruction to
follow.

Two consequences worth holding:

- **The tag names are arbitrary.** `<sample>` or `<finding_example>` would work; they are
  conventions, not reserved words. What matters is that open and close match and that you stay
  consistent within a prompt. Name a tag after what it holds.
- **This is the same boundary as [Q21](#m-q21).** A tool definition is not code the platform runs,
  and an XML tag is not syntax the platform parses. Both are text put in front of the model, and
  both invite the assumption that something behind the API is interpreting them. Nothing is.
""")

for num, title, fn, rows in INV:
    A("---\n")
    sec_qs = sorted({q for h, _ in rows for q in SYN[(num, h)][1]})
    # pandoc reads {#id} as an attribute block only when it ends the heading line,
    # so any badge has to come before it.
    A(f"## Section {int(num)} — {title}" + (f" {badges(sec_qs)}" if sec_qs else "")
      + f" {{#s{num}}}\n")
    A(f'<p class="src">Source: <a href="{fn}">{fn}</a> — {len(rows)} subsections</p>\n')
    for h, anchor in rows:
        syn, qs = SYN[(num, h)]
        hid = f"s{num}-{anchor}"
        A(f"### {h}" + (f" {badges(qs)}" if qs else "") + f" {{#{hid}}}\n")
        A('<div class="syn">\n')
        A(re.sub(r"\n(?!\n)", " ", syn).strip() + "\n")
        A(f'\n<p class="src"><a href="{fn}#{anchor}">↪ read the lecture</a></p>\n')
        A("</div>\n")

A("---\n")
A("""## Index Of The Seven Misses {#miss-index}

The reverse lookup: for each question missed in Test 4, the subsections that carry its answer, in
the order you would read them.
""")
for q, d in MISSES.items():
    hits = [(num, h, f"s{num}-{a}") for num, _, _, rows in INV for h, a in rows
            if q in SYN[(num, h)][1]]
    A(f"### {q} — {d} {{#m-{q.lower()}}}\n")
    A(f"[The question card]({'Practice_Tests_1+2+3+4_04.html#t4' + q.lower()}) · "
      f"[why it was missed](Practice_Tests_1+2+3+4_04.html#course-{q.lower()})\n")
    for num, h, hid in hits:
        A(f"- **§{int(num)}** · [{h}](#{hid})")
    A("")

md = "\n".join(P)

toc = ["## Table of Contents {#table-of-contents}\n"]
for lvl, head, hid in re.findall(r"^(#{2,3}) (.+?)\s*\{#([^}]+)\}\s*$", md, flags=re.M):
    if hid == "table-of-contents":
        continue
    head = re.sub(r"\s*<span class=\"qflag\">.*", "", head)
    toc.append(("- " if len(lvl) == 2 else "    - ") + f"[{head}](#{hid})")
md = md.replace("@@TOC@@", "\n".join(toc) + "\n")

ids = re.findall(r"\{#([^}]+)\}", md)
dupes = {i for i in ids if ids.count(i) > 1}
assert not dupes, f"duplicate anchors: {sorted(dupes)}"
dangling = sorted({m for m in re.findall(r"\]\(#([^)]+)\)", md) if m not in set(ids)})
assert not dangling, f"dangling internal links: {dangling}"

md_path = OUT / f"{STEM}.md"
md_path.write_text(md, encoding="utf-8")
print(f"[md]   {md_path}  ({len(md.splitlines())} lines)")

css_path = OUT / "_syn_style.html"
css_path.write_text(CSS, encoding="utf-8")
html_path = OUT / f"{STEM}.html"
subprocess.run([
    "pandoc", "-f", "markdown-implicit_figures", md_path.name, "-s", "--embed-resources",
    "-H", str((REPO / "Refs/formatted_transcript_style.html").resolve()),
    "-H", css_path.name,
    "--metadata", "title=Kane CCAR-F — Subsection Synopses",
    "-o", html_path.name,
], cwd=OUT, check=True)
subprocess.run([sys.executable, str(REPO / "scripts/heading_backlinks.py"), str(html_path)],
               check=True)
css_path.unlink()
print(f"[html] {html_path}  ({html_path.stat().st_size // 1024} KB)")
