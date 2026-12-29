#!/usr/bin/env python3
"""Divide-by-4 quadrature divider layout, TSPC version (Matt, 2026-12-29; xschem/quad_div4.sch with xschem/quad_ff.sch,
sim/quad/tspcq.py). IHP SG13G2 / CMOS5L, Metal1-Metal4. First cut by Claude (Anthropic's AI model, in Claude Code),
2026-12-29, for Matt to review. The flip-flop cell is drawn with the divider's TwoRow chains (layout/gen/divlib.py,
used unchanged: the same device placement style as layout/gen/tspc23.py).

Run from the repo root (the LVS reference is made from the sheets' xschem netlist, so netlist it first):
    tools/osic-mac bash -c 'cd xschem && xschem -n -s -q -x -o ../build/quad_div4/xschem quad_div4.sch'
    tools/osic-mac klayout -b -r layout/gen/quad_div4.py [-rd out=layout/quad_div4.gds] [-rd mutate=1]
Writes layout/quad_div4.gds (top cell quad_div4, subcell quad_ff) and layout/ref/quad_div4.spice. mutate=1 swaps the
ta / tc pins in a copy, build/quad_div4/quad_div4_mut.gds, for the LVS mutation test.

quad_ff (one cell, used 5 times): PMOS row over NMOS row, 2 um fingers, left to right S1, S2, S3, S4 (the TSPC
flip-flop), I (side inverter), T (tap inverter). Pins: d, q, qn, t as Metal3 columns to the cell's top edge, ck as a
Metal3 column to its bottom edge; vdd / vss rails (Metal1 + Metal2).

quad_div4: A | B | C | DD | D1 abutted in one row (translated copies, none mirrored).
  - above the row, a Metal4 channel: track 1 the four identical hops q(k) -> d(k+1) (qa -> B.d, qb -> C.d,
    qc -> DD.d, qd -> D1.d); a full-width vdd shield track; track 2 qbn (B.qn -> A.d); the t columns run on up to the
    tap pins on the top edge.
  - below the row, the clock only: each ck column ends on a Metal4 branch (A..B, C..DD), the branch midpoints drop
    on Metal3 to a Metal3 trunk, and the trunk's midpoint goes down to the ck pin on the bottom edge: a balanced tree,
    every flip-flop the same wire from the pin. D1's clock column is tied to the VSS rail instead.
"""
import os
import re
import sys

import pya

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["DIVLIB_IMPORT"] = "1"
from divlib import Lay, TwoRow, series, parallel, M2, M3, M4, V2, V3  # noqa: E402

G = globals()
OUT = G.get("out", "layout/quad_div4.gds")
MUT = int(G.get("mutate", 0))
REF = "layout/ref/quad_div4.spice"
XS = "build/quad_div4/xschem/quad_div4.spice"
V, S = "vdd", "vss"


def chains():
    P = [
        dict(name="S1", w=2, seq=series("d", "ck", 4, V, "S1m", "a")),
        dict(name="S2", w=2, seq=series("a", "ck", 4, V, "S2m", "bb")),
        dict(name="S3", w=2, seq=parallel("bb", 2, V, "x")),
        dict(name="S4", w=2, seq=parallel("x", 4, V, "q")),
        dict(name="I", w=2, seq=parallel("q", 2, V, "qn")),
        dict(name="T", w=1.12, seq=parallel("q", 1, V, "t")),
    ]
    N = [
        dict(name="S1", w=2, seq=["a", "d", S]),
        dict(name="S2", w=2, seq=["bb", "a", S]),
        dict(name="S3", w=2, seq=series("bb", "ck", 2, S, "S3m", "x")),
        dict(name="S4", w=2, seq=series("x", "ck", 4, S, "S4m", "q")),
        dict(name="I", w=2, seq=["qn", "q", S]),
        dict(name="T", w=0.74, seq=["t", "q", S]),
    ]
    return P, N


ly = pya.Layout()
ly.technology_name = "sg13g2"
ly.dbu = 0.001
ffl = Lay("quad_ff", ly)
P_, N_ = chains()
tr = TwoRow(ffl, P_, N_, {"d": "T", "q": "T", "qn": "T", "t": "T", "ck": "B"})
tr.draw()
ffl.top.flatten(-1, True)
X0, X1 = tr.X0, tr.X1
W = X1 - X0                                   # cell pitch (rails abut)
YT, YB = tr.yVD + 240, tr.yVS - 240           # column ends (top / bottom edge of the cell)
col = {n: tr.cols[n][0] for n in ("d", "q", "qn", "t", "ck")}
print(f"quad_ff: {W / 1000:.2f} x {(YT - YB) / 1000:.2f} um (rails), columns " +
      ", ".join(f"{n} {x / 1000:.2f}" for n, x in col.items()))

top = Lay("quad_div4", ly)
names = ["XA", "XB", "XC", "XDD", "XD1"]
xo = [k * W - X0 for k in range(5)]           # cell k origin; its left edge at k * W
for x in xo:
    top.top.insert(pya.CellInstArray(ffl.top.cell_index(), pya.Trans(x, 0)))
cx = lambda k, n: xo[k] + col[n]
XL, XR = 0, 5 * W


