#!/usr/bin/env python3
"""PTAT branch of bias reference B, Matt's sizing (2026-12-13): constant-gm loop at about 2 uA.
MN1 1 x 2/4 um (diode), MN2 4 x 2/4 um (K = 4), R1 rppd 0.5 x L um (about 50 kOhm), MP1 / MP2 2 x 2/4 um each
(mirror, gm/ID about 8). Start-up MS1-MS3 from the earlier study (sim/bias/biaslib.py ref_B).
Branch current measured through R1, tt, 20 / 30 / 40 C, VDD 1.14 / 1.26 V.

    tools/osic-mac python3 sim/bias/ptat_branch.py [R1 length um]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biaslib import build_dir, grab, nm, pm, res, run

L1 = float(sys.argv[1]) if len(sys.argv) > 1 else 96.0
b = build_dir("ptat_branch")
body = nm("MN1", "n1", "n1", "0", 2, 4)
body += nm("MN2", "n2", "n1", "nr", 2, 4, m=4)
body += res("R1", "nrr", "0", "rppd", 0.5, L1)
body += "Vr nr nrr 0\n"
body += pm("MP1", "n1", "n2", "vdd", 2, 4, m=2)
body += pm("MP2", "n2", "n2", "vdd", 2, 4, m=2)
body += pm("MS1", "x", "0", "vdd", 0.15, 40)
body += nm("MS2", "x", "n1", "0", 4, 0.13)
body += nm("MS3", "n2", "x", "n1", 0.5, 0.13)
decks = []
for v in (1.14, 1.26):
    ctl = "".join(f'set temp={t}\nop\necho "PT {v} {t} $&v(n1) $&v(n2) $&v(nr) $&v(x) $&i(Vr)"\n'
                  for t in (20, 30, 40))
    decks.append((f"ptat_{int(v*100)}", f"""* ptat branch {v} V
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
    r = grab(logs[name], "PT")
    if not r:
        print(logs[name][-2000:])
    rows += r
print(f"PTAT branch: MN1 1x2/4, MN2 4x2/4, R1 rppd 0.5 x {L1:g} um, MP1/MP2 2x2/4; tt")
print(f"{'VDD':>5} {'T C':>4} {'I uA':>7} {'n1 V':>6} {'n2 V':>6} {'nr V':>6} {'x V':>6} {'R1 kOhm':>8}")
for v, t, n1, n2, nr, x, i in rows:
    print(f"{v:5.2f} {t:4.0f} {i*1e6:7.3f} {n1:6.3f} {n2:6.3f} {nr:6.3f} {x:6.3f} {nr/i/1e3:8.1f}")
for v in (1.14, 1.26):
    r = [q for q in rows if q[0] == v]
    i20, i30, i40 = r[0][6], r[1][6], r[2][6]
    print(f"VDD {v}: current tempco {(i40-i20)/i30/20*1e6:+.0f} ppm/C ({(i40-i20)/i30/20*100:+.2f} %/C)")
a = [q for q in rows if q[1] == 30]
print(f"supply sensitivity at 30 C: {(a[1][6]-a[0][6])/a[0][6]*100:+.2f} % for 1.14 -> 1.26 V")
