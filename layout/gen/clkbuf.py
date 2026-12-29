#!/usr/bin/env python3
"""Clock buffer from the ring to the divider (Matt's sizing, sim/div/clkbuf.py --newcell --s4 1.15; drawn in
xschem/ring_vco.sch as the clock tap). Generator by Claude (first cut, 2026-12-29), on layout/gen/divlib.py.

    tools/osic-mac klayout -b -r layout/gen/clkbuf.py [-rd cl=4600] [-rd nf=9]

Writes layout/clkbuf.gds (top cell clkbuf) and layout/ref/clkbuf.spice (the clock-tap devices of the xschem netlist
of ring_vco.sch, build/divider/xschem/ring_vco.spice; X -> M / R lines; Cc dropped: it is a metal finger capacitor,
not an LVS device, checked on the extraction instead).

  n1 -> Cc (Metal2/3/4 finger capacitor, about 9 fF) -> g1 -> B1 (0.5 / 1 um), RFB (rhigh 0.5 x 24 um) g1 - o1
  -> B2 (2 / 2 x 2) -> B3 (4 x 2 / 8 x 2) -> B4b (4 x 2 / 8 x 2) -> ck4 and B4a (4 x 2.3 / 8 x 2.3) -> ck.
B4a is drawn as 4 / 8 fingers of 2.3 um (9.2 / 18.4 um, the schematic's 15 % wider last inverter; simulated as
m = 4.6 / 9.2 fingers of 2 um). Cc and RFB sit under the buffer row; ck leaves on the right (to divider cell 1),
ck4 at the top (to the /4), n1 on the left.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pya  # noqa: E402
from divlib import Lay, TwoRow, parallel, pdk_paths, M1, M2, M3, M4, V1, V2, V3, mos_ref_lines  # noqa: E402

G = globals()
NAME = G.get("name", "clkbuf")
OUT = G.get("out", f"layout/{NAME}.gds")
REF = G.get("ref", f"layout/ref/{NAME}.spice")
XNL = G.get("xnl", "build/divider/xschem/ring_vco.spice")
CL = int(G.get("cl", 3600))     # finger capacitor: n1 bar to g1 bar (nm), set from the extraction (9 fF)
NF = int(G.get("nf", 5))        # fingers per layer
V, S = "vdd", "vss"
XG1, XO1 = 5200, int(G.get("xo1", 6400))   # Metal3 columns of g1 (also the capacitor's g1 bar) and o1


def chains():
    P = [dict(name="B1", w=1, seq=[V, "g1", "o1"]),
         dict(name="B2", w=2, seq=parallel("o1", 2, V, "o2")),
         dict(name="B3", w=2, seq=parallel("o2", 8, V, "o3")),
         dict(name="B4b", w=2, seq=parallel("o3", 8, V, "ck4")),
         dict(name="B4a", w=2.3, seq=parallel("o3", 8, V, "ck"))]
    N = [dict(name="B1", w=0.5, seq=["o1", "g1", S]),
         dict(name="B2", w=2, seq=["o2", "o1", S]),
         dict(name="B3", w=2, seq=parallel("o2", 3 if G.get("mut") == "size" else 4, S, "o3")),   # mut=size: LVS must fail
         dict(name="B4b", w=2, seq=parallel("o3", 4, S, "ck4")),
         dict(name="B4a", w=2.3, seq=parallel("o3", 4, S, "ck"))]
    return P, N


def build(lay, yvd_min=0):
    pdk_paths()
    import sg13g2_pycell_lib  # noqa: F401
    P, N = chains()
    YCT = -1300                                 # capacitor top finger centre
    YCB = YCT - (NF - 1) * 420
    YR = YCB - 1500                             # resistor terminal centre line
    YO = YR - 1500                              # second resistor segment (o1 end) and the o1 lead
    tr = TwoRow(lay, P, N, {"ck": "R:PROW", "ck4": "T"}, colpref={"g1": XG1, "o1": XO1},
                down={"g1": YR - 145, "o1": YO - 145},
                # o1 never on a track next to g1 or o2 (both swing against it: Miller), also across zone edges; next to o3
                # (in phase) or an empty track. Adjacent g1 / o1 tracks gave 3.1 fF of g1-o1 Miller capacitance
                fixed_tracks={"NROW": {"o3": 0, "o1": 1, "o2": 3}, "NGATE": {"o1": 0, "g1": 2, "o2": 3},
                              "PGATE": {"g1": 0, "o2": 1, "o1": 3}, "PROW": {"o3": 0, "o1": 1, "o2": 3}})
    tr.yvd_min = yvd_min
    tr.draw()
    assert abs(tr.cols["g1"][0] - XG1) < 5 and abs(tr.cols["o1"][0] - XO1) < 5, tr.cols
    # ---- finger capacitor n1 - g1 on Metal2, 3, 4: fingers alternate nets, and swap between layers
    xa = XG1 - CL                               # n1 bar (left), g1 bar = the g1 column at XG1 (right)
    xb = XG1
    for k in range(NF):
        y = YCT - k * 420
        for li, (m, swap) in enumerate(((M2, 0), (M3, 1), (M4, 0))):
            net_n1 = (k + swap) % 2 == 0
            if net_n1:
                lay.box(m, xa, y - 105, xb - 105 - 250, y + 105)
            else:
                lay.box(m, xa + 105 + 250, y - 105, xb, y + 105)
    for m in (M2, M3, M4):
        lay.box(m, xa - 105, YCB - 145, xa + 105, YCT + 145)          # n1 bar
        lay.box(m, xb - 105, YCB - 145, xb + 105, YCT + 145)          # g1 bar
    for y in (YCT, YCB):
        for x in (xa, xb):
            lay.box(V2, x - 95, y - 95, x + 95, y + 95)
            lay.box(V3, x - 95, y - 95, x + 95, y + 95)
    lay.box(M2, xa - 105, YCT - 105, xa + 105, YCT + 105)
    lay.pin(M2, "n1", tr.X0 - 310, YCB - 105, xa + 105, YCB + 105)
    tr.n1box = (tr.X0 - 310, YCB - 105, xa + 105, YCB + 105)
    # ---- RFB: rhigh 0.5 x 24 um as 2 x 12 um in series (A at YR from g1, B at YO back to o1), joined on Metal1 at
    # the far end, so both terminals sit by B1. One 24 um segment needed a 24 um o1 lead back from its far end: about
    # 5 fF on o1 and B1 (0.5 / 1 um) too slow to square the clock up
    LR = 12000
    rc = lay.ly.create_cell("rhigh", "SG13_dev", {"w": "0.5u", "l": f"{LR / 1000:g}u"})
    ends = []
    for xc, y in ((XG1, YR), (XO1, YO)):
        dx = xc + 700 + LR + 280                 # left terminal x = dx - LR - 280 = xc + 700
        if not G.get("nor"):   # nor=1: experiment only, resistor left out
            lay.top.insert(pya.CellInstArray(rc.cell_index(), pya.Trans(pya.Trans.R90, pya.Vector(dx, y - 250))))
        xl, xr = dx - LR - 280 + 0, dx + 280     # terminal centres (Metal1 pads 260 x 460)
        lay.box(V1, xl - 95, y - 95, xl + 95, y + 95)
        lay.box(M2, xc - 145, y - 105, xl + 145, y + 105)
        lay.via2(xc, y)
        ends.append(xr)
    xa_, xb_ = ends                              # far ends: A's at YR, B's (1200 nm further right) at YO
    lay.box(M1, xa_ - 130, YR - 230, xb_ + 130, YR + 230)
    lay.box(M1, xb_ - 130, YO - 230, xb_ + 130, YR + 230)
    return tr


if not os.environ.get("DIVLIB_IMPORT"):
    lay = Lay(NAME)
    tr = build(lay, yvd_min=int(G.get("yvd", 0)))
    lay.top.flatten(-1, True)
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    lay.ly.write(OUT)
    bb = lay.top.dbbox()
    print(f"{OUT}: {bb.width():.2f} x {bb.height():.2f} um; tracks " + ", ".join(f"{z} {tr.trk[z][1]}" for z in tr.trk))

    # LVS reference: the clock-tap devices of ring_vco.sch
    _, body = mos_ref_lines(XNL)
    keep = [ln for ln in body if ln.split()[0][1:].startswith("B")]
    for ln in open(XNL):
        t = ln.split()
        if t and t[0] == "XRFB":
            keep.append("R" + " ".join(t[:4]) + " rhigh w=0.5u l=24u m=1 b=0")
    os.makedirs(os.path.dirname(REF), exist_ok=True)
    open(REF, "w").write(f"* {NAME}: LVS reference from the clock-tap devices of {XNL} (layout/gen/clkbuf.py); Cc is a metal "
                         "finger capacitor (not an LVS device)\n.subckt clkbuf n1 ck ck4 vdd vss\n" + "\n".join(keep) + "\n.ends\n")
    print("wrote", REF)
