#!/usr/bin/env python3
"""Standard-cell divide-by-2/3 cell (divider cells 3-6): xschem/std23.sch (sim/div/chain6lib.py STDC). Generator by
Claude (first cut, 2026-12-29), on layout/gen/divlib.py StdRow. No LibreLane: the PDK cells are placed in one row
and wired by this script.

    tools/osic-mac klayout -b -r layout/gen/std23.py

Row, left to right: XN nor2_1, XQ dfrbp_1, XA and3_1, XH dfrbp_1, XM and2_1, XL dllrq_1 (the IHP cells carry their
own well and substrate taps in the rails). Wiring on Metal2 tracks over the VDD rail; hold (XH.Q -> XN.B) on a track
under the VSS rail, because nor2's B and Y pins share an x. RESET_B tied to the VDD rail on Metal2 (as the schematic:
RESET_B = vdd, no tie cell). Pins: ck, q, p, modin, modout as Metal3 at the top edge; vdd / vss Metal2 rails.
Writes layout/std23.gds and layout/ref/std23.spice (xschem netlist build/divider/xschem/std23.spice + the PDK CDL
subcircuits of the five cells).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from divlib import Lay, StdRow, std_subckts  # noqa: E402

G = globals()
NAME = G.get("name", "std23")
OUT = G.get("out", f"layout/{NAME}.gds")
REF = G.get("ref", f"layout/ref/{NAME}.spice")
XNL = G.get("xnl", "build/divider/xschem/std23.spice")
MUT = G.get("mut", "")

INSTS = [
    ("sg13g2_nor2_1", "XN", {"A": "q", "B": "hold", "Y": "d"}),
    ("sg13g2_dfrbp_1", "XQ", {"D": "d", "CLK": "ck", "RESET_B": "vdd", "Q": "q"}),
    ("sg13g2_and3_1", "XA", {"A": "q", "B": "p", "C": "modin", "X": "hd"}),
    ("sg13g2_dfrbp_1", "XH", {"D": "hd", "CLK": "ck", "RESET_B": "vdd", "Q": ("hold", "D")}),
    ("sg13g2_and2_1", "XM", {"A": "d", "B": "modin", "X": "moa"}),
    ("sg13g2_dllrq_1", "XL", {"D": "moa", "GATE_N": "ck", "RESET_B": "vdd", "Q": "modout"}),
]
TPIN = {"ck": "XQ.CLK", "q": "XQ.Q", "p": "XA.B", "modin": "XA.C", "modout": "XL.Q"}
if G.get("sorder", "c") == "c":
    # order c (default since 2026-12-29): XN, XQ, XM, XL, XA, XH. The mod path (modin -> XM -> XL -> modout) next to
    # the clock pin, so in the divider both cell 4's ck and modout sit within about 8 um of cell 3's risers; d 17 -> 9 fF
    _by = {x[1]: x for x in INSTS}
    INSTS = [_by[i] for i in ("XN", "XQ", "XM", "XL", "XA", "XH")]
    TPIN = {"ck": "XQ.CLK", "q": "XQ.Q", "p": "XA.B", "modin": "XM.B", "modout": "XL.Q"}
elif G.get("sorder", "c") == "b":
    # order b (2026-12-29): XA, XH, XN, XQ, XM, XL. Short d (XN -> XQ.D, XM.A), hold (XH -> XN.B), hd and moa; the
    # mod path (modin -> XM -> XL -> modout) all at the right, modin's pin on XM.B. Order a put d (17 fF, 5.8 fF to
    # ck) and hold (9 fF, 8 fF to vss) across the whole row, and cells 2 / 3 missed the mod window at ss on the extraction
    _by = {i: x for x in INSTS for i in [x[1]]}
    INSTS = [_by[i] for i in ("XA", "XH", "XN", "XQ", "XM", "XL")]
    TPIN = {"ck": "XQ.CLK", "q": "XQ.Q", "p": "XA.B", "modin": "XM.B", "modout": "XL.Q"}


def build(lay):
    insts = [(c, i, dict(k)) for c, i, k in INSTS]
    if MUT == "swap":        # LVS mutation: and2 inputs swapped onto q instead of d
        next(k for _, i, k in insts if i == "XM")["A"] = "q"
    r = StdRow(lay, insts, TPIN)
    r.draw()
    return r


if not os.environ.get("DIVLIB_IMPORT"):
    lay = Lay(NAME)
    r = build(lay)
    lay.ly.write(OUT)
    bb = lay.top.dbbox()
    print(f"{OUT}: {bb.width():.2f} x {bb.height():.2f} um, tracks up {len(r.tY['U'])} down {len(r.tY['D'])}")
    ports, body = None, []
    for ln in open(XNL):
        t = ln.split()
        if t and t[0] == "**.subckt":
            ports = t[2:]
        elif t and t[0][0] == "X":
            body.append(ln.strip())
    os.makedirs(os.path.dirname(REF), exist_ok=True)
    open(REF, "w").write(f"* {NAME}: LVS reference from {XNL} and the PDK CDL (layout/gen/std23.py)\n"
                         + f".subckt {NAME} {' '.join(ports)}\n" + "\n".join(body) + "\n.ends\n"
                         + std_subckts({c for c, _, _ in INSTS}))
    print("wrote", REF)
