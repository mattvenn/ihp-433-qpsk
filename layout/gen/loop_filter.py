#!/usr/bin/env python3
"""Loop-filter layout (IHP SG13G2 / CMOS5L, Metal1-Metal3): C2 || (R + C1), NMOS capacitors and one rppd.
First cut by Claude (Anthropic's AI model, in Claude Code), 2026-12-29, for Matt to review.

Run from the repo root (KLayout batch inside the tools image):
    tools/osic-mac klayout -b -r layout/gen/loop_filter.py [-rd out=layout/loop_filter.gds] [-rd mutate=1]
Writes <out> (GDS, top cell loop_filter). The LVS reference comes from the xschem netlist
(layout/gen/loop_filter_ref.py), not from this file. mutate=1 writes a deliberately wrong copy (the vctrl / vc1
bus split moved one finger right: C2 9 units, C1 78) for the LVS mutation test.

Circuit (xschem/loop_filter.sch): C2 = 6 x sg13_lv_nmos 2/5 um (gate vctrl), C1 = 81 x the same unit (gate vc1),
R1 = rppd 0.5 x 123 um from vctrl to vc1; every source / drain / body on vss (the charge pump's ground).

Floorplan (x left to right, y bottom to top), all in one cell:
  Three Activ rows (A, B, C; each W = 2 um high) crossed by 29 vertical gate-poly fingers (L = 5 um wide), so each
  finger is 3 unit devices in series along its length (one per row): 29 x 3 = 87 = 81 + 6. Every unit has the same
  W, L, orientation and neighbours (Matt: C2 from C1's unit cell). Fingers 0-1 (left) are C2, fingers 2-28 are C1.
  The two gaps between the rows carry each finger's gate contacts and a Metal1 bus: the left part of each bus
  (fingers 0-1) is vctrl, the rest is vc1. A Metal1 bar at the left joins the vctrl buses, one at the right the
  vc1 buses.
  Source / drain: one contacted strip between every pair of fingers in every row, Via1 up to a Metal2 ground plate.
  R1: one straight rppd under the rows (below a p+ tap strip), left head on the vctrl bar, right head on a Metal1
  wire to the vc1 bar.
  Shield: Metal2 ground plate over the rows, the gaps and R1; Metal3 ground plate over the whole block (lands the
  top level's vss anywhere and shields the vctrl bar and pin from Metal4 routes). A p+ guard ring all round.
  Pins: vctrl on Metal2 at the left edge; vss on Metal2 and Metal3 at the right edge.
"""
import os
import sys
import pya

base = os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.tech/klayout")
sys.path += [base + "/python", base + "/python/pycell4klayout-api/source/python"]
import sg13g2_pycell_lib  # noqa: E402,F401  (registers the SG13_dev library)

G = globals()
NAME = G.get("name", "loop_filter")
OUT = G.get("out", f"layout/{NAME}.gds")
MUTATE = int(G.get("mutate", 0))

NF, NC2 = 29, 2            # fingers in all, of which C2 (left)
if MUTATE:                 # mutation test: the bus split one finger to the right (C2 9 units, C1 78)
    NC2 = 3
W, L, GAP_SD = 2000, 5000, 500   # unit W, L; diffusion between fingers (nm)
PITCH = L + GAP_SD
ROWS = [0, 2800, 5600]     # Activ row bottoms; gaps 2000-2800 and 4800-5600
GAPC = [2400, 5200]        # gate-contact / bus centre lines
XA = NF * PITCH + GAP_SD   # Activ right edge (160 um)
RL = 123000                # rppd body length

ACT, POLY, CONT, M1, V1, M2, V2, M3 = (1, 0), (5, 0), (6, 0), (8, 0), (19, 0), (10, 0), (29, 0), (30, 0)
PSD = (14, 0)
PIN = {M1: (8, 2), M2: (10, 2), M3: (30, 2)}
TXT = {M1: (8, 25), M2: (10, 25), M3: (30, 25)}

ly = pya.Layout()
ly.technology_name = "sg13g2"
ly.dbu = 0.001
top = ly.create_cell(NAME)
lid = {}


def L_(layer):
    if layer not in lid:
        lid[layer] = ly.layer(*layer)
    return lid[layer]


def box(layer, x1, y1, x2, y2):
    top.shapes(L_(layer)).insert(pya.Box(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))


def label(layer, name, x, y):
    top.shapes(L_(TXT[layer])).insert(pya.Text(name, pya.Trans(x, y)))


