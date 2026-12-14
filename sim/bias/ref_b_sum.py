#!/usr/bin/env python3
"""Bias reference B, Matt's sizing (2026-12-13/14): PTAT branch (sim/bias/ptat_branch.py) + CTAT branch with its mirror
re-sized like the PTAT one (MPB / MPA 2 x 2/4 um), and the summing copies chosen in whole 2/4 um PMOS fingers.
One unit finger copies each branch into its own 0.5 V sink (the DAC input's diode voltage, about); the copies don't load
the branches, so a PTAT + b CTAT fingers is the sum of a and b unit currents. tt, 20 / 30 / 40 C, VDD 1.14 / 1.26 V.

    tools/osic-mac python3 sim/bias/ref_b_sum.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biaslib import build_dir, grab, nm, pm, res, run

VOUT = 0.5
b = build_dir("ref_b_sum")
body = nm("MN1", "n1", "n1", "0", 2, 4)                       # PTAT
body += nm("MN2", "n2", "n1", "nr", 2, 4, m=4)
body += res("R1", "nr", "0", "rppd", 0.5, 96)
body += pm("MP1", "n1", "n2", "vdd", 2, 4, m=2)
body += pm("MP2", "n2", "n2", "vdd", 2, 4, m=2)
body += pm("MS1", "x", "0", "vdd", 0.15, 40)
body += nm("MS2", "x", "n1", "0", 4, 0.13)
body += nm("MS3", "n2", "x", "n1", 0.5, 0.13)
body += nm("MA", "yc", "xc", "0", 20, 1)                      # CTAT
body += nm("MB", "zc", "yc", "xc", 20, 0.5)
body += res("RC", "xc", "0", "rppd", 0.5, 175)
body += pm("MPB", "zc", "zc", "vdd", 2, 4, m=2)
body += pm("MPA", "yc", "zc", "vdd", 2, 4, m=2)
body += pm("MS4", "sc", "0", "vdd", 0.15, 40)
body += nm("MS5", "sc", "yc", "0", 4, 0.13)
body += nm("MS6", "zc", "sc", "0", 0.5, 0.13)
body += pm("MCP", "op", "n2", "vdd", 2, 4) + f"Vop op 0 {VOUT}\n"   # one PTAT unit finger
body += pm("MCC", "oc", "zc", "vdd", 2, 4) + f"Voc oc 0 {VOUT}\n"   # one CTAT unit finger
decks = []
for v in (1.14, 1.26):
    ctl = "".join(f'set temp={t}\nop\necho "S {v} {t} $&i(Vop) $&i(Voc) $&v(n2) $&v(zc) $&v(x) $&v(sc)"\n'
                  for t in (20, 30, 40))
    decks.append((f"sum_{int(v*100)}", f"""* ref B sum {v} V
.lib cornerMOSlv.lib mos_tt
.lib cornerRES.lib res_typ
Vdd vdd 0 {v}
{body}.control
{ctl}.endc
.end
"""))
logs = run(b, decks)
rows = []
for name, _ in decks:
    r = grab(logs[name], "S")
    if not r:
        print(logs[name][-2000:])
    rows += r
U = {(v, t): (ip, ic) for v, t, ip, ic, *_ in rows}
print(f"unit 2/4 um PMOS finger into {VOUT} V, tt (uA):")
print(f"{'VDD':>5} {'T C':>4} {'PTAT':>7} {'CTAT':>7} {'n2':>6} {'zc':>6} {'x':>6} {'sc':>6}")
for v, t, ip, ic, n2, zc, x, sc in rows:
    print(f"{v:5.2f} {t:4.0f} {ip*1e6:7.3f} {ic*1e6:7.3f} {n2:6.3f} {zc:6.3f} {x:6.3f} {sc:6.3f}")


def out(a, c, v, t):
    p, q = U[(v, t)]
    return a * p + c * q


print("\nfinger counts a (PTAT) + c (CTAT) near 20 uA at 1.2 V-ish (VDD 1.14 / 1.26):")
print(f"{'a':>3} {'c':>3} {'I30 uA':>8} {'tempco ppm/C @1.14':>19} {'@1.26':>7} {'supply %':>9}")
best = []
for a in range(4, 30):
    for c in range(2, 40):
        i30 = out(a, c, 1.14, 30)
        if not 17e-6 < i30 < 23e-6:
            continue
        tc = [(out(a, c, v, 40) - out(a, c, v, 20)) / out(a, c, v, 30) / 20 * 1e6 for v in (1.14, 1.26)]
        sup = (out(a, c, 1.26, 30) - i30) / i30 * 100
        best.append((abs(tc[0]) + abs(tc[1]), a, c, i30, tc, sup))
for _, a, c, i30, tc, sup in sorted(best)[:8]:
    print(f"{a:3d} {c:3d} {i30*1e6:8.2f} {tc[0]:19.0f} {tc[1]:7.0f} {sup:9.2f}")
