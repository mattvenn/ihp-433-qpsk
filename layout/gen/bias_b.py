#!/usr/bin/env python3
"""Bias reference B layout (cell bias_b), IHP SG13G2 / CMOS5L, Metal1-Metal4. First cut by Claude (Anthropic's AI
model), 2026-12-29, for Matt to review. Helpers and routing scheme: layout/gen/biaslay.py.

    tools/osic-mac klayout -b -r layout/gen/bias_b.py
writes layout/bias_b.gds and layout/ref/bias_b.spice (LVS reference from build/xschem/bias_ref_b.spice; run
tools/osic-mac python3 xschem/gen/check.py --no-mutants first so the netlist is current).

Floorplan (v3, 2026-12-30, after Matt's review: resistors moved from the bottom left to the bottom right, beside
the NMOS stack, block shrunk). x: signal-column channel | devices | vdd, vss straps; bottom to top:
  lower section, side by side:
    left (NMOS stack)  small start-up NMOS MS2, MS5 (2 x 2/0.13), MS3, MS6 (0.5/0.13)
                       N0  MA (10 x 2/1) and MB (10 x 2/0.5)
                       N1  MN1 : MN2 (1 : 4, 2/4 um fingers) as D M2 M2 M1 M2 M2 D, one island per finger
    vss spine          a vertical Metal4 vss column between the stack and the resistors (the stack's vss lands on it,
                       so no vss track crosses the resistors); joined to the vss strap by the resistors' bottom vss track
    right (resistors)  R1 (6 x rppd 0.5 x 16 um) and RC (11 x 0.5 x 16 um) interleaved, common centroid, a dummy at
                       each end: D [B A B B A B A B] B [B A B A B B A B] D   (A = R1, B = RC); right edge flush with
                       the PMOS array's; nr and xc leave on bottom tracks that run under the stack to the left channel
  P0..P3     PMOS 2/4 um fingers (core mirrors MP1 MP2 MPB MPA + summing copies), 4 rows, see PROWS
  top        MS1, MS4 (PMOS 0.15/40 start-up pull-ups)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from biaslay import (ACT, CONT, M1, M2, M3, M4, NW, POLY, PSD, PADW, PADH, COLW, Band, Lay, ref_from_xschem)  # noqa: E402

G = globals()
OUT = G.get("out", "layout/bias_b.gds")
REF = G.get("ref", "layout/ref/bias_b.spice")
XS = G.get("xs", "build/xschem/bias_ref_b.spice")
MUT = G.get("mutant", "")          # mutation test (must fail LVS): "gate" puts MS5's gate on n1 (not yc); "size" MA L 1.2 um

lay = Lay("bias_b")

# ---------------------------------------------------------------- columns
SIG = ["icp_ref", "hv_ref", "vb", "vbb", "n2", "zc", "n1", "yc", "x", "sc", "nr", "xc"]
for i, n in enumerate(SIG):
    lay.col[n] = (600 + i * 1200, COLW)
X0 = 600 + len(SIG) * 1200 + 600          # devices start here

# ---------------------------------------------------------------- resistors (bottom right)
P_PITCH = 4000 + 380                       # PMOS 2/4 finger pitch (Band: L + 380)
P_XMAX = X0 + 600 + 22 * P_PITCH + 300     # right end of the widest PMOS row (22 gates, the middle row); asserted below
RL, RPITCH = 16.0, 1400
ORDER = "D" + "BABBABAB" + "B" + "BABABBAB" + "D"
assert ORDER.count("A") == 6 and ORDER.count("B") == 11
Y_R = 4000                                 # resistor body bottom
L_ = int(RL * 1000)
XRES = P_XMAX - 400 - (len(ORDER) - 1) * RPITCH - 900   # so that x_r2 (rail right end) = P_XMAX
SPX = XRES - 1400                          # vss spine (Metal4) between the NMOS stack and the resistors
lay.col["vssL"] = (SPX, 1200)
xs = [XRES + 400 + i * RPITCH for i in range(len(ORDER))]
for x in xs:
    lay.rppd(0.5, RL, x, Y_R)
cx = [x + 250 for x in xs]
yb_head, yt_head = Y_R - 280, Y_R + L_ + 280   # head contact centres


def chain(kind, start, end):
    """Series chain of the segments of one kind, left to right: links alternate top / bottom.
    Returns ({(seg index, 'T'|'B'): net})."""
    idx = [i for i, k in enumerate(ORDER) if k == kind]
    ends = {}
    ends[(idx[0], "B")] = start
    for j in range(len(idx) - 1):
        side = "T" if j % 2 == 0 else "B"
        ends[(idx[j], side)] = ends[(idx[j + 1], side)] = f"{ {'A': 'r1', 'B': 'rc'}[kind]}_{j + 1}"   # schematic names
    last_side = "T" if (len(idx) - 1) % 2 == 0 else "B"
    ends[(idx[-1], last_side)] = end
    return ends


ends = {**chain("A", "nr", "vss"), **chain("B", "xc", "vss")}
for i, k in enumerate(ORDER):
    if k == "D":
        ends[(i, "T")] = ends[(i, "B")] = "vss"


def assign(side):
    """Left-edge track assignment of one channel (top or bottom). Column-bound nets extend to their side."""
    iv = {}
    for (i, s), net in ends.items():
        if s != side:
            continue
        a = iv.setdefault(net, [cx[i], cx[i]])
        a[0], a[1] = min(a[0], cx[i]), max(a[1], cx[i])
    for net in iv:
        if net in ("nr", "xc"):
            iv[net][0] = -1e9
        if net == "vss":
            iv[net][1] = 1e9
            if side == "B":
                iv[net][0] = min(iv[net][0], SPX)     # the bottom vss track also runs left to the spine
    tracks = []
    out = {}
    for net, (a, b) in sorted(iv.items(), key=lambda kv: kv[1][0]):
        for t, last in enumerate(tracks):
            if last + PADW + 300 <= a:
                tracks[t] = b
                out[net] = t
                break
        else:
            tracks.append(b)
            out[net] = len(tracks) - 1
    return out


tb, tt = assign("B"), assign("T")
Y_VSSB = yb_head - 650 - tb["vss"] * 510   # bottom vss track: joins the spine to the vss strap
lay.track("vss", SPX, Y_VSSB)
lay.cuts((49, 0), SPX, Y_VSSB)            # via3 onto the spine
lay.colpts.setdefault("vssL", []).append(Y_VSSB)
Y_NRXC = max(yb_head - 650 - tb[n] * 510 for n in ("nr", "xc"))   # highest track that runs under the stack
LOCAL = [n for n in set(ends.values()) if n not in ("nr", "xc", "vss")]
for (i, s), net in ends.items():
    if s == "T":
        y = yt_head + 650 + tt[net] * 510
        lay.box(M1, cx[i] - 230, yt_head - 150, cx[i] + 230, yt_head + 150)
        lay.box(M1, cx[i] - 150, yt_head, cx[i] + 150, y)
    else:
        y = yb_head - 650 - tb[net] * 510
        lay.box(M1, cx[i] - 230, yb_head - 150, cx[i] + 230, yb_head + 150)
        lay.box(M1, cx[i] - 150, y, cx[i] + 150, yb_head)
    lay.land(net, cx[i], y)
    if net in LOCAL:
        lay.text(M3, net, cx[i], y)
BODIES = [dict(x=xs[i], y=Y_R, ends=[ends[(i, "B")], ends[(i, "T")]]) for i in range(len(ORDER))]
y_rbot = yb_head - 650 - (max(tb.values()) + 1) * 510
y_rtop = yt_head + 650 + max(tt.values()) * 510 + 150
# substrate taps: a p+ rail under the bottom tracks and one over the top tracks, both on vss
x_r2 = xs[-1] + 900
assert x_r2 == P_XMAX


def ptap_rail(x1, x2, yc, net="vss"):
    lay.box(ACT, x1, yc - 200, x2, yc + 200)
    lay.box(PSD, x1 - 180, yc - 380, x2 + 180, yc + 380)
    lay.cuts(CONT, (x1 + x2) / 2, yc, n=max(1, int((x2 - x1 - 140 + 180) // 340)), size=160, space=180)
    lay.box(M1, x1, yc - 250, x2, yc + 250)
    lay.bus(net, M1, x2 - 250, yc)


ptap_rail(XRES, x_r2, y_rbot - 300)
ptap_rail(XRES, x_r2, y_rtop + 450)
y_res_top = y_rtop + 450 + 380             # top of the resistors' upper tap rail (p+ implant)
# the NMOS stack starts so that its lowest Metal3 (the tap rail's via pad on the spine, y_cur + 1000) sits one track
# pitch above the nr / xc tracks that run under it and the bottom vss track
y_cur = max(Y_NRXC, Y_VSSB) + 510 - 1000

# ---------------------------------------------------------------- small start-up NMOS (L = 0.13)
UP = ["n2", "zc", "x", "sc", "n1", "yc"]
DN = ["vssL", "n1"]
WS = 2000
y_sa = y_cur + 2700                                       # activ bottom of the small devices
up_y = {n: y_sa + WS + 1000 + i * 510 for i, n in enumerate(UP)}
dn_y = {n: y_sa - 600 - i * 510 for i, n in enumerate(DN)}
assert min(dn_y.values()) - 150 >= y_cur + 1250 + 180
SMALL = [  # name, w per finger, ng, d, g, s
    ("MS2", 2.0, 2, "x", "n1", "vssL"),
    ("MS3", 0.5, 1, "n2", "x", "n1"),
    ("MS5", 2.0, 2, "sc", "yc" if MUT != "gate" else "n1", "vssL"),
    ("MS6", 0.5, 1, "zc", "sc", "vssL"),
]
x = X0 + 1200
for name, wf, ng, d, gnet, s in SMALL:
    W = int(wf * 1000)
    ya = y_sa + (WS - W) / 2 if W < WS else y_sa
    lay.fet("nmos", wf * ng, 0.13, ng, x, ya)
    strips = [x + 150 + j * 510 for j in range(ng + 1)]
    for j, sx in enumerate(strips):
        if j % 2 == 1 or ng == 1 and j == 1:      # drain
            yt = up_y[d]
            lay.box(M1, sx - 150, ya + W - 100, sx + 150, yt)
            lay.land(d, sx, yt)
        else:                                       # source
            yt = dn_y[s]
            lay.box(M1, sx - 150, yt, sx + 150, ya + 100)
            lay.land(s, sx, yt)
    # gates: poly up to a bar, bar to a contacted pad at the left
    yb1, yb2 = ya + W + 200, ya + W + 500
    gx = x - 450
    for j in range(ng):
        g1 = x + 340 + j * 510
        lay.box(POLY, g1, ya + W, g1 + 130, yb2)
    lay.box(POLY, gx - 350, yb1, x + 340 + (ng - 1) * 510 + 130, yb2)
    ygc = (yb1 + yb2) / 2
    lay.cuts(CONT, gx, ygc, n=2, size=160, space=180)
    lay.box(M1, gx - 350, ygc - 150, gx + 350, ygc + 150)
    lay.box(M1, gx - 150, ygc, gx + 150, up_y[gnet])
    lay.land(gnet, gx, up_y[gnet])
    x = strips[-1] + 2600
x_small2 = x
ptap_rail(X0, x_small2, y_cur + 1000, net="vssL")        # tap rail under the small devices' bottom tracks
y_cur = max(up_y.values()) + 150

# ---------------------------------------------------------------- NMOS bands
y_n0 = y_cur + 270 + 630
ma = dict(kind="nmos", l=1.0 if MUT != "size" else 1.2, ng=10, diff=["vssL" if j % 2 == 0 else "yc" for j in range(11)], gates=[("xc", "T")] * 10)
mb = dict(kind="nmos", l=0.5, ng=10, diff=["xc" if j % 2 == 0 else "zc" for j in range(11)], gates=[("yc", "B")] * 10,
          gap=1200)
n0 = Band(lay, X0 + 600, y_n0, [ma, mb], ["vssL", "yc", "xc", "zc"], tap="p", rail_net="vssL")

y_n1 = n0.top + 900
dmy = dict(kind="nmos", l=4.0, ng=1, diff=["vssL", "vssL"], gates=[("rail", "T")])
m2 = dict(kind="nmos", l=4.0, ng=1, diff=["nr", "n2"], gates=[("n1", "T")])
m1 = dict(kind="nmos", l=4.0, ng=1, diff=["vssL", "n1"], gates=[("n1", "T")])
n1 = Band(lay, X0 + 600, y_n1, [dmy, m2, m2, m1, m2, m2, dmy], ["vssL", "nr", "n2", "n1"], gap=700, tap="p", rail_net="vssL",
          out=True)   # matched: no metal above Metal1 over the gates (Matt, 2026-12-29)

# ---------------------------------------------------------------- PMOS rows
# 5 rows x 9 two-finger units sharing a drain (relayout 2026-12-30, Claude: bias B's two new outputs). A = (MCPA, MCCA)
# on vb, B = (MCPB, MCCB) on vbb, I = (MCPI, MCCI) on icp_ref, H = (MCPH, MCCH) on hv_ref. The core mirror units in the
# middle column (n1, n2, zc, yc, bottom to top) and one I unit at the centre of the middle row (I has 9 pairs). Rows 1 / 5
# and 2 / 4 are point images of each other about the centre unit and row 3 is mirror-symmetric, so A, B, I and H each
# have their centroid at the array centre. One row-end dummy each side (gate on vdd); the 13th MCPA / MCPB finger at
# the two ends of the middle row (beside its dummy), so the other rows start one finger pitch further right.
PROWS = [("ABHA", "n1", "BIAB", ()), ("IABH", "n2", "HABI", ()), ("IABH", None, "HBAI", ("vb", "vbb")),
         ("IBAH", "zc", "HBAI", ()), ("BAIB", "yc", "AHBA", ())]
CORE_G = {"n1": "n2", "n2": "n2", "zc": "zc", "yc": "zc"}   # core unit drain -> gate net
UNIT_D = {"A": "vb", "B": "vbb", "I": "icp_ref", "H": "hv_ref"}
_cnt = {u: sum(r[0].count(u) + r[2].count(u) for r in PROWS) + sum(1 for r in PROWS if r[1] is None and u == "I")
        for u in "ABIH"}
assert _cnt == {"A": 12, "B": 12, "I": 9, "H": 8}, _cnt


def prow(left, core, right, single):
    diff, gates = ["vdd"], []
    if "vb" in single:                         # left end: dummy (vdd | vb), then MCPA (vb | vdd)
        gates += [("rail", "T"), ("n2", "T")]
        diff += ["vb", "vdd"]
    else:
        gates += [("rail", "T")]
        diff += ["vdd"]
    units = ([(u, True) for u in left] + ([("core", None)] if core else [("I", True)])
             + [(u, False) for u in right])
    for u, lft in units:
        if u == "core":
            g = CORE_G[core]
            side = "T" if g == "n2" else "B"
            gates += [(g, side), (g, side)]
            diff += [core, "vdd"]
        else:
            d = UNIT_D[u]
            pc = [("n2", "T"), ("zc", "B")]
            gates += pc if lft else pc[::-1]
            diff += [d, "vdd"]
    if "vbb" in single:                        # right end: MCPB (vdd | vbb), dummy (vbb | vdd)
        gates += [("n2", "T"), ("rail", "T")]
        diff += ["vbb", "vdd"]
    else:
        gates += [("rail", "T")]
        diff += ["vdd"]
    return dict(kind="pmos", l=4.0, ng=len(gates), diff=diff, gates=gates)


assert max(x_small2, n0.xmax, n1.xmax) + 200 + 1000 <= SPX - 600, "NMOS stack runs into the vss spine"
pb = []
y_p = max(n1.top, y_res_top) + 2000
for left, core, right, single in PROWS:
    b = Band(lay, X0 + 600 + (0 if single else P_PITCH), y_p, [prow(left, core, right, single)],
             ["vdd", "vb", "vbb", "icp_ref", "hv_ref"] + ([core] if core else []), tap="n", rail_net="vdd",
             out=True)   # matched: no metal above Metal1 over the gates (Matt, 2026-12-29)
    pb.append(b)
    y_p = b.top + 900

# ---------------------------------------------------------------- MS1, MS4 (PMOS 0.15 / 40 um)
y_ms = pb[-1].top + 500
for name, d in (("MS1", "x"), ("MS4", "sc")):
    xm = X0 + 1200
    lay.fet("pmos", 0.15, 40.0, 1, xm, y_ms)
    t0, t1 = y_ms + 1300, y_ms + 1810
    # drain = left strip, source = right strip (vdd), gate (vss) through a poly head in the middle
    lay.box(M1, xm + 0, y_ms + 20, xm + 300, t0)
    lay.land(d, xm + 150, t0)
    lay.box(M1, xm + 40440, y_ms + 20, xm + 40740, t1)
    lay.land("vdd", xm + 40590, t1)
    gxc = xm + 20370
    lay.box(POLY, gxc - 350, y_ms + 405, gxc + 350, y_ms + 900)
    lay.cuts(CONT, gxc, y_ms + 720, n=2, size=160, space=180)
    lay.box(M1, gxc - 350, y_ms + 570, gxc + 350, y_ms + 870)
    lay.box(M1, gxc - 150, y_ms + 720, gxc + 150, t0)
    lay.land("vss", gxc, t0)
    y_ms = t1 + 150 + 700
y_top = y_ms

# n-well over all PMOS (rows + MS1 / MS4)
assert max(b.xmax for b in pb) == P_XMAX, (max(b.xmax for b in pb), P_XMAX)
xr = max(b.xmax for b in pb) + 600
lay.box(NW, X0 + 600 - 1200, pb[0].y0 - 1000, xr + 400, y_top - 300)

# ---------------------------------------------------------------- supply straps (right) and routes
X_VDD = xr + 1600
X_VSS = X_VDD + 3000
lay.col["vdd"] = (X_VDD, 2000)
lay.col["vss"] = (X_VSS, 2000)
lay.finish_routes(local=LOCAL)

# pins: vb, vbb columns run to the top edge; vdd, vss straps over the full height
ybot = 0
for n in ("icp_ref", "hv_ref", "vb", "vbb"):
    x1, y1, x2, y2 = lay.cols_drawn[n]
    lay.box(M4, x1, y1, x2, y_top)
    lay.label(M4, n, x1, y_top - 1000, x2, y_top)
for n in ("vdd", "vss"):
    x1, y1, x2, y2 = lay.cols_drawn[n]
    lay.box(M4, x1, ybot, x2, y_top)
    lay.label(M4, n, x1, y_top - 1000, x2, y_top)

# internal net names (text only, no pin shape): readable LVS and named nodes in the extraction
for n in ("n1", "n2", "nr", "x", "xc", "yc", "zc", "sc"):
    x1, y1, x2, y2 = lay.cols_drawn[n]
    lay.text(M4, n, (x1 + x2) / 2, (y1 + y2) / 2)

bb = lay.write(OUT)
print(f"{OUT}: bias_b {bb.width():.2f} x {bb.height():.2f} um = {bb.width() * bb.height():.0f} um^2, "
      f"{lay.ndev} MOS fingers")
import json  # noqa: E402
json.dump(BODIES, open(os.path.splitext(OUT)[0] + "_bodies.json" if MUT else "build/bias_b/bias_b_bodies.json", "w"))
if os.path.exists(XS) and not MUT:
    ref_from_xschem(XS, "bias_b", REF, "xschem sheet bias_ref_b")
    print("wrote", REF)
