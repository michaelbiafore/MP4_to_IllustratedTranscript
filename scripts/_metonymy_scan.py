"""Verb-driven scan for instrument-for-agent metonymy, reported by domain.

Finds <determiner> <noun phrase> <agentive verb>, drops subjects that really are agents
(you, the team, a person, Claude, a model), and prints what is left grouped by the
nearest Pass/Domain heading.

    PYTHONUTF8=1 .venv/Scripts/python.exe scripts/_metonymy_scan.py [domain-filter]

This scan is one of three, and on its own it misses most of them. Run all three.

2. Relative clauses -- "two numbers that fight", "the half that says". No determiner + noun +
   finite verb for the pattern above to match, so grep the form directly:

       grep -nE "(that|which|who) (fight|fights|wants|decides|knows|cares|refuses|likes|hides|
       tells|says|sees|judges|lies|struggles|suffers|punishes|rewards|remembers|forgets)"          scratch/_ccarp_p?.md scratch/_ccarp_answers_p?.md

3. The answer keys and the Glossary. They carry copies of body lines, and on 28 Dec four
   corrections landed in the body while their twins kept the defect. A correction that fixes the
   body and not its answer key is WORSE than no correction -- the document then contradicts
   itself. Always re-scan _ccarp_answers_p?.md and p4's Glossary after a body patch.

Triage: "X needs Y" is a requirement, not personification, and it is most of the raw hits.
Discard those first and the list becomes tractable. Restrict to finite -s forms when the noise is
high: base forms collide with nouns ("cheat sheet", "the completeness promise", "a prompt line
limiting reads").

A mechanism performing its own mechanical function is NOT the defect and stays: the vector
database hands back the stored text; a metadata filter decides which chunks may compete; a search
finds a chunk. The test is whether a human decider has been written out.
"""
import io, re, sys, glob, collections

# Verbs that need a mind, or that lend one to their subject.
VERBS = r"""ships?|decides?|chooses?|wants?|believes?|knows?|thinks?|agrees?|refuses?|insists?|
demands?|argues?|tells?|asks?|says?|promises?|judges?|cares?|hides?|admits?|remembers?|forgets?|
likes?|dislikes?|punishes?|rewards?|trusts?|blames?|expects?|prefers?|sees?|watches?|learns?|
understands?|accepts?|rejects?|allows?|permits?|flatters?|lets?|assumes?|intends?|hopes?|fears?|
worries|notices?|ignores?|respects?|obeys?|guards?|polices?|guarantees?|lies?|pretends?|tries|
attempts?|struggles?|suffers?|survives?|speaks?|listens?|reads?|hunts?|seeks?|discovers?|
realises?|realizes?|complains?|warns?|reminds?|teaches?|explains?|claims?|concludes?|reasons?|
negotiates?|owns?|cheats?|panics?|forgives?|needs?|minds?|recalls?|recognises?|recognizes?"""
VERBS = re.sub(r"\s+", "", VERBS)

# Subjects that genuinely act: people, organisations, and the model itself.
AGENT = re.compile(r"""\b(you|we|i|they|he|she|team|teams|person|people|engineer|engineers|
developer|developers|customer|customers|user|users|reader|readers|leadership|stakeholder|
stakeholders|owner|owners|anthropic|claude|model|models|agent|agents|assistant|examiner|
examiners|candidate|operator|operators|staff|sre|on-call|attacker|attackers|auditor|auditors|
reviewer|reviewers|lawyer|lawyers|vendor|vendors|client|clients|caller|callers|judge|judges|
grader|graders|lecturer|author|authors|everyone|nobody|someone|anyone|who|that|which|it|
company|companies|organisation|organization|board|regulator|regulators|manager|managers)\b""",
    re.I | re.X)

DET = r"(?:a|an|the|every|each|no|any|one|your|its|their|this|that|those|these|my|our|his|her|some|most|both|either|neither)"
PAT = re.compile(r"\b" + DET + r"\s+((?:[\w'’-]+[ -]){0,3}[\w'’-]+)\s+(" + VERBS + r")\b", re.I)

HEAD = re.compile(r"^#{2,4}\s+(.*?)(?:\s*\{.*\})?\s*$")

want = sys.argv[1].lower() if len(sys.argv) > 1 else None
rows = []
for f in sorted(glob.glob("scratch/_ccarp_p?.md")) + sorted(glob.glob("scratch/_ccarp_answers_p?.md")):
    sec = "(front matter)"
    for n, line in enumerate(io.open(f, encoding="utf-8"), 1):
        m = HEAD.match(line)
        if m and ("Domain" in m.group(1) or "Part" in m.group(1) or "Glossary" in m.group(1)
                  or "Pairs" in m.group(1) or "Terms of art" in m.group(1)
                  or "Takeaways" in m.group(1) or "Calendar" in m.group(1)
                  or "Gate" in m.group(1) or "Exam Day" in m.group(1)):
            sec = m.group(1)
        key = re.search(r"ANSWER KEY — [^\]]*", line)
        if key:
            sec = key.group(0)
        for g in PAT.finditer(line):
            subj, verb = g.group(1), g.group(2)
            if AGENT.search(subj):
                continue
            if want and want not in sec.lower():
                continue
            s = max(0, g.start() - 55); e = min(len(line), g.end() + 75)
            rows.append((sec, f.split("/")[-1].split("\\")[-1], n, subj.lower() + " " + verb.lower(),
                         line[s:e].strip()))

by = collections.OrderedDict()
for sec, f, n, pair, ctx in rows:
    by.setdefault(sec, []).append((f, n, pair, ctx))
for sec, items in by.items():
    print("\n=== %s  (%d)" % (sec, len(items)))
    for f, n, pair, ctx in items:
        print("  %s:%-4d [%s]  ...%s..." % (f, n, pair, ctx))
print("\nTOTAL %d" % len(rows))
