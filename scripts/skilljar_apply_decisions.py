#!/usr/bin/env python3
"""Apply the review pass: drop the rejected candidates, attach the written captions.

Input is the seeded picks (captions inherited from a previous build where the frame
was unchanged) plus a ``caption_decisions.json`` holding the human review of
everything that was left: ``_drops`` with a reason per rejected ref, and
``captions`` with the written caption per kept ref.

Anything still carrying a TODO caption afterwards is reported and the run fails --
a figure with no caption is a figure nobody looked at.

    python scripts/skilljar_apply_decisions.py <picks_seeded.json> <decisions.json> <out.json>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    picks_p, dec_p, out_p = (Path(x) for x in sys.argv[1:])

    picks = json.loads(picks_p.read_text(encoding="utf-8"))
    dec = json.loads(dec_p.read_text(encoding="utf-8"))
    drops = dec.get("_drops", {})
    caps = dec.get("captions", {})

    kept, dropped, missing = [], [], []
    for p in picks:
        ref = p["ref"]
        if ref in drops:
            dropped.append((ref, drops[ref]))
            continue
        if ref in caps:
            p["caption"] = caps[ref]
            p["caption_src"] = "review"
        if p.get("caption", "TODO") in ("TODO", "", None):
            missing.append(ref)
        kept.append(p)

    # Frames the review ADDS back: a screen the proposal's spacing rule skipped but
    # that the coverage gate (or the eye) says the document needs.
    adds = dec.get("_adds", {})
    if adds:
        import re
        mod = picks_p.parent
        timeline = json.loads((mod / "module_timeline.json").read_text(encoding="utf-8"))
        off = {L["ordinal"]: L["offset_s"] for L in timeline["timeline"]}
        title = {L["ordinal"]: L["title"] for L in timeline["timeline"]}
        ldir = {d.name[:3]: d.name for d in mod.iterdir()
                if d.is_dir() and re.match(r"L\d\d_", d.name)}
        have = {p["ref"] for p in kept}
        for ref, cap in adds.items():
            if ref in have:
                continue
            m = re.match(r"(L(\d\d))#(\d+)$", ref)
            if not m:
                print(f"!! cannot resolve added ref {ref}")
                continue
            o, idx = int(m.group(2)), int(m.group(3))
            kept.append({
                "ref": ref,
                "module_t": round(off[o] + (idx - 1) / 2.0, 2),
                "src": "video", "screen": "code", "lesson": title[o],
                "path": str(mod / ldir[m.group(1)] / "figs" / f"frame_{idx:05d}.jpg"),
                "caption": cap, "caption_src": "review:added",
            })
        print(f"added {len(adds)} frame(s) back in")

    unused_caps = [r for r in caps if r not in {p["ref"] for p in picks}]
    unused_drops = [r for r in drops if r not in {p["ref"] for p in picks}]

    kept.sort(key=lambda r: r["module_t"])
    out_p.write_text(json.dumps(kept, indent=1), encoding="utf-8")

    print(f"{len(picks)} candidates -> {len(kept)} kept, {len(dropped)} dropped")
    by_src: dict[str, int] = {}
    for p in kept:
        by_src[p.get("caption_src", "?")] = by_src.get(p.get("caption_src", "?"), 0) + 1
    for k, v in sorted(by_src.items()):
        print(f"  captions {k:<22} {v}")
    if unused_caps:
        print(f"!! {len(unused_caps)} captions reference a ref not in the picks: {unused_caps}")
    if unused_drops:
        print(f"!! {len(unused_drops)} drops reference a ref not in the picks: {unused_drops}")
    if missing:
        print(f"!! {len(missing)} figures still have no caption: {missing}")
        return 1
    print(f"-> {out_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
