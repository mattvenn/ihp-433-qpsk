#!/usr/bin/env python3
"""Dummy-node buffer on its own: unity-gain follower (bufnet, 3.3 V VAPWR, hv devices, output stage hung from 1.2 V),
output loaded by C_dum and the steering switches' drains (approximated by 50 fF). DC: follower error v(dummy) - Vctrl
over Vctrl 0.2-1.1 V at every corner and supply. AC: open-loop gain and phase margin (loop broken with 1 GH / 1 F),
tt, for C_dum 0.5 / 2 / 5 pF. Also the replica amplifier's loop: bufnet driving the UP sources' gate (pb).

    tools/osic-mac python3 sim/cp/buf_check.py > sim/cp/results/buf_check.txt
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import build_dir, run, grab, LIBS, bufnet, cpnet, B   # noqa: E402

b = build_dir("buf_check")
VAP = {1.14: 3.135, 1.2: 3.3, 1.26: 3.465}
decks = []
for c in ("tt", "ss", "ff", "sf", "fs"):
    for v in (1.14, 1.2, 1.26):
        decks.append((f"dc_{c}_{v}", f"""* buffer dc
{LIBS.format(c=c)}.temp 27
Vdd vdd 0 {v}
Vap vapwr 0 {VAP[v]}
Vc vctrl 0 0.6
Cdum dummy 0 2p
{bufnet(bias="ideal")}.control
dc Vc 0.2 1.1 0.01
let err = v(dummy) - v(vctrl)
wrdata dc_{c}_{v}.dat err
op
let ivap = -i(Vap)
let ivdd = -i(Vdd)
echo "P $&ivap $&ivdd"
.endc
.end
"""))
for cd in (0.5e-12, 2e-12, 5e-12):
    for vc in (0.34, 0.93):
        decks.append((f"ac_{cd*1e12:g}_{vc}", f"""* buffer loop gain
{LIBS.format(c='tt')}.temp 27
Vdd vdd 0 1.14
Vap vapwr 0 3.135
Vc vctrl 0 {vc}
Cdum dummy 0 {cd}
Csw dummy 0 50f
Lb dummy fb 1G
Cb fb acs 1
Vac acs 0 dc 0 ac 1
{bufnet(inn='fb', bias="ideal")}.control
ac dec 40 1e3 1e10
let t = -v(dummy)/v(fb)
wrdata ac_{cd*1e12:g}_{vc}.dat mag(t) ph(t)
.endc
.end
"""))
logs = run(b, decks) if os.environ.get('REPLOT') is None else {n: open(os.path.join(b, n + '.log')).read() for n, _ in decks}
print("Dummy-node buffer, 27 C. Sizes:", {k: v for k, v in B.items()})
print("\nDC follower error v(dummy) - Vctrl, mV, C_dum 2 pF, no load current; supply current at Vctrl 0.6 V")
print(f"{'corner':>6} {'VDD':>5} {'0.34 V':>8} {'0.60 V':>8} {'0.93 V':>8} {'worst 0.34-0.93':>16} {'I VAPWR':>9} {'I VDD':>8}")
for c in ("tt", "ss", "ff", "sf", "fs"):
    for v in (1.14, 1.2, 1.26):
        d = np.loadtxt(os.path.join(b, f"dc_{c}_{v}.dat"))
        vc, e = d[:, 0], d[:, 1] * 1e3
        m = (vc >= 0.34) & (vc <= 0.93)
        pw = grab(logs[f"dc_{c}_{v}"], "P")[0]
        print(f"{c:>6} {v:5.2f} " + " ".join(f"{np.interp(x, vc, e):8.2f}" for x in (0.34, 0.6, 0.93)) +
              f" {e[m][np.argmax(abs(e[m]))]:16.2f} {pw[0]*1e6:7.1f}uA {pw[1]*1e6:6.1f}uA")
print("\nOpen-loop gain (tt, VDD 1.14 V): DC gain, unity-gain frequency, phase margin")
for cd in (0.5e-12, 2e-12, 5e-12):
    for vc in (0.34, 0.93):
        d = np.loadtxt(os.path.join(b, f"ac_{cd*1e12:g}_{vc}.dat"))
        f, mag, ph = d[:, 0], d[:, 1], np.degrees(np.unwrap(d[:, 3]))   # ngspice ph() is in radians
        k = np.where(mag < 1)[0][0]
        fu = np.interp(0, [-20*np.log10(mag[k-1]), -20*np.log10(mag[k])], [f[k-1], f[k]])
        pm = 180 + np.interp(fu, f, ph) - (360 if ph[0] > 90 else 0)
        print(f"  C_dum {cd*1e12:3g} pF, Vctrl {vc:.2f}: A0 {20*np.log10(mag[0]):5.1f} dB, f_u {fu/1e6:6.1f} MHz, "
              f"PM {pm:5.1f} deg")
