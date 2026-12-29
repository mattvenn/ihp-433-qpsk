"""layout/rcfix.py's fix for these cells (Claude, 2026-12-29): magic's extresist adds the coupling caps a second time
as caps to the substrate on the resistor sub-nodes; scale each net's C to the substrate so its sum equals the
C-only run's. Same method as layout/rcfix.py, but the substrate here is named "vss" and values carry f / p / a units.
    python3 layout/gen/rd_rcfix.py <rc_raw.spice> <c_raw.spice> <out.spice>"""
import re
import sys
from collections import defaultdict

SUB = "vss"
U = {"f": 1e-15, "p": 1e-12, "a": 1e-18, "n": 1e-9, "": 1.0}
base = lambda n: re.sub(r"\.[nt]\d+$", "", n)
val = lambda s: float(re.match(r"[\d.eE+-]+", s).group()) * U[re.sub(r"[\d.eE+-]+", "", s, count=1)[:1].lower()]


def tosub(f):
    d = defaultdict(float)
    for ln in open(f):
        if ln[:1] in "Cc":
            t = ln.split(); a, b = base(t[1]), base(t[2])
            if (a == SUB) != (b == SUB):
                d[b if a == SUB else a] += val(t[3])
    return d


rc, c = tosub(sys.argv[1]), tosub(sys.argv[2])
k = {n: c[n] / rc[n] for n in rc if rc[n] > 0}
out = []
for ln in open(sys.argv[1]):
    if ln[:1] in "Cc":
        t = ln.split(); a, b = base(t[1]), base(t[2])
        if (a == SUB) != (b == SUB):
            t[3] = f"{val(t[3]) * k[b if a == SUB else a] * 1e15:.6g}f"; ln = " ".join(t) + "\n"
    out.append(ln)
open(sys.argv[3], "w").writelines(out)
print("C to vss scale per net (C-only / RC):", ", ".join(f"{n} {v:.3f}" for n, v in sorted(k.items())))
