#!/usr/bin/env python3
"""÷4 quadrature: 2-stage twisted ring (Johnson counter) from two sg13g2_dfrbp_1 standard-cell flip-flops (Q and Q_N),
A.D = B.Q_N, B.D = A.Q (Matt, 2026-12-26: buffer all four taps, dummy loads to even them). Each tap drives one
sg13g2_inv_1 (the tap buffer); A.Q and B.Q_N also drive a flip-flop D input, so A.Q_N and B.Q get a dummy D input
(a third dfrbp_1 with its clock held low). Ideal clock (40 ps edges) from 1.2 to 3.2 GHz, ss / tt / ff. Bench by Claude.
Measures: does it divide by 4, and each tap's rising-edge phase against A (ideal 0 / 90 / 180 / 270 degrees).

    MAXPAR=2 tools/osic-mac python3 sim/quad/twisted_ring_std.py > sim/quad/results/twisted_ring_std.txt
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run  # noqa: E402

STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
FS = [1.2, 1.74, 2.2, 2.7, 3.2]
COR = [("ss", 1.16, 40), ("tt", 1.2, 27), ("ff", 1.23, 20)]
b = build_dir("twisted_ring_std")
decks = []
for c, v, t in COR:
    for f in FS:
        T = 1 / (f * 1e9); n = 48
        decks.append((f"{c}_{f}", f"""* twisted ring
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.temp {t}
Vdd vdd 0 {v}
Vck ck 0 pulse(0 {v} 0 40p 40p {T/2-40e-12:.4e} {T:.4e})
XA a an ck bn vdd vdd 0 sg13g2_dfrbp_1
XB b bn ck a vdd vdd 0 sg13g2_dfrbp_1
XDA d1 d1n 0 an vdd vdd 0 sg13g2_dfrbp_1
XDB d2 d2n 0 b vdd vdd 0 sg13g2_dfrbp_1
XIa ta a vdd 0 sg13g2_inv_1
XIan tan an vdd 0 sg13g2_inv_1
XIb tb b vdd 0 sg13g2_inv_1
XIbn tbn bn vdd 0 sg13g2_inv_1
.control
tran 1p {n*T:.4e}
wrdata {c}_{f}.dat v(a) v(b) v(an) v(bn)
.endc
.end
"""))
run(b, decks)


def rises(t, y, th):
    i = np.where((y[:-1] < th) & (y[1:] >= th))[0]
    return t[i] + (th - y[i]) / (y[i + 1] - y[i]) * (t[i + 1] - t[i])


print(__doc__.split("\n\n")[0] + "\n")
print(f"{'corner':>6} {'f GHz':>6} {'divides':>8} {'B':>8} {'A_N':>8} {'B_N':>8}   (rising-edge phase against A, degrees; ideal 90 / 180 / 270)")
for c, v, t in COR:
    for f in FS:
        d = np.loadtxt(os.path.join(b, f"{c}_{f}.dat"))
        tt = d[:, 0]; T = 1 / (f * 1e9)
        sig = {k: d[:, 2 * i + 1] for i, k in enumerate(("a", "b", "an", "bn"))}
        r = {k: rises(tt, y, v / 2) for k, y in sig.items()}
        ra = r["a"][r["a"] > 16 * T]
        per = np.diff(ra) / T if len(ra) > 2 else np.array([0])
        ok = len(ra) > 4 and np.all(np.abs(per - 4) < 0.05)
        ph = []
        for k in ("b", "an", "bn"):
            rk = r[k][r[k] > 16 * T]
            dts = [((x - ra[ra <= x].max()) / (4 * T)) * 360 for x in rk if (ra <= x).any()]
            ph.append(np.median(dts) if dts else float("nan"))
        print(f"{c:>6} {f:6.2f} {'÷4 ok' if ok else 'FAIL':>8} {ph[0]:8.2f} {ph[1]:8.2f} {ph[2]:8.2f}")
