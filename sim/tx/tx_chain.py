#!/usr/bin/env python3
"""TX output chain, first cut (Matt's level shifter and output inverter, 2027-01-01; taper and testbench by Claude).
434 MHz square wave (a ÷4 tap) -> level shifter (ls_first.py sizes) -> skewed hv inverter N1.4/P4 (re-tuned for the lowest H2 at tt) -> hv inverters
N4/P16, N12/P48 (Claude's taper, ratio about 3) -> output inverter N39/P162 (Matt, R_on 43 ohm at ss) -> 0.3 pF of
on-chip wiring -> Tiny Tapeout analog switch tt_asw_3v3 (transistor level, on) -> pin: 2.0 pF (pad 0.25 + TVS 0.25 +
header and trace about 1.5, an estimate) -> board: 1 nF DC block, series L to a 50 ohm antenna.
Board match: the pin's own capacitance is the shunt C of an L-match from about 430 ohm to 50 ohm (Q 2.76: 2.35 pF,
51 nH), so no separate resonating inductor is needed. Ideal L and C (no Q, no tolerance).
Measures the fundamental power into 50 ohm, harmonics at the pin and at the antenna, the VAPWR and VDD power.

    tools/osic-mac python3 sim/tx/tx_chain.py > sim/tx/results/tx_chain.txt
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import build_dir, run   # noqa: E402

F = 433.92e6; T = 1 / F; L = 0.45
NCYC, NAVG = 100, 40
import argparse
ap = argparse.ArgumentParser()
ap.add_argument("--lser", type=float, default=51e-9)
ap.add_argument("--s1n", type=float, default=1.4)   # re-tuned 2027-01-01 for the lowest H2 at tt (was 4)
ap.add_argument("--s1p", type=float, default=4)
ap.add_argument("--only", help="run only this corner at its nominal rails, e.g. tt")
A = ap.parse_args()
LSER, S1N, S1P, ONLY = A.lser, A.s1n, A.s1p, A.only
CORNERS = [("ss", 1.16, 40, 3.19), ("tt", 1.20, 27, 3.30), ("ff", 1.23, 20, 3.38),
           ("ss", 1.16, 40, 3.38), ("ff", 1.23, 40, 3.19)]
b = build_dir("tx_chain")

def inv(name, o, i, wn, wp, nfn=1, nfp=1):
    return (f"X{name}p {o} {i} vaa vaa sg13_hv_pmos w={wp}u l={L}u ng={nfp} m=1\n"
            f"X{name}n {o} {i} 0 0 sg13_hv_nmos w={wn}u l={L}u ng={nfn} m=1\n")

def deck(name, c, vdd, temp, vaa):
    return f"""* TX chain first cut
.lib cornerMOSlv.lib mos_{c}
.lib cornerMOShv.lib mos_{c}
.temp {temp}
.options gmin=1e-15 reltol=1e-4
Vdd vdd 0 {vdd}
Vaa vaa 0 {vaa}
Vin tap 0 pulse(0 {vdd} 0 30p 30p {T/2-30e-12:.4e} {T:.4e})
XBp1 inb tap vdd vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
XBn1 inb tap 0 0 sg13_lv_nmos w=1u l=0.13u ng=1 m=1
XBp2 inn inb vdd vdd sg13_lv_pmos w=2u l=0.13u ng=1 m=1
XBn2 inn inb 0 0 sg13_lv_nmos w=1u l=0.13u ng=1 m=1
XMN1 out inn 0 0 sg13_hv_nmos w=7u l={L}u ng=1 m=1
XMN2 outb inb 0 0 sg13_hv_nmos w=7u l={L}u ng=1 m=1
XMP1 out outb vaa vaa sg13_hv_pmos w=1u l={L}u ng=1 m=1
XMP2 outb out vaa vaa sg13_hv_pmos w=1u l={L}u ng=1 m=1
{inv("S1", "s1", "out", S1N, S1P)}{inv("S2", "s2", "s1", 4, 16, 2, 4)}{inv("S3", "s3", "s2", 12, 48, 6, 12)}{inv("S4", "drv", "s3", 39, 162, 10, 40)}
Cw drv 0 0.3p
* TT analog switch, on (gates at VAPWR / 0)
XT1 pin 0 drv vaa sg13_hv_pmos l=0.4u w=375.44u ng=19 m=1
XT2 drv vaa pin 0 sg13_hv_nmos l=0.45u w=131.22u ng=9 m=1
Cpin pin 0 2.0p
Cblk pin n1 1n
Lser n1 ant {LSER:.4e}
Rant ant 0 50
.control
tran 2p {NCYC*T:.4e} 0 2p
linearize v(drv) v(pin) v(ant) i(Vaa) i(Vdd) v(s3)
wrdata {name}.txt v(drv) v(pin) v(ant) i(Vaa) i(Vdd) v(s3)
.endc
.end
"""

if ONLY: CORNERS = [x for x in CORNERS if x[0] == ONLY and x[3] == {'ss': 3.19, 'tt': 3.30, 'ff': 3.38}[ONLY]] or CORNERS
NAMES = [f"{c}_{v}_{a}_{t}_{S1N}_{S1P}" for c, v, t, a in CORNERS]
logs = run(b, [(n, deck(n, c, v, t, a)) for n, (c, v, t, a) in zip(NAMES, CORNERS)])

def harm(t, x, k):
    m = t >= t[-1] - NAVG * T
    tt, xx = t[m], x[m]
    return 2 * abs(np.trapezoid(xx * np.exp(-2j * np.pi * k * F * tt), tt)) / (NAVG * T)

print(f"TX chain first cut at 433.92 MHz, skewed S1 N{S1N:g}/P{S1P:g} um, series L {LSER*1e9:.1f} nH, last {NAVG} of {NCYC} cycles\n")
print(f"{'case':>16} {'Pout dBm':>9} {'H2 ant':>7} {'H3 ant':>7} {'H3 pin':>7} {'Vpin pk':>8} {'P_aa mW':>8} {'P_dd mW':>8} {'eff %':>6} {'duty s3':>8}")
for name, (c, vdd, temp, vaa) in zip(NAMES, CORNERS):
    lg = logs[name]
    flag = " (singular/top!)" if ("singular" in lg.lower() or "Transient op started" in lg) else ""
    d = np.loadtxt(os.path.join(b, name + ".txt"))
    t = d[:, 0]; drv, pin, ant, iaa, idd, s3 = d[:, 1], d[:, 3], d[:, 5], d[:, 7], d[:, 9], d[:, 11]
    a1 = harm(t, ant, 1); pout = a1**2 / 2 / 50
    h2 = 20 * np.log10(harm(t, ant, 2) / a1); h3 = 20 * np.log10(harm(t, ant, 3) / a1)
    p1 = harm(t, pin, 1); h3p = 20 * np.log10(harm(t, pin, 3) / p1)
    m = t >= t[-1] - NAVG * T
    paa = -np.mean(iaa[m]) * vaa * 1e3; pdd = -np.mean(idd[m]) * vdd * 1e3
    duty = np.mean(s3[m] > vaa / 2) * 100
    print(f"{c+' '+str(vdd)+'/'+str(vaa)+' '+str(temp)+'C':>16} {10*np.log10(pout*1e3):9.2f} {h2:7.1f} {h3:7.1f} {h3p:7.1f} "
          f"{p1:8.3f} {paa:8.2f} {pdd:8.3f} {100*pout*1e3/paa:6.1f} {duty:7.1f}%{flag}")
print("\nH2 / H3: harmonics in dBc (at the antenna after the L-match, and at the pin). Efficiency = Pout / VAPWR power.")
