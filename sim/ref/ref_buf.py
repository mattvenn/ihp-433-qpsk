#!/usr/bin/env python3
"""Reference buffer, PFD branch (Matt, 2026-12-26): two tapered inverters, sg13g2_inv_1 then sg13g2_inv_4, on their
own supply and ground (the dedicated VDPWR trunk), driving 10 fF (the PFD's edge-to-pulse input plus wire). Compared
with one sg13g2_buf_1. Bench by Claude.

The input is an ideal ramp 0 -> 1.2 V (referenced to a clean ground) with 0-100 % rise times 0.1 / 0.5 / 1 / 2 ns.
Supply sensitivity: the buffer's VDD or ground is moved by +/-5 mV (a step held through the edge: the same as a bump
at the moment of the crossing) and the output's mid-swing crossing time is measured: ps per mV.

    MAXPAR=2 tools/osic-mac python3 sim/ref/ref_buf.py > sim/ref/results/ref_buf.txt
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run, grab  # noqa: E402

STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
TRS = [0.1, 0.5, 1.0, 2.0]                       # ns
CASES = [("0", 0, 0), ("v+", 5e-3, 0), ("v-", -5e-3, 0), ("g+", 0, 5e-3), ("g-", 0, -5e-3)]
TYPES = ["inv2", "buf1"]
T0 = 2e-9
b = build_dir("ref_buf")
decks = []
for c, v, t in (("ss", 1.16, 40), ("tt", 1.2, 27), ("ff", 1.23, 20)):
    net, meas = [], []
    for ty in TYPES:
        for tr in TRS:
            for cn, dv, dg in CASES:
                k = f"{ty}_{int(tr*1000)}_{cn.replace('+', 'p').replace('-', 'm')}"
                net.append(f"Vin_{k} in_{k} 0 pwl(0 0 {T0} 0 {T0 + tr * 1e-9} 1.2)")
                net.append(f"Vd_{k} vd_{k} 0 {v + dv}")
                net.append(f"Vs_{k} vs_{k} 0 {dg}")
                if ty == "inv2":
                    net.append(f"X1_{k} n_{k} in_{k} vd_{k} vs_{k} sg13g2_inv_1")
                    net.append(f"X2_{k} out_{k} n_{k} vd_{k} vs_{k} sg13g2_inv_4")
                else:
                    net.append(f"X1_{k} out_{k} in_{k} vd_{k} vs_{k} sg13g2_buf_1")
                net.append(f"C_{k} out_{k} vs_{k} 10f")
                mid = (v + dv + dg) / 2
                meas.append(f"meas tran t_{k} when v(out_{k})={mid:.5f} rise=1")
                meas.append(f"meas tran a_{k} when v(out_{k})={dg + 0.2 * (v + dv - dg):.5f} rise=1")
                meas.append(f"meas tran b_{k} when v(out_{k})={dg + 0.8 * (v + dv - dg):.5f} rise=1")
                meas.append(f'echo "M {TYPES.index(ty)} {tr} {CASES.index((cn, dv, dg))} $&t_{k} $&a_{k} $&b_{k}"')
    decks.append((f"{c}", f"""* reference buffer, PFD branch
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.temp {t}
{chr(10).join(net)}
.control
tran 1p 6n
{chr(10).join(meas)}
.endc
.end
"""))
logs = run(b, decks)
print(__doc__.split("\n\n")[0] + "\n")
print(f"{'corner':>6} {'buffer':>6} {'input edge':>10} {'delay':>8} {'out 20-80%':>10} {'VDD ps/mV':>10} {'GND ps/mV':>10}")
for c, log in logs.items():
    r = {(int(x[0]), x[1], int(x[2])): x[3:] for x in grab(log, "M")}
    for ti, ty in enumerate(TYPES):
        for tr in TRS:
            tin = T0 + 0.5 * tr * 1e-9
            d0 = r[(ti, tr, 0)]
            sv = (r[(ti, tr, 1)][0] - r[(ti, tr, 2)][0]) / 10e-3 * 1e-12 / 1e-12   # s per V -> below in ps/mV
            sg = (r[(ti, tr, 3)][0] - r[(ti, tr, 4)][0]) / 10e-3
            print(f"{c:>6} {ty:>6} {tr:7.1f} ns {(d0[0]-tin)*1e12:6.1f} ps {(d0[2]-d0[1])*1e12:7.1f} ps"
                  f" {sv*1e9:10.2f} {sg*1e9:10.2f}")
