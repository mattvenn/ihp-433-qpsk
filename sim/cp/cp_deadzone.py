#!/usr/bin/env python3
"""Dead zone against PFD reset time: charge per cycle Q(dt) for small phase errors dt at several reset times t_rst,
tt / ss / ff, VDD 1.2 V, Vctrl 0.6 V, both amplifiers real, ideal drive (30 ps edges, as cp_tran.py). Gain near zero
(Q(+d) - Q(-d)) / 2d, divided by the gain over +-100 ps: 1 = no dead zone. For Matt's PFD reset-delay sizing.

    tools/osic-mac python3 sim/cp/cp_deadzone.py > sim/cp/results/cp_deadzone.txt
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cplib import build_dir, run, grab, LIBS, cpnet, bufnet, RESULTS   # noqa: E402

T, TR, V, VC = 40e-9, 30e-12, 1.2, 0.6
TRST = [50e-12, 75e-12, 100e-12, 150e-12, 200e-12, 300e-12]
DT = [0.0, 10e-12, -10e-12, 25e-12, -25e-12, 50e-12, -50e-12, 100e-12, -100e-12]
CORNERS = ["tt", "ss", "ff"]
b = build_dir("cp_deadzone")


def deck(c, trst, dt):
    wu, wd = trst + max(dt, 0), trst + max(-dt, 0)
    pul = lambda lo, hi, w: f"PULSE({lo} {hi} 1n {TR} {TR} {w - TR} {T})"
    return f"""* dead zone
{LIBS.format(c=c)}.temp 27
Vdd vdd 0 {V}
Vap vapwr 0 3.3
Vc vctrl 0 {VC}
{bufnet()}
Vup up 0 {pul(0, V, wu)}
Vupb upb 0 {pul(V, 0, wu)}
Vdn dn 0 {pul(0, V, wd)}
Vdnb dnb 0 {pul(V, 0, wd)}
{cpnet(replica="real")}.nodeset v(pb)={V - 0.5}
.options method=gear reltol=1e-4 abstol=1e-13 chgtol=1e-17
.control
tran 1p {3 * T + 2e-9} 0 2p
meas tran q integ i(Vc) from={2 * T + 0.5e-9} to={3 * T + 0.5e-9}
echo "Q $&q"
.endc
.end
"""


keys, decks = [], []
for c in CORNERS:
    for tr in TRST:
        for dt in DT:
            keys.append((c, tr, dt))
            decks.append((f"{c}_{tr*1e12:.0f}_{dt*1e12:+.0f}", deck(c, tr, dt)))
if "--analyse-only" in sys.argv:       # re-read the logs of the last run
    logs = {n: open(os.path.join(b, n + ".log")).read() for n, _ in decks}
else:
    logs = run(b, decks)
Q = {}
for k, (n, _) in zip(keys, decks):
    r = grab(logs[n], "Q")
    Q[k] = r[0][0] if r else np.nan           # charge into Vctrl, the same sign as cp_tran.py
    if not r:
        print("FAILED", n)

print("Dead zone against reset time: VDD 1.2 V, Vctrl 0.6 V, 27 C, both amplifiers real, ideal 30 ps drive edges")
print("gain(d) = (Q(+d) - Q(-d)) / 2d, normalised to the gain over +-100 ps (1.00 = no dead zone)\n")
print(f"{'corner':>6} {'t_rst ps':>8} {'I eff uA':>9} {'+-10 ps':>8} {'+-25 ps':>8} {'+-50 ps':>8} {'Q(0) fC':>8}")
out = {}
for c in CORNERS:
    for tr in TRST:
        g = lambda d: (Q[(c, tr, d)] - Q[(c, tr, -d)]) / (2 * d)
        i_eff = g(100e-12)
        row = [g(d) / i_eff for d in (10e-12, 25e-12, 50e-12)]
        out[f"{c}_{tr*1e12:.0f}"] = dict(i_eff=i_eff, gain=row, q0=Q[(c, tr, 0.0)],
                                        q={f"{d*1e12:+.0f}": Q[(c, tr, d)] for d in DT})
        print(f"{c:>6} {tr*1e12:8.0f} {i_eff*1e6:9.1f} " + " ".join(f"{x:8.3f}" for x in row)
              + f" {Q[(c, tr, 0.0)]*1e15:8.2f}")
json.dump(out, open(os.path.join(RESULTS, "cp_deadzone.json"), "w"), indent=1)
