#!/usr/bin/env python3
"""Fine tuning leg layout (cell fine_leg), IHP SG13G2 / CMOS5L, Metal1-Metal4. First cut by Claude (Anthropic's AI
model), 2026-12-29, for Matt to review. Helpers and routing scheme: layout/gen/biaslay.py.

    tools/osic-mac klayout -b -r layout/gen/fine_leg.py
writes layout/fine_leg.gds and layout/ref/fine_leg.spice (LVS reference from build/xschem/fine_leg.spice).

Floorplan, bottom to top: FR (rppd 0.5 x 14 um, horizontal row of one) | N0: FM1 (2/0.5, gate vctrl from below) |
N1: FND + FNO (2/0.5, shared vss diffusion, gates fm) | P: FPD (10 x 2/0.5) + FPC (1 x 2/0.5) in one finger row.
Vctrl comes in on a Metal4 column at the left edge, vg leaves on one at the right edge (input and output on opposite
sides); vdd and vss straps at the right. No matching rules for this block (Matt, 2026-12-27).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from biaslay import ACT, CONT, M1, M4, NW, PSD, COLW, Band, Lay, ref_from_xschem  # noqa: E402

G = globals()
OUT = G.get("out", "layout/fine_leg.gds")
REF = G.get("ref", "layout/ref/fine_leg.spice")
XS = G.get("xs", "build/xschem/fine_leg.spice")
MUT = G.get("mutant", "")          # mutation test (must fail LVS): "net" FPC's drain on vg (not fm); "size" FM1 L 0.6 um

lay = Lay("fine_leg")
LEFT = ["vctrl", "fd", "fm", "fs"]
for i, n in enumerate(LEFT):
    lay.col[n] = (600 + i * 1200, COLW)
X0 = 600 + len(LEFT) * 1200 + 600

# ---------------------------------------------------------------- FR: rppd 0.5 x 14 um, horizontal is not offered by
# the pcell, so it stands vertical; heads: top -> fs, bottom -> vss
RL = 14.0
Y_R = 2500
xr = X0 + 1500
lay.rppd(0.5, RL, xr, Y_R)
cxr = xr + 250
yb, yt = Y_R - 280, Y_R + int(RL * 1000) + 280
lay.box(M1, cxr - 150, yb - 900, cxr + 150, yb)
lay.land("vss", cxr, yb - 900)
lay.box(M1, cxr - 150, yt, cxr + 150, yt + 900)
lay.land("fs", cxr, yt + 900)
# substrate tap rail under it
y_tap = yb - 1800
x_t1, x_t2 = X0, X0 + 4000
lay.box(ACT, x_t1, y_tap - 200, x_t2, y_tap + 200)
lay.box(PSD, x_t1 - 180, y_tap - 380, x_t2 + 180, y_tap + 380)
lay.cuts(CONT, (x_t1 + x_t2) / 2, y_tap, n=int((x_t2 - x_t1 - 140 + 180) // 340), size=160, space=180)
lay.box(M1, x_t1, y_tap - 250, x_t2, y_tap + 250)
lay.bus("vss", M1, x_t2 - 250, y_tap)

# ---------------------------------------------------------------- NMOS bands, to the right of the resistor
XN = xr + 2500
n0 = Band(lay, XN, Y_R, [dict(kind="nmos", l=0.5 if MUT != "size" else 0.6, ng=1, diff=["fs", "fd"], gates=[("vctrl", "B")])],
          ["fs", "fd"], tap="p", rail_net="vss")
d_fno, d_fnd = "vg", "fm"
n1 = Band(lay, XN, n0.top + 900,
          [dict(kind="nmos", l=0.5, ng=2, diff=[d_fnd, "vss", d_fno], gates=[("fm", "T"), ("fm", "T")])],
          ["vss", "fm", "vg"], tap="p", rail_net="vss")

# ---------------------------------------------------------------- PMOS: FPD (10 fingers, diode) + FPC (1 finger)
y_p = n1.top + 2000
diff = ["vdd" if j % 2 == 0 else "fd" for j in range(11)] + ["fm" if MUT != "net" else "vg"]
pb = Band(lay, XN, y_p, [dict(kind="pmos", l=0.5, ng=11, diff=diff, gates=[("fd", "T")] * 11)],
          ["vdd", "fd", "fm" if MUT != "net" else "vg"], tap="n", rail_net="vdd")
lay.box(NW, XN - 1200, y_p - 1000, pb.xmax + 600, pb.top + 300)

# ---------------------------------------------------------------- right side: vg column, then the supply straps
xright = max(pb.xmax, n0.xmax, n1.xmax) + 1200
lay.col["vg"] = (xright, COLW)
lay.col["vdd"] = (xright + 2200, 2000)
lay.col["vss"] = (xright + 5000, 2000)
lay.finish_routes()

y_top = pb.top + 1200
y_bot = y_tap - 1000
for n in ("vctrl", "vg"):
    x1, y1, x2, y2 = lay.cols_drawn[n]
    lay.box(M4, x1, y_bot, x2, y2)
    lay.label(M4, n, x1, y_bot, x2, y_bot + 1000)
for n in ("vdd", "vss"):
    x1, y1, x2, y2 = lay.cols_drawn[n]
    lay.box(M4, x1, y_bot, x2, y_top)
    lay.label(M4, n, x1, y_top - 1000, x2, y_top)
for n in ("fd", "fm", "fs"):
    x1, y1, x2, y2 = lay.cols_drawn[n]
    lay.text(M4, n, (x1 + x2) / 2, (y1 + y2) / 2)

bb = lay.write(OUT)
print(f"{OUT}: fine_leg {bb.width():.2f} x {bb.height():.2f} um = {bb.width() * bb.height():.0f} um^2, "
      f"{lay.ndev} MOS fingers")
import json  # noqa: E402
os.makedirs("build/fine_leg", exist_ok=True)
json.dump([dict(x=xr, y=Y_R, ends=["vss", "fs"])], open("build/fine_leg/fine_leg_bodies.json", "w"))
if os.path.exists(XS) and not MUT:
    ref_from_xschem(XS, "fine_leg", REF, "xschem sheet fine_leg")
    print("wrote", REF)
