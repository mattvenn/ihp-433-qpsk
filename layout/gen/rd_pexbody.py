"""magic reports each poly resistor's body as its own node (C to substrate and coupling) but leaves it out of the
resistor line. Lump each body node's caps half onto each end of its resistor (a pi model), so nothing hangs on a
floating node. The bodies come from the generator's sidecar build/ring_dac/<top>_bodies.json (lower-left corner of
each resistor body in nm, and its two end nets, joints labelled by the generator). Claude, 2026-12-29.
    python3 layout/gen/rd_pexbody.py <pex.spice> <bodies.json>"""
import json
import re
import sys

p, side = sys.argv[1], sys.argv[2]
bodies = {}
for b in json.load(open(side)):
    f = lambda v: f"n{-v // 5}" if v < 0 else f"{v // 5}"
    bodies[f"a_{f(b['x'])}_{f(b['y'])}#"] = b["ends"]
lines = open(p).read().splitlines()
out, n, seen = [], 0, set()
for ln in lines:
    t = ln.split()
    if ln[:1] in "Cc" and (t[1] in bodies or t[2] in bodies):
        seen.update(x for x in t[1:3] if x in bodies)
        v = re.match(r"([\d.eE+-]+)([a-zA-Z]*)", t[3])
        val = float(v.group(1)) * {"f": 1e-15, "p": 1e-12, "a": 1e-18, "": 1}[v.group(2)[:1]]
        sa = bodies.get(t[1], [t[1]])      # a body splits into its two ends, half each (both bodies: quarters)
        sb = bodies.get(t[2], [t[2]])
        for a in sa:
            for b in sb:
                if a != b:
                    out.append(f"{t[0]}_{a}_{b} {a} {b} {val / len(sa) / len(sb):.6g} $ body cap {t[1]} {t[2]}")
        n += 1
        continue
    out.append(ln)
left = [x for x in set(re.findall(r"a_n?\d+_n?\d+#", "\n".join(out))) if x in bodies]
open(p, "w").write("\n".join(out) + "\n")
missing = set(bodies) - seen
print(f"{p}: {n} body caps of {len(seen)} resistor bodies lumped half / half onto their ends"
      + (f"; bodies with no caps found: {sorted(missing)}" if missing else ""))
