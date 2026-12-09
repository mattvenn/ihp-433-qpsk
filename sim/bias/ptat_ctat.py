#!/usr/bin/env python3
"""Candidate B: PTAT + CTAT sum. A constant-gm (NMOS input, K = 4, rppd; current rises with temperature) plus a
VGS / rppd loop (MA's gate-source voltage across R2, MB as the follower, PMOS mirror; current falls with
temperature), each copied by a PMOS of weight ap / ac (x 16 um) into the common DAC diode vb. The PTAT share is swept
to null the drift of the ring frequency at tt over 20-40 C, with the total held at 220 uA (DAC) at 30 C; then ss / ff
are checked at 20 and 40 C with the weights kept.

    tools/osic-mac python3 sim/bias/ptat_ctat.py > sim/bias/results/ptat_ctat.txt
Needs sim/bias/results/ring_map.json (sim/bias/ring_map.py).
"""
import json
import os
import pickle
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biaslib import (B_DEF, FILT_DEFAULT, REPO, RESULTS, Timer, area, build_dir, characterise, dc_deck, grab,
                     out_stage, ref_B, report, ring_model, run)

TARGET = 220e-6
TEMPS = [20, 30, 40]
SHARES = np.linspace(0, 1, 11)
model, kI = ring_model()
tm = Timer()
b = build_dir("B_search")


def dc(p):
    d = grab(run(b, [("p", dc_deck(ref_B(p) + out_stage(), "tt", TEMPS))])["p"], "DC")
    return np.array([-x[2] for x in d])


# each branch alone through a unit copy (weight 1 = 16 um)
IP = dc(dict(ap=1, ac=0))
IC = dc(dict(ap=0, ac=1))
print("Branch currents through a unit copy (16/4 um) into the DAC, tt (uA at the DAC, x 11 of the reference):")
for lab, i in (("PTAT (constant-gm, rppd)", IP), ("CTAT (VGS / rppd)", IC)):
    print(f"  {lab:26s} " + " / ".join(f"{x*1e6:.2f}" for x in i) + f" at 20 / 30 / 40 C, tc {(i[2]-i[0])/i[1]/20*1e6:+.0f} ppm/C")

def weights(share, scale):
    """Copy weights for a PTAT share of the current at 30 C (from the unit-copy currents) times a scale."""
    return share * TARGET / IP[1] * scale, (1 - share) * TARGET / IC[1] * scale


def at_target(share):
    """Scale the weights until the real summed circuit gives TARGET at 30 C (log-log secant, 3 passes)."""
    s1, s2 = 1.0, 1.1
    for _ in range(3):
        i1, i2 = dc(dict(zip(("ap", "ac"), weights(share, s1)))), dc(dict(zip(("ap", "ac"), weights(share, s2))))
        sl = np.log(i2[1] / i1[1]) / np.log(s2 / s1)
        s1 = s1 * np.exp(np.log(TARGET / i1[1]) / sl)
        s2 = s1 * 1.02
    i = dc(dict(zip(("ap", "ac"), weights(share, s1))))
    return s1, i


rows = []
print(f"\nPTAT share sweep (share of the current at 30 C by the unit-copy currents); weights scaled on the real summed")
print("circuit for 220 uA at 30 C; ring drift predicted from the tt map")
print(f"{'PTAT share':>10} {'ap':>6} {'ac':>6} {'I20 uA':>8} {'I30':>8} {'I40':>8} {'I tc ppm/C':>10} {'f40-f20 MHz':>11}")
for s in SHARES:
    sc, i = at_target(s)
    ap, ac = weights(s, sc)
    df = model(i[2], 40) - model(i[0], 20)
    rows.append(dict(share=s, ap=ap, ac=ac, scale=sc, i=i.tolist(), tci=(i[2] - i[0]) / i[1] / 20 * 1e6, df=df))
    print(f"{s:10.2f} {ap:6.3f} {ac:6.3f} " + " ".join(f"{x*1e6:8.2f}" for x in i) + f" {rows[-1]['tci']:10.0f} {df/1e6:11.2f}")
dfs = np.array([w["df"] for w in rows])
k = np.where(np.sign(dfs[:-1]) != np.sign(dfs[1:]))[0][0]
s0 = SHARES[k] - dfs[k] * (SHARES[k + 1] - SHARES[k]) / (dfs[k + 1] - dfs[k])
for it in range(2):   # secant on the share with the real circuit
    sc, i = at_target(s0)
    df = model(i[2], 40) - model(i[0], 20)
    sc2, i2 = at_target(s0 + 0.01)
    df2 = model(i2[2], 40) - model(i2[0], 20)
    s0 -= df * 0.01 / (df2 - df)
sc, i = at_target(s0)
ap, ac = weights(s0, sc)
df = model(i[2], 40) - model(i[0], 20)
print(f"\nB null (tt): PTAT share {s0:.3f}; copy weights ap {ap:.3f} (MP3 {16*ap:.2f}/4 um), ac {ac:.3f} (MP4 {16*ac:.2f}/4 um); "
      f"I 20/30/40 C = " + " / ".join(f"{x*1e6:.2f}" for x in i) + f" uA; predicted f40-f20 {df/1e6:+.2f} MHz")
P = dict(ap=ap, ac=ac)
json.dump(dict(IP=IP.tolist(), IC=IC.tolist(), rows=rows, null=dict(share=s0, ap=ap, ac=ac)),
          open(os.path.join(RESULTS, "ptat_ctat_search.json"), "w"), default=float)
print(f"search run time {tm}")


def body(filt):
    return ref_B(P) + out_stage(filt, **(FILT_DEFAULT if filt else {}))


nt, nr, at_, ar = area(ref_B(P))
print(f"\nB counts (reference only, output stage excluded): {nt} transistors, {nr} resistors; "
      f"transistor W*L {at_:.0f} um^2, resistor w*l {ar:.0f} um^2")
q = dict(B_DEF, **P)
print("B sizes: PTAT MN1 {wn}/{ln}, MN2 4 x {wn}/{ln}, MP1/MP2 {wp}/{lp}, rppd 0.5 x {lppd} um; CTAT MA {wa}/{la}, "
      "MB {wb}/{lb}, MPA/MPB {wp}/{lp}, rppd 0.5 x {lc} um; start-ups 0.15/40 PMOS, 4/0.13 and 0.5/0.13 NMOS (um)".format(**q))
o = characterise("B", body)
report("B (PTAT constant-gm + CTAT VGS/R)", o, kI(220e-6, 30))
o["counts"] = (nt, nr, at_, ar)
o["null"] = dict(share=s0, ap=ap, ac=ac)
pickle.dump(o, open(os.path.join(REPO, "build", "bias", "ptat_ctat.pkl"), "wb"))
print(f"\ntotal run time {tm}")
