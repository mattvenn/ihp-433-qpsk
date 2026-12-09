#!/usr/bin/env python3
"""Current-fed ring oscillator layout (IHP SG13G2 / CMOS5L, Metal1-Metal3), built from the PDK's own PyCells.

Run from the repo root (KLayout batch inside the tools image):
    tools/osic-mac klayout -b -r layout/gen/ring5.py [-rd stages=5] [-rd wn=2.5] [-rd wp=5] [-rd l=0.13]
                                                    [-rd foldp=1] [-rd foldn=0]
                                                    [-rd name=ring5] [-rd out=layout/ring5.gds] [-rd ref=<ref.spice>]
Writes <out> (GDS, top cell <name>) and <ref> (default layout/ref/<name>.spice: the LVS reference, same sizes).

foldp=1 (default): each PMOS is two fingers (ng=2, 2 x wp/2) sharing one drain in the middle, the two sources on
the outsides to VDD; this halves the PMOS drain area and the drain Metal1 strip that runs beside the VDD source strip.
foldp=0 gives the first layout (v1: one finger per PMOS). foldn=1 folds the NMOS the same way (sources to vg).

Circuit: <stages> inverters in a ring, NMOS w=wn l=l (source on vg, body VSS), PMOS w=wp l=l (source and body VDD).
Stage k (k = 1..N) has input a<k> and output a<k+1>; the last stage drives a1.

Floorplan (x left to right, one column per stage at pitch PITCH; y bottom to top):
  VSS : p+ substrate tap strip, Metal1 rail + Metal2 strap (pin VSS).
  vg  : Metal1 bus + Metal2 strap (pin vg); every NMOS source strip drops straight into it.
  NMOS row (one pcell per stage, ng=1).
  gap : per stage a vertical gate poly NMOS -> PMOS with a contacted poly pad (left of the gate) and the drain
        Metal1 joining the N and P drains (right of the gate). Output a<k+1>: Via1 on the drain, a Metal2 jumper to
        the next stage's gate pad at y = YC. The loop closes on Metal3 lower in the gap (y = YR), from the last
        stage's drain back to stage 1's gate pad.
        A folded device's second gate runs down (or up) to a poly bridge in the gap, above the gate pad.
  PMOS row (one pcell per stage) in one n-well, with one merged pSD.
  VDD : n+ well tap strip, Metal1 rail + Metal2 strap (pin VDD).
No Metal4/5 (Tiny Tapeout reserves the top metals).
"""
import os
import sys
import pya

base = os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.tech/klayout")
sys.path += [base + "/python", base + "/python/pycell4klayout-api/source/python"]
import sg13g2_pycell_lib  # noqa: E402,F401  (registers the SG13_dev library)

G = globals()
N = int(G.get("stages", 5))
WN = float(G.get("wn", 2.5))
WP = float(G.get("wp", 5.0))
L = float(G.get("l", 0.13))
NGP = 2 if int(G.get("foldp", 1)) else 1
NGN = 2 if int(G.get("foldn", 0)) else 1
NAME = G.get("name", "ring5")
OUT = G.get("out", f"layout/{NAME}.gds")
REF = G.get("ref", f"layout/ref/{NAME}.spice")

# layers (GDS layer, datatype)
ACT, POLY, CONT, M1, V1, M2, V2, M3 = (1, 0), (5, 0), (6, 0), (8, 0), (19, 0), (10, 0), (29, 0), (30, 0)
PSD, NW = (14, 0), (31, 0)
PIN = {M1: (8, 2), M2: (10, 2), M3: (30, 2)}
TXT = {M1: (8, 25), M2: (10, 25), M3: (30, 25)}

