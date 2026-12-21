#!/usr/bin/env python3
"""Dummy-node capacitor C_dum against the dummy node's jump and the charge delivered, at the tightest headroom
(ss, VDD 1.14 V, Vctrl 0.93 V) and at tt 1.2 V. First-cut buffer (B_FIRST) and real replica amplifier, ideal drive, Vctrl held.
The phase error changes from cycle to cycle, as a sigma-delta would make it, so a source that hasn't recovered from the
last pulse shows up as a charge error in the next one.

    tools/osic-mac python3 sim/cp/cp_cdum.py > sim/cp/results/cp_cdum.txt
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cplib import build_dir, run, grab, LIBS, cpnet, bufnet, B_FIRST   # noqa: E402

VAP = {1.14: 3.135, 1.2: 3.3}
T, TR, TRST = 40e-9, 30e-12, 200e-12
SEQ = [0, 0, 0, 0, -1, -1, -1, 1, 1, 1, -1, 1]          # phase error of each cycle, ns (+ = UP longer)
b = build_dir("cp_cdum")


def pwl(lo, hi, widths):
    p = [f"0 {lo}"]
    for k, wd in enumerate(widths):
        t = k * T + 5e-9
        p += [f"{t:.6e} {lo}", f"{t+TR:.6e} {hi}", f"{t+wd:.6e} {hi}", f"{t+wd+TR:.6e} {lo}"]
    return "PWL(" + " ".join(p) + ")"


def deck(c, v, vc, cd):
    wu = [TRST + max(d, 0) * 1e-9 for d in SEQ]
    wd = [TRST + max(-d, 0) * 1e-9 for d in SEQ]
    meas = ""
    for k in range(len(SEQ)):
        a, z = k * T + 4e-9, (k + 1) * T + 4e-9
        meas += (f"meas tran q integ i(Vc) from={a} to={z}\nmeas tran hi max v(dummy) from={a} to={z}\n"
                 f"meas tran lo min v(dummy) from={a} to={z}\nmeas tran st find v(dummy) at={a}\n"
                 f"meas tran pb find v(pb) at={a}\nmeas tran xx find v(x) at={a}\n"
                 f'echo "C{k}_ $&q $&hi $&lo $&st $&pb $&xx"\n')
    return f"""* C_dum check
{LIBS.format(c=c)}.temp 27
Vdd vdd 0 {v}
Vap vapwr 0 {VAP[v]}
Vc vctrl 0 {vc}
{bufnet(B_FIRST)}
Vup up 0 {pwl(0, v, wu)}
Vupb upb 0 {pwl(v, 0, wu)}
Vdn dn 0 {pwl(0, v, wd)}
Vdnb dnb 0 {pwl(v, 0, wd)}
{cpnet(dict(cdum=cd), replica="real")}.nodeset v(pb)={v-0.5}
.options method=gear reltol=1e-4 abstol=1e-13 chgtol=1e-17
.control
tran 5p {len(SEQ)*T + 5e-9} 0 10p
{meas}.endc
.end
"""


keys, decks = [], []
for c, v, vc in (("ss", 1.14, 0.93), ("tt", 1.2, 0.93), ("ss", 1.14, 0.6)):
    for cd in (2e-12, 7e-12):
        keys.append((c, v, vc, cd))
        decks.append((f"{c}_{v}_{vc}_{cd*1e12:.0f}p", deck(c, v, vc, cd)))
logs = run(b, decks)
print("C_dum check: real buffer and replica, 27 C, t_rst 200 ps, phase error changing cycle to cycle")
print("Q = charge into Vctrl per cycle; start = dummy - Vctrl just before the pulse; max / min within the cycle;\npb (UP sources' gate) and x (UP source's drain) just before the pulse\n")
for (c, v, vc, cd), (n, _) in zip(keys, decks):
    print(f"{c}, VDD {v} V, Vctrl {vc} V, C_dum {cd*1e12:.0f} pF")
    print(f"{'cycle':>6} {'dt ns':>6} {'Q fC':>9} {'start mV':>9} {'max mV':>8} {'min mV':>8} {'pb mV':>8} {'x mV':>8}")
    for k, d in enumerate(SEQ):
        r = grab(logs[n], f"C{k}_")
        if not r:
            print(f"{k:6d}  FAILED"); continue
        q, hi, lo, st, pb, xx = r[0]
        print(f"{k:6d} {d:6.1f} {q*1e15:9.2f} {(st-vc)*1e3:9.1f} {(hi-vc)*1e3:8.1f} {(lo-vc)*1e3:8.1f} {pb*1e3:8.2f} {xx*1e3:8.1f}")
    print()
