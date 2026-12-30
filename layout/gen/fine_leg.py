#!/usr/bin/env python3
"""Fine tuning leg layout (cell fine_leg), IHP SG13G2 / CMOS5L, Metal1-Metal4. Layout by Claude (Anthropic's AI
model): first cut 2026-12-29, compact relayout 2026-12-30 after Matt's review ("very empty ... squeeze it together").
Helpers and routing scheme: layout/gen/biaslay.py (not changed here; bias B shares it).

    tools/osic-mac klayout -b -r layout/gen/fine_leg.py
writes layout/fine_leg.gds and layout/ref/fine_leg.spice (LVS reference from build/xschem/fine_leg.spice).

Floorplan (2026-12-30), two rows:
  top:    P: FPD (10 x 2/0.5) + FPC (1 x 2/0.5, right end) in one finger row | N0: FM1 (2/0.5, gate vctrl from
          below) | N1: FND + FNO (2/0.5, shared vss diffusion, gates fm). All three bands on one baseline.
  bottom: FR (rppd 0.5 x 14 um) lying horizontal (the PyCell instance rotated 90 degrees): fs head at the left,
          vss head at the right, under the vss strap.
Metal4 columns sit over the devices (no metal rule for this block): vctrl at the left edge and vg at the right edge,
pins at the bottom; vdd strap over the PMOS row and vss strap over N1, pins at the top; short fd / fm / fs columns.
Metal3 track heights are shared between bands so that each net keeps one height across the row:
  Y1 vdd (P) | vss (N1);  Y2 fd (P + N0, one track);  Y3 fm (P's FPC + N1, one track);  Y4 fs (N0) | vg (N1).
No matching rules for this block (Matt, 2026-12-27).
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from biaslay import M4, NW, COLW, Band, Lay, g5, ref_from_xschem  # noqa: E402
import pya  # noqa: E402

G = globals()
OUT = G.get("out", "layout/fine_leg.gds")
REF = G.get("ref", "layout/ref/fine_leg.spice")
XS = G.get("xs", "build/xschem/fine_leg.spice")
MUT = G.get("mutant", "")          # mutation test (must fail LVS): "net" FM1's drain on fm (not fd); "size" FM1 L 0.6 um

lay = Lay("fine_leg")

# ---------------------------------------------------------------- vertical: resistor row, then the device row
YR = 1000                  # rotated rppd: body from YR to YR + 500, heads' centre at YR + 250
Y0 = YR + 1700             # baseline (activ bottom) of all three bands; N0's gate head reaches Y0 - 700
XP = 1300                  # PMOS band origin
NWM = 400                  # NWell margin beyond the PMOS band's n+ tap rail

# ---------------------------------------------------------------- P: FPD (10 fingers, diode) + FPC (1 finger)
diff = ["vdd" if j % 2 == 0 else "fd" for j in range(11)] + ["fm"]
pb = Band(lay, XP, Y0, [dict(kind="pmos", l=0.5, ng=11, diff=diff, gates=[("fd", "T")] * 11)],
          ["vdd", "fd", "fm", "_p4"], tap="n", rail_net="vdd")
nw_x1, nw_x2 = XP - 200 - NWM, pb.xmax + 200 + NWM
lay.box(NW, nw_x1, Y0 - 400, nw_x2, pb.top + 300)

# ---------------------------------------------------------------- N0: FM1 (gate vctrl from below)
XN0 = nw_x2 + 700
n0 = Band(lay, XN0, Y0, [dict(kind="nmos", l=0.5 if MUT != "size" else 0.6, ng=1,
                              diff=["fs", "fd" if MUT != "net" else "fm"], gates=[("vctrl", "B")])],
          ["_a", "fd", "fm", "fs"], tap="p", rail_net="vss")
# ---------------------------------------------------------------- N1: FND + FNO (gates fm), shared vss diffusion
XN1 = n0.xmax + 400
n1 = Band(lay, XN1, Y0, [dict(kind="nmos", l=0.5, ng=2, diff=["fm", "vss", "vg"], gates=[("fm", "T"), ("fm", "T")])],
          ["vss", "_c", "fm", "vg"], tap="p", rail_net="vss")

# ---------------------------------------------------------------- FR: rppd 0.5 x 14 um, rotated to lie horizontal
RL = 14.0
xr_r = XN1 + 620           # rotated instance origin: body from xr_r - 14000 to xr_r; right head at xr_r + 280
c = lay.ly.create_cell("rppd", "SG13_dev", {"w": "0.5u", "l": f"{RL:g}u", "b": "0"})
lay.top.insert(pya.CellInstArray(c.cell_index(), pya.Trans(pya.Trans.R90, g5(xr_r), g5(YR))))
yh = YR + 250
lay.land("vss", xr_r + 280, yh)                    # right head (PyCell bottom) -> vss
lay.land("fs", xr_r - int(RL * 1000) - 280, yh)    # left head (PyCell top) -> fs

# ---------------------------------------------------------------- Metal4 columns
lay.col["vctrl"] = (XP - 900 + COLW / 2, COLW)                     # left edge, pin at the bottom
lay.col["fd"] = (XP + 1500, COLW)                                  # ties fd's gate bus to its track
lay.col["vdd"] = (XP + 5000, 2000)                                 # strap over the PMOS row
lay.col["fs"] = (XP + 9300, COLW)                                  # resistor head up to FM1's source
lay.col["fm"] = (XN0 + 590, COLW)                                  # over N0: ties fm's gate bus to its track
lay.col["vss"] = (XN1 + 900, 1600)                                 # strap over N1
lay.col["vg"] = (XN1 + 2400, COLW)                                 # right edge, pin at the bottom
lay.finish_routes()

# Metal4 columns must not touch each other (they overlap in x only where their y ranges are apart)
y_top = pb.top + 300
y_bot = YR - 200
ext = {"vctrl": "bot", "vg": "bot", "vdd": "both", "vss": "both"}
boxes = {}
for n, (x1, y1, x2, y2) in lay.cols_drawn.items():
    if ext.get(n) == "bot":
        y1 = y_bot
    elif ext.get(n) == "both":
        y1, y2 = y_bot, y_top
    boxes[n] = (x1, y1, x2, y2)
    lay.box(M4, x1, y1, x2, y2)
ns = sorted(boxes)
for i, a in enumerate(ns):
    for b in ns[i + 1:]:
        A, B = boxes[a], boxes[b]
        dx = max(A[0] - B[2], B[0] - A[2])
        dy = max(A[1] - B[3], B[1] - A[3])
        assert dx >= 210 or dy >= 210, f"Metal4 columns {a} and {b} too close: {A} {B}"
for n in ("vctrl", "vg"):
    x1, y1, x2, y2 = boxes[n]
    lay.label(M4, n, x1, y_bot, x2, y_bot + 1000)
for n in ("vdd", "vss"):
    x1, y1, x2, y2 = boxes[n]
    lay.label(M4, n, x1, y_top - 1000, x2, y_top)
for n in ("fd", "fm", "fs"):
    x1, y1, x2, y2 = boxes[n]
    lay.text(M4, n, (x1 + x2) / 2, (y1 + y2) / 2)

bb = lay.write(OUT)
print(f"{OUT}: fine_leg {bb.width():.2f} x {bb.height():.2f} um = {bb.width() * bb.height():.0f} um^2, "
      f"{lay.ndev} MOS fingers")
os.makedirs("build/fine_leg", exist_ok=True)
# body lower-left of the rotated resistor (for layout/gen/biaspex.py); not for mutants (the size mutant moves it)
if not MUT:
    json.dump([dict(x=g5(xr_r - int(RL * 1000)), y=g5(YR), ends=["fs", "vss"])],
              open("build/fine_leg/fine_leg_bodies.json", "w"))
if os.path.exists(XS) and not MUT:
    ref_from_xschem(XS, "fine_leg", REF, "xschem sheet fine_leg")
    print("wrote", REF)
