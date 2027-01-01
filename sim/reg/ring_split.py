#!/usr/bin/env python3
"""Where the ring's supply sensitivity K_vdd comes from: the ring's own PMOS sources (the rail a regulator would feed)
against the feed (bias B, the coarse DAC, the base leg and the fine leg, which stay on VDPWR). Same circuit and
operating point as sim/pn/isf.py stage A (tt, 27 C, code 16, Vctrl 0.61 V, the filtered DAC gates held at their DC
values: right at 25-100 MHz, where the MOS-capacitor filters hold them to ground), with the ring's five PMOS sources
on their own rail vddr. Central differences of +/-20 mV on vddr alone, on the feed's vdd alone, and on both.
Also the ring's average supply current and its waveform (for the regulator's load), from the reference run.
Written by Claude (AI), 2026-12-30, for Matt's regulator study.

    tools/osic-mac python3 sim/reg/ring_split.py tt > sim/reg/results/ring_split_tt.txt     (7 short transients, ~3 min)
Optional argument: ss or ff (the code stays 16). Output per corner: results/ring_split_<corner>.txt
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(REPO, "sim", "pn"))
import isf  # noqa: E402

isf.CORNER = sys.argv[1] if len(sys.argv) > 1 else "tt"
isf.BUILD = os.path.join(REPO, "build", "reg", "split_" + isf.CORNER)
isf.MAXPAR = 1                      # one ngspice at a time on the Mac (other long runs share it)
RING_R = isf.RING.replace(" vdd vg inv", " vddr vg inv")
DV = 0.02
VR = 1.2


def deck(name, vddr=VR, vdd=isf.VDD, save=False):
    d = isf.deck_ring(name).replace(isf.RING, RING_R)
    d = d.replace(f"Vdd vdd 0 {isf.VDD}\n", f"Vdd vdd 0 {vdd}\nVddr vddr 0 {vddr}\n")
    d = d.replace("meas tran idd AVG i(Vdd)", "meas tran iddr AVG i(Vddr) FROM=t1 TO=t21\nmeas tran idd AVG i(Vdd)")
    d = d.replace('echo "A ', 'echo "IR $&iddr"\necho "A ')
    if save:
        d = d.replace("quit\n", f"wrdata {name}_i.txt i(Vddr)\nquit\n")
    return d


isf.setup()  # noqa
hold = isf.dc_op()
decks = {"ref": deck("ref", save=True),
         "r_hi": deck("r_hi", vddr=VR + DV), "r_lo": deck("r_lo", vddr=VR - DV),
         "f_hi": deck("f_hi", vdd=isf.VDD + DV), "f_lo": deck("f_lo", vdd=isf.VDD - DV),
         "b_hi": deck("b_hi", VR + DV, isf.VDD + DV), "b_lo": deck("b_lo", VR - DV, isf.VDD - DV)}
logs = isf.run(decks)
r = {k: isf.parse_a(v) for k, v in logs.items()}
ir = {k: -float(re.search(r"^IR (\S+)", v, re.M).group(1)) for k, v in logs.items()}
k = lambda a, b: (r[a]["f"] - r[b]["f"]) / (2 * DV)
kr, kf, kb = k("r_hi", "r_lo"), k("f_hi", "f_lo"), k("b_hi", "b_lo")
print(__doc__.split("\n\n")[0] + "\n")
print(f"corner {isf.CORNER}, filtered gates held at vbf {hold[0]:.4f} V, vbbf {hold[1]:.4f} V")
print(f"reference: f0 {r['ref']['f'] / 1e6:.1f} MHz, vg {r['ref']['vg']:.3f} V, swing {r['ref']['amin']:.3f}-{r['ref']['amax']:.3f} V")
print(f"ring rail current I(vddr) {ir['ref'] * 1e6:.1f} uA (the regulator's load); feed I(vdd) {r['ref']['idd'] * 1e6:.1f} uA")
print(f"  d I(vddr) / d vddr = {(ir['r_hi'] - ir['r_lo']) / (2 * DV) * 1e6:.0f} uA/V (the load's own conductance)")
print("\nSupply sensitivity (MHz/V):")
print(f"  ring PMOS rail vddr alone  K_r  {kr / 1e6:7.1f}")
print(f"  feed vdd alone             K_f  {kf / 1e6:7.1f}")
print(f"  both together              K    {kb / 1e6:7.1f}   (K_r + K_f = {(kr + kf) / 1e6:.1f}; sim/pn/isf.py's K_vdd)")
print(f"  share of K on the ring rail: {kr / kb * 100:.0f} %")
print("\nGround: a ground bounce v_g moves every supply by -v_g against the ground; with the ring's rail regulated to the")
print("local ground, only the feed's VDPWR is left: K_ground = -(K_f + K_r x what the regulator lets through).")
t = np.loadtxt(os.path.join(isf.BUILD, "ref_i.txt"))
tt, ii = t[:, 0], -t[:, 1]
m = (tt > r["ref"]["t1"]) & (tt < (r["ref"]["t1"] + 20 / r["ref"]["f"]))
print(f"\nRing rail current over 20 periods: mean {ii[m].mean() * 1e6:.0f} uA, min {ii[m].min() * 1e6:.0f}, "
      f"max {ii[m].max() * 1e6:.0f} uA, rms ripple {ii[m].std() * 1e6:.0f} uA")
tu = np.linspace(r["ref"]["t1"], (r["ref"]["t1"] + 20 / r["ref"]["f"]), 4096, endpoint=False)
iu = np.interp(tu, tt, ii)
X = np.fft.rfft(iu - iu.mean()) / len(iu) * 2
fx = np.fft.rfftfreq(len(iu), tu[1] - tu[0])
top = np.argsort(np.abs(X))[::-1][:5]
print("  largest lines: " + ", ".join(f"{fx[j] / 1e9:.2f} GHz {abs(X[j]) * 1e6:.0f} uA" for j in sorted(top)))
np.savez(os.path.join(HERE, "results", f"ring_split_{isf.CORNER}.npz"), t=tt, i=ii, kr=kr, kf=kf, kb=kb,
         iddr=ir["ref"], f0=r["ref"]["f"])
