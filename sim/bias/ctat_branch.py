#!/usr/bin/env python3
"""CTAT branch of bias reference B, Matt's sizing (2026-12-12): MA 20/1 um at about 2 uA, R2 rppd 0.5 x L um.
Mirror MPB / MPA and follower MB from the agent's sizes for now (16/4 um PMOS, MB 20/0.5 um), start-up included.
Branch current I = V(xc) / R2 measured through R2 at tt, 20 / 30 / 40 C, 1.2 V.

    tools/osic-mac python3 sim/bias/ctat_branch.py [R2 length um]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biaslib import build_dir, grab, nm, pm, res, run

L2 = float(sys.argv[1]) if len(sys.argv) > 1 else 175.0
b = build_dir("ctat_branch")
body = nm("MA", "yc", "xc", "0", 20, 1)
body += nm("MB", "zc", "yc", "xc", 20, 0.5)
body += res("RC", "xc", "0", "rppd", 0.5, L2)
body += pm("MPB", "zc", "zc", "vdd", 16, 4)
body += pm("MPA", "yc", "zc", "vdd", 16, 4)
body += pm("MS4", "sc", "0", "vdd", 0.15, 40)
body += nm("MS5", "sc", "yc", "0", 4, 0.13)
body += nm("MS6", "zc", "sc", "0", 0.5, 0.13)
ctl = "".join(f'set temp={t}\nop\necho "CT {t} $&v(xc) $&v(yc) $&v(zc) $&i(Vr)"\n' for t in (20, 30, 40))
deck = f"""* ctat branch
.lib cornerMOSlv.lib mos_tt
.lib cornerRES.lib res_typ
Vdd vdd 0 1.2
{body.replace('XRC xc 0', 'XRC xcr 0')}Vr xc xcr 0
.control
{ctl}.endc
.end
"""
log = run(b, [("ctat", deck)])["ctat"]
rows = grab(log, "CT")
if not rows:
    print(log[-2000:])
print(f"CTAT branch: MA 20/1 um, R2 rppd 0.5 x {L2:g} um; tt, 1.2 V")
print(f"{'T C':>4} {'VGS(MA)=xc V':>13} {'I uA':>7} {'R2 kOhm':>8} {'yc V':>6} {'zc V':>6}")
for t, xc, yc, zc, i in rows:
    print(f"{t:4.0f} {xc:13.4f} {i*1e6:7.3f} {xc/i/1e3:8.1f} {yc:6.3f} {zc:6.3f}")
i20, i30, i40 = rows[0][4], rows[1][4], rows[2][4]
v20, v40 = rows[0][1], rows[2][1]
print(f"VGS slope {(v40-v20)/20*1e3:+.2f} mV/C; current tempco {(i40-i20)/i30/20*1e6:+.0f} ppm/C")
