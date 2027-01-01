#!/usr/bin/env python3
"""
The mechanical half of the editorial pass for a Udemy document.

Three jobs, all of them derivable from module.json rather than from judgement, so they
replay identically on every rebuild:

1. **Heading structure.** The draft gives every lecture a `##`. This course groups its
   lectures under short "Intro:" lectures that open a topic, so an `Intro:` lecture
   becomes the `##` for its topic and the lectures that follow become `###` under it.
   Both get their redundant prefixes stripped -- "Intro: The Exam" -> "The Exam", and
   "The Exam: What Architects Decide" -> "What Architects Decide" -- which is what makes
   a 20-lecture document navigable. Headings are never numbered and em dashes are kept
   out of them, because pandoc mangles both.

2. **The intro blockquote.** Replaces the draft's TODO with the attribution this
   document actually needs: where the narration came from, that the timestamps are one
   continuous ladder, where the figures came from and why they carry no timestamp, and
   what was corrected.

3. **The Resources table.** ExternalLink supplementary assets are not files and have no
   size, so they are not in downloads/index.json; they are rendered here instead.

Key Takeaways stays a stub -- it is the one part that is genuinely a judgement call.

Usage:
    python scripts/udemy_editorial.py <module_dir> <document.md>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


_SECTION_RECAP_RE = re.compile(r"^\s*\[section recap\]\s*", re.I)


def structural_heading(title: str) -> str:
    """Rename a heading that names its position instead of its subject.

    A course that opens every section with a lecture called exactly "Intro" and closes
    it with "[Section Recap] <the section title again>" yields a table of contents whose
    first entry says "Intro" and whose last repeats the document title. Neither tells
    the reader anything, and in a one-document-per-section build the position is already
    obvious, so both are renamed to what they are. Any other title is returned
    unchanged, so this is inert on a course that does not use the convention.
    """
    t = title.strip()
    if t.lower() in ("intro", "introduction"):
        return "Section Overview"
    if _SECTION_RECAP_RE.match(t):
        return "Section Recap"
    return title


def strip_prefix(title: str, kind: str = "regular") -> str:
    """'Intro: The Exam' -> 'The Exam'; 'The Exam: What Architects Decide' -> 'What
    Architects Decide'. Only strips a leading 'Topic: ' label, never a real colon in a
    sentence, and never leaves an empty heading."""
    t = re.sub(r"^\s*(intro|inro)\s*:\s*", "", title, flags=re.I)
    if kind == "lab":
        # "Lab 1a: Build MCP Server" keeps its label -- the reader needs to know this
        # section is a hands-on session, not another explanatory lecture.
        return t.replace("—", "-").strip()
    m = re.match(r"^[^:]{3,46}:\s*(\S.*)$", t)
    if m and len(m.group(1)) >= 4:
        t = m.group(1)
    # One lecture is titled "Tool-Use Loop: : Choosing The Next Tool Call" -- the course's
    # own double colon -- which left the heading starting with a colon.
    t = t.lstrip(": -–—").strip()
    return t.replace("—", "-").replace("  ", " ").strip()


def restructure(text: str, mod: dict,
                strip_prefixes: bool = True) -> tuple[str, int, int]:
    """Promote Intro lectures to ##, demote the rest to ###.

    `strip_prefixes` is the CCAR-F "Topic: Subtopic" convention, where the part before
    the colon repeats the enclosing ## and is noise in the heading. It is wrong for a
    course that does not use that convention: in the Agentic AI Security Masterclass
    "IAM Platforms: Entra, Bedrock, AgentForce" would lose the half that says what the
    lecture is about. Pass False there.
    """
    lessons = mod["lessons"]
    by_title = {l["title"]: l for l in lessons}

    def head(title: str, kind: str | None) -> str:
        # Structural renames apply either way: they are about the heading's role in
        # the document, not about the course's "Topic: Subtopic" naming convention.
        structural = structural_heading(title)
        if structural != title:
            return structural
        return strip_prefix(title, kind) if strip_prefixes \
            else title.replace("—", "-").strip()

    out, n_h2, n_h3 = [], 0, 0
    current_is_topic = False
    for ln in text.splitlines():
        if ln.startswith("## ") and not ln.startswith("## Table") :
            title = ln[3:].strip()
            les = by_title.get(title)
            if les is None:
                out.append(ln)
                continue
            if les.get("udemy_kind") == "intro":
                out.append(f"## {head(title, les.get('udemy_kind'))}")
                current_is_topic = True
                n_h2 += 1
            # A Lab is a standalone practical session of 8-15 minutes, not a subsection
            # of the topic that happens to precede it -- in this document "Lab:
            # Prerequisites" follows the Messages API lectures but is course setup.
            elif current_is_topic and les.get("udemy_kind") == "regular":
                out.append(f"### {head(title, les.get('udemy_kind'))}")
                n_h3 += 1
            else:
                out.append(f"## {head(title, les.get('udemy_kind'))}")
                current_is_topic = False
                n_h2 += 1
            continue
        out.append(ln)
    return "\n".join(out) + "\n", n_h2, n_h3


def intro_blockquote(mod: dict, corrections: list[dict], n_figs: int,
                     fig_source: str = "video", deck_kind: str = "",
                     fig_width: int = 1280) -> str:
    n_man = sum(1 for l in mod["lessons"] if l.get("caption_source") == "manual")
    n_auto = sum(1 for l in mod["lessons"] if l.get("caption_source") == "auto")
    n_whisp = sum(1 for l in mod["lessons"] if l.get("caption_source") == "whisper")
    mix = []
    if n_man:
        mix.append(f"{n_man} written by the publisher")
    if n_auto:
        mix.append(f"{n_auto} generated automatically by Udemy")
    if n_whisp:
        mix.append(f"{n_whisp} transcribed here with Whisper, because the platform "
                   f"ships no caption track for them at all")
    if not mix:
        mixtxt = "supplied by the publisher"
    elif len(mix) == 1:
        mixtxt = mix[0]
    else:
        mixtxt = ", ".join(mix[:-1]) + " and " + mix[-1]

    # Two different kinds of correction, and conflating them would misdescribe what was
    # changed: the auto-captioner mis-hears product names ("cloud" for Claude), and it
    # writes identifiers as the speaker pronounced them ("stop reason" for stop_reason).
    # The capitalisation heuristic is only a default: "agenic" -> "agentic" is a
    # mis-heard word, not a spoken API identifier, and listing it as one reads wrong.
    # A correction may say which it is with "kind": "name" | "ident".
    def kind_of(c: dict) -> str:
        return c.get("kind") or ("name" if c["replace"][0].isupper() else "ident")

    # The blockquote shows only the first few of each kind, and list ORDER is fixed by
    # correctness (a specific rule has to run before the general one it protects), not
    # by how much a reader learns from it. Without this, a CCAR-F document declared
    # "clodk -> Claude" and "prongs clots -> prompts Claude" -- two one-off repairs --
    # and never mentioned the 427 occurrences of "cloud" that matter. A rule may set
    # "declare": true to be listed first; everything else keeps list order.
    def ordered(kind: str) -> list[dict]:
        rules = [c for c in corrections if kind_of(c) == kind]
        return ([c for c in rules if c.get("declare")]
                + [c for c in rules if not c.get("declare")])

    names = ordered("name")
    idents = ordered("ident")
    bits = []
    if names:
        bits.append("names the auto-captioner mis-hears are restored ("
                    + ", ".join(f"*{c.get('says') or c['find']}* → **{c['replace']}**"
                                for c in names[:4]) + ")")
    if idents:
        # Several spoken forms can land on the same identifier ("cloud md" and
        # "cloud.md" both give CLAUDE.md); listing it twice reads like an error.
        seen_id, shown = set(), []
        for c in idents:
            # A replacement that is a regex template ("\1_\2") is meaningless to a
            # reader; such a rule carries "shows" with the form they will actually see.
            r = c.get("shows") or c["replace"]
            if r not in seen_id:
                seen_id.add(r)
                shown.append(r)
        bits.append("spoken forms of API identifiers are shown as the identifiers themselves ("
                    + ", ".join(f"`{r}`" for r in shown[:6]) + ")")
    # Not str.capitalize() -- it lowercases the REST of the string, which turned
    # "**Claude**", "**Agent SDK**" and "API identifiers" into lowercase in the header.
    joined = "; ".join(bits)
    corr = (" " + joined[0].upper() + joined[1:] +
            ". Nothing else in the wording was changed.") if bits else ""

    # Where the figures came from is not boilerplate: this course mixes lectures whose
    # video downloads as a plain MP4 with lectures Udemy serves under Widevine, and the
    # second kind can carry no figure at all. Say which, and how many.
    n_drm = sum(1 for l in mod["lessons"] if l.get("drmed"))
    n_lec = len(mod["lessons"])
    if not n_figs:
        figs = ("This document carries no figures." if not n_drm else
                f"This document carries no figures: all {n_drm} of its lectures are "
                f"served under DRM, so no frame can be captured from them.")
    elif fig_source == "page":
        # Slide figures have no timestamp: nothing in a PDF records when a page was on
        # screen, and the video that would say so is DRM-locked. do_manifest() spreads
        # them evenly through their lecture, and the header has to admit that rather
        # than let the reader read them as timed screenshots.
        #
        # Say only what is true of every document. A recap deck's pages are a mix --
        # a per-lecture summary card, a section title card, a course overview slide --
        # and which of those a given document gets depends on the section, so the
        # per-figure caption is where the specific claim belongs, not here.
        plural, verb = ("" if n_figs == 1 else "s"), ("is" if n_figs == 1 else "are")
        deck = ("the recap deck this course publishes as a download"
                if deck_kind == "recap" else
                "the slide deck this course publishes as a download")
        art = "a " if n_figs == 1 else ""
        figs = (f"The {n_figs} figure{plural} {verb} {art}page{plural} of {deck}, rendered at "
                f"{fig_width} px; each figure's caption names the slide it came from. Udemy "
                f"serves this course's video under DRM, so no frame of a lecture can be "
                f"captured and nothing records when a given slide was on screen: the "
                f"figures carry no timestamp and sit at even intervals inside the "
                f"lecture they belong to, rather than at the moment they were shown.")
        if n_drm and n_drm < n_lec:
            figs += f" {n_drm} of the {n_lec} lectures are served under DRM."
    else:
        figs = (f"The {n_figs} figures are frames from the lecture video itself, "
                f"captured at native 1920×1080 and placed at the moment they appear, "
                f"so each carries its own timestamp on the same ladder.")
        if n_drm:
            figs += (f" {n_drm} of the {n_lec} lectures are served under "
                     f"DRM and so contribute narration but no frames.")

    return (
        f"> This is a lightly cleaned transcript of the {len(mod['lessons'])} lectures of "
        f"*{mod['section_title']}*, assembled from the course's own English caption "
        f"tracks — {mixtxt}. Timestamps "
        f"(`*[~MM:SS]*`) mark roughly five-minute intervals on one continuous ladder "
        f"running across the whole document, not restarting at each lecture. {figs}{corr}"
    )


def resources_table(links: list[dict]) -> str:
    if not links:
        return ""
    rows = ["## Resources", "",
            "Links the instructor attaches to the lectures in this document.", "",
            "| Resource | Lecture | Link |", "|----------|---------|------|"]
    for l in sorted(links, key=lambda x: (x["ordinal"], x["title"])):
        url = l.get("external_url") or ""
        rows.append(f"| {l['title']} | {l['lesson_title']} | <{url}> |")
    rows += ["", "---", ""]
    return "\n".join(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("doc")
    ap.add_argument("--keep-prefixes", action="store_true",
                    help="do not strip a leading 'Topic: ' from lecture headings; use "
                         "on a course that does not follow the Intro:/Topic: convention")
    a = ap.parse_args()

    mdir = Path(a.module_dir)
    doc = Path(a.doc)
    mod = json.loads((mdir / "module.json").read_text(encoding="utf-8"))
    # Same lookup order as skilljar_build_doc.load_corrections: the module's own file
    # wins, else the course-wide one. Without the fallback the header silently stopped
    # declaring corrections that were still being applied.
    corr_p = mdir / "corrections.json"
    if not corr_p.exists():
        corr_p = mdir.parent / "corrections.json"
    corrections = json.loads(corr_p.read_text(encoding="utf-8")) if corr_p.exists() else []
    links_p = mdir / "downloads" / "links.json"
    links = json.loads(links_p.read_text(encoding="utf-8")) if links_p.exists() else []
    man_p = mdir / "module_frames_manifest.json"
    man = json.loads(man_p.read_text(encoding="utf-8")) if man_p.exists() else []
    n_figs = len(man)
    # Where the figures came from is a fact of the manifest, not a property of the
    # platform: the same course can mix slide pages and real frames.
    srcs = {f.get("source") for f in man}
    fig_source = "page" if srcs == {"page"} else "video"
    # The render width is a fact of the run, not a constant: a deck whose pages are
    # themselves images needs a wider render than a vector deck (see render_pages).
    # Claiming 1280 px in the header while rendering at 1440 is a lie the reader can
    # measure with Save Image As.
    widths = {f.get("width") for f in man if f.get("width")}
    fig_width = max(widths) if widths else 1280
    pdf_map_p = mdir.parent / "pdf_map.json"
    deck_kind = ""
    if fig_source == "page" and pdf_map_p.exists():
        deck_kind = json.loads(pdf_map_p.read_text(encoding="utf-8")).get("deck_kind", "")

    text = doc.read_text(encoding="utf-8")

    # 1. intro blockquote
    todo = re.search(r"^> TODO\(editorial\).*$", text, flags=re.M)
    if todo:
        text = text[:todo.start()] + intro_blockquote(
            mod, corrections, n_figs, fig_source, deck_kind, fig_width) + text[todo.end():]
        print("  + intro blockquote")
    else:
        print("  = intro blockquote already written")

    # 2. headings
    text, n2, n3 = restructure(text, mod, strip_prefixes=not a.keep_prefixes)
    print(f"  + headings: {n2} topic (##), {n3} lecture (###)")

    # 3. resources, inserted before Key Takeaways
    if links and "## Resources" not in text:
        tbl = resources_table(links)
        i = text.find("## Key Takeaways")
        if i == -1:
            text += "\n" + tbl
        else:
            text = text[:i] + tbl + text[i:]
        print(f"  + resources table ({len(links)} links)")

    doc.write_text(text, encoding="utf-8")
    print(f"  -> {doc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
