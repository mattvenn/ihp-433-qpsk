#!/usr/bin/env python3
"""Charge-pump DC currents against Vctrl: UP alone on (I_up into Vctrl) and DN alone on (I_dn out of it), Vctrl held by
a source and swept 0.2-1.1 V, ideal buffer (the dummy node at Vctrl). Corners tt / ss / ff / sf / fs x VDD 1.14 / 1.2 /
1.26 V (VAPWR 3.135 / 3.3 / 3.465 V with them), 27 C. Prints I_up, I_dn and the mismatch (I_up - I_dn) / mean at
Vctrl 0.34 / 0.6 / 0.93 V; saves the curves. --replica none / ideal / real (UP source gate from a replica-bias loop),
--buffer ideal / real (the dummy node's buffer).

    tools/osic-mac python3 sim/cp/cp_dc.py > sim/cp/results/cp_dc.txt
    tools/osic-mac python3 sim/cp/cp_dc.py --replica ideal > sim/cp/results/cp_dc_repideal.txt
    tools/osic-mac python3 sim/cp/cp_dc.py --replica real --buffer real > sim/cp/results/cp_dc_real.txt
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import build_dir, run, LIBS, cpnet, bufnet, pexnet, RESULTS   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--replica", default="none", choices=("none", "ideal", "real"))
ap.add_argument("--buffer", default="ideal", choices=("ideal", "real"))
ap.add_argument("--pex", action="store_true", help="the extracted layout (layout/pex/charge_pump.spice, real replica and "
                "buffer inside) in place of the schematic devices")
ap.add_argument("--corners", default="tt,ss,ff,sf,fs")
A = ap.parse_args()
if A.pex:
    A.replica, A.buffer = "real", "real"
TAG = ("" if A.replica == "none" else f"_rep{A.replica}") + ("" if A.buffer == "ideal" else "_bufreal") + \
      ("_pex" if A.pex else "")
VAP = {1.14: 3.135, 1.2: 3.3, 1.26: 3.465}
b = build_dir("cp_dc" + TAG)
decks = []
CORNERS, VDDS = tuple(A.corners.split(",")), (1.14, 1.2, 1.26)
for c in CORNERS:
    for v in VDDS:
        decks.append((f"{c}_{v}", f"""* cp dc
{LIBS.format(c=c)}.temp 27
Vdd vdd 0 {v}
Vap vapwr 0 {VAP[v]}
Vc vctrl 0 0.6
{"" if A.pex else "Edum dummy 0 vctrl 0 1" if A.buffer == "ideal" else bufnet()}
Vup up 0 0
Vupb upb 0 {v}
Vdn dn 0 0
Vdnb dnb 0 {v}
{pexnet() if A.pex else cpnet(replica=None if A.replica == 'none' else A.replica)}.nodeset v(pb)={v-0.5}
.control
alter Vup dc={v}
alter Vupb dc=0
dc Vc 0.2 1.1 0.01
wrdata {c}_{v}_up.dat i(Vc)
alter Vup dc=0
alter Vupb dc={v}
alter Vdn dc={v}
alter Vdnb dc=0
dc Vc 0.2 1.1 0.01
wrdata {c}_{v}_dn.dat i(Vc)
.endc
.end
"""))
run(b, decks)
out = {}
print(f"Charge pump, current steering, replica {A.replica}, buffer {A.buffer}{', EXTRACTED LAYOUT' if A.pex else ''}, 27 C. I in uA; mismatch = (I_up - I_dn) / mean")
print(f"{'corner':>6} {'VDD':>5} | " + " | ".join(f"Vctrl {x:.2f}: I_up  I_dn  mism" for x in (0.34, 0.6, 0.93)))
worst = 0
for c in CORNERS:
    for v in VDDS:
        u = np.loadtxt(os.path.join(b, f"{c}_{v}_up.dat"))
        d = np.loadtxt(os.path.join(b, f"{c}_{v}_dn.dat"))
        vc, iu, idn = u[:, 0], u[:, 1], -d[:, 1]
        out[f"{c}_{v}"] = dict(vc=vc.tolist(), iup=iu.tolist(), idn=idn.tolist())
        row = f"{c:>6} {v:5.2f} | "
        for x in (0.34, 0.6, 0.93):
            a, bb = np.interp(x, vc, iu) * 1e6, np.interp(x, vc, idn) * 1e6
            mm = 200 * (a - bb) / (a + bb)
            worst = max(worst, abs(mm))
            row += f"      {a:6.1f} {bb:6.1f} {mm:+5.1f} % | "
        print(row)
print(f"\nworst |mismatch| over 0.34-0.93 V (at the three points): {worst:.1f} %")
json.dump(out, open(os.path.join(RESULTS, f"cp_dc{TAG}.json"), "w"))
