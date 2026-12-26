#!/usr/bin/env python3
"""÷4 quadrature (Matt, 2026-12-26): the twisted pair A, B (sg13g2_dfrbp_1, A.D = B.Q_N, B.D = A.Q; starts by itself)
plus two plain copies C (D = B.Q) and D (D = C.Q), all clocked by the ring. Taps A, B, C, D are all Q outputs of
identical cells: 0 / 90 / 180 / 270 degrees. Loads matched: each Q drives one D input and one sg13g2_inv_1 tap buffer
(D.Q gets a dummy D input); B.Q_N drives A's D, so the other Q_N outputs get a dummy D input each. Dummy D input = a
dfrbp_1 with its clock held low. Ideal clock (40 ps edges) 1.2-3.2 GHz, ss / tt / ff. Bench by Claude.

    MAXPAR=2 tools/osic-mac python3 sim/quad/tpair_shift.py > sim/quad/results/tpair_shift.txt
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run  # noqa: E402

STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
FS = [1.2, 1.74, 2.2, 2.7, 3.2]
COR = [("ss", 1.16, 40), ("tt", 1.2, 27), ("ff", 1.23, 20)]
b = build_dir("tpair_shift")
DUM = lambda n, x: f"XD{n} dq{n} dqn{n} 0 {x} vdd vdd 0 sg13g2_dfrbp_1\n"
decks = []
for c, v, t in COR:
    for f in FS:
        T = 1 / (f * 1e9); n = 48
        net = ("XA qa qan ck qbn vdd vdd 0 sg13g2_dfrbp_1\n"
               "XB qb qbn ck qa vdd vdd 0 sg13g2_dfrbp_1\n"
               "XC qc qcn ck qb vdd vdd 0 sg13g2_dfrbp_1\n"
               "XDD qd qdn ck qc vdd vdd 0 sg13g2_dfrbp_1\n"
               + DUM(1, "qd") + DUM(2, "qan") + DUM(3, "qcn") + DUM(4, "qdn")
               + "".join(f"XI{k} t{k} q{k} vdd 0 sg13g2_inv_1\n" for k in "abcd"))
        decks.append((f"{c}_{f}", f"""* twisted pair + 2 copies
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.temp {t}
Vdd vdd 0 {v}
Vck ck 0 pulse(0 {v} 0 40p 40p {T/2-40e-12:.4e} {T:.4e})
{net}.control
tran 1p {n*T:.4e}
wrdata {c}_{f}.dat v(qa) v(qb) v(qc) v(qd)
.endc
.end
"""))
run(b, decks)


def cross(t, y, th, up=True):
    i = np.where((y[:-1] < th) & (y[1:] >= th))[0] if up else np.where((y[:-1] >= th) & (y[1:] < th))[0]
    return t[i] + (th - y[i]) / (y[i + 1] - y[i]) * (t[i + 1] - t[i])


print(__doc__.split("\n\n")[0] + "\n")
print(f"{'corner':>6} {'f GHz':>6} {'divides':>8} {'B':>8} {'C':>8} {'D':>8} {'A duty':>8}   (phase against A, deg; ideal 90 / 180 / 270)")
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
