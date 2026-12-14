#!/usr/bin/env python3
"""Bias reference B (Matt's sizing) + the output stage (diode MD, 11x copy MO, as biaslib.out_stage) + the ring,
simulated together: ring frequency at ss / tt / ff, 20 / 30 / 40 C, 1.2 V, for the summing copies 13 PTAT + 8 CTAT
to 13 + 11 fingers of 2/4 um. The ring is fed MO's current (current-controlled source, MO's drain held at 0.4 V).

    tools/osic-mac python3 sim/bias/ref_b_ring.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biaslib import build_dir, grab, nm, out_stage, pm, res, ring_deck, ring_freq, run


def ref(ap, ac):
    s = nm("MN1", "n1", "n1", "0", 2, 4)
    s += nm("MN2", "n2", "n1", "nr", 2, 4, m=4)
    s += res("R1", "nr", "0", "rppd", 0.5, 96)
    s += pm("MP1", "n1", "n2", "vdd", 2, 4, m=2)
    s += pm("MP2", "n2", "n2", "vdd", 2, 4, m=2)
    s += pm("MS1", "x", "0", "vdd", 0.15, 40)
    s += nm("MS2", "x", "n1", "0", 4, 0.13)
    s += nm("MS3", "n2", "x", "n1", 0.5, 0.13)
    s += nm("MA", "yc", "xc", "0", 20, 1)
    s += nm("MB", "zc", "yc", "xc", 20, 0.5)
    s += res("RC", "xc", "0", "rppd", 0.5, 175)
    s += pm("MPB", "zc", "zc", "vdd", 2, 4, m=2)
    s += pm("MPA", "yc", "zc", "vdd", 2, 4, m=2)
    s += pm("MS4", "sc", "0", "vdd", 0.15, 40)
    s += nm("MS5", "sc", "yc", "0", 4, 0.13)
    s += nm("MS6", "zc", "sc", "0", 0.5, 0.13)
    s += pm("MCP", "vb", "n2", "vdd", 2, 4, m=ap)
    s += pm("MCC", "vb", "zc", "vdd", 2, 4, m=ac)
    return s + out_stage()


VARS, CORNERS, TEMPS = ((13, 8), (13, 9), (13, 10), (13, 11)), ("ss", "tt", "ff"), (20, 30, 40)
b = build_dir("ref_b_ring")
decks = [(f"r{ap}_{ac}_{c}_{t}", ring_deck(ref(ap, ac), c, t, title=f"r{ap}_{ac}_{c}_{t}"))
         for ap, ac in VARS for c in CORNERS for t in TEMPS]
logs = run(b, decks)
print("Bias B + output stage (x11) + ring, 1.2 V, resistors typical")
print(f"{'fingers':>8} {'corner':>6} {'I_ring 30C uA':>14} {'f20 MHz':>9} {'f30 MHz':>9} {'f40 MHz':>9} "
      f"{'MHz/C':>7} {'20-40 C MHz':>12} {'I ppm/C':>8}")
for ap, ac in VARS:
    for c in CORNERS:
        f = {}
        for t in TEMPS:
            n = f"r{ap}_{ac}_{c}_{t}"
            f[t] = ring_freq(b, n)[0]
            ii = abs(grab(logs[n], "OPI")[0][0])
            if t == 30:
                i30 = ii
            if t == 20:
                i20 = ii
            if t == 40:
                i40 = ii
        d = f[40] - f[20]
        print(f"{ap:>4}+{ac:<3} {c:>6} {i30*1e6:14.1f} {f[20]/1e6:9.1f} {f[30]/1e6:9.1f} {f[40]/1e6:9.1f} "
              f"{d/20/1e6:+7.3f} {d/1e6:+12.2f} {(i40-i20)/i30/20*1e6:+8.0f}")
