#!/usr/bin/env python3
"""tt map of the ideal-current-fed ring, f(I, T), used by the null searches in cgm_rmix.py and ptat_ctat.py.
Ring as sim/vco/ring_sensitivity.py; I = 200 / 220 / 240 uA, T = 20 / 30 / 40 C, 1.2 V.

    tools/osic-mac python3 sim/bias/ring_map.py > sim/bias/results/ring_map.txt
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biaslib import RESULTS, Timer, build_dir, ideal_ring_deck, ring_freq, run

IS = [200e-6, 220e-6, 240e-6]
TS = [20, 30, 40]
tm = Timer()
b = build_dir("ring_map")
decks = [(f"r_{int(i*1e6)}_{t}", ideal_ring_deck(i, "tt", t, f"r_{int(i*1e6)}_{t}")) for i in IS for t in TS]
run(b, decks)
rows = []
print("Ring at tt, 1.2 V, ideal feed current (map for the null searches)\n")
print(f"{'I uA':>6} {'T C':>4} {'f MHz':>9} {'vg V':>7}")
for i in IS:
    for t in TS:
        f, vg = ring_freq(b, f"r_{int(i*1e6)}_{t}")
        rows.append([i, t, f])
        print(f"{i*1e6:6.0f} {t:4d} {f/1e6:9.1f} {vg:7.3f}")
json.dump(rows, open(os.path.join(RESULTS, "ring_map.json"), "w"))
print(f"\nrun time {tm} (9 transients, 2 at a time, 1 thread each)")
