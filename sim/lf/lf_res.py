#!/usr/bin/env python3
"""Loop-filter resistor (Matt, 2026-12-26: rhigh, for area). The value of a 0.5 um wide rhigh and rppd against length
at res_typ / res_bcs / res_wcs and 20 / 40 C, with the 1.2 V-ish bias of the filter (both ends near Vctrl 0.6 V, body
at ground). Bench by Claude: finds the rhigh length for 64 kOhm and the spread the loop has to tolerate.

    MAXPAR=2 tools/osic-mac python3 sim/lf/lf_res.py > sim/lf/results/lf_res.txt
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run, grab  # noqa: E402

TYPES = [("rhigh", [10, 20, 40]), ("rppd", [60, 123, 240])]
b = build_dir("lf_res")
decks = []
for rc in ("res_typ", "res_bcs", "res_wcs"):
    for t in (20, 40):
        net, meas = [], []
        for ty, ls in TYPES:
            for l in ls:
                k = f"{ty}_{l}"
                net.append(f"V{k} a{k} 0 0.61\nVb{k} b{k} 0 0.59\nX{k} a{k} b{k} 0 {ty} w=0.5e-6 l={l}e-6")
                meas.append(f'echo "M {TYPES.index((ty, ls))} {l} $&@V{k}[i]"')
        decks.append((f"{rc}_{t}", f"""* resistor values
.lib cornerRES.lib {rc}
.temp {t}
{chr(10).join(net)}
.control
op
{chr(10).join(meas)}
.endc
.end
"""))
logs = run(b, decks)
print(__doc__.split("\n\n")[0] + "\n")
R = {}
for name, log in logs.items():
    for ti, l, i in grab(log, "M"):
        R[(name, TYPES[int(ti)][0], int(l))] = 0.02 / abs(i)
print(f"{'type':>6} {'L um':>5} " + " ".join(f"{n:>13}" for n in logs))
for ty, ls in TYPES:
    for l in ls:
        print(f"{ty:>6} {l:5.0f} " + " ".join(f"{R[(n, ty, l)]/1e3:10.2f} kΩ" for n in logs))
for ty, ls in TYPES:
    l = ls[1]; v = [R[(n, ty, l)] for n in logs]; typ = R[("res_typ_20", ty, l)]
    print(f"{ty}: {l} um -> {min(v)/1e3:.1f}-{max(v)/1e3:.1f} kΩ ({100*(min(v)/typ-1):+.1f} / {100*(max(v)/typ-1):+.1f} % about typ 20 C)")
