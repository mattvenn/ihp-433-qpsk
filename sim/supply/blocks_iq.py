#!/usr/bin/env python3
"""Supply current of the always-switching transistor-level blocks on VDPWR in the locked state, from their extracted
(C-only or R + C) netlists: the multi-modulus divider (layout/pex/divider.spice, N = 69 static), the PFD with its
switch drivers (layout/pex/pfd.spice, loaded by the charge pump's switch gates), the reference buffer
(layout/pex/ref_buf_rc.spice) and the ÷4 (layout/pex/quad_div4_rc.spice). Written by Claude (2026-12-30).

Each block has its own ideal VDD source; i(VDD) over whole periods gives the average current, the charge per period,
the Fourier components at the block's repetition rate and its harmonics, and the peak current and width of its
pulses. The divider repeats every N = 69 ring cycles (25.2 MHz at 1.74 GHz: the sigma-delta moves N 66-73 in lock, so
the lines spread a little around 25 MHz); the PFD and reference buffer every 40 ns (25 MHz); the ÷4 every 4 ring
cycles (434 MHz: no 25 MHz line at all, only DC). The clock inputs are ideal ramps (their drivers, the ring's clock
buffer, are not in these currents: their charge is listed from the ck source separately).

    MAXPAR=2 tools/osic-mac python3 sim/supply/blocks_iq.py [--corners tt@1.2@27] > sim/supply/results/blocks_iq.txt
Writes sim/supply/results/blocks_iq.npz (one period of each block's current, for pdn_ripple.py).
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import build_dir, run, pvt, pvt_name   # noqa: E402

REPO = os.path.join(HERE, "..", "..")
PEX = os.path.join(REPO, "layout", "pex")
STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
F_RING = 1.74e9
T_RING = 1 / F_RING
N_DIV = 69
T_REF = 40e-9
# ring clock tap edges at tt on the final extraction (sim/div/div_chain6.py PEX_EDGE), full-swing ramps
EDGE = {"ss": (78.8e-12 / 0.8, 69.1e-12 / 0.8), "tt": (61.9e-12 / 0.8, 53.6e-12 / 0.8), "ff": (48.7e-12 / 0.8, 47.4e-12 / 0.8)}

ap = argparse.ArgumentParser()
ap.add_argument("--corners", default="tt@1.2@27")
ap.add_argument("--blocks", default="divider,pfd,ref_buf,quad", help="which to simulate (all are analysed)")
ap.add_argument("--analyse-only", action="store_true")
A = ap.parse_args()
b = build_dir("supply_blocks")


def ck_src(v, c, name="ck"):
    tr, tf = EDGE[c]
    return f"Vck {name} 0 PULSE(0 {v} 0.1n {tr:.4g} {tf:.4g} {T_RING / 2 - (tr + tf) / 2:.4g} {T_RING:.6g})\n"


def deck_div(c, v, t, name):
    p = [((N_DIV - 64) >> k) & 1 for k in range(6)]
    nper = 6
    tstop = nper * N_DIV * T_RING + 0.2e-9
    return name, nper, N_DIV * T_RING, f"""* divider, extracted, N = {N_DIV}
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.include {os.path.abspath(os.path.join(PEX, 'divider.spice'))}
.temp {t}
Vdd vdd 0 {v}
{''.join(f'Vp{k} p{k} 0 {v * p[k]}' + chr(10) for k in range(6))}{ck_src(v, c)}Xd ck p0 p1 p2 p3 p4 p5 mo1 mo6 q6 vdd 0 divider
Cq6 q6 0 20f
Cm1 mo1 0 10f
Cm6 mo6 0 10f
.control
tran 1p {tstop:.4g} 0 2p
wrdata {name}.txt i(Vdd) i(Vck) v(q6) v(mo1)
.endc
.end
"""


def deck_pfd(c, v, t, name):
    nper = 5
    pul = f"PULSE(0 {v} 1n 40p 40p {T_REF / 2 - 40e-12:.4g} {T_REF:.4g})"
    # charge-pump switch gates as loads (layout/pex/charge_pump.spice: up / upb 12 x PMOS 2/0.13, dn / dnb 8 x NMOS 2.5/0.13)
    loads = ("Xlu1 vc up vc vdd sg13_lv_pmos w=2u l=0.13u m=12\nXlu2 vc upb vc vdd sg13_lv_pmos w=2u l=0.13u m=12\n"
             "Xld1 vc dn vc 0 sg13_lv_nmos w=2.5u l=0.13u m=8\nXld2 vc dnb vc 0 sg13_lv_nmos w=2.5u l=0.13u m=8\n")
    return name, nper, T_REF, f"""* PFD + switch drivers, extracted, locked (ref and div together)
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.include {os.path.abspath(os.path.join(PEX, 'pfd.spice'))}
.temp {t}
Vdd vdd 0 {v}
Vvc vc 0 0.7
Vref ref 0 {pul}
Vdiv div 0 {pul}
Xpfd ref div up upb dn dnb vdd 0 pfd
.ic v(xpfd.lqu)=0 v(xpfd.lqbu)={v} v(xpfd.lqd)=0 v(xpfd.lqbd)={v}
{loads}.control
tran 1p {nper * T_REF + 1.2e-9:.4g} 0 5p
wrdata {name}.txt i(Vdd) v(up) v(dn)
.endc
.end
"""


def deck_ref(c, v, t, name):
    nper = 5
    pul = f"PULSE(0 {v} 1n 0.5n 0.5n {T_REF / 2 - 0.5e-9:.4g} {T_REF:.4g})"   # 0.5 ns edges from the pad (assumed)
    return name, nper, T_REF, f"""* reference buffer, extracted R + C, 10 fF load (the PFD's input plus wire)
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.include {os.path.abspath(os.path.join(PEX, 'ref_buf_rc.spice'))}
.temp {t}
Vdd vdd 0 {v}
Vin in 0 {pul}
Xb in out vdd 0 ref_buf
Cl out 0 10f
.control
tran 1p {nper * T_REF + 1.2e-9:.4g} 0 5p
wrdata {name}.txt i(Vdd) v(out)
.endc
.end
"""


def deck_quad(c, v, t, name):
    nper = 12
    return name, nper, 4 * T_RING, f"""* ÷4 quadrature divider, extracted R + C, 1.74 GHz
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.include {os.path.abspath(os.path.join(PEX, 'quad_div4_rc.spice'))}
.temp {t}
Vdd vdd 0 {v}
{ck_src(v, c)}Xq ck ta tb tc td vdd 0 quad_div4
.control
tran 1p {nper * 4 * T_RING + 0.2e-9:.4g} 0 2p
wrdata {name}.txt i(Vdd) i(Vck) v(ta)
.endc
.end
"""


BLOCKS = {"divider": deck_div, "pfd": deck_pfd, "ref_buf": deck_ref, "quad": deck_quad}
items = []
for c, v, t in pvt(A.corners):
    for bn, fn in BLOCKS.items():
        items.append((bn, c, v, t) + fn(c, v, t, f"{bn}_{pvt_name(c, v, t)}"))
if not A.analyse_only:
    run(b, [(it[4], it[7]) for it in items if it[0] in A.blocks.split(",")])


def period_stats(t, i, T, nper, skip):
    """Supply current (positive = drawn from VDD) over the last nper - skip whole periods, resampled at 1 ps."""
    t1 = t[-1]
    t0 = t1 - (nper - skip) * T
    tt = np.arange(t0, t1, 1e-12)
    ii = np.interp(tt, t, i)
    k = len(tt) // (nper - skip)
    per = ii[: k * (nper - skip)].reshape(nper - skip, k).mean(axis=0)   # one averaged period
    avg = per.mean()
    q = avg * T
    f0 = 1 / T
    X = np.fft.rfft(per) / len(per)
    harm = [2 * abs(X[h]) for h in range(1, 5)]            # amplitude of the h-th harmonic (A)
    pk = per.max()
    above = per > (avg + pk) / 2                            # width of the pulses above half their peak (sum per period)
    width = above.sum() * 1e-12
    return dict(avg=avg, q=q, f0=f0, harm=harm, peak=pk, width=width, per=per)


print(__doc__.split("\n\n")[0] + "\n")
print(f"{'block':<8} {'corner':<14} {'f0 MHz':>7} {'I avg uA':>9} {'Q/period pC':>11} {'I1 uA':>7} {'I2 uA':>7} "
      f"{'I3 uA':>7} {'I4 uA':>7} {'peak mA':>8} {'>half-pk ps':>11} {'ck src uA':>9}")
out = {}
for bn, c, v, t, name, nper, T, _ in items:
    try:
        x = np.loadtxt(os.path.join(b, name + ".txt"))
    except OSError:
        print(f"{bn:<8} {pvt_name(c, v, t):<14} NO RUN")
        continue
    tt, i = x[:, 0], -x[:, 1]
    s = period_stats(tt, i, T, nper, 2)
    ck = ""
    if bn in ("divider", "quad"):
        sc = period_stats(tt, np.maximum(-x[:, 3], 0.0), T, nper, 2)   # charging part only: a buffer's VDD draw
        ck = f"{sc['avg'] * 1e6:9.1f}"
    h = s["harm"]
    print(f"{bn:<8} {pvt_name(c, v, t):<14} {s['f0'] / 1e6:7.2f} {s['avg'] * 1e6:9.1f} {s['q'] * 1e12:11.3f} "
          + " ".join(f"{a * 1e6:7.1f}" for a in h) + f" {s['peak'] * 1e3:8.3f} {s['width'] * 1e12:11.0f} {ck}")
    out[f"{bn}_{c}_per"] = s["per"]
    out[f"{bn}_{c}_T"] = T
    out[f"{bn}_{c}_avg"] = s["avg"]
np.savez(os.path.join(HERE, "results", "blocks_iq.npz"), **out)
print("""
I1..I4: amplitude of the supply current's harmonics of f0 (A peak, sine). Positive current = drawn from VDD.
Peak and width: of the averaged period (pulses above half their peak, summed over one period). Loads: divider q6
20 fF, mo1 / mo6 10 fF; PFD outputs into the charge pump's switch gates (MOS loads); reference buffer 10 fF;
÷4 taps unloaded beyond the cell's own tap inverters. ck src: the charging part of the ideal clock source's current (what the ring's clock
buffer would draw from VDD to drive the block's clock gates; at 1.74 GHz, no 25 MHz content).""")
