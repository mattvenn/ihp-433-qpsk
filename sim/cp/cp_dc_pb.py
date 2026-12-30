#!/usr/bin/env python3
"""Charge-pump DC currents against Vctrl, as sim/cp/cp_dc.py, at the supply corners decided on 2026-12-23
(VDD 1.16 / 1.2 / 1.23 V, VAPWR 3.3 V x VDD / 1.2 V), 5 corners, 27 C, and with the UP source's gate pb and the replica
node rep saved too, for the explainer's replica-biasing page (docs/explainer/). Two cases:
  plain: pb from a PMOS diode reference, ideal dummy buffer (as cp_dc.json);
  rep:   the replica-bias loop and the dummy buffer, both amplifiers real (as cp_dc_repreal_bufreal.json).

    MAXPAR=2 tools/osic-mac python3 sim/cp/cp_dc_pb.py > sim/cp/results/cp_dc_pb.txt
Writes sim/cp/results/cp_dc_pb.json. Added by the AI for the explainer (2026-12-23).
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import build_dir, run, LIBS, cpnet, bufnet, RESULTS   # noqa: E402

CORNERS, VDDS = ("tt", "ss", "ff", "sf", "fs"), (1.16, 1.2, 1.23)
b = build_dir("cp_dc_pb")
decks = []
for case in ("plain", "rep"):
    for c in CORNERS:
        for v in VDDS:
            n = f"{case}_{c}_{v}"
            decks.append((n, f"""* cp dc with pb, {case}
{LIBS.format(c=c)}.temp 27
Vdd vdd 0 {v}
Vap vapwr 0 {3.3 * v / 1.2:.4f}
Vc vctrl 0 0.6
{"Edum dummy 0 vctrl 0 1" if case == "plain" else bufnet()}
Vup up 0 0
Vupb upb 0 {v}
Vdn dn 0 0
Vdnb dnb 0 {v}
{cpnet(replica=None if case == "plain" else "real")}.nodeset v(pb)={v-0.5}
.control
alter Vup dc={v}
alter Vupb dc=0
dc Vc 0.2 1.1 0.01
wrdata {n}_up.dat i(Vc) v(pb)
alter Vup dc=0
alter Vupb dc={v}
alter Vdn dc={v}
alter Vdnb dc=0
dc Vc 0.2 1.1 0.01
wrdata {n}_dn.dat i(Vc) v(pb)
.endc
.end
"""))
run(b, decks)
out = {"plain": {}, "rep": {}}
print("Charge pump DC, 27 C, VDD 1.16 / 1.2 / 1.23 V. plain: pb from a diode reference, ideal buffer; rep: replica loop "
      "and dummy buffer, both real. I in uA; mismatch = (I_up - I_dn) / mean; pb in V (UP on)")
print(f"{'case':>5} {'corner':>6} {'VDD':>5} | " + " | ".join(f"Vctrl {x:.2f}: I_up  I_dn  mism    pb" for x in (0.34, 0.6, 0.93))
      + " | worst 0.34-0.93")
for case in ("plain", "rep"):
    for c in CORNERS:
        for v in VDDS:
            n = f"{case}_{c}_{v}"
            u = np.loadtxt(os.path.join(b, f"{n}_up.dat"))
            d = np.loadtxt(os.path.join(b, f"{n}_dn.dat"))
            vc, iu, pb, idn = u[:, 0], u[:, 1], u[:, 3], -d[:, 1]
            out[case][f"{c}_{v}"] = dict(vc=vc.tolist(), iup=iu.tolist(), idn=idn.tolist(), pb=pb.tolist())
            row = f"{case:>5} {c:>6} {v:5.2f} | "
            for x in (0.34, 0.6, 0.93):
                a, bb = np.interp(x, vc, iu) * 1e6, np.interp(x, vc, idn) * 1e6
                row += f"      {a:6.1f} {bb:6.1f} {200 * (a - bb) / (a + bb):+6.2f} % {np.interp(x, vc, pb):.3f} | "
            w = (vc >= 0.34 - 1e-9) & (vc <= 0.93 + 1e-9)
            row += f"{np.max(np.abs(200 * (iu[w] - idn[w]) / (iu[w] + idn[w]))):6.2f} %"
            print(row)
json.dump(out, open(os.path.join(RESULTS, "cp_dc_pb.json"), "w"))
