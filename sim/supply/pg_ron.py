#!/usr/bin/env python3
"""On-resistance of Tiny Tapeout's VDPWR power gate on IHP SG13CMOS5L: the switch PMOS of tt_pg_1v5_hp_2 (W 4462.5 /
L 0.13 um, 595 fingers) and tt_pg_1v5_ll_2 (3922.5 / 0.2 um, 523 fingers), sizes from the schematics on the
tt-multiplexer branch dev-ihp-sg13cmos5l (pg/ihp-sg13cmos5l/*/xschem). Device only: the gate's own metal is not
included. Gate at 0 V, source at VDD, 3 mA drawn from the drain (the PLL's order of current). Written by Claude (2026-12-30).
    tools/osic-mac python3 sim/supply/pg_ron.py > sim/supply/results/pg_ron.txt
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import build_dir, run   # noqa: E402

b = build_dir("supply_pg")
GATES = {"hp_2": (4462.5, 0.13, 595), "ll_2": (3922.5, 0.20, 523)}
CORNERS = [("ss", 1.16, 40), ("tt", 1.2, 27), ("ff", 1.23, 20)]
decks = []
for g, (w, l, ng) in GATES.items():
    for c, v, t in CORNERS:
        n = f"pg_{g}_{c}"
        decks.append((n, f"""* {g} switch PMOS
.lib cornerMOSlv.lib mos_{c}
.temp {t}
Vs vs 0 {v}
Xm dx 0 vs vs sg13_lv_pmos w={w / ng:.4g}u l={l}u m={ng}
Il dx 0 3m
.control
op
let r = (v(vs) - v(dx)) / 3m
print r
.endc
.end
"""))
logs = run(b, decks) or {}
print(__doc__.split("\n\n")[0] + "\n")
print(f"{'gate':<6} {'corner':<14} {'R on (ohm)':>10}")
for g in GATES:
    for c, v, t in CORNERS:
        log = open(os.path.join(b, f"pg_{g}_{c}.log")).read()
        r = [float(x.split("=")[1]) for x in log.splitlines() if x.strip().startswith("r =")]
        print(f"{g:<6} {c} {v:.2f} V {t} C   {r[0] if r else float('nan'):10.3f}")
