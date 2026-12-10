#!/usr/bin/env python3
"""Ap and B at their tt nulls, across MOS corners (ss / tt / ff) x resistor corners (res_bcs / res_typ / res_wcs),
30 C, 1.2 V: DAC current and ring frequency with the real reference feeding the ring (no filter; DC is the same).
Shows how much of the ring's spread the reference cancels when the resistors move as well as the transistors.

    tools/osic-mac python3 sim/bias/res_corners.py > sim/bias/results/res_corners.txt
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biaslib import RESULTS, Timer, build_dir, grab, out_stage, ref_Ap, ref_B, ring_deck, ring_freq, run

nA = json.load(open(os.path.join(RESULTS, "cgm_rmix_search.json")))["null"]
nB = json.load(open(os.path.join(RESULTS, "ptat_ctat_search.json")))["null"]
CANDS = {
    "Ap": ref_Ap(dict(lsil=nA["lsil"], lppd=nA["lppd"])) + out_stage(),
    "B": ref_B(dict(ap=nB["ap"], ac=nB["ac"])) + out_stage(),
}
MOS = ["ss", "tt", "ff"]
RES = ["res_bcs", "res_typ", "res_wcs"]
T = 30
tm = Timer()
b = build_dir("res_corners")
decks = [(f"{c}_{m}_{r}", ring_deck(body, m, T, res_corner=r, title=f"{c}_{m}_{r}"))
         for c, body in CANDS.items() for m in MOS for r in RES]
logs = run(b, decks)
print(f"Ap (75.5 % rsil) and B (PTAT share {nB['share']:.3f}) at their tt nulls; {T} C, 1.2 V, no filter.")
print("I = DAC current (uA), f = ring frequency (MHz) with the real reference feeding the ring.\n")
for c in CANDS:
    fs = []
    print(f"{c}:  {'':8}" + "".join(f"{r:>20}" for r in RES))
    for m in MOS:
        row = f"    {m:>10}  "
        for r in RES:
            n = f"{c}_{m}_{r}"
            f, _ = ring_freq(b, n)
            i = -grab(logs[n], "OPI")[0][0]
            fs.append(f)
            row += f"   {i*1e6:6.1f} uA {f/1e6:6.0f} MHz"
        print(row)
    print(f"    spread over all 9: {min(fs)/1e6:.0f}-{max(fs)/1e6:.0f} MHz "
          f"({(max(fs)-min(fs))/2/((max(fs)+min(fs))/2)*100:+.1f} % about the middle)\n")
print(f"Run time {tm}, at most 2 ngspice at once, num_threads=1.")
