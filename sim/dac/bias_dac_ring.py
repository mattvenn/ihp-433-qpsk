#!/usr/bin/env python3
"""Bias reference B + coarse DAC + ring, all transistor level (Matt's sizing, 2026-12-15): two sets of summing copies
(13 PTAT + c CTAT fingers of 2/4 um each): set A into MD (14 units of 4 x 2/5 um), set B into the base diode MDB
(18 x 2/2 um); bits 4 x 2/5 um per unit, gates on vb (bit on) or ground (off); base 120 x 2/2 um; all DAC drains on the
ring's vg directly. Ring frequency at ss / tt / ff, 20 / 30 / 40 C, 1.2 V, fixed code CODE; sweep c for the null.

    tools/osic-mac python3 sim/dac/bias_dac_ring.py [code] [c list, e.g. 11,12,13]
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
import biaslib
from biaslib import build_dir, header, nm, pm, res, ring_freq, run

AP = 13
CORNERS, TEMPS = ("ss", "tt", "ff"), (20, 30, 40)
RING = biaslib.RING.replace("Fring vg 0 Vo -1\n", "")
if __name__ == "__main__":
    CODE = int(sys.argv[1]) if len(sys.argv) > 1 else 37
    CS = tuple(int(x) for x in sys.argv[2].split(',')) if len(sys.argv) > 2 else (8, 9, 10, 11, 12)


def circuit(ac, code):
    s = nm("MN1", "n1", "n1", "0", 2, 4) + nm("MN2", "n2", "n1", "nr", 2, 4, m=4) + res("R1", "nr", "0", "rppd", 0.5, 96)
    s += pm("MP1", "n1", "n2", "vdd", 2, 4, m=2) + pm("MP2", "n2", "n2", "vdd", 2, 4, m=2)
    s += pm("MS1", "x", "0", "vdd", 0.15, 40) + nm("MS2", "x", "n1", "0", 4, 0.13) + nm("MS3", "n2", "x", "n1", 0.5, 0.13)
    s += nm("MA", "yc", "xc", "0", 20, 1) + nm("MB", "zc", "yc", "xc", 20, 0.5) + res("RC", "xc", "0", "rppd", 0.5, 175)
    s += pm("MPB", "zc", "zc", "vdd", 2, 4, m=2) + pm("MPA", "yc", "zc", "vdd", 2, 4, m=2)
    s += pm("MS4", "sc", "0", "vdd", 0.15, 40) + nm("MS5", "sc", "yc", "0", 4, 0.13) + nm("MS6", "zc", "sc", "0", 0.5, 0.13)
    for tag, node in (("A", "vb"), ("B", "vbb")):
        s += pm(f"MCP{tag}", node, "n2", "vdd", 2, 4, m=AP) + pm(f"MCC{tag}", node, "zc", "vdd", 2, 4, m=ac)
    s += nm("MD", "vb", "vb", "0", 2, 5, m=56) + nm("MDB", "vbb", "vbb", "0", 2, 2, m=18)
    for j in range(6):
        g = "vb" if (code >> j) & 1 else "0"
        s += nm(f"MBIT{j}", "vg", g, "0", 2, 5, m=4 * (1 << j))
    s += nm("MBASE", "vg", "vbb", "0", 2, 2, m=120)
    return s


def deck(ac, c, t, name):
    return f"""* bias + dac + ring {c} {t} C, c = {ac}
{header(c)}.temp {t}
Vdd vdd 0 1.2
{circuit(ac, CODE)}{RING}.nodeset v(vg)=0.2
.ic v(n1r)=0 v(n2r)=1.2 v(n3r)=0 v(n4r)=1.2 v(n5r)=0
.control
op
echo "VB $&v(vb) $&v(vbb) $&i(Vdd)"
save v(n1r) v(vg)
tran 2p {biaslib.TS}
wrdata {name}.dat v(n1r) v(vg)
.endc
.end
"""


def main():
    b = build_dir(f"bias_dac_ring_{CODE}")
    decks = [(f"c{ac}_{c}_{t}", deck(ac, c, t, f"c{ac}_{c}_{t}")) for ac in CS for c in CORNERS for t in TEMPS]
    run(b, decks)
    print(f"Bias B + DAC + ring, all transistor level, code {CODE}, 1.2 V, resistors typical; {AP} PTAT + c CTAT fingers")
    print(f"{'c':>3} {'corner':>6} {'f20 MHz':>9} {'f30 MHz':>9} {'f40 MHz':>9} {'MHz/C':>7} {'20-40 C MHz':>12} {'vg30 V':>7}")
    for ac in CS:
        for c in CORNERS:
            f, vg = {}, {}
            for t in TEMPS:
                f[t], vg[t] = ring_freq(b, f"c{ac}_{c}_{t}")
            d = f[40] - f[20]
            print(f"{ac:3d} {c:>6} {f[20]/1e6:9.1f} {f[30]/1e6:9.1f} {f[40]/1e6:9.1f} {d/20/1e6:+7.3f} {d/1e6:+12.2f} "
                  f"{vg[30]:7.3f}")


if __name__ == "__main__":
    main()
