#!/usr/bin/env python3
"""Charge-pump transient: net charge into a held Vctrl per 40 ns reference cycle. UP and DN both pulse for the reset
time t_rst (200 ps), UP for t_rst + dt (dt > 0) or DN for t_rst - dt (dt < 0): dt is the phase error. Ideal
complementary drive (30 ps edges). Q(dt) gives the static charge (dt = 0: injection + mismatch; the reference spur) and
the linearity (slope for dt > 0 against dt < 0: UP / DN gain mismatch, which folds sigma-delta noise).
--replica, --buffer as cp_dc.py; --corners runs dt = 0 at every corner and supply.

    tools/osic-mac python3 sim/cp/cp_tran.py --replica ideal > sim/cp/results/cp_tran_repideal.txt
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "model"))
from cplib import build_dir, run, grab, LIBS, cpnet, bufnet, pexnet, RESULTS   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--replica", default="ideal", choices=("none", "ideal", "real"))
ap.add_argument("--buffer", default="ideal", choices=("ideal", "real"))
ap.add_argument("--corners", action="store_true")
ap.add_argument("--trst", type=float, default=200e-12)
ap.add_argument("--p", default="", help="charge-pump size overrides, e.g. wpsw=12,wnsw=10")
ap.add_argument("--pex", action="store_true", help="the extracted layout (real replica and buffer inside)")
A = ap.parse_args()
if A.pex:
    A.replica, A.buffer = "real", "real"
PO = {k: float(v) for k, v in (kv.split("=") for kv in A.p.split(",") if kv)}
TAG = f"_rep{A.replica}" + ("" if A.buffer == "ideal" else "_bufreal") + ("_corners" if A.corners else "") + \
      ("_" + A.p.replace(",", "_").replace("=", "") if A.p else "") + ("_pex" if A.pex else "")
VAP = {1.14: 3.135, 1.2: 3.3, 1.26: 3.465}
T, TR, TRST = 40e-9, 30e-12, A.trst
b = build_dir("cp_tran" + TAG)
DUM = "xcp.dummy" if A.pex else "dummy"


def deck(c, v, vc, dt):
    wu, wd = TRST + max(dt, 0), TRST + max(-dt, 0)
    t0 = 1e-9
    pul = lambda lo, hi, w: f"PULSE({lo} {hi} {t0} {TR} {TR} {w - TR} {T})"
    return f"""* cp tran
{LIBS.format(c=c)}.temp 27
Vdd vdd 0 {v}
Vap vapwr 0 {VAP[v]}
Vc vctrl 0 {vc}
{"" if A.pex else "Edum dummy 0 vctrl 0 1" if A.buffer == "ideal" else bufnet()}
Vup up 0 {pul(0, v, wu)}
Vupb upb 0 {pul(v, 0, wu)}
Vdn dn 0 {pul(0, v, wd)}
Vdnb dnb 0 {pul(v, 0, wd)}
{pexnet() if A.pex else cpnet(PO, replica=None if A.replica == 'none' else A.replica)}.nodeset v(pb)={v-0.5}
.options method=gear reltol=1e-4 abstol=1e-13 chgtol=1e-17
.control
tran 2p {3*T + 2e-9} 0 5p
meas tran q integ i(Vc) from={2*T + 0.5e-9} to={3*T + 0.5e-9}
meas tran qa integ i(Vc) from={T + 0.5e-9} to={2*T + 0.5e-9}
meas tran vdmax max v({DUM}) from={2*T} to={3*T}
meas tran vdmin min v({DUM}) from={2*T} to={3*T}
echo "Q $&q $&qa $&vdmax $&vdmin"
.endc
.end
"""


decks, keys = [], []
if A.corners:
    for c in ("tt", "ss", "ff", "sf", "fs"):
        for v in (1.14, 1.2, 1.26):
            for vc in (0.34, 0.6, 0.93):
                keys.append((c, v, vc, 0.0)); decks.append((f"{c}_{v}_{vc}_0", deck(c, v, vc, 0.0)))
else:
    for vc in (0.34, 0.6, 0.93):
        for dt in (-1e-9, -0.5e-9, -0.2e-9, -0.05e-9, 0.0, 0.05e-9, 0.2e-9, 0.5e-9, 1e-9):
            keys.append(("tt", 1.2, vc, dt)); decks.append((f"tt_{vc}_{dt*1e12:.0f}", deck("tt", 1.2, vc, dt)))
logs = run(b, decks)
res = {}
for (c, v, vc, dt), (n, _) in zip(keys, decks):
    r = grab(logs[n], "Q")
    res[(c, v, vc, dt)] = r[0] if r else [np.nan] * 4
    if not r:
        print("FAILED", n)

import pll_model as pmod                                   # noqa: E402
NN = 4 * 433.92e6 / 25e6
lf = pmod.loop_filter(1e6, 60, 41.3e6, NN, None, 10e-12)


def spur_dbc(i_avg, lf):
    """As model/cp_spurs.py: a charge train of average i_avg at f_ref -> ripple -> narrowband FM, -12 dB to the carrier."""
    _, z = pmod.transfer(np.array([25e6]), lf, 41.3e6, NN)
    beta = 41.3e6 * 2 * i_avg * abs(z[0]) / 25e6
    return 20 * np.log10(beta / 2 + 1e-30) - 20 * np.log10(4), None
print(f"Charge pump transient: replica {A.replica}, buffer {A.buffer}{', EXTRACTED LAYOUT' if A.pex else ''}, t_rst {TRST*1e12:.0f} ps, ideal drive, 27 C"
      + (f", sizes {PO}" if PO else ""))
print("Q = net charge into Vctrl over one cycle (3rd cycle; 2nd in brackets); spur from cp_spurs.spur_dbc (10 pF loop)\n")
if A.corners:
    print(f"{'corner':>6} {'VDD':>5} {'Vctrl':>6} {'Q fC':>8} {'(2nd)':>8} {'spur dBc':>9} {'dummy min-max mV':>17}")
    for (c, v, vc, dt), (q, qa, dmx, dmn) in res.items():
        print(f"{c:>6} {v:5.2f} {vc:6.2f} {q*1e15:8.2f} {qa*1e15:8.2f} {spur_dbc(abs(q)*25e6, lf)[0]:9.1f} "
              f"{dmn*1e3:7.1f}-{dmx*1e3:6.1f}")
else:
    print(f"{'Vctrl':>6} {'dt ps':>7} {'Q fC':>9} {'Q - Q(0) fC':>12} {'per ps of dt':>13}")
    out = {}
    for vc in (0.34, 0.6, 0.93):
        q0 = res[("tt", 1.2, vc, 0.0)][0]
        dts = sorted(dt for (c, v, x, dt) in res if x == vc)
        for dt in dts:
            q = res[("tt", 1.2, vc, dt)][0]
            g = (q - q0) / (dt * 1e12) if dt else np.nan
            print(f"{vc:6.2f} {dt*1e12:7.0f} {q*1e15:9.2f} {(q-q0)*1e15:12.2f} {g*1e18 if dt else float('nan'):10.1f} aC")
        up = (res[("tt", 1.2, vc, 1e-9)][0] - q0) / 1e-9
        dn = (q0 - res[("tt", 1.2, vc, -1e-9)][0]) / 1e-9
        print(f"       effective I_up {up*1e6:.1f} uA, I_dn {dn*1e6:.1f} uA over +/-1 ns: gain mismatch "
              f"{200*(up-dn)/(up+dn):+.2f} %; static Q(0) {q0*1e15:+.2f} fC -> spur {spur_dbc(abs(q0)*25e6, lf)[0]:.1f} dBc\n")
        out[vc] = dict(dt=dts, q=[res[('tt', 1.2, vc, d)][0] for d in dts])
    json.dump(out, open(os.path.join(RESULTS, f"cp_tran{TAG}.json"), "w"))
