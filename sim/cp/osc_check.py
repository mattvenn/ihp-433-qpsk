#!/usr/bin/env python3
"""Which amplifier oscillates? 20-cycle transient at tt, VDD 1.2 V, Vctrl 0.6 V, dt = 0, with one amplifier real and the
other ideal; prints the dummy node's and pb's swing in the last cycle. Plus the replica loop's gain (broken at the
amplifier's + input with 1 GH / 1 F) for the real replica amplifier.

    tools/osic-mac python3 sim/cp/osc_check.py [--p cc=4e-12,...] [--rep itail=5e-6,...]
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import build_dir, run, LIBS, cpnet, bufnet, P, B   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--p", default="", help="charge-pump overrides")
ap.add_argument("--rep", default="", help="replica-amplifier overrides")
ap.add_argument("--buf", default="", help="buffer overrides")
ap.add_argument("--only-ac", action="store_true")
ap.add_argument("--corner", default="tt")
ap.add_argument("--vdd", type=float, default=1.2)
ap.add_argument("--vctrl", type=float, default=0.6)
A = ap.parse_args()
kv = lambda s: {k: float(v) for k, v in (x.split("=") for x in s.split(",") if x)}
PO, RO, BO = kv(A.p), kv(A.rep), kv(A.buf)
PO["repamp"] = dict(P["repamp"], **RO)
b = build_dir("osc_check")
v, vc, T, TR, TRST = A.vdd, A.vctrl, 40e-9, 30e-12, 200e-12
pul = lambda lo, hi: f"PULSE({lo} {hi} 1n {TR} {TR} {TRST - TR} {T})"
HEAD = f"""{LIBS.format(c=A.corner)}.temp 27
Vdd vdd 0 {v}
Vap vapwr 0 {3.3 * v / 1.2:.3f}
Vc vctrl 0 {vc}
"""
decks = []
if not A.only_ac:
    for name, rep, buf in (("repideal_bufreal", "ideal", "real"), ("repreal_bufideal", "real", "ideal")):
        decks.append((name, f"""* which oscillates
{HEAD}{"Edum dummy 0 vctrl 0 1" if buf == "ideal" else bufnet(BO)}
Vup up 0 {pul(0, v)}
Vupb upb 0 {pul(v, 0)}
Vdn dn 0 {pul(0, v)}
Vdnb dnb 0 {pul(v, 0)}
{cpnet(PO, replica=rep)}.nodeset v(pb)=0.78
.options method=gear reltol=1e-4 abstol=1e-13
.control
tran 5p 801n 0 10p
meas tran dmax max v(dummy) from=761n to=800n
meas tran dmin min v(dummy) from=761n to=800n
meas tran pmax max v(pb) from=761n to=800n
meas tran pmin min v(pb) from=761n to=800n
let ic = i(Vc)
meas tran q integ ic from=760.5n to=800.5n
echo "S $&dmin $&dmax $&pmin $&pmax $&q"
.endc
.end
"""))
# replica loop gain: amp + input fed from rep through 1 GH, AC injected through 1 F
net = cpnet(dict(PO), replica="real").replace("XMI2_r o1_r rep ", "XMI2_r o1_r repin ")
assert "repin" in net
decks.append(("repac", f"""* replica loop gain
{HEAD}Edum dummy 0 vctrl 0 1
Vup up 0 0
Vupb upb 0 {v}
Vdn dn 0 0
Vdnb dnb 0 {v}
{net}Lb rep repin 1G
Cb repin acs 1
Vac acs 0 dc 0 ac 1
.nodeset v(pb)=0.78
.control
ac dec 40 1e3 1e10
let t = -v(rep)/v(repin)
wrdata repac.dat mag(t) ph(t)
.endc
.end
"""))
logs = run(b, decks)
print("overrides: cp", {k: v for k, v in PO.items() if k != "repamp"}, "replica amp", RO, "buffer", BO)
for n in ("repideal_bufreal", "repreal_bufideal"):
    if n in logs:
        s = [l for l in logs[n].splitlines() if l.startswith("S ")]
        if s:
            x = [float(t) for t in s[0].split()[1:]]
            print(f"{n:>18}: last cycle dummy {x[0]:.4f}-{x[1]:.4f} V, pb {x[2]:.4f}-{x[3]:.4f} V, Q {x[4]*1e15:+.2f} fC")
        else:
            print(n, "FAILED")
d = np.loadtxt(os.path.join(b, "repac.dat"))
f, mag, ph = d[:, 0], d[:, 1], np.degrees(np.unwrap(d[:, 3]))
k = np.where(mag < 1)[0]
if len(k):
    k = k[0]
    fu = f[k]
    print(f"replica loop: A0 {20*np.log10(mag[0]):.1f} dB, f_u {fu/1e6:.1f} MHz, PM {180 + ph[k] - 360*(ph[0] > 90):.1f} deg")
else:
    print("replica loop: no unity crossing below 10 GHz")