# geometry in nm (dbu 1 nm). From the pcells: ng=1 activ 0..810 wide, poly 340..470, S strip 70..230, D strip
# 580..740; ng=2 activ 0..1320, poly 340..470 and 850..980, S strips 70..230 and 1090..1250, D strip 580..740 (middle).
AW = {1: 810, 2: 1320}        # activ width per ng
NW_ = int(round(WN * 1000)) // NGN    # NMOS activ height (finger width)
WP_ = int(round(WP * 1000)) // NGP    # PMOS activ height (finger width)
AWX = max(AW[NGN], AW[NGP])
PITCH = 1300 if AWX == 810 else AWX + 230   # stage pitch (activ + space >= 0.21; v1: 1300)
GAP = 1400                    # NMOS activ top -> PMOS activ bottom
YP = NW_ + GAP                # PMOS activ bottom
YC = NW_ + 650                # gate pad / Metal2 jumper centre
YR = NW_ + 200                # Metal3 loop-return centre
YB = NW_ + 1000               # poly bridge to a folded device's second gate (bottom; 160 high, 195 above the pad)
XEND = (N - 1) * PITCH + AWX
SRC = {1: [70], 2: [70, 1090]}  # source strip left edges per ng

ly = pya.Layout()
ly.technology_name = "sg13g2"
ly.dbu = 0.001
top = ly.create_cell(NAME)
lid = {}


def box(layer, x1, y1, x2, y2):
    if layer not in lid:
        lid[layer] = ly.layer(*layer)
    top.shapes(lid[layer]).insert(pya.Box(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))


