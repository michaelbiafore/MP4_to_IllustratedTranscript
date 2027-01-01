#!/usr/bin/env python3
"""
Build a document's References section from links that have been proven to resolve.

Two sources feed it:

* **Lesson page links** — every href the course page carried, taken from `module.json`
  (`lessons[].links`). These are the instructors' own pointers: the Playbook Template,
  the glossary, booking links, vendor sites.
* **`references.json` in the module directory** — the authored half. Papers, tools,
  benchmarks and standards that the *narration or the slides* name but never link. A
  document that says "we use BoolQ" should let the reader reach BoolQ.

Every URL is passed through `check_links.py` before it is written, and the verdict
decides what happens to it:

    live    linked normally
    login   linked, flagged "(sign-in required)" -- LinkedIn and Google Docs `copy`
            URLs are real pages that no anonymous fetch can see, and dropping them
            would lose the instructors' own contact details
    dead    NOT written; reported on stdout so it can be fixed or removed
    error   NOT written; reported

So the section can only ever contain links that something actually answered on.

`references.json` entry shape (all but `url` optional):

    [{"title": "LLM-as-a-judge (Zheng et al., 2023)",
      "url": "https://arxiv.org/abs/2306.05685",
      "note": "the paper behind the judge pattern",
      "where": "Automated Evals"}]

Usage:
    python scripts/maven_references.py <module_dir> <document.md> [--cache PATH]
    python scripts/maven_references.py <module_dir> --report      # check only
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_links                                                  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

# Links that are plumbing rather than references: the course's own player pages, the
# platform's chrome, and anything that only makes sense inside a logged-in Maven session.
SKIP_HOST = {"maven.com", "www.maven.com"}
SKIP_RE = re.compile(r"/(?:signin|login|logout|account|settings)\b", re.I)

# A few hrefs on the course pages are malformed -- the editor wrapped a mailto in an
# http scheme. Repair rather than report, since the address itself is right.
BAD_MAILTO = re.compile(r"^https?://mailto:(.+?)/?$", re.I)


def normalise(url: str) -> str | None:
    url = (url or "").strip()
    if not url:
        return None
    m = BAD_MAILTO.match(url)
    if m:
        return "mailto:" + m.group(1)
    if url.startswith("mailto:"):
        return url
    if not url.startswith(("http://", "https://")):
        return None
    p = urlparse(url)
    if p.netloc.lower() in SKIP_HOST or SKIP_RE.search(p.path):
        return None
    return url


def pretty_title(url: str) -> str:
    """A readable label for a page link that came with no text of its own."""
    if url.startswith("mailto:"):
        # urlparse puts the address in `path` with an empty netloc, so the generic
        # host-plus-slug path below renders it as " — support@maven".
        return url[len("mailto:"):]
    p = urlparse(url)
    host = p.netloc.replace("www.", "")
    tail = [s for s in p.path.split("/") if s]
    if host == "docs.google.com":
        return "Google Doc"
    if host == "drive.google.com":
        return "Google Drive file"
    if host == "calendar.app.google":
        return "Google Calendar booking link"
    if host == "linkedin.com" and len(tail) >= 2:
        return f"LinkedIn — {tail[-1]}"
    if host == "arxiv.org" and tail:
        return f"arXiv:{tail[-1]}"
    if not tail:
        return host
    slug = re.sub(r"[-_]+", " ", tail[-1].rsplit(".", 1)[0])
    return f"{host} — {slug}" if slug else host


def gather(module_dir: Path) -> list[dict]:
    """Authored references first, then the lesson-page links not already covered."""
    out: list[dict] = []
    seen: set[str] = set()

    ref_p = module_dir / "references.json"
    if ref_p.exists():
        for r in json.loads(ref_p.read_text(encoding="utf-8")):
            u = normalise(r.get("url", ""))
            if not u or u in seen:
                continue
            seen.add(u)
            out.append({"title": r.get("title") or pretty_title(u), "url": u,
                        "note": r.get("note", ""),
                        "where": r.get("where", ""), "src": "authored"})

    mod_p = module_dir / "module.json"
    if mod_p.exists():
        mod = json.loads(mod_p.read_text(encoding="utf-8"))
        for les in mod.get("lessons") or []:
            for href in les.get("links") or []:
                u = normalise(href)
                if not u or u in seen:
                    continue
                seen.add(u)
                out.append({"title": pretty_title(u), "url": u, "note": "",
                            "where": les.get("title", ""), "src": "lesson page"})
    return out


def render(rows: list[dict], verdicts: dict[str, dict]) -> tuple[str, list[dict]]:
    """Returns (markdown, dropped). Dead and errored links never reach the document."""
    keep, dropped = [], []
    for r in rows:
        v = verdicts.get(r["url"], {}).get("verdict", "error")
        if v in ("dead", "error"):
            dropped.append({**r, "verdict": v,
                            "status": verdicts.get(r["url"], {}).get("status")})
            continue
        keep.append({**r, "verdict": v})
    if not keep:
        return "", dropped

    lines = ["## References", "",
             "*Every link below was requested before this document was built; dead "
             "links are removed rather than shipped. Links marked "
             "**(sign-in required)** answered, but only to a signed-in browser.*", "",
             "| Reference | Link | Where it comes up |", "|---|---|---|"]
    for r in keep:
        url = r["url"]
        label = "email" if url.startswith("mailto:") else "link"
        gate = " **(sign-in required)**" if r["verdict"] == "login" else ""
        title = r["title"] + (f" — {r['note']}" if r["note"] else "")
        lines.append(f"| {title} | [{label}]({url}){gate} | {r['where'] or '—'} |")
    lines.append("")
    return "\n".join(lines), dropped


def insert(md_path: Path, section: str) -> bool:
    text = md_path.read_text(encoding="utf-8")
    if "## References" in text:
        # Replace in place so a rebuild is idempotent.
        text = re.sub(r"## References\n.*?(?=\n## |\n---\n*$|$)", section,
                      text, count=1, flags=re.S)
        md_path.write_text(text, encoding="utf-8")
        return True
    # Ahead of Key Takeaways if there is one, otherwise at the end.
    marker = "\n## Key Takeaways"
    if marker in text:
        text = text.replace(marker, "\n" + section + "\n---\n" + marker, 1)
    else:
        text = text.rstrip() + "\n\n---\n\n" + section
    md_path.write_text(text, encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("module_dir")
    ap.add_argument("md", nargs="?")
    ap.add_argument("--cache", help="defaults to <course root>/links_cache.json")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--report", action="store_true", help="check and print, write nothing")
    a = ap.parse_args()

    module_dir = Path(a.module_dir)
    cache = Path(a.cache) if a.cache else module_dir.parent / "links_cache.json"
    rows = gather(module_dir)
    if not rows:
        print("references: none found (no references.json, no lesson-page links)")
        return 0

    verdicts = check_links.check_all([r["url"] for r in rows], cache, a.refresh)
    section, dropped = render(rows, verdicts)

    # stdout, not stderr: maven_course.py relays stdout on success and only shows
    # stderr when a step fails, and a dropped reference is something to see either way.
    for d in dropped:
        print(f"! dropped {d['verdict']} ({d.get('status')}): {d['url']}")
    if a.report or not a.md:
        for r in rows:
            v = verdicts.get(r["url"], {})
            print(f"  {check_links.MARKS[v.get('verdict', 'error')]} "
                  f"{str(v.get('status') or '')[:6]:>6}  {r['title'][:46]:<48} {r['url']}")
        return 1 if dropped else 0

    if section:
        insert(Path(a.md), section)
    n_gate = sum(1 for r in rows
                 if verdicts.get(r["url"], {}).get("verdict") == "login")
    print(f"references: {len(rows) - len(dropped)} link(s) verified"
          + (f", {n_gate} sign-in gated" if n_gate else "")
          + (f", {len(dropped)} dropped" if dropped else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
