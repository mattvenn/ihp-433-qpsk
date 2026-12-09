"""Undo magic rc's double counting: scale each net's caps to VSS so their sum equals the C-only extraction's.
    python3 layout/rcfix.py <rc_raw.spice> <c_raw.spice> <out.spice>
magic's extresist adds the coupling caps a second time as caps to VSS on the resistor sub-nodes; this keeps the
R network and the coupling caps and rescales each net's total C to VSS to the C-only extraction's value."""
import re, sys
from collections import defaultdict
base = lambda n: re.sub(r'\.[nt]\d+$', '', n)
def tovss(f):
    d = defaultdict(float)
    for l in open(f):
        if l.startswith('C'):
            t = l.split(); a, b = base(t[1]), base(t[2])
            if (a == 'VSS') != (b == 'VSS'):
                d[b if a == 'VSS' else a] += float(t[3].rstrip('f'))
    return d
rc, c = tovss(sys.argv[1]), tovss(sys.argv[2])
k = {n: c[n] / rc[n] for n in rc}
out = []
for l in open(sys.argv[1]):
    if l.startswith('C'):
        t = l.split(); a, b = base(t[1]), base(t[2])
        if (a == 'VSS') != (b == 'VSS'):
            n = b if a == 'VSS' else a
            t[3] = f"{float(t[3].rstrip('f')) * k[n]:.6g}f"; l = ' '.join(t) + '\n'
    out.append(l)
open(sys.argv[3], 'w').writelines(out)
print('C to VSS scale per net:', ', '.join(f'{n} {v:.3f}' for n, v in sorted(k.items())))
