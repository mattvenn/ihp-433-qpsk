#!/usr/bin/env python3
"""Dummy buffer: chosen size (Matt, 2026-12-21) against the first cut and the runner-up, over corners and Vctrl, with a
mixed pattern of phase errors. Charge error = residual of each cycle's charge from a static fit (offset, UP slope, DN
slope): what is left is memory of earlier pulses plus curvature. Loop f_u and phase margin at the same points.

    tools/osic-mac python3 sim/cp/buf_verify.py > sim/cp/results/buf_verify.txt
"""
import os
import sys

os.environ.setdefault("MAXPAR", "6")
import numpy as np   # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import build_dir, run, grab, LIBS, cpnet, bufnet, B_FIRST   # noqa: E402

b = build_dir("buf_verify")
T, TR, TRST = 40e-9, 30e-12, 200e-12
SEQ = [0, -1, -1, 1, 1, -1, 0.5, -0.5, 1, 0.2, -0.2, 0]      # ns
VAP = {1.14: 3.135, 1.2: 3.3, 1.26: 3.465}
SIZES = {"first cut 20/1, 20 uA, 2 pF": B_FIRST,
         "chosen 40/0.45, 40 uA, 2 pF": dict(wpin=40, lpin=0.45, itail=40e-6, wtl=40, cc=2e-12),
         "runner-up 20/0.45, 20 uA, 1 pF": dict(wpin=20, lpin=0.45, itail=20e-6, wtl=20, cc=1e-12)}
PTS = [(c, v, vc) for c, v in (("tt", 1.2), ("ss", 1.14), ("ff", 1.26), ("sf", 1.14), ("fs", 1.14)) for vc in (0.34, 0.93)]


def pwl(lo, hi, widths):
    p = [f"0 {lo}"]
    for k, wd in enumerate(widths):
        t = k * T + 5e-9
        p += [f"{t:.6e} {lo}", f"{t+TR:.6e} {hi}", f"{t+wd:.6e} {hi}", f"{t+wd+TR:.6e} {lo}"]
    return "PWL(" + " ".join(p) + ")"


def head(c, v, vc):
    return LIBS.format(c=c) + f".temp 27\nVdd vdd 0 {v}\nVap vapwr 0 {VAP[v]}\nVc vctrl 0 {vc}\n"


def tran(p, c, v, vc):
    wu, wd = ([TRST + max(s * d, 0) * 1e-9 for d in SEQ] for s in (1, -1))
    m = "".join(f'meas tran q integ i(Vc) from={k*T+4e-9} to={(k+1)*T+4e-9}\necho "C{k}_ $&q"\n' for k in range(len(SEQ)))
    return f"""* tran
{head(c, v, vc)}{bufnet(p, bias="ideal")}Vup up 0 {pwl(0, v, wu)}
Vupb upb 0 {pwl(v, 0, wu)}
Vdn dn 0 {pwl(0, v, wd)}
Vdnb dnb 0 {pwl(v, 0, wd)}
{cpnet(dict(bias="ideal"), replica="real")}.nodeset v(pb)={v-0.5}
.options method=gear reltol=1e-4 abstol=1e-13 chgtol=1e-17
.control
tran 5p {len(SEQ)*T+5e-9} 0 10p
{m}.endc
.end
"""


def ac(p, c, v, vc, n):
    return f"""* loop gain
{head(c, v, vc)}Cdum dummy 0 2p
Csw dummy 0 50f
Lb dummy fb 1G
Cb fb acs 1
Vac acs 0 dc 0 ac 1
{bufnet(p, inn='fb', bias="ideal")}.control
ac dec 40 1e3 1e10
let t = -v(dummy)/v(fb)
wrdata {n}.dat mag(t) ph(t)
.endc
.end
"""


decks = []
for i, p in enumerate(SIZES.values()):
    for j, pt in enumerate(PTS):
        decks += [(f"tr{i}_{j}", tran(p, *pt)), (f"ac{i}_{j}", ac(p, *pt, f"ac{i}_{j}"))]
logs = run(b, decks)
x = np.array(SEQ)
M = np.column_stack([np.ones_like(x), np.maximum(x, 0), np.minimum(x, 0)])
print("Dummy buffer check, 27 C, C_dum 2 pF, real replica. Phase errors, ns:", SEQ)
print("rms / max = charge error left after a static fit (offset + UP slope + DN slope); % of the 1 ns charge\n")
for i, name in enumerate(SIZES):
    print(name)
    print(f"{'corner':>7} {'VDD':>5} {'Vctrl':>6} {'f_u MHz':>8} {'PM deg':>7} {'rms fC':>7} {'max fC':>7} {'rms %':>6}")
    for j, (c, v, vc) in enumerate(PTS):
        d = np.loadtxt(os.path.join(b, f"ac{i}_{j}.dat"))
        f, mag, ph = d[:, 0], d[:, 1], np.degrees(np.unwrap(d[:, 3]))
        k = np.where(mag < 1)[0][0]
        fu = np.interp(0, [-20*np.log10(mag[k-1]), -20*np.log10(mag[k])], [f[k-1], f[k]])
        pm = 180 + np.interp(fu, f, ph) - (360 if ph[0] > 90 else 0)
        if "Transient op started" in logs[f"tr{i}_{j}"]:
            print("WARNING transient op fallback")
        q = np.array([grab(logs[f"tr{i}_{j}"], f"C{k}_")[0][0] for k in range(len(SEQ))]) * 1e15
        a, *_ = np.linalg.lstsq(M, q, rcond=None)
        r = q - M @ a
        rms = np.sqrt(np.sum(r**2) / (len(q) - 3))
        print(f"{c:>7} {v:5.2f} {vc:6.2f} {fu/1e6:8.1f} {pm:7.1f} {rms:7.2f} {np.abs(r).max():7.2f} {100*rms/a[1]:6.2f}")
    print()
