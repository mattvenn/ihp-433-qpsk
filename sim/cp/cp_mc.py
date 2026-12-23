#!/usr/bin/env python3
"""Charge pump Monte Carlo (mismatch): UP against DN current with the real replica amplifier and the real dummy
buffer, and the buffer's offset, per chip. Circuit and sizes as cplib (Matt's); bench by Claude.

One chip per ngspice process with its own seed (.options seed), every finger its own instance (MC_EXPAND=1: the PDK
draws W / L mismatch once per instance, not divided by m). Per chip, DC sweeps of Vctrl: UP on (I_up), DN on (I_dn),
both idle (the buffer's error v(dummy) - Vctrl). Reported at Vctrl 0.34 / 0.6 / 0.93 V: mean, sigma, mean +- 4 sigma.
The duplicate-row check catches seeds that do not change the draw; --nomm (mismatch libraries off) must give zero
spread.

    MC_EXPAND=1 tools/osic-mac python3 sim/cp/cp_mc.py [--corner tt] [--vdd 1.2] [--temp 27] [--n 200] \
        > sim/cp/results/cp_mc_tt.txt
"""
import argparse
import json
import os
import sys

import numpy as np

os.environ["MC_EXPAND"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cplib import build_dir, run, cpnet, bufnet, RESULTS   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--corner", default="tt")
ap.add_argument("--vdd", type=float, default=1.2)
ap.add_argument("--temp", type=float, default=27)
ap.add_argument("--n", type=int, default=200)
ap.add_argument("--seed0", type=int, default=1)
ap.add_argument("--nomm", action="store_true", help="mismatch off: every chip must come out identical")
ap.add_argument("--tag", default="", help="appended to the run name (own build dir and json)")
ap.add_argument("--analyse-only", action="store_true")
A = ap.parse_args()
v, c = A.vdd, A.corner
lib = c if A.nomm else f"{c}_mismatch"
TAG = f"{c}_{v:.2f}_{A.temp:g}" + ("_nomm" if A.nomm else "") + A.tag
b = build_dir("cp_mc_" + TAG)
VCS = (0.34, 0.6, 0.93)


def deck(k):
    return f"""* charge pump mc chip {k}
.options seed={A.seed0 + k}
.lib cornerMOSlv.lib mos_{lib}
.lib cornerMOShv.lib mos_{lib}
.temp {A.temp:g}
Vdd vdd 0 {v}
Vap vapwr 0 {3.3 * v / 1.2:.4f}
Vc vctrl 0 0.6
{bufnet()}Vup up 0 0
Vupb upb 0 {v}
Vdn dn 0 0
Vdnb dnb 0 {v}
{cpnet(replica="real")}.nodeset v(pb)={v - 0.5}
.control
dc Vc 0.3 0.97 0.01
let err = v(dummy) - v(vctrl)
wrdata c{k}_idle.dat err
alter Vup dc={v}
alter Vupb dc=0
dc Vc 0.3 0.97 0.01
wrdata c{k}_up.dat i(Vc)
alter Vup dc=0
alter Vupb dc={v}
alter Vdn dc={v}
alter Vdnb dc=0
dc Vc 0.3 0.97 0.01
wrdata c{k}_dn.dat i(Vc)
.endc
.end
"""


decks = [(f"c{k}", deck(k)) for k in range(A.n)]
if not A.analyse_only:
    run(b, decks)
rows = []
for k in range(A.n):
    try:
        u = np.loadtxt(os.path.join(b, f"c{k}_up.dat"))
        d = np.loadtxt(os.path.join(b, f"c{k}_dn.dat"))
        e = np.loadtxt(os.path.join(b, f"c{k}_idle.dat"))
    except Exception as ex:   # noqa: BLE001
        print("FAILED chip", k, ex)
        continue
    r = []
    for x in VCS:
        iu, idn = np.interp(x, u[:, 0], u[:, 1]), -np.interp(x, d[:, 0], d[:, 1])
        r += [iu, idn, 200 * (iu - idn) / (iu + idn), np.interp(x, e[:, 0], e[:, 1])]
    rows.append(r)
R = np.array(rows)
print(f"Charge pump Monte Carlo, {len(R)} chips, {c}{' (mismatch OFF)' if A.nomm else ''}, VDD {v} V, {A.temp:g} C; "
      "real replica and buffer; every finger its own instance")
print(f"{'Vctrl':>6} {'I_up uA':>16} {'I_dn uA':>16} {'(up-dn)/mean %':>26} {'buffer error mV':>26}")
print(f"{'':>6} {'mean':>8} {'sigma':>7} {'mean':>8} {'sigma':>7} {'mean':>8} {'sigma':>7} {'+-4sig':>9} "
      f"{'mean':>8} {'sigma':>7} {'+-4sig':>9}")
for j, x in enumerate(VCS):
    iu, idn, mm, er = R[:, 4 * j], R[:, 4 * j + 1], R[:, 4 * j + 2], R[:, 4 * j + 3] * 1e3
    w4 = lambda a: max(abs(a.mean() - 4 * a.std()), abs(a.mean() + 4 * a.std()))
    print(f"{x:6.2f} {iu.mean()*1e6:8.1f} {iu.std()*1e6:7.2f} {idn.mean()*1e6:8.1f} {idn.std()*1e6:7.2f} "
          f"{mm.mean():8.3f} {mm.std():7.3f} {w4(mm):9.3f} {er.mean():8.2f} {er.std():7.2f} {w4(er):9.2f}")
dup = len({tuple(np.round(r, 12)) for r in R.tolist()}) < len(R)
print(f"duplicate chips: {'YES' if dup else 'none'}  (with --nomm every chip must be identical)")
json.dump(dict(corner=c, vdd=v, temp=A.temp, nomm=A.nomm, vctrl=VCS, rows=R.tolist()),
          open(os.path.join(RESULTS, f"cp_mc_{TAG}.json"), "w"))
