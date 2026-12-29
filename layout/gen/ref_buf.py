#!/usr/bin/env python3
"""Reference buffer layout, PFD branch (xschem/ref_buf.sch, STATUS item 10): sg13g2_inv_1 then sg13g2_inv_4, one row
of IHP SG13G2 standard cells, Metal1-Metal3. First cut by Claude (Anthropic's AI model, in Claude Code), 2026-12-29,
for Matt to review.

Run from the repo root (the LVS reference is made from the sheet's xschem netlist, so netlist it first):
    tools/osic-mac bash -c 'cd xschem && xschem -n -s -q -x -o ../build/quad_div4/xschem ref_buf.sch'
    tools/osic-mac klayout -b -r layout/gen/ref_buf.py [-rd out=layout/ref_buf.gds] [-rd mutate=1]
Writes layout/ref_buf.gds (top cell ref_buf) and layout/ref/ref_buf.spice. mutate=1 writes
build/ref_buf/ref_buf_mut.gds with the in and out pins swapped, for the LVS mutation test.

Row: fill_2 | inv_1 | inv_4 | fill_2. in (Metal2, left edge) -> inv_1 A; n on one short Metal1 bar (inv_1 Y ->
inv_4 A, 0.9 um); out from inv_4 Y on Metal2 straight to the right edge. Input and output on opposite edges, nothing
else crosses the output. Supplies: the cells' Metal1 rails with Metal3 straps over them (via1 + via2 pairs), pins vdd
/ vss on Metal3 at the left edge; this block goes on the dedicated PFD / CP / reference trunk (its own pins).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stdcell_rows as sr  # noqa: E402

G = globals()
OUT = G.get("out", "layout/ref_buf.gds")
MUT = int(G.get("mutate", 0))
REF = "layout/ref/ref_buf.spice"
XS = "build/quad_div4/xschem/ref_buf.spice"
H = sr.H
b = sr.Block("ref_buf")

b.fill(0, 960, 0)
i1 = b.place("sg13g2_inv_1", 960, 0, "x1")
i4 = b.place("sg13g2_inv_4", 2400, 0, "x2")
b.fill(5280, 6240, 0)
XL, XR = -600, 6240 + 600
PIN_IN, PIN_OUT = ("out", "in") if MUT else ("in", "out")

# in -> inv_1 A
ax, ay = i1.p(465, 1685)
b.via(ax, ay, 1, 2, "in")
b.wire(2, XL, 1540, ax + 145, 1830, "in")
b.pin(2, PIN_IN, XL, 1540, XL + 400, 1830)

# n: inv_1 Y -> inv_4 A on Metal1 (between inv_4's VSS and VDD strips)
yx1, _ = i1.p(855, 0)
ax4, _ = i4.p(500, 0)
b.box(sr.M[1], yx1, 1560, ax4, 1860)
b.label(1, "n", (yx1 + ax4) // 2 // 10 * 10, 1710)

# out: inv_4 Y (right strip) -> right edge on Metal2
ox, _ = i4.p(2390, 0)
b.via(ox, 1700, 1, 2, "out", ny=2)
b.wire(2, ox - 145, 1550, XR, 1850, "out")
b.pin(2, PIN_OUT, XR - 400, 1550, XR, 1850)

for y, net in ((0, "vss"), (H, "vdd")):
    n = b.rail_stacks(y, 600, 5800, net)
    b.strap(3, y, XL, XR, net)
    print(f"  {net} rail y={y / 1000:.2f}: {n} via1+via2 pairs (2 cuts each)")
b.pin(3, "vss", XL, -200, XL + 400, 200)
b.pin(3, "vdd", XL, H - 200, XL + 400, H + 200)

if MUT:
    b.write("build/ref_buf/ref_buf_mut.gds")
else:
    b.write(OUT)
    sr.write_ref(XS, REF, "ref_buf")
