#!/usr/bin/env python3
"""Draw the CTAT branch of bias reference B (teaching figure).
    tools/osic-mac python3 docs/img/gen_ctat_schematic.py  ->  docs/img/bias_ctat_branch.png
"""
import os
import matplotlib
matplotlib.use("Agg")
import schemdraw
import schemdraw.elements as elm

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bias_ctat_branch.png")
BLUE, ORANGE = "#1f77b4", "#ff7f0e"
with schemdraw.Drawing(show=False) as d:
    d.config(fontsize=12, bgcolor="white")
    # left column
    mpb = d.add(elm.PFet().theta(0).anchor("source").at((0, 0)).label("MPB\n(PMOS diode)", loc="lft", ofst=(-0.3, 0)))
    d.add(elm.Line().at((0, 0)).to((0, 0.5)))
    d.add(elm.Vdd().at((0, 0.5)).label("VDD"))
    d.add(elm.Line().at((0, -1.5)).to((0, -2.5)))
    d.add(elm.Dot().at((0, -2.0)).label("zc", loc="left"))
    mb = d.add(elm.NFet().theta(0).anchor("drain").at((0, -2.5)).label("MB\n(follower)", loc="lft", ofst=(-0.3, 0)))
    d.add(elm.Line().at((0, -4.0)).to((0, -4.5)))
    d.add(elm.Dot().at((0, -4.5)).label("xc", loc="left"))
    d.add(elm.Resistor().at((0, -4.5)).to((0, -7.5)).label("R2 (rppd)", loc="bottom", ofst=0.2))
    d.add(elm.Ground().at((0, -7.5)))
    # MPB diode: gate to drain
    d.add(elm.Line().at((1.37, -0.75)).to((3.63, -0.75)))
    d.add(elm.Dot().at((2.0, -0.75)))
    d.add(elm.Line().at((2.0, -0.75)).to((2.0, -2.0)))
    d.add(elm.Line().at((2.0, -2.0)).to((0, -2.0)))
    # right column
    mpa = d.add(elm.PFet().theta(0).reverse().anchor("source").at((5, 0)).label("MPA\n(copy)", loc="rgt", ofst=(0.3, 0)))
    d.add(elm.Line().at((5, 0)).to((5, 0.5)))
    d.add(elm.Vdd().at((5, 0.5)).label("VDD"))
    d.add(elm.Line().at((5, -1.5)).to((5, -3.5)))
    d.add(elm.Dot().at((5, -2.5)).label("yc", loc="right"))
    ma = d.add(elm.NFet().theta(0).reverse().anchor("drain").at((5, -3.5)).label("MA\n(sets VGS)", loc="rgt", ofst=(0.3, 0)))
    d.add(elm.Line().at((5, -5.0)).to((5, -5.5)))
    d.add(elm.Ground().at((5, -5.5)))
    # cross connections
    for a, b in (((5, -2.5), (2.6, -2.5)), ((2.6, -2.5), (2.6, -3.25)), ((2.6, -3.25), (1.37, -3.25))):
        d.add(elm.Line().at(a).to(b).color(BLUE))
    for a, b in (((0, -4.5), (3.0, -4.5)), ((3.0, -4.5), (3.0, -4.25)), ((3.0, -4.25), (3.63, -4.25))):
        d.add(elm.Line().at(a).to(b).color(ORANGE))
    d.add(elm.Label().at((2.5, -9.0)).label("I = VGS(MA) / R2  (down MPB, MB, R2; MPA copies it into MA)"))
    d.save(OUT, dpi=150, transparent=False)
print(OUT)
