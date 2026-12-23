#!/usr/bin/env python3
"""Bias reference B + coarse DAC + ring (the circuit of bias_dac_ring.py, 13 PTAT + 12 CTAT fingers: the null chosen
2026-12-15) over the corner set: MOS corner x VDD x temperature (biaslib.pvt) x resistor corner (res_typ / res_bcs /
res_wcs), at codes 0 / 16 / 32 / 48 / 63. Bench by Claude; circuit and sizes Matt's.

Per condition: the ring frequency at each code; the code that gives 1.74 GHz (interpolated) and how many codes are
left at each end (the calibration range); vg at that code (the DAC's headroom: it needs about 0.14 V); and the drift
from 20 to 40 C at that code (MHz), per MOS corner, supply and resistor corner.

    tools/osic-mac python3 sim/dac/bias_dac_ring_pvt.py [--corners full] [--res typ,bcs,wcs] > sim/dac/results/bias_dac_ring_pvt.txt
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
import biaslib   # noqa: E402
from biaslib import build_dir, header, ring_freq, run, pvt, pvt_name   # noqa: E402
from bias_dac_ring import circuit, RING   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--corners", default="full")
ap.add_argument("--res", default="typ,bcs,wcs")
ap.add_argument("--codes", default="0,16,32,48,63")
ap.add_argument("--ctat", type=int, default=12)
ap.add_argument("--tag", default="")
ap.add_argument("--analyse-only", action="store_true")
A = ap.parse_args()
CODES = [int(x) for x in A.codes.split(",")]
COND = pvt(A.corners, 1.2, 27)
RES = A.res.split(",")
F_TGT = 1.74e9
b = build_dir("bias_dac_ring_pvt" + A.tag)


def deck(c, v, t, rc, code, name):
    return f"""* bias + dac + ring {c} {v} V {t} C res_{rc} code {code}
{header(c, 'res_' + rc)}.temp {t}
Vdd vdd 0 {v}
{circuit(A.ctat, code)}{RING}.nodeset v(vg)=0.2
.ic v(n1r)=0 v(n2r)={v} v(n3r)=0 v(n4r)={v} v(n5r)=0
.control
op
save v(n1r) v(vg)
tran 2p {biaslib.TS}
wrdata {name}.dat v(n1r) v(vg)
.endc
.end
"""


jobs, decks = [], []
for c, v, t in COND:
    for rc in RES:
        for code in CODES:
            n = f"{pvt_name(c, v, t)}_{rc}_{code}"
            jobs.append((c, v, t, rc, code, n))
            decks.append((n, deck(c, v, t, rc, code, n)))
if not A.analyse_only:
    run(b, decks)
F, VG = {}, {}
for c, v, t, rc, code, n in jobs:
    try:
        F[(c, v, t, rc, code)], VG[(c, v, t, rc, code)] = ring_freq(b, n)
    except Exception as e:   # noqa: BLE001
        print("FAILED", n, e)

print(f"Bias B (13 PTAT + {A.ctat} CTAT fingers) + coarse DAC + ring, transistor level; codes {CODES}")
print("code@1.74: interpolated code for 1.74 GHz; low / high: codes left below / above it; vg@1.74: the DAC's headroom "
      "(needs about 0.14 V)\n")
print(f"{'corner_V_T':>14} {'res':>4} " + " ".join(f"{'f'+str(k):>7}" for k in CODES)
      + f" {'code@1.74':>9} {'low':>5} {'high':>5} {'vg@1.74':>8}   (MHz, V)")
AT = {}
for c, v, t in COND:
    for rc in RES:
        fs = [F.get((c, v, t, rc, k)) for k in CODES]
        if None in fs:
            continue
        fs, vgs = np.array(fs), np.array([VG[(c, v, t, rc, k)] for k in CODES])
        if fs[0] <= F_TGT <= fs[-1]:
            code = float(np.interp(F_TGT, fs, CODES))
            vg = float(np.interp(code, CODES, vgs))
            cs = f"{code:9.1f} {code:5.1f} {63 - code:5.1f} {vg:8.3f}"
            AT[(c, v, t, rc)] = (code, vg)
        else:
            cs = f"{'OUT OF RANGE':>21}       {vgs.min():8.3f}"
        print(f"{pvt_name(c, v, t):>14} {rc:>4} " + " ".join(f"{x/1e6:7.0f}" for x in fs) + " " + cs)

print("\nDrift from 20 to 40 C at the 1.74 GHz code (frequency at fixed code, interpolated), MHz")
print(f"{'corner':>6} {'VDD':>5} {'res':>4} {'f20':>8} {'f40':>8} {'drift':>7}")
for c in dict.fromkeys(x[0] for x in COND):
    for v in dict.fromkeys(x[1] for x in COND if x[0] == c):
        for rc in RES:
            if (c, v, 20, rc) not in AT or (c, v, 40, rc) not in AT:
                continue
            code = AT[(c, v, 20, rc)][0]
            f20 = np.interp(code, CODES, [F[(c, v, 20, rc, k)] for k in CODES])
            f40 = np.interp(code, CODES, [F[(c, v, 40, rc, k)] for k in CODES])
            print(f"{c:>6} {v:5.2f} {rc:>4} {f20/1e6:8.1f} {f40/1e6:8.1f} {(f40-f20)/1e6:+7.1f}")

if AT:
    lo = min(AT.items(), key=lambda kv: kv[1][0])
    hi = max(AT.items(), key=lambda kv: kv[1][0])
    hv = min(AT.items(), key=lambda kv: kv[1][1])
    print("\nBounding conditions")
    print(f"  lowest code for 1.74 GHz : {lo[1][0]:5.1f} at {lo[0]}")
    print(f"  highest code for 1.74 GHz: {hi[1][0]:5.1f} at {hi[0]}")
    print(f"  least vg (headroom)      : {hv[1][1]:.3f} V at {hv[0]}")
