"""Apply an ordered list of exact prose rewrites to one file.

Each pair is [old, new] or [old, new, expected_count]. Every pair must match exactly
expected_count times (default 1). Any pair that matches a different number of times
aborts the whole file untouched -- a rule that never fires is the failure mode that
ships the defect while the log claims success.

Used for the CCAR-P strategy document: edit scratch/_ccarp_p?.md through this rather
than by hand, then re-run the build chain. See the RESUME HERE block in
Notes/InterimSummary_CCAR-P.md and Notes/DefinitionRepair_Method.md.

    import sys; sys.path.insert(0, "scripts")
    from _apply_rewrites import apply
    apply("scratch/_ccarp_p1.md", [[old, new], [old2, new2, 2]])
"""
import os
import sys


def apply(path, pairs):
    doc = open(path, encoding="utf-8").read()
    orig = doc
    bad = []
    for i, pair in enumerate(pairs):
        old, new = pair[0], pair[1]
        want = pair[2] if len(pair) > 2 else 1
        n = doc.count(old)
        if n != want:
            bad.append((i, n, want, old[:70].replace("\n", " / ")))
            continue
        doc = doc.replace(old, new)
    if bad:
        print("ABORT %s -- %d bad pair(s), file untouched:" % (os.path.basename(path), len(bad)))
        for i, n, want, s in bad:
            print("   [%d] matched %d times, wanted %d: %s" % (i, n, want, s))
        return False
    open(path, "w", encoding="utf-8", newline="\n").write(doc)
    print("OK %s -- %d rewrites, %+d bytes" % (os.path.basename(path), len(pairs), len(doc) - len(orig)))
    return True
