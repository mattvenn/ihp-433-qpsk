#!/usr/bin/env python3
"""Matt's TSPC divide-by-2/3 cell (divider cells 1 and 2) as layout: xschem/tspc23.sch, sim/div/tspclib.py
cell(nand3=True, modout=True, modlatch=True). Generator by Claude (first cut, 2026-12-29), on layout/gen/divlib.py.

    tools/osic-mac klayout -b -r layout/gen/tspc23.py [-rd out=layout/tspc23.gds]

Writes layout/tspc23.gds (top cell tspc23) and the LVS reference layout/ref/tspc23.spice (from the xschem netlist of
xschem/tspc23.sch: build/divider/xschem/tspc23.spice, written by layout/gen/netlist.sh).

One PMOS row over one NMOS row, every finger 2 um (MO* 1.28 / 0.64 um), each stage a single diffusion with its
series devices interleaved (s a m b o b m a s ...). Order left to right: mod latch ML2, ML1, mod AND (MO), NOR,
S1, S2, S3, S4, H1, H2, H3, H4: the main loop NOR -> S1..S4 -> q is contiguous and d sits next to both its loads
(S1, MO); hold (H4 -> NOR) is the long return. Each NMOS chain is centred under its PMOS chain.
Pins: ck (left, Metal2), modout (left, Metal2), q and modin (right, Metal2), p (bottom, Metal3), vdd / vss (Metal2
rails, full width).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from divlib import Lay, TwoRow, series, series3, parallel, mos_ref_lines  # noqa: E402

G = globals()
NAME = G.get("name", "tspc23")
OUT = G.get("out", f"layout/{NAME}.gds")
REF = G.get("ref", f"layout/ref/{NAME}.spice")
XNL = G.get("xnl", "build/divider/xschem/tspc23.spice")
V, S = "vdd", "vss"


def chains():
    P = [
        dict(name="ML2", w=2, seq=series("mol", "ck", 4, V, "ML2m", "modout")),
        dict(name="ML1", w=2, seq=series("moa", "ck", 4, V, "ML1m", "mol")),
        dict(name="MO", w=1.28, seq=["moa", "mon", V, "d", "mon", "modin", V]),
        dict(name="NOR", w=2, seq=series("q", "hold", 5, V, "nm", "d")),
        dict(name="S1", w=2, seq=series("d", "ck", 4, V, "S1m", "a")),
        dict(name="S2", w=2, seq=series("a", "ck", 4, V, "S2m", "bb")),
        dict(name="S3", w=2, seq=parallel("bb", 2, V, "x")),
        dict(name="S4", w=2, seq=parallel("x", 4, V, "q")),
        dict(name="H1", w=2, seq=2 * [V, "q", "h1m", "p", V, "modin", "h1m", "ck", "ha", "ck", "h1m", "q", V, "p", "h1m", "modin"] + [V]),
        dict(name="H2", w=2, seq=series("ha", "ck", 4, V, "H2m", "hb")),
        dict(name="H3", w=2, seq=parallel("hb", 2, V, "hx")),
        dict(name="H4", w=2, seq=parallel("hx", 2, V, "hold")),
    ]
    N = [
        dict(name="ML2", w=2, seq=["modout", "mol", S]),
        dict(name="ML1", w=2, seq=["mol", "moa", S]),
        dict(name="MO", w=0.64, seq=["moa", "mon", S, "modin", "mox", "d", "mon"]),
        dict(name="NOR", w=2, seq=["d", "q", S, "hold", "d"]),
        dict(name="S1", w=2, seq=["a", "d", S]),
        dict(name="S2", w=2, seq=["bb", "a", S]),
        dict(name="S3", w=2, seq=series("bb", "ck", 2, S, "S3m", "x")),
        dict(name="S4", w=2, seq=series("x", "ck", 4, S, "S4m", "q")),
        dict(name="H1", w=2, seq=series3("p", "q", "modin", 3, S, "h1o", "h1n", "ha")),
        dict(name="H2", w=2, seq=["hb", "ha", S]),
        dict(name="H3", w=2, seq=series("hb", "ck", 2, S, "H3m", "hx")),
        dict(name="H4", w=2, seq=series("hx", "ck", 2, S, "H4m", "hold")),
    ]
    return P, N


PINS = {"modout": "L:PROW", "p": "B"}
# long nets on Metal4 (clusters routed locally, joined by one Metal4 wire): y above the VSS rail, width, pin side
M4NETS = {"hold": (1200, 210, ""), "modin": (3000, 210, "R"), "ck": (5000, 600, "L"), "q": (7200, 300, "R")}


MUT = G.get("mut", "")   # LVS mutation tests: 'size' = ML2's PMOS stack 3 fingers instead of 4; 'swap' = S1ni gate on a instead of d


def build(lay, yvd_min=0):
    P, N = chains()
    if MUT == "size":
        P[0]["seq"] = series("mol", "ck", 3, V, "ML2m", "modout")
    elif MUT == "swap":
        N[4]["seq"] = ["d", "a", S]
    tr = TwoRow(lay, P, N, PINS, m4nets=M4NETS)
    tr.yvd_min = yvd_min
    if G.get("floatm"):   # experiment (not LVS-clean against the current schematic): series nodes uncontacted
        tr.float_nets = {"S1m", "S2m", "nm", "H2m", "ML1m", "ML2m", "S3m", "S4m", "H3m", "H4m", "h1n", "h1o"}
    tr.draw()
    return tr


if not os.environ.get("DIVLIB_IMPORT"):
    lay = Lay(NAME)
    tr = build(lay)
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    lay.ly.write(OUT)
    bb = lay.top.dbbox()
    print(f"{OUT}: {bb.width():.2f} x {bb.height():.2f} um; tracks per zone "
          + ", ".join(f"{z} {tr.trk[z][1]}" for z in tr.trk))
    ports, body = mos_ref_lines(XNL)
    os.makedirs(os.path.dirname(REF), exist_ok=True)
    open(REF, "w").write(f"* {NAME}: LVS reference from the xschem netlist {XNL} (X -> M lines), layout/gen/tspc23.py\n"
                         f".subckt {NAME} {' '.join(ports)}\n" + "\n".join(body) + "\n.ends\n")
    print("wrote", REF)
