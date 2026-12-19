#!/usr/bin/env python3
"""Functional schematic: bias B -> two diodes (vb for the bits, vbb for the base) -> coarse DAC legs on vg -> ring.
Shows where the vb filter (R_f, C_f, to be sized) sits. Teaching figure, Matt's sizing (2026-12-15).
    tools/osic-mac python3 docs/img/gen_bias_dac_ring.py  ->  docs/img/bias_dac_ring.png
"""
import os
import matplotlib
matplotlib.use("Agg")
import schemdraw
import schemdraw.elements as elm

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bias_dac_ring.png")
BLUE, ORANGE, GREY = "#1f77b4", "#ff7f0e", "#737373"


def line(d, pts, color="black", lw=None):
    for a, b in zip(pts, pts[1:]):
        e = elm.Line().at(a).to(b).color(color)
        if lw:
            e = e.linewidth(lw)
        d.add(e)


def box(d, x0, y0, x1, y1, text, color="black"):
    line(d, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], color)
    d.add(elm.Label().at(((x0 + x1) / 2, (y0 + y1) / 2)).label(text, fontsize=10))


def nfet(d, x, ytop, gate_left, label=None, lx=None):
    f = elm.NFet().theta(0)
    if gate_left:
        f = f.reverse()
    d.add(f.anchor("drain").at((x, ytop)))
    line(d, [(x, ytop - 1.5), (x, ytop - 1.9)])
    d.add(elm.Ground().at((x, ytop - 1.9)))
    if label:
        d.add(elm.Label().at((lx if lx is not None else x + 1.6, ytop - 0.75)).label(label, fontsize=9))
    return (x - 1.37 if gate_left else x + 1.37, ytop - 0.75)


with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=11, bgcolor="white")
    # ---- bias B
    box(d, -1.5, -0.8, 4.5, -2.8, "bias B (PTAT + CTAT)\ntwo copy sets,\n13 PTAT + 12 CTAT fingers each")
    line(d, [(1.5, -0.8), (1.5, 0)])
    d.add(elm.Vdd().at((1.5, 0)))
    # set A -> vb, diode MD
    d.add(elm.SourceI().down().at((0, -2.8)).to((0, -4.3)).label("≈ 24 µA", loc="bottom", fontsize=9))
    gA = nfet(d, 0, -4.3, True)
    line(d, [gA, (gA[0], -4.3), (0, -4.3)], ORANGE)
    d.add(elm.Dot().at((0, -4.3)).color(ORANGE))
    d.add(elm.Label().at((-2.3, -5.6)).label("MD (diode)\n14 units, L 5 µm", fontsize=9))
    d.add(elm.Label().at((-0.9, -4.05)).label("vb", fontsize=10, color=ORANGE))
    # filter
    d.add(elm.Resistor().right().at((0, -4.3)).to((3, -4.3)).color(ORANGE).label("R_f ?", fontsize=10))
    d.add(elm.Dot().at((3, -4.3)).color(ORANGE))
    d.add(elm.Capacitor().down().at((3, -4.3)).to((3, -5.8)).color(ORANGE).label("C_f ?\n(MOS)", loc="top", fontsize=9))
    d.add(elm.Ground().at((3, -5.8)))
    d.add(elm.Label().at((3.5, -4.0)).label("vbf", fontsize=10, color=ORANGE))
    line(d, [(3, -4.3), (4.0, -4.3), (4.0, -7.4), (9.8, -7.4)], ORANGE)
    # ---- DAC bit legs (b0 and b5 drawn), switched at the gate
    for x, xs, lab in ((7.5, 4.8, "b0: 1 unit\n4 × 2/5 µm "), (12.5, 9.8, "b5: 32 units")):
        g = nfet(d, x, -4.0, True, lab, x + 1.5)
        line(d, [(xs, -7.4), (xs, g[1])], ORANGE)
        d.add(elm.Switch().right().at((xs, g[1])).to(g).color(ORANGE))
        d.add(elm.Label().at((xs + 0.4, g[1] - 0.55)).label("bit", fontsize=8, color=GREY))
        line(d, [(x, -4.0), (x, -3.2)])
    d.add(elm.Dot().at((4.8, -7.4)).color(ORANGE))
    d.add(elm.Label().at((10.3, -6.4)).label("b1 ... b4", fontsize=10, color=GREY))
    d.add(elm.Label().at((7.0, -7.85)).label("vbf to every bit's gate switch (on: vbf, off: ground)", fontsize=8,
                                             color=ORANGE))
    # ---- base leg + its own diode MDB (vbb)
    gb = nfet(d, 15.5, -4.0, False)
    d.add(elm.Label().at((14.0, -6.1)).label("base\n120 × 2/2 µm", fontsize=9))
    line(d, [(15.5, -4.0), (15.5, -3.2)])
    gD = nfet(d, 18.5, -4.0, True)
    line(d, [gD, (gD[0], -4.0), (18.5, -4.0)], BLUE)
    line(d, [gb, gD], BLUE)
    d.add(elm.Dot().at((18.5, -4.0)).color(BLUE))
    d.add(elm.Label().at((19.2, -4.35)).label("vbb", fontsize=10, color=BLUE))
    d.add(elm.Label().at((19.9, -5.4)).label("MDB (diode)\n18 × 2/2 µm", fontsize=9))
    line(d, [(3.5, -0.8), (3.5, 0.9), (18.5, 0.9), (18.5, -2.5)], BLUE)
    d.add(elm.SourceI().down().at((18.5, -2.5)).to((18.5, -4.0)).color(BLUE).label("≈ 24 µA", fontsize=9))
    # ---- vg rail, ring, fine leg
    line(d, [(7.5, -3.2), (15.5, -3.2)], "black", 3)
    d.add(elm.Label().at((6.9, -3.2)).label("vg", fontsize=11))
    box(d, 8.5, -0.8, 12.5, -2.6, "5-stage ring\n(current-fed)\n≈ 1.74 GHz")
    line(d, [(10.5, -0.8), (10.5, 0)])
    d.add(elm.Vdd().at((10.5, 0)))
    line(d, [(10.5, -2.6), (10.5, -3.2)])
    box(d, 13.3, -0.8, 16.5, -2.6, "fine leg\n(Vctrl from the\nloop filter)")
    line(d, [(14.9, -2.6), (14.9, -3.2)])
    d.add(elm.Label().at((8.0, -9.0)).label(
        "The ring draws exactly the DAC's current (base + bits + fine leg) out of vg: more current, faster ring.\n"
        "Orange: vb, filtered to vbf, feeds the bit gates. Blue: vbb feeds the base. Where to filter, and how much: the question.",
        fontsize=9))
    d.save(OUT, dpi=150, transparent=False)
print(OUT)
