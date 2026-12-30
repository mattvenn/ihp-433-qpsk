#!/usr/bin/env python3
"""Bias reference B, Matt's sizing (13 PTAT + 8 CTAT fingers, sim/bias/ref_b_sum.py) at ss / tt / ff (MOS), resistors
typical. 1) tempco: op at 20 / 30 / 40 C, VDD 1.14 / 1.26 V, output into a 0.5 V sink. 2) start-up: VDD ramped
0 -> 1.2 V in 10 us (fast) and 1 ms (slow, the harder case: nodes follow the rail), from all nodes at 0 V, at 20 and
40 C; the end current must match the op point.

    tools/osic-mac python3 sim/bias/ref_b_corners.py
    tools/osic-mac python3 sim/bias/ref_b_corners.py --block sch    # the xschem sheet bias_ref_b (13 + 12, two outputs)
    tools/osic-mac python3 sim/bias/ref_b_corners.py --block pex    # its layout extraction, layout/pex/bias_b.spice
--block sch / pex (added 2026-12-29 for the layout, Claude): the whole block with both outputs (vb, vbb) into 0.5 V; the
current reported is vb's (13 PTAT + 12 CTAT fingers); compare with the default run at --ctat 12.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biaslib import build_dir, grab, header, nm, pm, res, run

ap = argparse.ArgumentParser()
ap.add_argument("--corners", default="ss,tt,ff")
ap.add_argument("--ctat", type=int, default=8, help="CTAT fingers (12 is the null chosen with the DAC, 2026-12-15)")
ap.add_argument("--slow", type=float, default=1e-3, help="slow ramp time, s (10e-3 for the sign-off set)")
ap.add_argument("--vdds", default="1.2", help="end supply of the ramps, V")
ap.add_argument("--tag", default="")
ap.add_argument("--block", default="bench", choices=["bench", "sch", "pex"])
A = ap.parse_args()
AP, AC, VOUT = 13, A.ctat, 0.5
CORNERS, TEMPS = tuple(A.corners.split(",")), (20, 30, 40)
VE = [float(x) for x in A.vdds.split(",")]
b = build_dir("ref_b_corners" + (A.tag or ("_" + A.block if A.block != "bench" else "")))
body = nm("MN1", "n1", "n1", "0", 2, 4)
body += nm("MN2", "n2", "n1", "nr", 2, 4, m=4)
body += res("R1", "nr", "0", "rppd", 0.5, 96)
body += pm("MP1", "n1", "n2", "vdd", 2, 4, m=2)
body += pm("MP2", "n2", "n2", "vdd", 2, 4, m=2)
body += pm("MS1", "x", "0", "vdd", 0.15, 40)
body += nm("MS2", "x", "n1", "0", 4, 0.13)
body += nm("MS3", "n2", "x", "n1", 0.5, 0.13)
body += nm("MA", "yc", "xc", "0", 20, 1)
body += nm("MB", "zc", "yc", "xc", 20, 0.5)
body += res("RC", "xc", "0", "rppd", 0.5, 175)
body += pm("MPB", "zc", "zc", "vdd", 2, 4, m=2)
body += pm("MPA", "yc", "zc", "vdd", 2, 4, m=2)
body += pm("MS4", "sc", "0", "vdd", 0.15, 40)
body += nm("MS5", "sc", "yc", "0", 4, 0.13)
body += nm("MS6", "zc", "sc", "0", 0.5, 0.13)
body += pm("MCP", "o", "n2", "vdd", 2, 4, m=AP)
body += pm("MCC", "o", "zc", "vdd", 2, 4, m=AC)
body += f"Vo o 0 {VOUT}\n"
XN, SCN = "x", "sc"
if A.block != "bench":
    import re
    REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if A.block == "sch":
        src = open(os.path.join(REPO, "build/xschem/bias_ref_b.spice")).read()
        src = re.sub(r"^\*\*\.subckt", ".subckt", src, flags=re.M)
        src = re.sub(r"^\*\*\.ends", ".ends", src, flags=re.M)
        src = re.sub(r"^\.end\s*$", "", src, flags=re.M)
        cell = "bias_ref_b"
    else:
        src = open(os.path.join(REPO, "layout/pex/bias_b.spice")).read()
        cell = "bias_b"
    A.tag = A.tag or "_" + A.block
    AC = 12
    extra = " bicp bhv"     # the charge-pump outputs (2026-12-30; in the extraction too since its relayout), left open
    body = src + f"\nXb vdd 0 o o2{extra} {cell}\nVo o 0 {VOUT}\nVo2 o2 0 {VOUT}\n"
    XN, SCN = "xb.x", "xb.sc"

decks = []
for c in CORNERS:
    ctl = ""
    for v in (1.14, 1.26):
        for t in TEMPS:
            ctl += f'alter Vdd dc={v}\nset temp={t}\nop\necho "DC {v} {t} $&i(Vo) $&v({XN}) $&v({SCN})"\n'
    decks.append((f"dc_{c}", f"* dc {c}\n{header(c)}Vdd vdd 0 1.2\n{body}.control\n{ctl}.endc\n.end\n"))
    for t in (20, 40):
      for ve in VE:
        for tag, tr, ts, st in (("fast", 10e-6, 60e-6, 20e-9), ("slow", A.slow, 1.2 * A.slow, 200e-9 * A.slow / 1e-3)):
            decks.append((f"su_{c}_{t}_{ve:.2f}_{tag}", f"""* start-up {c} {t} {tag}
{header(c)}.temp {t}
Vdd vdd 0 PWL(0 0 {tr} {ve})
{body}.control
tran {st} {ts} uic
meas tran iend FIND i(Vo) AT={ts}
meas tran xend FIND v({XN}) AT={ts}
meas tran scend FIND v({SCN}) AT={ts}
echo "SU $&iend $&xend $&scend"
.endc
.end
"""))
    decks.append((f"op_{c}", f"* op {c}\n{header(c)}Vdd vdd 0 1.2\n{body}.control\n"
                  + "".join(f'alter Vdd dc={ve}\nset temp={t}\nop\necho "OP {t} {ve} $&i(Vo)"\n' for t in (20, 40) for ve in VE)
                  + ".endc\n.end\n"))
logs = run(b, decks)
out = [f"Bias B, {AP} PTAT + {AC} CTAT fingers into {VOUT} V; resistors typical; netlist: {A.block}"]
out.append(f"{'corner':>6} {'VDD':>5} {'I20 uA':>7} {'I30 uA':>7} {'I40 uA':>7} {'tempco ppm/C':>13}")
for c in CORNERS:
    r = grab(logs[f"dc_{c}"], "DC")
    if not r:
        print(logs[f"dc_{c}"][-1500:])
    for v in (1.14, 1.26):
        i = {t: abs(q[2]) for q in r if q[0] == v for t in [q[1]]}
        tc = (i[40] - i[20]) / i[30] / 20 * 1e6
        out.append(f"{c:>6} {v:5.2f} {i[20]*1e6:7.2f} {i[30]*1e6:7.2f} {i[40]*1e6:7.2f} {tc:13.0f}")
out.append("\nstart-up from 0 V (end current vs op at 1.2 V; x / sc = start-up nodes, should be near 0):")
out.append(f"slow ramp {A.slow*1e3:g} ms, fast 10 us; end supply {VE} V")
out.append(f"{'corner':>6} {'T':>3} {'VDD':>5} {'ramp':>5} {'I end uA':>9} {'I op uA':>8} {'x V':>6} {'sc V':>6} {'ok':>4}")
for c in CORNERS:
    op = {(int(q[0]), round(q[1], 3)): abs(q[2]) for q in grab(logs[f"op_{c}"], "OP")}
    for t in (20, 40):
      for ve in VE:
        for tag in ("fast", "slow"):
            g = grab(logs[f"su_{c}_{t}_{ve:.2f}_{tag}"], "SU")
            if not g:
                out.append(f"{c:>6} {t:3d} {ve:5.2f} {tag:>5}  FAILED: " + logs[f'su_{c}_{t}_{ve:.2f}_{tag}'][-300:].replace("\n", " "))
                continue
            ie, xe, se = abs(g[0][0]), g[0][1], g[0][2]
            o = op[(t, round(ve, 3))]
            ok = abs(ie - o) / o < 0.01
            out.append(f"{c:>6} {t:3d} {ve:5.2f} {tag:>5} {ie*1e6:9.2f} {o*1e6:8.2f} {xe:6.3f} {se:6.3f} {'yes' if ok else 'NO':>4}")
print("\n".join(out))
