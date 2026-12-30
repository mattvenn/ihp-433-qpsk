#!/usr/bin/env python3
"""Dummy buffer sizing sweep (Matt's three knobs): input pair width at L 0.45 um, tail current, compensation Cc.
For each: loop f_u and phase margin (ss, VDD 1.14 V, worst of Vctrl 0.34 / 0.93 V), and the charge error of the first
1 ns UP pulse after two 1 ns DN pulses against the third (ss, 1.14 V, Vctrl 0.93 V; as cp_cdum.py). C_dum 2 pF, Rz 2 k.

    tools/osic-mac python3 sim/cp/buf_sweep.py > sim/cp/results/buf_sweep.txt
"""
import itertools
import os
import sys

os.environ.setdefault("MAXPAR", "6")
import numpy as np   # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import build_dir, run, grab, LIBS, cpnet, bufnet, B_FIRST   # noqa: E402

b = build_dir("buf_sweep")
V, VAP, T, TR, TRST = 1.14, 3.135, 40e-9, 30e-12, 200e-12
SEQ = [0, -1, -1, 1, 1, 1]
HEAD = LIBS.format(c="ss") + f".temp 27\nVdd vdd 0 {V}\nVap vapwr 0 {VAP}\n"
cases = [("first cut", B_FIRST)]
for it, cc, w in itertools.product((20, 40), (2, 1), (20, 40, 80)):
    cases.append((f"{w}/0.45, {it} uA, {cc} pF", dict(wpin=w, lpin=0.45, itail=it * 1e-6, wtl=it, cc=cc * 1e-12)))


def pwl(lo, hi, widths):
    p = [f"0 {lo}"]
    for k, wd in enumerate(widths):
        t = k * T + 5e-9
        p += [f"{t:.6e} {lo}", f"{t+TR:.6e} {hi}", f"{t+wd:.6e} {hi}", f"{t+wd+TR:.6e} {lo}"]
    return "PWL(" + " ".join(p) + ")"


def tran(p):
    wu, wd = ([TRST + max(s * d, 0) * 1e-9 for d in SEQ] for s in (1, -1))
    m = "".join(f"meas tran q integ i(Vc) from={k*T+4e-9} to={(k+1)*T+4e-9}\nmeas tran st find v(dummy) at={k*T+4e-9}\n"
                f'echo "C{k}_ $&q $&st"\n' for k in range(len(SEQ)))
    return f"""* tran
{HEAD}Vc vctrl 0 0.93
{bufnet(p, bias="ideal")}Vup up 0 {pwl(0, V, wu)}
Vupb upb 0 {pwl(V, 0, wu)}
Vdn dn 0 {pwl(0, V, wd)}
Vdnb dnb 0 {pwl(V, 0, wd)}
{cpnet(dict(bias="ideal"), replica="real")}.nodeset v(pb)={V-0.5}
.options method=gear reltol=1e-4 abstol=1e-13 chgtol=1e-17
.control
tran 5p {len(SEQ)*T+5e-9} 0 10p
{m}.endc
.end
"""


def ac(p, vc, n):
    return f"""* loop gain
{HEAD}Vc vctrl 0 {vc}
Cdum dummy 0 2p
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
for i, (_, p) in enumerate(cases):
    decks += [(f"tr{i}", tran(p))] + [(f"ac{i}_{vc}", ac(p, vc, f"ac{i}_{vc}")) for vc in (0.34, 0.93)]
logs = run(b, decks)
print("Dummy buffer sweep: ss, VDD 1.14 V, 27 C, C_dum 2 pF. f_u and PM: worst of Vctrl 0.34 / 0.93 V; charge at 0.93 V")
print("error = first UP pulse - third UP pulse; idle, before = dummy - Vctrl settled, and just before that first UP pulse\n")
print(f"{'pair, tail, Cc':>22} {'f_u MHz':>8} {'PM deg':>7} {'error fC':>9} {'error %':>8} {'idle mV':>8} {'before mV':>10}")
for i, (name, _) in enumerate(cases):
    r = []
    for vc in (0.34, 0.93):
        d = np.loadtxt(os.path.join(b, f"ac{i}_{vc}.dat"))
        f, mag, ph = d[:, 0], d[:, 1], np.degrees(np.unwrap(d[:, 3]))
        k = np.where(mag < 1)[0][0]
        fu = np.interp(0, [-20*np.log10(mag[k-1]), -20*np.log10(mag[k])], [f[k-1], f[k]])
        r.append((fu, 180 + np.interp(fu, f, ph) - (360 if ph[0] > 90 else 0)))
    if "Transient op started" in logs[f"tr{i}"]:
        print("WARNING: transient op fallback in", name)
    c = [grab(logs[f"tr{i}"], f"C{k}_")[0] for k in range(len(SEQ))]
    e = c[3][0] - c[5][0]
    print(f"{name:>22} {min(x[0] for x in r)/1e6:8.1f} {min(x[1] for x in r):7.1f} {e*1e15:9.2f} {100*e/c[5][0]:8.2f} "
          f"{(c[0][1]-0.93)*1e3:8.1f} {(c[3][1]-0.93)*1e3:10.1f}")