def m3col(x, y1, y2):
    top.box(M3, x - 105, min(y1, y2), x + 105, max(y1, y2))


def v3(x, y):
    top.via3(x, y)


# ---------------------------------------------------------------- top channel (Metal4 tracks)
T1, TS, T2 = YT + 600, YT + 1200, YT + 1800
YTOP = YT + 2500
for k in range(4):                            # q(k) -> d(k+1): identical by translation
    a, b = cx(k, "q"), cx(k + 1, "d")
    assert a < b, "hop: q column must be left of the next cell's d column"
    for x in (a, b):
        m3col(x, YT - 300, T1 + 145)
        v3(x, T1)
    top.box(M4, a - 145, T1 - 105, b + 145, T1 + 105)
    top.text(M4, ["qa", "qb", "qc", "qd"][k], (a + b) // 2, T1)
a, b = cx(0, "d"), cx(1, "qn")                # qbn: B.qn -> A.d
for x in (a, b):
    m3col(x, YT - 300, T2 + 145)
    v3(x, T2)
top.box(M4, a - 145, T2 - 105, b + 145, T2 + 105)
top.text(M4, "qbn", a + 300, T2)
# vdd shield track between the hops and qbn (qbn ran 0.5 um beside the qa hop and part of qb's: qa 9.4 against
# 8.4 fF); joined to the cells' VDD rail (Metal2) at each cell's left edge, clear of every column
top.box(M4, XL, TS - 105, XR, TS + 105)
for k in range(5):
    x = k * W + 400
    assert all(abs(x - cx(j, n)) > 700 for j in range(5) for n in col), "shield via on a column"
    top.via2(x, tr.yVD)
    m3col(x, tr.yVD, TS + 145)
    v3(x, TS)
top.text(M4, "vdd", XL + 300, TS)
TAPS = ["ta", "tb", "tc", "td"]
if MUT:
    TAPS[0], TAPS[2] = TAPS[2], TAPS[0]
for k in range(4):
    x = cx(k, "t")
    m3col(x, YT - 300, YTOP)
    top.pin(M3, TAPS[k], x - 105, YTOP - 400, x + 105, YTOP)

# ---------------------------------------------------------------- clock tree under the row
YL2, YL1 = YB - 600, YB - 1300
YBOT = YB - 2000
leaf = [cx(k, "ck") for k in range(4)]
for x in leaf:
    m3col(x, YB + 300, YL2 - 145)
    v3(x, YL2)
mids = [(leaf[0] + leaf[1]) // 2, (leaf[2] + leaf[3]) // 2]
for (l1, l2), m in zip(((leaf[0], leaf[1]), (leaf[2], leaf[3])), mids):
    top.box(M4, l1 - 145, YL2 - 105, l2 + 145, YL2 + 105)
    v3(m, YL2)
    m3col(m, YL2 + 145, YL1 - 105)
root = (mids[0] + mids[1]) // 2
top.box(M3, mids[0] - 105, YL1 - 105, mids[1] + 105, YL1 + 105)
m3col(root, YL1, YBOT)
top.pin(M3, "ck", root - 105, YBOT, root + 105, YBOT + 400)
for x in leaf:     # the branch midpoints and the root must not sit on a leaf column
    assert all(abs(x - m) > 600 for m in mids + [root]), "clock tree point on a leaf column"
# D1: clock tied low (its ck column onto the VSS rail's Metal2)
top.via2(cx(4, "ck"), tr.yVS)

# ---------------------------------------------------------------- supply pins (the cells' Metal2 rails)
top.pin(M2, "vss", XL, tr.yVS - 240, XL + 600, tr.yVS + 240)
top.pin(M2, "vdd", XL, tr.yVD - 240, XL + 600, tr.yVD + 240)

out = "build/quad_div4/quad_div4_mut.gds" if MUT else OUT
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
ly.write(out)
bb = top.top.dbbox()
print(f"{out}: {bb.width():.2f} x {bb.height():.2f} um = {bb.width() * bb.height():.0f} um2; clock tree: leaves "
      + ", ".join(f"{x / 1000:.2f}" for x in leaf) + f", branch midpoints {mids[0] / 1000:.2f} / {mids[1] / 1000:.2f},"
      f" root {root / 1000:.2f} um")


def write_ref(src, dst):
    """The xschem netlist (quad_div4 + quad_ff) as the LVS reference: the top .subckt uncommented, X MOS lines -> M."""
    outl = []
    for ln in open(src):
        ln = ln.rstrip("\n")
        if ln.startswith("**.subckt"):
            ln = ln[2:]
        elif ln.startswith("**.ends"):
            ln = ".ends"
        elif ln.startswith("*") or ln.strip() == ".end" or not ln.strip():
            continue
        t = ln.split()
        if t[0][0] in "Xx" and len(t) > 5 and re.fullmatch(r"sg13_lv_[np]mos", t[5]):
            ln = "M" + ln[1:]
        outl.append(ln)
    # subcircuits first (reader order does not matter to KLayout, but keep it readable)
    open(dst, "w").write(f"* quad_div4: LVS reference from {src} (xschem netlist), X -> M lines (layout/gen/quad_div4.py)\n"
                         + "\n".join(outl) + "\n.end\n")
    print("wrote", dst)


if not MUT:
    write_ref(XS, REF)
