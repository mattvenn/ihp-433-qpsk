#!/usr/bin/env python3
"""TX level shifter, first cut (Matt's topology and sizes, 2027-01-01; testbench by Claude).
434 MHz square wave (as a ÷4 tap) -> 1.2 V core buffer (inv, inv) -> cross-coupled hv PMOS latch (PMOS 1/0.45 um,
NMOS pull-downs 7/0.45 um) -> skewed hv inverter (N 4, P 4 um) -> hv inverter (N 4, P 8 um) -> 50 fF dummy load.
VAPWR has the same tolerance as VDPWR (Matt, 2027-01-01): 3.19 / 3.3 / 3.38 V. Measures the latch node's edges and the duty
cycle after each inverter.

    tools/osic-mac python3 sim/tx/ls_first.py > sim/tx/results/ls_first.txt
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import build_dir, run   # noqa: E402

F = 433.92e6; T = 1 / F
CORNERS = [("ss", 1.16, 40, 3.19), ("tt", 1.20, 27, 3.30), ("ff", 1.23, 20, 3.38),   # VAPWR as VDPWR: -3.3 / +2.5 %
           ("ss", 1.16, 40, 3.38), ("ss", 1.16, 20, 3.38), ("ff", 1.23, 40, 3.19)]    # crossed rails: weak NMOS drive, strong PMOS
LHV = 0.45
b = build_dir("ls_first")

def deck(name, c, vdd, temp, VAA):
    return f"""* level shifter first cut
.lib cornerMOSlv.lib mos_{c}
.lib cornerMOShv.lib mos_{c}
.temp {temp}
.options gmin=1e-15 reltol=1e-4
Vdd vdd 0 {vdd}
Vaa vaa 0 {VAA}
Vin tap 0 pulse(0 {vdd} 0 30p 30p {T/2-30e-12:.4e} {T:.4e})
* core buffer: tap -> inb -> inn
XBp1 inb tap vdd vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
XBn1 inb tap 0 0 sg13_lv_nmos w=1u l=0.13u ng=1 m=1
XBp2 inn inb vdd vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
XBn2 inn inb 0 0 sg13_lv_nmos w=1u l=0.13u ng=1 m=1
* latch: out falls when inn high (MN1), outb falls when inb high (MN2)
XMN1 out inn 0 0 sg13_hv_nmos w=7u l={LHV}u ng=1 m=1
XMN2 outb inb 0 0 sg13_hv_nmos w=7u l={LHV}u ng=1 m=1
XMP1 out outb vaa vaa sg13_hv_pmos w=1u l={LHV}u ng=1 m=1
XMP2 outb out vaa vaa sg13_hv_pmos w=1u l={LHV}u ng=1 m=1
* skewed hv inverter, then a normal one, then a dummy load
XSp s1 out vaa vaa sg13_hv_pmos w=4u l={LHV}u ng=1 m=1
XSn s1 out 0 0 sg13_hv_nmos w=4u l={LHV}u ng=1 m=1
XIp s2 s1 vaa vaa sg13_hv_pmos w=8u l={LHV}u ng=1 m=1
XIn s2 s1 0 0 sg13_hv_nmos w=4u l={LHV}u ng=1 m=1
Cl s2 0 50f
Cd outb 0 1f
.control
tran 2p {30*T:.4e} {10*T:.4e}
wrdata {name}.txt v(tap) v(out) v(s1) v(s2)
.endc
.end
"""

NAMES = [f"{c}_{v}_{a}_{t}" for c, v, t, a in CORNERS]
logs = run(b, [(n, deck(n, c, v, t, a)) for n, (c, v, t, a) in zip(NAMES, CORNERS)])
for c in NAMES:
    lg = logs[c]
    if "singular" in lg.lower() or "Transient op started" in lg:
        print(f"WARNING {c}: singular or transient op in the log")

def edges(t, v, lvl, rising):
    s = np.sign(v - lvl); idx = np.where(np.diff(s) > 0)[0] if rising else np.where(np.diff(s) < 0)[0]
    return np.array([t[i] + (lvl - v[i]) * (t[i+1] - t[i]) / (v[i+1] - v[i]) for i in idx])

def duty(t, v, lvl):
    r = edges(t, v, lvl, True); f = edges(t, v, lvl, False)
    r = r[r > r[0]]; n = min(len(r), len(f)) - 1
    fr = np.array([f[f > x][0] for x in r[:n] if np.any(f > x)])
    return np.mean(fr - r[:len(fr)]) / T

print(f"Level shifter first cut, 433.92 MHz, VAPWR 3.19 / 3.3 / 3.38 V (half-period {T/2*1e9:.3f} ns)\n")
print(f"{'corner':>16} {'out min':>8} {'out max':>8} {'rise ns':>8} {'fall ns':>8} {'high out':>9} {'high s1':>8} {'high s2':>8} {'delay ns':>9}")
for name, (c, vdd, temp, VAA) in zip(NAMES, CORNERS):
    d = np.loadtxt(os.path.join(b, name + ".txt"))
    t, tap, out, s1, s2 = d[:, 0], d[:, 1], d[:, 3], d[:, 5], d[:, 7]
    lo, hi = 0.1 * VAA, 0.9 * VAA
    r10, r90 = edges(t, out, lo, True), edges(t, out, hi, True)
    f90, f10 = edges(t, out, hi, False), edges(t, out, lo, False)
    rise = np.mean([r90[r90 > x][0] - x for x in r10[:-1] if np.any(r90 > x)])
    fall = np.mean([f10[f10 > x][0] - x for x in f90[:-1] if np.any(f10 > x)])
    tr = edges(t, tap, vdd / 2, True); s2r = edges(t, s2, VAA / 2, True)
    dl = np.mean([s2r[s2r > x][0] - x for x in tr[:-2] if np.any(s2r > x)])
    print(f"{c+' '+str(vdd)+'/'+str(VAA)+'V '+str(temp)+'C':>16} {out.min():8.3f} {out.max():8.3f} {rise*1e9:8.3f} {fall*1e9:8.3f} "
          f"{duty(t, out, VAA/2)*100:8.1f}% {duty(t, s1, VAA/2)*100:7.1f}% {duty(t, s2, VAA/2)*100:7.1f}% {dl*1e9:9.3f}")
print("\nduty: fraction of the period each node is high. out and s2 are inverted from the tap, s1 is in phase with it.")
