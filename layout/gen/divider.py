#!/usr/bin/env python3
"""The multi-modulus feedback divider: cells 1-3 (tspc23; cell 3 since 2026-12-29, Matt) + cells 4-6 (std23), clocked
by ck from the ring's clock tap (which lives on xschem/ring_vco.sch and in the ring_dac layout, not here).
Schematic: xschem/divider.sch. Generator by Claude (2026-12-29), on layout/gen/divlib.py, tspc23.py and std23.py.

    tools/osic-mac klayout -b -r layout/gen/divider.py [-rd nts=2] [-rd order=fwd]

Floorplan (y up):
  row 2   std23 x3, cells 6, 5, 4 left to right, mirrored so their Metal3 pins face down into the channel; cell 4
          centred under cell 3's q3 / mo4 risers (its ck to their left, its modout to their right)
  channel Metal4 tracks, Metal3 drops to the pins
  row 1   cells 1 | 2 | 3 (tspc23), 2.5 um gaps with the q / mod_out jogs, VSS rails at y 0, VDD rails at y YVD
ck: input pin, Metal4 at the left edge, 0.6 um wide, straight into cell 1's Metal4 clock spine. Cell 6's modin is
tied to its VDD rail with a Via2.
Pins: ck, mo1 (Metal4, left), p0 / p1 / p2 (Metal3, bottom), p3 (Metal4, right), q6, mo6, p5, p4 (Metal3, top edge,
left of cell 6), vdd / vss (Metal3 straps at the right end, joining both rows' rails).
The clock buffer generator layout/gen/clkbuf.py is superseded (the tap is the ring agent's, in ring_dac).
Writes layout/divider.gds and layout/ref/divider.spice.
"""
import os
import sys

