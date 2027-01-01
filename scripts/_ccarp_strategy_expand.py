"""Expand each acronym at its first use in CCAR-P_Strategy_3PassesOver7Domains_01.md.

The repo's house style (Notes/FormattedTranscript_Style.md §2.5) requires both a
Glossary *and* an inline expansion at first use. This patches the first occurrence
of each acronym only, and fails loudly if a target string is missing or ambiguous,
so it can be re-run safely after an edit to the source parts.

Pass a document path as the one argument to expand a revision assembled
somewhere other than the default rev-01 file.

Run:  .venv/Scripts/python.exe scripts/_ccarp_strategy_expand.py [docpath]
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "Output", "Formatted",
                   "CCAR-P_Strategy_3PassesOver7Domains_01.md")

# (needle, replacement) — each needle must occur exactly once, at the first use.
PATCHES = [
    ("**Figures:** 6 inline SVG diagrams",
     "**Figures:** 6 inline **SVG** (scalable vector graphics) diagrams"),

    ("5 (RAG), 6 (agents at scale)",
     "5 (**RAG** — retrieval-augmented generation), 6 (agents at scale)"),

    ("**DemoClinic**\n(a healthcare example used for HIPAA)",
     "**DemoClinic**\n(a healthcare example used for **HIPAA**, the United States health-data regime)"),

    ("the **COO** (sponsor)",
     "the **COO** (chief operating officer — the sponsor)"),

    ("The project-management and SRE volumes.",
     "The project-management and **SRE** (site reliability engineering) volumes."),

    ("- **It does not teach the Claude API as an API.**",
     "- **It does not teach the Claude API (application programming interface) as an API.**"),

    ("An MCP server's reply is **data**",
     "An **MCP** (**Model Context Protocol**) server's reply is **data**"),

    ("including the developer who joins next month and the CI job at two in the morning",
     "including the developer who joins next month and the **CI** (continuous-integration) job at two in the morning"),

    ("Augmented LLM, workflow or agent — chosen by who owns the control flow",
     "Augmented **LLM** (large language model), workflow or agent — chosen by who owns the control flow"),

    ("cost, performance SLAs | Quality or customer experience",
     "cost, performance **SLAs** (service-level agreements) | Quality or customer experience"),

    ("Integration protocol selection — API, CLI, MCP, agent-to-agent",
     "Integration protocol selection — API, **CLI** (command-line interface), MCP, agent-to-agent"),

    ("| **Hybrid search** | Keyword (**BM25**) for codes",
     "| **Hybrid search** | Keyword (**BM25**, the standard keyword-ranking function) for codes"),

    ("| **PHI** | Health information tied to one patient",
     "| **PHI** (**protected health information**) | Health information tied to one patient"),

    ("| A **BAA** | Who may **hold** the data",
     "| A **BAA** (**business associate agreement**) | Who may **hold** the data"),

    ("the client libraries retry, the Agent SDK retries",
     "the client libraries retry, the Agent **SDK** (software development kit) retries"),

    ("6. For each of ZDR, a workspace, an audit log and a BAA",
     "6. For each of **ZDR** (zero data retention), a workspace, an audit log and a BAA"),

    ("One sentence each, no overlap: *authN / authZ*",
     "One sentence each, no overlap: *authN / authZ* (authentication / authorization)"),

    ("| **Cohen's kappa** | **TPR / TNR** |",
     "| **Cohen's kappa** | **TPR / TNR** (true-positive and true-negative rates) |"),

    ("| **Precision@k / Recall@k** | **MRR / NDCG@k** |",
     "| **Precision@k / Recall@k** | **MRR** (mean reciprocal rank) **/ NDCG@k** (normalised discounted cumulative gain) |"),

    ("A BAA, a DPA and a processor agreement",
     "A BAA, a **DPA** (data processing agreement) and a processor agreement"),
]


def main():
    doc_path = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else DOC
    with open(doc_path, encoding="utf-8") as f:
        doc = f.read()

    applied, already = 0, 0
    for needle, repl in PATCHES:
        n = doc.count(needle)
        if n == 0:
            if doc.count(repl):
                already += 1
                continue
            sys.exit("needle not found: %r" % needle[:70])
        if n > 1:
            sys.exit("needle is not unique (%d hits): %r" % (n, needle[:70]))
        doc = doc.replace(needle, repl, 1)
        applied += 1

    with open(doc_path, "w", encoding="utf-8") as f:
        f.write(doc)
    print("expansions applied: %d (already present: %d)" % (applied, already))


if __name__ == "__main__":
    main()
