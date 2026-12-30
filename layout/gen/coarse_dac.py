#!/usr/bin/env python3
"""Coarse current DAC layout (xschem/coarse_dac.sch), IHP SG13G2 / CMOS5L, Metal1-Metal4.
Written by Claude (Anthropic's AI model), first cut 2026-12-29.

    tools/osic-mac klayout -b -r layout/gen/coarse_dac.py [-rd out=layout/coarse_dac.gds]

Bit array: one NMOS 2/5 um finger per unit; every row is one diffusion, strips vss | drain | vss | drain ...,
so each pair of fingers shares a drain (vg for bit fingers, vb for the diode MD) and every finger is identical; a
finger belongs to a bit only through its gate's Metal2 line. 14 rows x 24 fingers: a dummy at each row end (MDUM,
every terminal on vss), MD in the outer pair of every row (pairs 0 and 10), the 252 bit fingers in the 14 x 18
middle. Bits in common centroid: the 14 x 18 block is mirrored in x and in y, so each bit's 4 x 2^j fingers are
2^j orbits of 4 mirror images (its centroid is the array centre); within one quadrant the 63 places, sorted by
distance from the centre, go to bit 5 - (trailing zeros of their rank 1..63), which interleaves the bits evenly.
Rows alternate up / down (mirrored in y): two rows share one gate channel (7 Metal2 lines g0..g5, vb), two rows
share one drain channel (Metal2 lines vb, vg) and the p+ tap with its vss rail.
Base array: MBASE 120 + MDB 18 fingers of 2/2 um, the same structure (3 rows of 23 pairs, MDB in the 3 middle
pairs of each row), no dummies (no matching need).
Left: the six gate switch pairs (SW / SN, 1/0.13 um, one 2-finger diffusion vbf | g_j | vss each; over the
resistor stack, beside the bit array's lower rows, outputs on Metal4) and Metal3 spines per gate net; right: the vg spine (Metal3, pin at the top edge) and the vss spine (Metal2).
Bottom band: RB (rhigh 0.5 x 462 um as 21 x 22 um in series) and RF (31 um as 2 x 15.5 um) stacked, CF (11 x 10/10
um) and CBB (10 x 10/10 um) MOS-capacitor rows; the base array sits directly over the capacitor rows (2026-12-30). vb, vbb pins at the bottom edge; b0..b5, bn0..bn5 at the left.
Filtered nodes vbf / vbbf stay in the bottom-left, the side away from the ring (which sits on top in ring_dac).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import rdlib  # noqa: E402
from rdlib import ACT, POLY, CONT, M1, V1, M2, V2, M3, V3, M4, PSD  # noqa: E402

G = globals()
NAME = G.get("name", "coarse_dac")
OUT = G.get("out", f"layout/{NAME}.gds")

SPN = 1000                       # left spine pitch (Metal3, 700 wide)
SPW = 700


def tz(n):
    k = 0
    while n % 2 == 0:
        n //= 2
        k += 1
    return k


def bit_rows(R=14, PAIRS=11):
    """Gate net of every finger, row by row (finger 0 and 23 dummies); drain net of every pair."""
    C = 2 * PAIRS                 # active fingers per row (22)
    grid = [[None] * C for _ in range(R)]
    for r in range(R):
        for c in (0, 1, C - 2, C - 1):
            grid[r][c] = "vb"     # MD: outer pairs
    cells = [(r, c) for r in range(R // 2) for c in range(2, C // 2)]     # one quadrant: rows 0-6, cols 2-10
    rc, cc = (R - 1) / 2, (C - 1) / 2
    cells.sort(key=lambda p: ((p[0] - rc) ** 2 + (p[1] - cc) ** 2, p[0], p[1]))
    for n, (r, c) in enumerate(cells, 1):
        g = f"g{5 - tz(n)}"
        for rr, ccc in ((r, c), (R - 1 - r, c), (r, C - 1 - c), (R - 1 - r, C - 1 - c)):
            grid[rr][ccc] = g
    rows = []
    for r in range(R):
        gates = ["DUMMY"] + grid[r] + ["DUMMY"]
        strips = ["vss", "vss"]
        for p in range(PAIRS):
            strips += ["vb" if grid[r][2 * p] == "vb" else "vg", "vss"]
        strips += ["vss"]
        rows.append((strips, gates))
    return rows, grid


def base_rows(R=3, PAIRS=23, MDB_PAIRS=(10, 11, 12)):
    rows = []
    for r in range(R):
        strips, gates = ["vss"], []
        for p in range(PAIRS):
            mdb = p in MDB_PAIRS
            gates += ["vbb", "vbb"] if mdb else ["vbbf", "vbbf"]
            strips += ["vbb" if mdb else "vg", "vss"]
        rows.append((strips, gates))
    return rows


class Array:
    """Rows of one-diffusion NMOS fingers, alternately up (gates above) and down. Lines: gate nets in a shared gate
    channel, drain nets in a shared drain channel with the p+ tap / vss rail in its middle."""

    def __init__(self, c, X0, Y0, rows, W, L, gate_nets, drain_nets, left_x, right_x, vss_x):
        self.c, self.X0, self.W, self.L = c, X0, W, L
        P = L + 380
        self.P = P
        ng = len(rows[0][1])
        self.width = ng * P + 300
        nl, m = len(gate_nets), len(drain_nets)
        Hg = 2100 + 600 * (nl - 1)
        dt = 800 + 700 * (m - 1) + 645          # drain edge -> tap centre
        Hd = 2 * dt
        self.lines = {}                          # net -> list of (y, h)
        self.taps = []
        ya = Y0 + 300 + dt                       # row 0 activ bottom (tap bottom at Y0)
        box = c.box
        xend = X0 + self.width
        for r, (strips, gates) in enumerate(rows):
            up = r % 2 == 0
            s = 1 if up else -1
            ge, de = (ya + W, ya) if up else (ya, ya + W)
            sd = -s
            yr = lambda e, k, d1, d2: (e + k * d1, e + k * d2)
            c.pcell("nmos", {"w": f"{W * len(gates) / 1000:g}u", "l": f"{L / 1000:g}u", "ng": str(len(gates))},
                    X0, ya)
            base_g = ge if up else ge - Hg
            for i, g in enumerate(gates):
                gx = X0 + 340 + P * i
                y1, y2 = yr(ge, s, 0, 530)
                box(POLY, gx, y1, gx + L, y2)
                y1, y2 = yr(ge, s, 300, 460)
                c.cuts(CONT, gx + 150, min(y1, y2), gx + L - 150, max(y1, y2), size=160, space=180)
                y1, y2 = yr(ge, s, 230, 530)
                box(M1, gx + 100, y1, gx + L - 100, y2)
                if g == "DUMMY":            # tie to the outer vss strip
                    xs = X0 + 70 + P * (0 if i == 0 else i + 1)
                    box(M1, xs, ge, xs + 160, ge + s * 530)
                    if i == 0:
                        box(M1, xs, min(y1, y2), gx + 100, max(y1, y2))
                    else:
                        box(M1, gx + L - 100, min(y1, y2), xs + 160, max(y1, y2))
                    continue
                k = gate_nets.index(g)
                yl = base_g + 1050 + 600 * k
                xa = gx + 200 if up else gx + L - 900
                box(M1, xa, ge + s * 230, xa + 290, yl + s * 145)
                c.via(M1, M2, xa, yl - 145, xa + 700, yl + 145)
            for k, n in enumerate(gate_nets):
                yl = base_g + 1050 + 600 * k
                box(M2, left_x[n], yl - 150, xend, yl + 150)
                self.lines.setdefault(n, []).append((yl, 300))
            # drains and sources
            yT = de + sd * dt
            for i, n in enumerate(strips):
                xs = X0 + 70 + P * i
                if n == "vss":
                    box(M1, xs, de, xs + 160, yT)
                else:
                    j = drain_nets.index(n)
                    yd = de + sd * (800 + 700 * j)
                    box(M1, xs, de, xs + 160, yd + sd * 145)
                    c.via(M1, M2, xs + 80 - 350, yd - 145, xs + 80 + 350, yd + 145)
            for j, n in enumerate(drain_nets):
                yd = de + sd * (800 + 700 * j)
                x1, x2 = (left_x[n], xend) if n in left_x else (X0, right_x[n] + SPW)
                box(M2, x1, yd - 200, x2, yd + 200)
                self.lines.setdefault(n, []).append((yd, 400))
            self.tap(X0, yT, vss_x)
            if r + 1 < len(rows):
                ya = ya + W + (Hg if up else Hd)
        self.top = (ya + W + Hg - 1050 + 300) if len(rows) % 2 == 1 else (ya + W + dt + 300)
        self.bottom = Y0

    def tap(self, X0, yT, vss_x):
        c, box = self.c, self.c.box
        box(ACT, X0, yT - 300, X0 + self.width, yT + 300)
        box(PSD, X0 - 30, yT - 330, X0 + self.width + 30, yT + 330)
        c.cuts(CONT, X0 + 100, yT - 80, X0 + self.width - 100, yT + 80, size=160, space=180)
        box(M1, X0, yT - 250, vss_x + 2000, yT + 250)
        c.cuts(V1, vss_x + 50, yT - 200, vss_x + 1950, yT + 200)
        self.taps.append(yT)


def build(ly, name=NAME):
    c = rdlib.Cell(ly, name)
    box = c.box
    bits, grid = bit_rows()
    base = base_rows()
    c.grid = grid

    # ---- x plan
    XB = 1000                    # vbf bus (Metal3)
    XS = 2500                    # switch activ left
    XT = XS + 1700               # switch tap column
    gnets = [f"g{j}" for j in range(6)] + ["vb"]
    XSP = {n: 5600 + SPN * k for k, n in enumerate(gnets)}       # left spines of the bit array
    X0 = XSP["vb"] + SPW + 1000                                 # bit array left
    W_BITS = 24 * 5380 + 300
    XR = X0 + W_BITS                                            # bit / base array right edge
    XVG = XR + 800                                              # vg spine
    XVS = XVG + SPW + 500                                       # vss spine (Metal2, 2 um)
    XEDGE = XVS + 2000
    RX0 = 3500                   # resistor bodies' left end
    LRB, NRB, LRF = 22000, 21, 15500
    CX0 = RX0 + LRB + 410 + 1500                                # MOS-capacitor rows' left
    CX0 = (CX0 + 99) // 100 * 100
    XVBBF = CX0 + 1500           # vbbf spine / Metal4 riser
    XVBB = CX0 + 4000            # vbb spine / Metal4 riser
    W_BASE = 46 * 2380 + 300
    XB0 = XR - W_BASE

    # ---- bottom band: vss bus, resistors, caps
    box(M2, 0, 0, XEDGE, 1000)
    c.pin(M2, "vss", 0, 0, 600, 1000)
    YR0 = 2000
    tys = [YR0 + 1500 * i for i in range(NRB + 2)]
    nodes = ["vbb"] + [f"rb_{i}" for i in range(1, NRB)] + ["vbbf"]
    c.bodies, c.joint_labels = [], []
    for i in range(NRB + 2):
        l = LRB if i < NRB else LRF
        c.pcell("rhigh", {"w": "0.5u", "l": f"{l / 1000:g}u", "b": "0"}, RX0 + l, tys[i], rot=1)
        if i < NRB:
            c.bodies.append(dict(x=RX0, y=tys[i], l=LRB, ends=[nodes[i], nodes[i + 1]]))
    c.bodies += [dict(x=RX0, y=tys[NRB], l=LRF, ends=["vb", "rf_m"]),
                 dict(x=RX0, y=tys[NRB + 1], l=LRF, ends=["rf_m", "vbf"])]
    for i in range(NRB - 1):     # RB joints: right after even segments, left after odd ones
        if i % 2 == 0:
            x1 = RX0 + LRB + 150
        else:
            x1 = RX0 - 410
        box(M1, x1, tys[i] + 20, x1 + 260, tys[i + 1] + 480)
        c.joint_labels.append((M1, nodes[i + 1], x1 + 130, tys[i] + 250))
    xj = RX0 + LRF + 150         # RF joint (right heads)
    box(M1, xj, tys[NRB] + 20, xj + 260, tys[NRB + 1] + 480)
    c.joint_labels.append((M1, "rf_m", xj + 130, tys[NRB] + 250))

    def head_pad(i, side, top):
        """Via stack M1 -> <top> on a resistor head, the pad widened outwards; returns its box."""
        l = LRB if i < NRB else LRF
        y1, y2 = tys[i] + 20, tys[i] + 480
        if side == "L":
            x1, x2 = RX0 - 410 - 440, RX0 - 150
        else:
            x1, x2 = RX0 + l + 150, RX0 + l + 410 + 440
        box(M1, x1, y1, x2, y2)
        c.via(M1, top, x1, y1, x2, y2)
        return x1, y1, x2, y2

    # caps: CF (vbf) then CBB (vbbf), each: tap, activ 10 um, gate bar (Metal1 + Metal2) above
    def cap_row(yT, ng, net):
        Pc = 10380
        wc = ng * Pc + 300
        box(ACT, CX0, yT - 300, CX0 + wc, yT + 300)
        box(PSD, CX0 - 30, yT - 330, CX0 + wc + 30, yT + 330)
        c.cuts(CONT, CX0 + 100, yT - 80, CX0 + wc - 100, yT + 80, size=160, space=180)
        box(M1, CX0, yT - 250, XVS + 2000, yT + 250)
        c.cuts(V1, XVS + 50, yT - 200, XVS + 1950, yT + 200)
        ya = yT + 900
        c.pcell("nmos", {"w": f"{10 * ng}u", "l": "10u", "ng": str(ng)}, CX0, ya)
        for i in range(ng + 1):
            xs = CX0 + 70 + Pc * i
            box(M1, xs, yT, xs + 160, ya)
        yg = ya + 10000
        for i in range(ng):
            gx = CX0 + 340 + Pc * i
            box(POLY, gx, yg, gx + 10000, yg + 530)
            c.cuts(CONT, gx + 150, yg + 300, gx + 10000 - 150, yg + 460, size=160, space=180)
            c.cuts(V1, gx + 150, yg + 285, gx + 10000 - 150, yg + 475)
        box(M1, CX0 + 440, yg + 230, CX0 + 340 + Pc * (ng - 1) + 9900, yg + 530)
        box(M2, CX0 + 440, yg + 230, CX0 + 340 + Pc * (ng - 1) + 9900, yg + 530)
        c.label(M2, net, CX0 + 1000, yg + 380)
        return yg + 230, yg + 530, wc

    cf_y1, cf_y2, _ = cap_row(2000, 11, "vbf")
    cbb_y1, cbb_y2, _ = cap_row(cf_y2 + 1500, 10, "vbbf")
    # 2026-12-30 (Matt's review: too much vertical space between the three blocks): the base array starts just over
    # the capacitor rows (it lies right of the resistor stack, so it need not clear it), and the switches stay over
    # the resistor stack at the left edge, beside the bit array's lower rows, their outputs on Metal4 to the spines.
    res_top = tys[-1] + 700 + 1500       # over the resistor stack (left: x < 27 um)
    cap_top = cbb_y2 + 1500              # over the capacitor rows (right)

    # ---- base array, then the bit array
    vss_x = XVS
    base_arr = Array(c, XB0, cap_top, base, 2000, 2000, ["vbbf", "vbb"], ["vbb", "vg"],
                           {"vbbf": XVBBF, "vbb": XVBB}, {"vg": XVG}, vss_x)
    sw_y = [res_top + 1500 + 3600 * j for j in range(6)]        # switches: left edge, over the resistor stack
    bit_y0 = max(base_arr.top, res_top) + 1500
    bit_arr = Array(c, X0, bit_y0, bits, 2000, 5000, gnets, ["vb", "vg"], XSP, {"vg": XVG}, vss_x)

    # ---- spines
    def spine(x, net, lines, y_lo=None, y_hi=None, layer=M3):
        ys = [y for y, h in lines]
        lo = min(ys) - 150 if y_lo is None else y_lo
        hi = max(ys) + 150 if y_hi is None else y_hi
        box(layer, x, lo, x + SPW, hi)
        for y, h in lines:
            c.via(M2, M3, x, y - h // 2, x + SPW, y + h // 2)
        return lo, hi

    # switches (bottom one over the resistor stack, upwards); their g lines join the spines on Metal4
    sw_ext = {}
    for j, y0 in enumerate(sw_y):
        c.pcell("nmos", {"w": "2u", "l": "0.13u", "ng": "2"}, XS, y0)
        # f0 (SW, gate b_j) up to a pad, f1 (SN, gate bn_j) down
        box(POLY, XS + 340, y0 + 1000, XS + 470, y0 + 1300)
        box(POLY, XS + 255, y0 + 1300, XS + 555, y0 + 2000)
        c.cuts(CONT, XS + 325, y0 + 1370, XS + 485, y0 + 1930, size=160, space=180)
        c.via(M1, M2, XS + 255, y0 + 1300, XS + 555, y0 + 2000)
        box(M2, 0, y0 + 1450, XS + 555, y0 + 1850)
        c.pin(M2, f"b{j}", 0, y0 + 1450, 600, y0 + 1850)
        box(POLY, XS + 850, y0 - 300, XS + 980, y0)
        box(POLY, XS + 765, y0 - 1000, XS + 1065, y0 - 300)
        c.cuts(CONT, XS + 835, y0 - 930, XS + 995, y0 - 370, size=160, space=180)
        c.via(M1, M2, XS + 765, y0 - 1000, XS + 1065, y0 - 300)
        box(M2, 0, y0 - 850, XS + 1065, y0 - 450)
        c.pin(M2, f"bn{j}", 0, y0 - 850, 600, y0 - 450)
        # s0 = vbf (left, Metal2 to the vbf bus), s1 = g_j (Metal2 to its spine), s2 = vss (Metal1 to the tap)
        box(M1, XS - 60, y0, XS + 230, y0 + 1000)
        c.via(M1, M2, XS - 60, y0 + 150, XS + 230, y0 + 850)
        box(M2, XB, y0 + 150, XS + 230, y0 + 850)
        c.via(M2, M3, XB, y0 + 150, XB + SPW, y0 + 850)
        box(M1, XS + 515, y0, XS + 805, y0 + 1000)
        c.via(M1, M4, XS + 515, y0 + 150, XS + 805, y0 + 850)
        # g_j on Metal4 over the other spines (the bit array's Metal2 gate lines start at their spines and run right)
        box(M4, XS + 515, y0 + 300, XSP[f"g{j}"] + SPW, y0 + 700)
        c.via(M3, M4, XSP[f"g{j}"], y0 + 300, XSP[f"g{j}"] + SPW, y0 + 700)
        sw_ext[f"g{j}"] = (y0 + 300, y0 + 700)
        box(M1, XS + 1090, y0 + 200, XT + 300, y0 + 800)
        c.label(M2, f"g{j}", XS + 660, y0 + 500)
    ysw_lo, ysw_hi = sw_y[0] - 1300, sw_y[-1] + 2300
    box(ACT, XT, ysw_lo, XT + 600, ysw_hi)
    box(PSD, XT - 30, ysw_lo - 30, XT + 630, ysw_hi + 30)
    c.cuts(CONT, XT + 220, ysw_lo + 100, XT + 380, ysw_hi - 100, size=160, space=180)
    box(M1, XT + 50, ysw_lo, XT + 550, ysw_hi)
    # the switch tap's vss: Metal1 down to the bit array's bottom vss rail, which runs left to here
    y_rail0 = bit_arr.taps[0]
    box(M1, XT + 50, y_rail0 - 250, XT + 550, ysw_lo)
    box(M1, XT + 50, y_rail0 - 250, X0, y_rail0 + 250)

    for n in gnets[:6]:
        lo, hi = spine(XSP[n], n, bit_arr.lines[n])
        box(M3, XSP[n], min(lo, sw_ext[n][0]), XSP[n] + SPW, max(hi, sw_ext[n][1]))
    # vb spine: bit array lines, down to the vb pin at the bottom edge; RF's vb head joins it on Metal4
    vb_lo, vb_hi = spine(XSP["vb"], "vb", bit_arr.lines["vb"], y_lo=0)
    c.pin(M3, "vb", XSP["vb"], 0, XSP["vb"] + SPW, 600)
    x1, y1, x2, y2 = head_pad(NRB, "L", M4)
    box(M4, x1, y1, XSP["vb"] + SPW, y2)
    c.via(M3, M4, XSP["vb"], y1, XSP["vb"] + SPW, y2)
    # vbf: RF's vbf head (Metal3) and CF's gate bar (Metal4 trunk) to the vbf bus, up to the switches
    x1, y1, x2, y2 = head_pad(NRB + 1, "L", M3)
    box(M3, XB, y1, x2, y2)
    yv = (cf_y1 + cf_y2) // 2
    c.via(M2, M4, CX0 + 500, cf_y1, CX0 + 1200, cf_y2)
    box(M4, XB, cf_y1 - 100, CX0 + 1200, cf_y2 + 100)
    c.via(M3, M4, XB, cf_y1 - 100, XB + SPW, cf_y2 + 100)
    box(M3, XB, cf_y1 - 100, XB + SPW, sw_y[-1] + 850)
    # vbbf: RB's last head -> Metal4 -> riser at XVBBF: down to CBB's gate bar, up to the base array's vbbf spine
    x1, y1, x2, y2 = head_pad(NRB - 1, "R", M4)
    box(M4, x1, y1, XVBBF + SPW, y2)
    blo, bhi = spine(XVBBF, "vbbf", base_arr.lines["vbbf"])
    box(M4, XVBBF, cbb_y1, XVBBF + SPW, blo + 600)
    c.via(M2, M4, XVBBF, cbb_y1, XVBBF + SPW, cbb_y2)
    c.via(M3, M4, XVBBF, blo, XVBBF + SPW, blo + 600)
    # vbb: pin at the bottom edge (Metal4), RB's first head, up to the base array's vbb spine
    blo2, bhi2 = spine(XVBB, "vbb", base_arr.lines["vbb"])
    x1, y1, x2, y2 = head_pad(0, "L", M4)
    box(M4, x1, y1, XVBB + SPW, y2)
    box(M4, XVBB, 0, XVBB + SPW, blo2 + 600)
    c.via(M3, M4, XVBB, blo2, XVBB + SPW, blo2 + 600)
    c.pin(M4, "vbb", XVBB, 0, XVBB + SPW, 600)
    # vg spine: base + bit lines, up to the top edge (pin)
    ytop = bit_arr.top + 1000
    spine(XVG, "vg", base_arr.lines["vg"] + bit_arr.lines["vg"], y_hi=ytop)
    c.pin(M3, "vg", XVG, ytop - 600, XVG + SPW, ytop)
    # vss spine (Metal2, 2 um): bottom bus to the top
    box(M2, XVS, 0, XVS + 2000, ytop)
    c.pin(M2, "vss", XVS, ytop - 600, XVS + 2000, ytop)
    c.info = dict(XVG=XVG, XVS=XVS, ytop=ytop, XEDGE=XEDGE, bit_top=bit_arr.top)
    return c


if __name__ == "__main__":
    ly = rdlib.new_layout()
    c = build(ly)
    rdlib.write(c, OUT)
    rdlib.write_bodies(c, NAME)
    for r in range(14):
        print(" ".join(f"{x[1:] if x != 'vb' else 'D':>1}" for x in c.grid[r]))
