#!/usr/bin/env python3
"""How late may mod_in arrive? Matt's TSPC /2/3 cell with H1 as NAND(q, p, modin) (cell(nand3=True), Matt 2026-12-24),
p = 1, clocked by an ideal source; a stand-in for cell 2 (an ideal XSPICE toggle flip-flop clocked by q's rising edge)
drives modin, so modin is high every other q period and the cell should alternate /3 and /2 (5 clocks per 2 q periods).
d = delay from q crossing mid-swing (rising) to modin crossing mid-swing; a standard-cell flip-flop plus a gate is
about 350 ps at ss (sim/div/results/ff_maxfreq.txt: clock-to-Q 282 ps). Netlist and bench by Claude.

PASS = over the last 40 clock cycles, q's periods alternate exactly 3, 2, 3, 2 clocks.

    MAXPAR=2 tools/osic-mac python3 sim/div/div23_modin.py [--corners ss@1.16@40] [--f 1.74] [--delays 100,...,600]
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run, pvt, pvt_name   # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tspclib import cell   # noqa: E402

NCYC = 80
# XSPICE defaults of 1 ns (adc bridge delay, d_dff rise / fall delay) set to 1 ps in the deck: d is clk_delay alone
TR = 50e-12          # modin edge (10-90 % of the dac bridge's ramp): its mid-swing comes TR/2 after the switch event

ap = argparse.ArgumentParser()
ap.add_argument("--corners", default="ss@1.16@40")
ap.add_argument("--f", type=float, default=1.74, help="clock, GHz")
ap.add_argument("--delays", default="100,150,200,250,300,350,400,450,500,550,600", help="ps, q rising to modin")
ap.add_argument("--analyse-only", action="store_true")
A = ap.parse_args()
b = build_dir("div23_modin")
f = A.f * 1e9
T = 1 / f
DL = [float(x) for x in A.delays.split(",")]


def deck(c, v, t, d, name):
    ckd = max(1e-12, d * 1e-12 - TR / 2)
    return f"""* TSPC /2/3, H1 = NAND(q, p, modin), modin from a toggle on q, d = {d:.0f} ps
.lib cornerMOSlv.lib mos_{c}
.temp {t}
Vdd vdd 0 {v}
Vp p 0 {v}
Vck ck 0 PULSE(0 {v} 0.1n 80p 80p {T/2-80e-12} {T})
{cell(nand3=True)}Cq q 0 20f
Cm modin 0 2f
Aadc [q] [qd] adcb
Aff nq qd null null tq nq dff1
Adac [tq] [modin] dacb
.model adcb adc_bridge(in_low={v/2 - 0.01} in_high={v/2 + 0.01} rise_delay=1e-12 fall_delay=1e-12)
.model dff1 d_dff(clk_delay={ckd:.4g} set_delay=1e-12 reset_delay=1e-12 rise_delay=1e-12 fall_delay=1e-12 ic=0)
.model dacb dac_bridge(out_low=0 out_high={v} out_undef={v/2} t_rise={TR} t_fall={TR})
.ic v(q)=0 v(hold)=0
.control
tran 1p {NCYC*T + 0.1e-9} 0 2p
wrdata {name}.txt v(ck) v(q) v(modin)
.endc
.end
"""


keys, decks = [], []
for c, v, t in pvt(A.corners):
    for d in DL:
        n = f"{pvt_name(c, v, t)}_{A.f:.2f}_{d:.0f}"
        keys.append((c, v, t, d, n))
        decks.append((n, deck(c, v, t, d, n)))
if not A.analyse_only:
    run(b, decks)


def cross(t, y, v):
    s = y > v / 2
    return t[1:][s[1:] & ~s[:-1]]


print(__doc__.split("\n\n")[0] + "\n")
print(f"clock {A.f:.2f} GHz (period {T*1e12:.0f} ps). Last 40 clock cycles.\n")
print(f"{'corner':>6} {'VDD':>5} {'T':>3} {'d set ps':>8} {'d meas ps':>9} {'result':>6}  q periods (clocks)")
for c, v, tc, d, n in keys:
    x = np.loadtxt(os.path.join(b, n + ".txt"))
    t, ck, q, m = x[:, 0], x[:, 1], x[:, 3], x[:, 5]
    t0 = t[-1] - 40 * T
    rq = cross(t, q, v)
    sm = m > v / 2
    rm = t[1:][sm[1:] != sm[:-1]]                     # every modin edge, rising or falling
    rq = rq[rq > t0]
    per = np.round(np.diff(rq) / T).astype(int)
    ok = len(per) >= 8 and all(sorted(per[i:i + 2].tolist()) == [2, 3] for i in range(len(per) - 1))
    dm = [rm[rm > r][0] - r for r in rq if np.any(rm > r) and rm[rm > r][0] - r < T]
    print(f"{c:>6} {v:5.2f} {tc:3.0f} {d:8.0f} {np.median(dm)*1e12 if dm else 0:9.0f} {'PASS' if ok else 'FAIL':>6}  "
          f"{' '.join(map(str, per[:12]))}")