def pin(layer, name, x1, y1, x2, y2):
    box(PIN[layer], x1, y1, x2, y2)
    if TXT[layer] not in lid:
        lid[TXT[layer]] = ly.layer(*TXT[layer])
    top.shapes(lid[TXT[layer]]).insert(pya.Text(name, pya.Trans((x1 + x2) // 2, (y1 + y2) // 2)))


def via_row(layer, x1, x2, yc, size=190, space=220):
    """A row of square cuts centred in x1..x2 at yc."""
    n = max(1, (x2 - x1 + space) // (size + space))
    span = n * size + (n - 1) * space
    x = x1 + (x2 - x1 - span) // 2
    for _ in range(n):
        box(layer, x, yc - size // 2, x + size, yc + size // 2)
        x += size + space


def fet(kind, w, ng, x, y):
    c = ly.create_cell(kind, "SG13_dev", {"w": f"{w}u", "l": f"{L}u", "ng": str(ng)})
    top.insert(pya.CellInstArray(c.cell_index(), pya.Trans(x, y)))


for k in range(N):
    x0 = k * PITCH
    fet("nmos", WN, NGN, x0, 0)
    fet("pmos", WP, NGP, x0, YP)
    # gate: poly from the NMOS to the PMOS, contacted pad on the left
    box(POLY, x0 + 340, NW_, x0 + 470, YP)
    if NGN == 2 or NGP == 2:  # second gate (x 850..980) and a bridge across to the first
        box(POLY, x0 + 850, NW_ if NGN == 2 else YB, x0 + 980, YP if NGP == 2 else YB + 160)
        box(POLY, x0 + 340, YB, x0 + 980, YB + 160)
    box(POLY, x0 + 45, YC - 155, x0 + 470, YC + 155)
    box(CONT, x0 + 115, YC - 80, x0 + 275, YC + 80)
    box(M1, x0 + 40, YC - 155, x0 + 350, YC + 155)
    box(V1, x0 + 100, YC - 95, x0 + 290, YC + 95)
    # drain: N drain strip -> P drain strip, widened at the via
    box(M1, x0 + 580, NW_, x0 + 740, YP)
    box(M1, x0 + 555, YC - 150, x0 + 765, YC + 150)
    box(V1, x0 + 565, YC - 95, x0 + 755, YC + 95)
    # sources: NMOS down into the vg bus, PMOS up into the VDD rail
    for xs in SRC[NGN]:
        box(M1, x0 + xs, -300, x0 + xs + 160, 0)
    for xs in SRC[NGP]:
        box(M1, x0 + xs, YP + WP_, x0 + xs + 160, YP + WP_ + 650)
    # Metal2: gate landing pad, and the output jumper to the next stage's gate
    box(M2, x0 + 95, YC - 145, x0 + 295, YC + 145)
    box(M2, x0 + 560, YC - 145, x0 + 760, YC + 145)
    if k < N - 1:
        box(M2, x0 + 560, YC - 100, x0 + PITCH + 295, YC + 100)
        pin(M2, f"a{k + 2}", x0 + 800, YC - 100, x0 + 1000, YC + 100)

# loop return a1: last drain -> Metal2 stub down to YR -> Metal3 left -> stage 1 gate pad stub
xl = (N - 1) * PITCH
box(M2, xl + 560, YR - 145, xl + 760, YC + 145)
box(V2, xl + 565, YR - 95, xl + 755, YR + 95)
box(M2, 95, YR - 145, 295, YC + 145)
box(V2, 100, YR - 95, 290, YR + 95)
box(M3, 50, YR - 100, xl + 805, YR + 100)
pin(M2, "a1", 95, YC - 100, 295, YC + 100)

# vg bus (Metal1 + Metal2 strap)
X1, X2 = -200, XEND + 200
box(M1, X1, -700, X2, -300)
box(M2, X1, -700, X2, -300)
via_row(V1, X1 + 50, X2 - 50, -500)
pin(M2, "vg", X1, -700, X1 + 400, -300)

# VSS: p+ tap strip, Metal1 rail, Metal2 strap
box(ACT, X1, -1700, X2, -1100)
box(PSD, X1 - 30, -1730, X2 + 30, -1070)
via_row(CONT, X1 + 70, X2 - 70, -1400, size=160, space=180)
box(M1, X1, -1530, X2, -1270)
box(M2, X1, -1530, X2, -1270)
via_row(V1, X1 + 50, X2 - 50, -1400)
pin(M2, "VSS", X1, -1530, X1 + 400, -1270)

# PMOS row: one merged pSD; n-well over the row and the VDD tap
box(PSD, -180, YP - 300, (N - 1) * PITCH + AW[NGP] + 180, YP + WP_ + 300)
yt = YP + WP_ + 600           # n+ tap activ bottom
box(ACT, X1, yt, X2, yt + 600)
via_row(CONT, X1 + 70, X2 - 70, yt + 300, size=160, space=180)
box(M1, X1, yt + 50, X2, yt + 550)
box(M2, X1, yt + 50, X2, yt + 550)
via_row(V1, X1 + 50, X2 - 50, yt + 300)
pin(M2, "VDD", X1, yt + 50, X1 + 400, yt + 550)
box(NW, X1 - 310, YP - 310, X2 + 310, yt + 600 + 310)

top.flatten(-1, True)
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
ly.write(OUT)
bb = top.dbbox()
print(f"{OUT}: {N} stages, NMOS {WN}/{L} um ng={NGN}, PMOS {WP}/{L} um ng={NGP}, cell {bb.width():.2f} x {bb.height():.2f} um")

# LVS reference netlist, same sizes (port order = the simulation subckt's: ring nodes, vg, VDD, VSS).
# M (not X) device lines: the IHP KLayout LVS reader maps only M lines onto its MOS device classes.
ports = [f"a{i + 1}" for i in range(N)] + ["vg", "VDD", "VSS"]
lines = [f"* {NAME}: LVS reference written by layout/gen/ring5.py (stages={N}, wn={WN}, wp={WP}, l={L}, "
         f"ng n/p={NGN}/{NGP})",
         f".subckt {NAME} {' '.join(ports)}"]
for k in range(N):
    a, b = f"a{k + 1}", f"a{(k + 1) % N + 1}"
    lines.append(f"MN{k + 1} {b} {a} vg VSS sg13_lv_nmos w={WN}u l={L}u ng={NGN} m=1")
    lines.append(f"MP{k + 1} {b} {a} VDD VDD sg13_lv_pmos w={WP}u l={L}u ng={NGP} m=1")
lines += [".ends", ""]
os.makedirs(os.path.dirname(REF), exist_ok=True)
open(REF, "w").write("\n".join(lines))
print("wrote", REF)