os.environ["DIVLIB_IMPORT"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pya  # noqa: E402
import divlib  # noqa: E402
from divlib import Lay, M2, M3, M4, V2, V3, TP, std_subckts, mos_ref_lines  # noqa: E402
import tspc23 as T  # noqa: E402
import std23 as S  # noqa: E402

G = globals()
NAME = G.get("name", "divider")
OUT = G.get("out", f"layout/{NAME}.gds")
REF = G.get("ref", f"layout/ref/{NAME}.spice")
MUT = G.get("mut", "")
LEFT, GAP2 = 3000, 2500     # room left of cell 1 for the mo1 riser and the ck pin; gap between TSPC cells

# dry run: the VDD rail heights, so row 1's rails line up
YVD = T.build(Lay("t", None)).yVD

ly = pya.Layout()
ly.technology_name = "sg13g2"
ly.dbu = 0.001
tl, sl = Lay("tspc23", ly), Lay("std23", ly)
tr = T.build(tl)
sr = S.build(sl)
assert tr.yVD == YVD
top = Lay(NAME, ly)
box, via2, via3 = top.box, top.via2, top.via3


def put(cell, x, y, mirror=False):
    t = pya.Trans(pya.Trans.M0 if mirror else pya.Trans.R0, pya.Vector(int(x), int(y)))
    top.top.insert(pya.CellInstArray(cell.cell_index(), t))


# ---------------- row 1: TSPC cells 1..NTS (NTS = 3 since 2026-12-29, Matt: cell 3 became TSPC)
NTS = int(G.get("nts", 3))
NSTD = 6 - NTS
# row 2 order (ORDER=rev, default): the standard cells NTS+1 .. 6 from right to left, so each mod_out runs back to the
# next cell on its right over about 20 um, and row 1 sits so that the last TSPC cell's q / mod_in risers land over the
# first standard cell's clock pin
SW = sr.W                                              # std23 cell width (rails extend 300 beyond)
REV = G.get("order", "rev") == "rev"
pinx = {}
for net, nm in S.TPIN.items():
    pinx[net] = next(l[0] for l in sr.land if l[4] == nm)
W1 = tr.X1 - tr.X0 + 620
to = [LEFT - (tr.X0 - 310) + k * (W1 + GAP2) for k in range(NTS)]    # TSPC cell origins
tR = [o + tr.X1 + 310 for o in to]
for o in to:
    put(tl.top, o, 0)
ybot = min(tl.top.bbox().bottom, -400) - 200           # divider bottom
for k in range(NTS - 1):
    for yc in (0, YVD):                                  # bridge the rails across the gaps
        box(M2, to[k] + tr.X1 - 10, yc - 240, to[k + 1] + tr.X0 + 10, yc + 240)

# ck: input pin, Metal4 0.6 um from the left edge into cell 1's clock spine
yck4 = T.M4NETS["ck"][0]
box(M4, 0, yck4 - 300, to[0] + tr.X0 + 10, yck4 + 300)
top.pin(M4, "ck", 0, yck4 - 300, 400, yck4 + 300)

# mo1: cell 1 modout (Metal2, left edge) -> Metal3 riser into the channel
ymo = tr.tracks["PROW"]["modout"]
xm = LEFT - 1000
box(M2, xm - 145, ymo - 105, to[0] + tr.X0 + 10, ymo + 105)
via2(xm, ymo)
# in each gap: q(k) (cell k q, Metal4 right) -> cell k+1 ck (Metal4 left); mo(k+1) (cell k+1 modout, Metal2 left) ->
# cell k modin (Metal4 right)
yq, ymi = T.M4NETS["q"][0], T.M4NETS["modin"][0]
for k in range(NTS - 1):
    xb, xa = tR[k] + 600, tR[k] + 1500
    box(M4, to[k] + tr.X1 - 10, yq - 150, xa + 145, yq + 150)
    via3(xa, yq)
    box(M3, xa - 105, yck4 - 145, xa + 105, yq + 145)
    via3(xa, yck4)
    box(M4, xa - 145, yck4 - 300, to[k + 1] + tr.X0 + 10, yck4 + 300)
    top.text(M4, f"q{k + 1}", xa, yck4)
    box(M2, xb - 145, ymo - 105, to[k + 1] + tr.X0 + 10, ymo + 105)
    via2(xb, ymo)
    box(M3, xb - 105, ymi - 145, xb + 105, ymo + 145)
    via3(xb, ymi)
    box(M4, to[k] + tr.X1 - 10, ymi - 105, xb + 145, ymi + 105)
    top.text(M4, f"mo{k + 2}", xb, ymi)
# last TSPC cell's q and modin: Metal4 stubs to risers on its right
xqL, xmiL = tR[-1] + 600, tR[-1] + 1400
if REV:   # first standard cell centred under the last TSPC cell's q / modin risers (its ck left, modout right of them)
    so0 = ((xqL + xmiL) - (pinx["ck"] + pinx["modout"])) // 20 * 10
    so = [so0 - k * SW for k in range(NSTD)]
    assert min(so) >= 300, so
else:
    so = [300 + k * SW for k in range(NSTD)]
box(M4, to[-1] + tr.X1 - 10, yq - 150, xqL + 145, yq + 150)
via3(xqL, yq)
box(M4, to[-1] + tr.X1 - 10, ymi - 105, xmiL + 145, ymi + 105)
via3(xmiL, ymi)
# p0 .. p(NTS-1): cell p columns down to the divider bottom
xp = tr.cols["p"][0]
for k, o in enumerate(to):
    box(M3, o + xp - 105, ybot, o + xp + 105, -200)
    top.pin(M3, f"p{k}", o + xp - 105, ybot, o + xp + 105, ybot + 400)
# ---------------- channel and row 2
row1top = YVD + 460
chB = row1top + 300
terms = {}                                             # net -> list of (x, 'B' / 'T')


def term(net, x, side):
    terms.setdefault(net, []).append((int(x), side))


term(f"q{NTS}", xqL, "B")
term(f"mo{NTS + 1}", xmiL, "B")
term("mo1", xm, "B")
for k in range(NSTD):
    c = k + NTS + 1
    term(f"q{c - 1}", so[k] + pinx["ck"], "T")
    term(f"q{c}", so[k] + pinx["q"], "T")
    term(f"p{c - 1}", so[k] + pinx["p"], "T")
    term(f"mo{c}", so[k] + pinx["modout"], "T")
    if c < 6:
        term(f"mo{c + 1}", so[k] + pinx["modin"], "T")
if MUT == "swap":       # LVS mutation: p4 and p5 swapped at the pins
    terms["p4"], terms["p5"] = terms["p5"], terms["p4"]
STDP = [f"p{c - 1}" for c in range(NTS + 1, 7)]
TOPX = {}
if REV:   # pins nearest their cell: cell 6's nets on Metal3 at the top edge in the free space left of cell 6
    RPIN = STDP[:1]
    LPIN = ["mo1"]
    for j, n in enumerate(["q6", "mo6"] + STDP[:0:-1]):
        TOPX[n] = so[-1] - 1200 - 900 * j
        term(n, TOPX[n], "T")
else:
    LPIN = ["mo1"] + STDP[:2]
    RPIN = STDP[2:] + ["mo6", "q6"]
X0 = 0
xr = max(max(so) + SW + 300, xmiL + 600, tR[-1] + 300) + 600
XE = xr + 3500 + 750                                   # divider right edge (past the supply straps)
iv = {}
for n, ts in terms.items():
    xs = [x for x, _ in ts]
    iv[n] = (X0 if n in LPIN else min(xs), XE if n in RPIN else max(xs))
    if iv[n][1] - iv[n][0] < 500:      # a straight drop onto a clock pin: keep the Metal4 over the minimum area
        m_ = (iv[n][0] + iv[n][1]) // 20 * 10
        iv[n] = (m_ - 250, m_ + 250)
# constrained left-edge: a B terminal within 430 nm of another net's T terminal must sit on a lower track
below = {n: set() for n in terms}
for a, ta in terms.items():
    for b, tb in terms.items():
        if a == b:
            continue
        for xa_, sa in ta:
            for xb_, sb in tb:
                if abs(xa_ - xb_) < 430:
                    assert sa != sb, f"{a} and {b} terminals {xa_} / {xb_} too close"
                    if sa == "B":
                        below[b].add(a)       # a (from below) under b (from above)
track, placed, k = {}, set(), 0
while len(placed) < len(terms):
    end = None
    for n in sorted((n for n in terms if n not in placed), key=lambda n: iv[n][0]):
        if below[n] - placed:
            continue
        if end is None or iv[n][0] >= end + 500:
            track[n] = k
            end = iv[n][1]
    placed |= {n for n in track if track[n] == k}
    k += 1
    assert k < 40, "channel routing cycle"
NT = k
ty = {n: chB + 300 + t * TP for n, t in track.items()}
chT = chB + 300 + (NT - 1) * TP + 300
for n, ts in terms.items():
    y = ty[n]
    a, b = iv[n]
    box(M4, a - (0 if n in LPIN else 145), y - 105, b + (0 if n in RPIN else 145), y + 105)
    if n in LPIN:
        top.pin(M4, n, X0, y - 105, X0 + 400, y + 105)
    elif n in RPIN:
        top.pin(M4, n, XE - 400, y - 105, XE, y + 105)
    else:
        top.text(M4, n, a, y)
    for x, side in ts:
        via3(x, y)
        if side == "B":
            y0 = {xqL: yq, xmiL: ymi, xm: ymo}.get(x, YVD + 240)
            box(M3, x - 105, y0 - 145, x + 105, y + 145)
        else:
            box(M3, x - 105, y - 145, x + 105, chT + 10)
# row 2: std23 mirrored, its pin edge (local ytop) on the channel top
SY = chT + sr.ytop
YTOP = SY - sr.ybot                                     # divider top edge
for n, x in TOPX.items():
    box(M3, x - 105, chT, x + 105, YTOP)
    top.pin(M3, n, x - 105, YTOP - 400, x + 105, YTOP)
for o in so:
    put(sl.top, o, SY, mirror=True)
# cell 6 modin to its VDD rail (Via2 where its modin pin stub crosses the rail's Metal2)
xmod6 = so[-1] + pinx["modin"]
box(V2, xmod6 - 95, SY - divlib.ROWH - 95, xmod6 + 95, SY - divlib.ROWH + 95)

# ---------------- supplies: Metal3 straps at the right end joining both rows' rails
XV, XS = xr + 1000, xr + 3500
yv2, ys2 = SY - divlib.ROWH, SY
for yc, xe in ((YVD, XV), (yv2, XV), (0, XS), (ys2, XS)):
    x1 = to[-1] + tr.X1 - 10 if yc in (0, YVD) else max(so) + SW + 290
    box(M2, x1, yc - 220, xe + 750, yc + 220)
for xe, ya, yb, net in ((XV, YVD, yv2, "vdd"), (XS, 0, ys2, "vss")):
    box(M3, xe - 750, ya - 220, xe + 750, yb + 220)
    for yc in (ya, yb):
        top.cut_row(V2, xe - 700, xe + 700, yc, 190, 220)
    ym = (ya + yb) // 20 * 10
    top.pin(M3, net, xe - 750, ym - 300, xe + 750, ym + 300)
# the sub-cells' own labels would name nets twice (two tspc23, four std23): drop them, keep the pin shapes
for c in (tl, sl):
    for li in ly.layer_indexes():
        for sh in list(c.top.shapes(li).each()):
            if sh.is_text():
                c.top.shapes(li).erase(sh)

os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
ly.write(OUT)
bb = top.top.dbbox()
print(f"YVD {YVD}"); print(f"{OUT}: {bb.width():.2f} x {bb.height():.2f} um ({bb.width() * bb.height():.0f} um2), channel {NT} tracks")

# ---------------- LVS reference: the xschem divider sheet as it is (ports and cells), with the cells' bodies
XNL = "build/divider/xschem/divider.spice"
txt = open(XNL).read()
i = txt.index("**.subckt divider ")
hdr = txt[i:txt.index("**.ends", i)].splitlines()
ports = hdr[0].split()[2:]
cells = [ln.strip() for ln in hdr if ln.split() and ln.split()[0][0] == "x"]
if NAME != "divider":
    pass


def body(path, name):
    t = open(path).read()
    j = t.index(f".subckt {name} ")
    return t[j:t.index(".ends", j) + 5] + "\n"


ref = (f"* {NAME}: LVS reference (layout/gen/divider.py) from {XNL} (xschem/divider.sch)\n"
       f".subckt {NAME} {' '.join(ports)}\n" + "\n".join(cells) + "\n.ends\n"
       + body("layout/ref/tspc23.spice", "tspc23") + body("layout/ref/std23.spice", "std23")
       + S.std_subckts({c for c, _, _ in S.INSTS}))
open(REF, "w").write(ref)
print("wrote", REF, "ports", " ".join(ports))
