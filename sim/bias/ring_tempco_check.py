#!/usr/bin/env python3
"""Check of the ring's own temperature drift at a fixed (ideal) 220 uA feed: does the 40 ns run (ring_map.py) settle?
Runs 200 ns and measures the last 10 cycles, and the 10 cycles ending at 40 ns, at ss / tt / ff, 20 / 30 / 40 C, 1.2 V.
(SPICE has no warm-up: .temp sets every device's temperature for the whole run; only the circuit's start-up settles.)

    tools/osic-mac python3 sim/bias/ring_tempco_check.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import biaslib
from biaslib import build_dir, ideal_ring_deck, run

biaslib.TS = 200e-9
b = build_dir("ring_tempco_check")
decks = [(f"r_{c}_{t}", ideal_ring_deck(220e-6, c, t, f"r_{c}_{t}")) for c in ("ss", "tt", "ff") for t in (20, 30, 40)]
run(b, decks)


def freq(name, tend):
    a = np.loadtxt(os.path.join(b, name + ".dat"))
    t, n1 = a[:, 0], a[:, 1]
    late = (t > 10e-9)
    mid = (n1[late].min() + n1[late].max()) / 2
    k = np.where((n1[:-1] < mid) & (n1[1:] >= mid))[0]
    tc = t[k] + (mid - n1[k]) / (n1[k + 1] - n1[k]) * (t[k + 1] - t[k])
    tc = tc[tc <= tend]
    return 10 / (tc[-1] - tc[-11])


print("Ring alone, ideal 220 uA, 1.2 V: frequency (MHz) from the 10 cycles ending at 40 ns and at 200 ns")
print(f"{'corner':>6} {'T C':>4} {'f @40ns':>9} {'f @200ns':>9}")
res = {}
for c in ("ss", "tt", "ff"):
    for t in (20, 30, 40):
        f40, f200 = freq(f"r_{c}_{t}", 40e-9), freq(f"r_{c}_{t}", 200e-9)
        res[(c, t)] = f200
        print(f"{c:>6} {t:4d} {f40/1e6:9.1f} {f200/1e6:9.1f}")
for c in ("ss", "tt", "ff"):
    d = (res[(c, 40)] - res[(c, 20)]) / 20
    print(f"{c}: {d/1e6:+.3f} MHz/C ({d/res[(c, 30)]*1e6:+.0f} ppm/C) at a fixed 220 uA")