def pin(layer, name, x1, y1, x2, y2):
    box(PIN[layer], x1, y1, x2, y2)
    label(layer, name, (x1 + x2) // 2, (y1 + y2) // 2)


def cuts(layer, x1, y1, x2, y2, size, space):
    """An array of square cuts centred in the box x1..x2, y1..y2 (at least one each way)."""
    nx = max(1, (x2 - x1 + space) // (size + space))
    ny = max(1, (y2 - y1 + space) // (size + space))
    sx = x1 + (x2 - x1 - (nx * size + (nx - 1) * space)) // 2
    sy = y1 + (y2 - y1 - (ny * size + (ny - 1) * space)) // 2
    for i in range(nx):
        for j in range(ny):
            x, y = sx + i * (size + space), sy + j * (size + space)
            box(layer, x, y, x + size, y + size)
    return nx * ny


def cont(x1, y1, x2, y2):
    return cuts(CONT, x1, y1, x2, y2, 160, 180)


def via1(x1, y1, x2, y2):
    return cuts(V1, x1, y1, x2, y2, 190, 220)


def via2(x1, y1, x2, y2):
    return cuts(V2, x1, y1, x2, y2, 190, 220)


def ptap(x1, y1, x2, y2, v1x=None, m1=None):
    """p+ substrate tap strip: Activ + pSD, contacts, Metal1 rail (m1 = its y range), Via1 up to the Metal2 plate
    over x range v1x (None: no Via1)."""
    box(ACT, x1, y1, x2, y2)
    box(PSD, x1 - 30, y1 - 30, x2 + 30, y2 + 30)
    cont(x1 + 70, y1 + 70, x2 - 70, y2 - 70)
    my1, my2 = m1 or (y1 + 20, y2 - 20)
    box(M1, x1, my1, x2, my2)
    if v1x:
        via1(v1x[0] + 50, y1 + 70, v1x[1] - 50, y2 - 70)


# ---- capacitor array
for y0 in ROWS:
    box(ACT, 0, y0, XA, y0 + W)
for k in range(NF):
    x0 = GAP_SD + k * PITCH
    box(POLY, x0, ROWS[0] - 180, x0 + L, ROWS[-1] + W + 180)
    for yc in GAPC:
        cont(x0 + 70, yc - 80, x0 + L - 70, yc + 80)
for j in range(NF + 1):          # source / drain strips, Via1 to the Metal2 plate
    cx = GAP_SD // 2 + j * PITCH
    for y0 in ROWS:
        cont(cx - 80, y0 + 60, cx + 80, y0 + W - 60)
        box(M1, cx - 130, y0, cx + 130, y0 + W)
        via1(cx - 95, y0 + 100, cx + 95, y0 + W - 100)

# gate buses in the gaps: vctrl (C2 fingers + left bar), vc1 (C1 fingers + right bar)
XBL, XBR = (-900, -600), (XA + 600, XA + 900)
x_c2_end = GAP_SD + (NC2 - 1) * PITCH + L - 50
x_c1_beg = GAP_SD + NC2 * PITCH + 50
for yc in GAPC:
    box(M1, XBL[0], yc - 150, x_c2_end, yc + 150)
    box(M1, x_c1_beg, yc - 150, XBR[1], yc + 150)

# ---- R1: rppd pcell, rotated to run along x under the rows (body x -300 .. 122700, y -2600 .. -2100)
YR = -2600
rc = ly.create_cell("rppd", "SG13_dev", {"w": "0.5u", "l": "123u", "b": "0"})
top.insert(pya.CellInstArray(rc.cell_index(), pya.Trans(1, False, RL - 300, YR)))
box(M1, XBL[0], YR, XBL[1], GAPC[1] + 150)                       # vctrl bar (overlaps R1's left head)
box(M1, RL - 300 + 130, YR + 100, XBR[1], YR + 400)              # vc1 wire from R1's right head
box(M1, XBR[0], YR + 100, XBR[1], GAPC[1] + 150)                 # vc1 bar
label(M1, "vc1", XBR[0] + 150, GAPC[0])

XP2 = -200   # Metal2 plate left edge
# ---- substrate: tap strip between R1 and row A, guard ring (its top side is row C's tap)
ptap(0, -1100, XA, -500, v1x=(0, XA))
RX1, RY1, RX2, RY2, RW = -2600, -4400, XA + 2500, ROWS[-1] + W + 1100, 600
ptap(RX1, RY1, RX2, RY1 + RW, v1x=(XP2 + 100, RX2))   # bottom
ptap(RX1, RY2 - RW, RX2, RY2, v1x=(XP2 + 100, RX2))   # top
ptap(RX1, RY1 + RW, RX1 + RW, RY2 - RW, m1=(RY1 + 20, RY2 - 20))   # left (no Metal2 plate: the vctrl pin crosses)
ptap(RX2 - RW, RY1 + RW, RX2, RY2 - RW, v1x=(RX2 - RW, RX2), m1=(RY1 + 20, RY2 - 20))   # right
# the side taps overlap the top / bottom ones: one merged Activ, pSD and Metal1 ring

# ---- shields: Metal2 plate (vss) over the rows, gaps, R1 and the ring except its left side; Metal3 over all
box(M2, XP2, RY1, RX2, RY2)
box(M3, RX1, RY1, RX2, RY2)
for (y1, y2) in [(RY1, RY1 + RW), (-1100, -500), (RY2 - RW, RY2)]:
    via2(XP2 + 100, y1 + 100, RX2 - 100, y2 - 100)
for y0 in ROWS:              # Via2 rows over each Activ row (between the Via1 columns' Metal2 landing is all plate)
    via2(XP2 + 100, y0 + 400, RX2 - RW - 300, y0 + W - 400)

# ---- pins
YP = (ROWS[0] + W + ROWS[1]) // 2      # vctrl pin at the lower gap's height, on the left bar
box(M2, RX1, YP - 400, XBL[1], YP + 400)
via1(XBL[0] + 40, YP - 350, XBL[1] - 40, YP + 350)
pin(M2, "vctrl", RX1, YP - 400, RX1 + 600, YP + 400)
pin(M2, "vss", RX2 - 600, RY1, RX2, RY2)
pin(M3, "vss", RX2 - 600, RY1, RX2, RY2)

top.flatten(-1, True)
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
ly.write(OUT)
bb = top.dbbox()
print(f"{OUT}: C2 {NC2 * 3} + C1 {(NF - NC2) * 3} units of 2/5 um, R1 rppd 0.5 x 123 um; "
      f"cell {bb.width():.2f} x {bb.height():.2f} um = {bb.width() * bb.height():.0f} um^2" + (" (MUTANT)" if MUTATE else ""))
