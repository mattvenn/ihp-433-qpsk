#!/usr/bin/env python3
"""Ring VCO + clock tap layout (xschem/ring_vco.sch), IHP SG13G2 / CMOS5L, Metal1-Metal4.
Written by Claude (Anthropic's AI model), first cut 2026-12-29. Ring core reused from layout/gen/ring5.py (Matt's
folded-PMOS layout, extracted 1 % faster than the schematic), unchanged in geometry; the clock tap is new.

    tools/osic-mac klayout -b -r layout/gen/ring_vco.py [-rd ccl=<nm>] [-rd out=layout/ring_vco.gds]

Floorplan (x left to right): ring core (5 stages, as ring5.py, nodes n1..n5) | Cc (interdigitated Metal1-3 comb,
n1 on the left spine, g1 on the right) | RFB | B1 B2 B3 B4b B4a (inverters, PMOS row over NMOS row, one poly bar per
stage in the gap, gate contact left of the device). RFB (rhigh 0.5 x 12 um) as five vertical 2.4 um segments in
series between the comb and B1, inside the cell (2026-12-30; was 2 x 6 um hanging below the VSS rail). ck leaves at the right edge (Metal2), ck4 at the top edge (Metal4), vg / vdd / vss at the left edge
(Metal2). The B4a input o3 runs on Metal3 under B4b.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import rdlib  # noqa: E402
from rdlib import ACT, POLY, CONT, M1, V1, M2, V2, M3, M4, PSD, NW  # noqa: E402

G = globals()
CCL = int(G.get("ccl", 830))         # Cc finger overlap length (nm), set from the extraction (9 fF target)
NAME = G.get("name", "ring_vco")
OUT = G.get("out", f"layout/{NAME}.gds")

# ---- ring core geometry (ring5.py, foldp=1, foldn=0)
N, WN, WP, L = 5, 2.5, 5.0, 0.13
NGP, NGN = 2, 1
AW = {1: 810, 2: 1320}
NW_, WP_ = 2500, 2500
PITCH = AW[2] + 230
GAP = 1400
YP, YC, YR, YB = NW_ + GAP, NW_ + 650, NW_ + 200, NW_ + 1000
XEND = (N - 1) * PITCH + AW[2]
X1 = -200
yt = YP + WP_ + 600                    # n+ well tap bottom


def build(ly, name=NAME, tp=""):
    """tp: prefix for the tap's internal net labels (g1, o1-o3, rfb_m), so they cannot clash in a bigger cell."""
    c = rdlib.Cell(ly, name)
    box = c.box

    def fet(kind, w, ng, x, y):
        c.pcell(kind, {"w": f"{w:g}u", "l": f"{L}u", "ng": str(ng)}, x, y)

    # ======== ring core (as ring5.py)
    for k in range(N):
        x0 = k * PITCH
        fet("nmos", WN, NGN, x0, 0)
        fet("pmos", WP, NGP, x0, YP)
        box(POLY, x0 + 340, NW_, x0 + 470, YP)
        box(POLY, x0 + 850, YB, x0 + 980, YP)
        box(POLY, x0 + 340, YB, x0 + 980, YB + 160)
        box(POLY, x0 + 45, YC - 155, x0 + 470, YC + 155)
        box(CONT, x0 + 115, YC - 80, x0 + 275, YC + 80)
        box(M1, x0 + 40, YC - 155, x0 + 350, YC + 155)
        box(V1, x0 + 100, YC - 95, x0 + 290, YC + 95)
        box(M1, x0 + 580, NW_, x0 + 740, YP)
        box(M1, x0 + 555, YC - 150, x0 + 765, YC + 150)
        box(V1, x0 + 565, YC - 95, x0 + 755, YC + 95)
        box(M1, x0 + 70, -300, x0 + 230, 0)
        for xs in (70, 1090):
            box(M1, x0 + xs, YP + WP_, x0 + xs + 160, YP + WP_ + 650)
        box(M2, x0 + 95, YC - 145, x0 + 295, YC + 145)
        box(M2, x0 + 560, YC - 145, x0 + 760, YC + 145)
        c.label(M2, f"n{k + 2 if k < N - 1 else 1}", x0 + 660, YC)
        if k < N - 1:
            box(M2, x0 + 560, YC - 100, x0 + PITCH + 295, YC + 100)
    xl5 = (N - 1) * PITCH
    box(M2, xl5 + 560, YR - 145, xl5 + 760, YC + 145)
    box(V2, xl5 + 565, YR - 95, xl5 + 755, YR + 95)
    box(M2, 95, YR - 145, 295, YC + 145)
    box(V2, 100, YR - 95, 290, YR + 95)
    box(M3, 50, YR - 100, xl5 + 805, YR + 100)
    # vg bus (Metal1 + Metal2) under the ring only
    box(M1, X1, -700, XEND + 200, -300)
    box(M2, X1, -700, XEND + 200, -300)
    c.cuts(V1, X1 + 50, -650, XEND + 150, -350)
    c.pin(M2, "vg", X1, -700, X1 + 400, -300)
    box(PSD, -180, YP - 300, xl5 + AW[2] + 180, YP + WP_ + 300)

    # ======== Cc: interdigitated comb on Metal1-3, n1 left spine, g1 right spine
    xl = XEND + 580
    xr = xl + 300 + 220 + CCL + 220 + 300
    ny0, ny1 = 0, 6400
    for m in (M1, M2, M3):
        box(m, xl, ny0, xl + 300, ny1)
        box(m, xr - 300, ny0, xr, ny1)
        y, k = ny0, 0
        while y + 200 <= ny1:
            if k % 2 == 0:
                box(m, xl, y, xr - 300 - 220, y + 200)
            else:
                box(m, xl + 300 + 220, y, xr, y + 200)
            y += 420
            k += 1
    for xa in (xl, xr - 300):
        for yv in range(ny0 + 300, ny1 - 300, 900):
            box(V1, xa + 55, yv, xa + 245, yv + 190)
            box(V2, xa + 55, yv, xa + 245, yv + 190)
    box(M2, xl5 + 560, YC - 100, xl + 300, YC + 100)       # n1 from stage 5's drain
    c.label(M2, tp + "g1", xr - 150, YC)

    # ======== clock tap inverters
    stages = [("B1", 1.5, 1, 3.0, 2, "g1", "o1"),   # B1 x3 (2026-12-29 tap sweep, sim/vco/tap_sweep.py)
               ("B2", 2.0, 1, 4.0, 2, "o1", "o2"),
              ("B3", 8.0, 4, 16.0, 8, "o2", "o3"), ("B4b", 8.0, 4, 16.0, 8, "o3", "ck4"),
              ("B4a", 9.2, 4, 18.4, 8, "o3", "ck")]
    # RFB column (below) between the comb and B1: 5 vertical rhigh segments at RP pitch, first body at xr + 450
    RP, RN = 1350, 5
    rtx = [xr + 450 + RP * i for i in range(RN)]
    x0 = rtx[-1] + 1300
    info = {}
    prev_out = None
    for nm_, wn, ngn, wp, ngp, gin, out in stages:
        ng = max(ngn, ngp)
        aw = 810 + 510 * (ng - 1)
        fn = int(round(wn * 1000 / ngn))
        fp = int(round(wp * 1000 / ngp))
        fet("nmos", wn, ngn, x0, 0)
        fet("pmos", wp, ngp, x0, YP)
        # poly bar in the gap, N gates up and P gates down into it, gate contact left of the device
        box(POLY, x0 - 330, YC - 320, x0 + 470 + 510 * (ng - 1), YC + 320)
        for i in range(ngn):
            box(POLY, x0 + 340 + 510 * i, fn, x0 + 470 + 510 * i, YC)
        for i in range(ngp):
            box(POLY, x0 + 340 + 510 * i, YC, x0 + 470 + 510 * i, YP)
        box(CONT, x0 - 260, YC - 250, x0 - 100, YC - 90)
        box(CONT, x0 - 260, YC + 90, x0 - 100, YC + 250)
        box(M1, x0 - 310, YC - 360, x0 - 50, YC + 360)
        box(V1, x0 - 275, YC - 305, x0 - 85, YC - 115)
        box(V1, x0 - 275, YC + 115, x0 - 85, YC + 305)
        box(M2, x0 - 300, YC - 360, x0 - 60, YC + 360)
        # drains: N strips up, P strips down to a Metal1 bar in the gap; output via on the last drain strip
        dn = [x0 + 70 + 510 * i for i in range(1, ngn + 1, 2)]
        dp = [x0 + 70 + 510 * i for i in range(1, ngp + 1, 2)]
        for xs in dn:
            box(M1, xs, fn, xs + 160, YC + 150)
        for xs in dp:
            box(M1, xs, YC - 150, xs + 160, YP)
        ds = sorted(set(dn + dp))
        box(M1, ds[0] - 25, YC - 150, ds[-1] + 185, YC + 150)
        xd = ds[-1] + 80                      # drain strip centre of the output via
        box(M1, xd - 145, YC - 360, xd + 145, YC + 360)
        box(V1, xd - 95, YC - 305, xd + 95, YC - 115)
        box(V1, xd - 95, YC + 115, xd + 95, YC + 305)
        box(M2, xd - 145, YC - 360, xd + 145, YC + 360)
        c.label(M2, out if out in ("ck", "ck4") else tp + out, xd, YC)
        # sources: N strips down to the VSS rail, P strips up to the VDD rail
        for i in range(0, ngn + 1, 2):
            xs = x0 + 70 + 510 * i
            box(M1, xs, -1270, xs + 160, 0)
        for i in range(0, ngp + 1, 2):
            xs = x0 + 70 + 510 * i
            box(M1, xs, YP + fp, xs + 160, yt + 50)
        info[nm_] = dict(x0=x0, aw=aw, xd=xd, fn=fn, fp=fp)
        if prev_out is not None and gin == prev_out:
            box(M2, info[prev]["xd"], YC - 100, x0 - 60, YC + 100)
        prev, prev_out = nm_, out
        x0 += aw + 700
    XR = x0 - 700 + 600
    tap0, tapl = info["B1"]["x0"], info["B4a"]["x0"] + info["B4a"]["aw"]
    box(PSD, tap0 - 180, YP - 300, tapl + 180, YP + 2300 + 300)
    # g1: comb right spine -> B1 gate pad
    box(M2, xr - 300, YC - 100, info["B1"]["x0"] - 60, YC + 100)
    # o3 -> B4a on Metal3 under B4b (stubs down from B3's output pad and B4a's gate pad)
    for xa in (info["B3"]["xd"], info["B4a"]["x0"] - 180):
        box(M2, xa - 145, 2100, xa + 145, YC)
        c.via(M2, M3, xa - 350, 2100, xa + 350, 2500)
    box(M3, info["B3"]["xd"] - 350, 2100, info["B4a"]["x0"] + 170, 2500)
    # ck4: B4b output up to the top edge on Metal4
    xd = info["B4b"]["xd"]
    ytop = yt + 600 + 310
    c.via(M2, M4, xd - 350, YC - 360, xd + 350, YC + 360)
    box(M4, xd - 350, YC - 360, xd + 350, ytop)
    c.pin(M4, "ck4", xd - 350, ytop - 600, xd + 350, ytop)
    # ck: B4a output to the right edge on Metal2
    xd = info["B4a"]["xd"]
    box(M2, xd, YC - 200, XR, YC + 200)
    c.pin(M2, "ck", XR - 500, YC - 200, XR, YC + 200)

    # ======== RFB: rhigh 0.5 x 12 um as 5 x 2.4 um in series, a vertical meander inside the cell between the comb
    # (g1) and B1 (o1), under the gap between the n-well and the VSS tap (2026-12-30, Matt's review: no resistor
    # hanging off the bottom). Was 2 x 6 um horizontal below the VSS rail (and 2 x 12 um before the tap sweep).
    # The comb's g1 spine (Metal1-3, full height) stands between the ring's n1 fingers and the resistor.
    lr, ty = 2400, -80                       # EXTBlock -690..2930: 0.38 um over the tap's pSD, 0.67 um under the PMOS pSD
    rnet = [tp + "g1"] + [tp + f"rfb_m{i}" for i in range(1, RN)] + [tp + "o1"]
    c.bodies, c.joint_labels = [], []
    for i, tx in enumerate(rtx):
        c.pcell("rhigh", {"w": "0.5u", "l": f"{lr / 1000:g}u", "b": "0"}, tx, ty)
        c.bodies.append(dict(x=tx, y=ty, l=lr, ends=[rnet[i], rnet[i + 1]], vertical=True))
    hb = (ty - 410, ty - 150)                # head pads (Metal1) at the bottom and the top
    ht = (ty + lr + 150, ty + lr + 410)
    for i in range(RN - 1):                  # joints: tops after even segments, bottoms after odd ones
        y1, y2 = ht if i % 2 == 0 else hb
        box(M1, rtx[i] + 20, y1, rtx[i + 1] + 480, y2)
        c.joint_labels.append((M1, rnet[i + 1], (rtx[i] + rtx[i + 1]) // 2 + 250, (y1 + y2) // 2))
    # g1: segment 0's bottom head along to the comb's right spine (Metal1), up into it
    box(M1, xr - 300, hb[0], rtx[0] + 480, hb[1])
    box(M1, xr - 300, hb[0], xr, ny0 + 100)
    # o1: the last segment's top head (Metal1 pad widened, via stack to Metal3) -> Metal3 -> B1's output pad
    xo = info["B1"]["xd"]
    yp2 = YC - 100 - 220                     # pad top: 0.22 um under the g1 Metal2 line
    box(M1, rtx[-1] - 100, ht[0], rtx[-1] + 600, yp2)
    c.via(M1, M3, rtx[-1] - 100, ht[0], rtx[-1] + 600, yp2)
    box(M3, rtx[-1] - 100, ht[0], xo + 350, yp2)
    box(M3, xo - 350, ht[0], xo + 350, YC - 360)
    c.via(M2, M3, xo - 145, YC - 360, xo + 145, YC + 360)

    # ======== supplies: VSS tap + rail along the whole cell, VDD well tap + rail, one n-well
    box(ACT, X1, -1700, XR, -1100)
    box(PSD, X1 - 30, -1730, XR + 30, -1070)
    c.cuts(CONT, X1 + 70, -1450, XR - 70, -1350, size=160, space=180)
    box(M1, X1, -1530, XR, -1270)
    box(M2, X1, -1530, XR, -1270)
    c.cuts(V1, X1 + 50, -1495, XR - 50, -1305)
    c.pin(M2, "vss", X1, -1530, X1 + 400, -1270)
    box(ACT, X1, yt, XR, yt + 600)
    c.cuts(CONT, X1 + 70, yt + 220, XR - 70, yt + 380, size=160, space=180)
    box(M1, X1, yt + 50, XR, yt + 550)
    box(M2, X1, yt + 50, XR, yt + 550)
    c.cuts(V1, X1 + 50, yt + 205, XR - 50, yt + 395)
    c.pin(M2, "vdd", X1, yt + 50, X1 + 400, yt + 550)
    box(NW, X1 - 310, YP - 310, XR + 310, yt + 600 + 310)
    return c, XR


if __name__ == "__main__":
    ly = rdlib.new_layout()
    c, _ = build(ly)
    rdlib.write(c, OUT)
    rdlib.write_bodies(c, NAME)
