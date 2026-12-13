#!/usr/bin/env python3
"""Draw the PTAT (constant-gm) branch with its start-up circuit (teaching figure).
    tools/osic-mac python3 docs/img/gen_ptat_full_schematic.py  ->  docs/img/bias_ptat_with_startup.png
"""
import os
import matplotlib
matplotlib.use("Agg")
import schemdraw
import schemdraw.elements as elm

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bias_ptat_with_startup.png")
BLUE, ORANGE, GREY = "#1f77b4", "#ff7f0e", "#737373"


def line(d, pts, color="black"):
    for a, b in zip(pts, pts[1:]):
        d.add(elm.Line().at(a).to(b).color(color))


with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=11, bgcolor="white")
    # ---- core (as bias_ptat_branch.png): MP1/MN1 at x = 0, MP2/MN2/R1 at x = 6
    d.add(elm.PFet().theta(0).anchor("source").at((0, 0)))
    d.add(elm.PFet().theta(0).reverse().anchor("source").at((6, 0)))
    for x in (0, 6, -6):
        line(d, [(x, 0), (x, 0.5)])
        d.add(elm.Vdd().at((x, 0.5)))
    d.add(elm.Label().at((0.9, 0.35)).label("MP1"))
    d.add(elm.Label().at((7.3, -0.75)).label("MP2 (diode)"))
    line(d, [(1.37, -0.75), (4.63, -0.75)], BLUE)
    d.add(elm.Dot().at((4.0, -0.75)))
    line(d, [(4.0, -0.75), (4.0, -2.0), (6, -2.0)], BLUE)
    line(d, [(0, -1.5), (0, -3.0)])
    d.add(elm.Dot().at((0, -2.5)))
    d.add(elm.Label().at((0.45, -2.25)).label("n1"))
    d.add(elm.NFet().theta(0).anchor("drain").at((0, -3.0)))
    d.add(elm.Label().at((1.9, -4.45)).label("MN1 (diode), W"))
    line(d, [(0, -4.5), (0, -5.0)])
    d.add(elm.Ground().at((0, -5.0)))
    line(d, [(6, -1.5), (6, -3.0)])
    d.add(elm.Dot().at((6, -2.0)))
    d.add(elm.Label().at((6.45, -2.0)).label("n2"))
    d.add(elm.NFet().theta(0).reverse().anchor("drain").at((6, -3.0)))
    d.add(elm.Label().at((7.2, -3.75)).label("MN2, 4 × W"))
    line(d, [(6, -4.5), (6, -5.0)])
    d.add(elm.Dot().at((6, -5.0)))
    d.add(elm.Label().at((6.45, -5.0)).label("nr"))
    d.add(elm.Resistor().at((6, -5.0)).to((6, -7.5)).label("R1", loc="bottom", ofst=0.2))
    d.add(elm.Ground().at((6, -7.5)))
    line(d, [(1.37, -3.75), (4.63, -3.75)], ORANGE)
    d.add(elm.Dot().at((2.5, -3.75)))
    line(d, [(2.5, -3.75), (2.5, -2.5), (0, -2.5)], ORANGE)
    # ---- start-up: MS1 (weak PMOS, gate to ground) and MS2 (gate n1) make node x; MS3 (gate x) kicks n2 -> n1
    d.add(elm.PFet().theta(0).anchor("source").at((-6, 0)))
    d.add(elm.Label().at((-7.6, -0.75)).label("MS1\nweak, always on"))
    line(d, [(-4.63, -0.75), (-4.2, -0.75)], GREY)
    d.add(elm.Ground().at((-4.2, -0.75)))
    line(d, [(-6, -1.5), (-6, -3.0)])
    d.add(elm.Dot().at((-6, -2.65)))
    d.add(elm.Label().at((-6.45, -2.65)).label("x"))
    d.add(elm.NFet().theta(0).anchor("drain").at((-6, -3.0)))
    d.add(elm.Label().at((-7.5, -3.75)).label("MS2\non once\nn1 is up"))
    line(d, [(-6, -4.5), (-6, -5.0)])
    d.add(elm.Ground().at((-6, -5.0)))
    line(d, [(-4.63, -3.75), (-1.0, -3.75), (-1.0, -2.5), (0, -2.5)], ORANGE)
    d.add(elm.NFet().theta(0).reverse().anchor("drain").at((-2.0, -1.9)))
    d.add(elm.Label().at((-2.0, -1.15)).label("MS3: the kick"))
    line(d, [(-6, -2.65), (-3.37, -2.65)], GREY)
    line(d, [(-2.0, -3.4), (-1.0, -3.4)], ORANGE)
    d.add(elm.Dot().at((-1.0, -3.4)))
    line(d, [(-2.0, -1.9), (4.0, -1.9)], BLUE)
    d.add(elm.Dot().at((4.0, -1.9)))
    d.add(elm.Label().at((0, -9.2)).label(
        "Off state: n2 high, n1 low → MS2 off → MS1 pulls x high → MS3 on, joining n2 to n1: n2 pulled down, n1 pulled up (the kick).\n"
        "Running: n1 up → MS2 on → x low → MS3 off; only MS1's tiny current flows, outside the loop.\n"
        "Blue = n2 net, orange = n1 net, grey = start-up node x."))
    d.save(OUT, dpi=150, transparent=False)
print(OUT)
