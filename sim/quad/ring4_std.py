#!/usr/bin/env python3
"""÷4 quadrature, option A (Matt, 2026-12-26): a ring of 4 identical sg13g2_sdfbbp_1 set/reset flip-flops, D(k) = Q(k-1),
D(1) = Q(4), no inversion; loaded with 0011 at reset (flip-flops 1-2 reset, 3-4 set; scan input off). All four taps
are Q outputs, each driving one D input and one sg13g2_inv_1 tap buffer, so the loads match with no dummies.
Ideal clock (40 ps edges) 1.2-3.2 GHz, ss / tt / ff; reset released in the clock's low phase after 3 cycles. Bench by Claude.
Measures: divides by 4, each tap's rising-edge phase against Q1 (ideal 90 / 180 / 270) and Q1's duty cycle.

    MAXPAR=2 tools/osic-mac python3 sim/quad/ring4_std.py > sim/quad/results/ring4_std.txt
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run  # noqa: E402

STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
FS = [1.2, 1.74, 2.2, 2.7, 3.2]
COR = [("ss", 1.16, 40), ("tt", 1.2, 27), ("ff", 1.23, 20)]
b = build_dir("ring4_std")
decks = []
for c, v, t in COR:
    for f in FS:
        T = 1 / (f * 1e9); n = 48; tr = 3.75 * T
        ff = ""
        for k in range(1, 5):
            d = f"q{4 if k == 1 else k - 1}"
            rb, sb = ("rst", "vdd") if k <= 2 else ("vdd", "rst")
            ff += f"X{k} q{k} qn{k} ck {d} {rb} 0 0 {sb} vdd 0 sg13g2_sdfbbp_1\nXI{k} t{k} q{k} vdd 0 sg13g2_inv_1\n"
        decks.append((f"{c}_{f}", f"""* 4-flop ring
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.temp {t}
Vdd vdd 0 {v}
Vck ck 0 pulse(0 {v} 0 40p 40p {T/2-40e-12:.4e} {T:.4e})
Vr rst 0 pwl(0 0 {tr:.4e} 0 {tr+40e-12:.4e} {v})
{ff}.control
tran 1p {n*T:.4e}
wrdata {c}_{f}.dat v(q1) v(q2) v(q3) v(q4)
.endc
.end
"""))
run(b, decks)


def cross(t, y, th, up=True):
    i = np.where((y[:-1] < th) & (y[1:] >= th))[0] if up else np.where((y[:-1] >= th) & (y[1:] < th))[0]
    return t[i] + (th - y[i]) / (y[i + 1] - y[i]) * (t[i + 1] - t[i])


print(__doc__.split("\n\n")[0] + "\n")
print(f"{'corner':>6} {'f GHz':>6} {'divides':>8} {'Q2':>8} {'Q3':>8} {'Q4':>8} {'Q1 duty':>8}   (phase against Q1, deg; ideal 90 / 180 / 270)")
for c, v, t in COR:
    for f in FS:
        d = np.loadtxt(os.path.join(b, f"{c}_{f}.dat")); tt = d[:, 0]; T = 1 / (f * 1e9)
        q = [d[:, 2 * i + 1] for i in range(4)]
        r = [cross(tt, y, v / 2) for y in q]
        r1 = r[0][r[0] > 16 * T]
        ok = len(r1) > 4 and np.all(np.abs(np.diff(r1) / T - 4) < 0.05)
        ph = []
        for k in (1, 2, 3):
            rk = r[k][r[k] > 16 * T]
            dts = [((x - r1[r1 <= x].max()) / (4 * T)) * 360 for x in rk if (r1 <= x).any()]
            ph.append(np.median(dts) if dts else float("nan"))
        fl = cross(tt, q[0], v / 2, up=False); fl = fl[fl > 16 * T]
        duty = np.median([(fl[fl > x].min() - x) / (4 * T) * 100 for x in r1 if (fl > x).any()]) if len(fl) else float("nan")
        print(f"{c:>6} {f:6.2f} {'÷4 ok' if ok else 'FAIL':>8} {ph[0]:8.2f} {ph[1]:8.2f} {ph[2]:8.2f} {duty:7.2f}%")
