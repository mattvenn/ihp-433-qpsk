"""Tidy magic's C-only extraction of bias_b / fine_leg (Claude, 2026-12-29).
magic reports each rppd body as its own node (its C to substrate and the coupling between neighbouring bodies) that
no device line touches, so ngspice's DC op is singular. Each body node's caps are moved half onto each end of its
resistor (a pi model); a cap between two bodies becomes four quarter caps between their ends.
The bodies (lower-left corner of the body in nm and the two end nets, all labelled in the layout) come from the
generator's sidecar build/<block>/<cell>_bodies.json.
    python3 layout/gen/biaspex.py <pex.spice> <bodies.json>        (edits <pex.spice> in place)"""
import json
import re
import sys

p, side = sys.argv[1], sys.argv[2]
f = lambda v: f"n{-v // 5}" if v < 0 else f"{v // 5}"
bodies = {f"a_{f(b['x'])}_{f(b['y'])}#": b["ends"] for b in json.load(open(side))}
SC = {"f": 1e-15, "p": 1e-12, "a": 1e-18, "n": 1e-9, "": 1}
out, seen, n = [], set(), 0
for ln in open(p).read().splitlines():
    t = ln.split()
    if ln[:1] in "Cc" and (t[1] in bodies or t[2] in bodies):
        v = re.match(r"([\d.eE+-]+)([a-zA-Z]*)", t[3])
        val = float(v.group(1)) * SC[v.group(2)[:1].lower()]
        a = bodies.get(t[1], [t[1]])
        b = bodies.get(t[2], [t[2]])
        seen |= {x for x in (t[1], t[2]) if x in bodies}
        k = 0
        for ea in a:
            for eb in b:
                k += 1
                if ea != eb:
                    out.append(f"{t[0]}_{k} {ea} {eb} {val / len(a) / len(b):.6g}")
        n += 1
        continue
    out.append(ln)
rest = set(re.findall(r"a_n?\d+_n?\d+#", "\n".join(out))) & set(bodies)
open(p, "w").write("\n".join(out) + "\n")
print(f"{p}: {n} caps on {len(seen)} of {len(bodies)} resistor bodies moved onto their ends"
      + (f"; LEFT: {sorted(rest)}" if rest else ""))
