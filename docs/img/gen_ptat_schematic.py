#!/usr/bin/env python3
"""Draw the PTAT (constant-gm) branch of bias reference B (teaching figure).
    tools/osic-mac python3 docs/img/gen_ptat_schematic.py  ->  docs/img/bias_ptat_branch.png
"""
import os
import matplotlib
matplotlib.use("Agg")
import schemdraw
import schemdraw.elements as elm

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bias_ptat_branch.png")
BLUE, ORANGE = "#1f77b4", "#ff7f0e"
with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=12, bgcolor="white")
    # PMOS mirror: MP1 left, MP2 (diode) right
    d.add(elm.PFet().theta(0).anchor("source").at((0, 0)).label("MP1", loc="lft", ofst=(-0.3, 0)))
    d.add(elm.PFet().theta(0).reverse().anchor("source").at((5, 0)).label("MP2\n(diode)", loc="rgt", ofst=(0.3, 0)))
    for x in (0, 5):
        d.add(elm.Line().at((x, 0)).to((x, 0.5)))
        d.add(elm.Vdd().at((x, 0.5)).label("VDD"))
    d.add(elm.Line().at((1.37, -0.75)).to((3.63, -0.75)).color(BLUE))
    d.add(elm.Dot().at((3.0, -0.75)))
    d.add(elm.Line().at((3.0, -0.75)).to((3.0, -2.0)).color(BLUE))
    d.add(elm.Line().at((3.0, -2.0)).to((5, -2.0)).color(BLUE))
    # left column: MN1 diode
    d.add(elm.Line().at((0, -1.5)).to((0, -3.0)))
    d.add(elm.Dot().at((0, -2.5)).label("n1", loc="left"))
    d.add(elm.NFet().theta(0).anchor("drain").at((0, -3.0)).label("MN1 (diode)\nW", loc="lft", ofst=(-0.3, 0)))
    d.add(elm.Line().at((0, -4.5)).to((0, -5.0)))
    d.add(elm.Ground().at((0, -5.0)))
    # right column: MN2 (K x W) with R1
    d.add(elm.Line().at((5, -1.5)).to((5, -3.0)))
    d.add(elm.Dot().at((5, -2.0)).label("n2", loc="right"))
    d.add(elm.NFet().theta(0).reverse().anchor("drain").at((5, -3.0)).label("MN2\nK × W", loc="rgt", ofst=(0.3, 0)))
    d.add(elm.Line().at((5, -4.5)).to((5, -5.0)))
    d.add(elm.Dot().at((5, -5.0)).label("nr", loc="right"))
    d.add(elm.Resistor().at((5, -5.0)).to((5, -7.5)).label("R1 (rppd)", loc="bottom", ofst=0.2))
    d.add(elm.Ground().at((5, -7.5)))
    # NMOS gates: MN1 is a diode, its gate drives MN2
    d.add(elm.Line().at((1.37, -3.75)).to((3.63, -3.75)).color(ORANGE))
    d.add(elm.Dot().at((2.0, -3.75)))
    d.add(elm.Line().at((2.0, -3.75)).to((2.0, -2.5)).color(ORANGE))
    d.add(elm.Line().at((2.0, -2.5)).to((0, -2.5)).color(ORANGE))
    d.add(elm.Label().at((2.5, -9.0)).label(
        "Same current in both sides (PMOS mirror). MN2 is K times wider, so it needs less VGS;\n"
        "the difference VGS(MN1) − VGS(MN2) sits across R1.  I ∝ 1 / (µ · R1²)   (plus a start-up circuit)"))
    d.save(OUT, dpi=150, transparent=False)
print(OUT)
