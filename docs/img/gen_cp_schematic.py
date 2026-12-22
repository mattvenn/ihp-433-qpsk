#!/usr/bin/env python3
"""Charge-pump schematics drawn from the netlist in sim/cp/cplib.py (there is no xschem schematic yet):
docs/img/cp_schematic.png (the whole charge pump: reference, main pump, dummy buffer, replica and replica amplifier)
docs/img/cp_amp_schematic.png (the two-stage amplifier used for both, with both sets of sizes) and
docs/img/cp_repamp_schematic.png (the replica amplifier alone, with its sizes and connections).

    tools/osic-mac python3 docs/img/gen_cp_schematic.py
"""
import os
import sys

import schemdraw
import schemdraw.elements as e

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "sim", "cp"))
from cplib import P, B   # noqa: E402

BLUE, ORANGE = "#1f77b4", "#ff7f0e"
schemdraw.config(fontsize=11, lw=1.3)
q, r = P, P["rs"]
um = lambda w, l: f"{w:g}/{l:g}"


def fet(d, kind, x, y_top, gate_left, name, size, color="black", note=""):
    """A FET with its top terminal (NMOS drain, PMOS source) at (x, y_top); returns the element."""
    el = (e.NFet if kind == "n" else e.PFet)().right()   # explicit: elements inherit the last direction
    if gate_left:
        el = el.reverse()
    el = d.add(el.at((x, y_top)).anchor("drain" if kind == "n" else "source").color(color))
    lab = "\n".join(x for x in (name, size, note) if x)
    side = 0.25 if gate_left else -0.25
    d.add(e.Label().right().at((x + side, y_top - 0.75)).label(lab, loc="right" if gate_left else "left",
                                                     fontsize=9, color=color))
    return el


def line(d, *pts, color="black", dot_end=False):
    for a, b in zip(pts, pts[1:]):
        d.add(e.Line().at(a).to(b).color(color))
    if dot_end:
        d.add(e.Dot().at(pts[-1]).color(color))


def text(d, xy, s, color="black", loc="right", fs=10):
    d.add(e.Label().right().at(xy).label(s, loc=loc, fontsize=fs, color=color))


def gnd(d, xy):
    d.add(e.Ground().at(xy))


def vdd(d, xy, lab="1.2 V"):
    d.add(e.Vdd().at(xy).label(lab, fontsize=9))


# ------------------------------------------------------------------ the whole charge pump
d = schemdraw.Drawing(show=False)
YT, YG = 12.0, 1.0
# NMOS reference: ideal 178 uA into diode MNR
vdd(d, (-4, YT))
d.add(e.SourceI().at((-4, YT)).down().length(3).label(f"{q['icp']*1e6:.0f} µA\n(ideal)", loc="bottom", fontsize=9))
line(d, (-4, YT - 3), (-4, 4.0))
mnr = fet(d, "n", -4, 4.0, False, "MNR", um(q["wns"], q["lns"]))
line(d, mnr.absanchors["gate"], (mnr.absanchors["gate"][0], 4.4), (-4, 4.4), dot_end=True)
line(d, mnr.absanchors["source"], (-4, YG)); gnd(d, (-4, YG))
text(d, (mnr.absanchors["gate"][0] + 0.1, mnr.absanchors["gate"][1] - 0.25), "nb", BLUE, fs=10)

# main pump
vdd(d, (5, YT))
mps = fet(d, "p", 5, YT, False, "MPS", um(q["wps"], q["lps"]))
line(d, mps.absanchors["drain"], (5, 10.0))
d.add(e.Dot().at((5, 10.0)))
text(d, (5.05, 10.25), "x", fs=10)
line(d, (3.5, 10.0), (8.5, 10.0))
mpu = fet(d, "p", 3.5, 10.0, True, "MPU", um(q["wpsw"], q["lpsw"]))
mpud = fet(d, "p", 8.5, 10.0, False, "MPUD", um(q["wpsw"], q["lpsw"]))
text(d, (mpu.absanchors["gate"][0] - 0.05, mpu.absanchors["gate"][1]), "UPb", ORANGE, loc="left")
text(d, (mpud.absanchors["gate"][0] + 0.05, mpud.absanchors["gate"][1]), "UP", ORANGE)
# Vctrl node
line(d, mpu.absanchors["drain"], (3.5, 6.0))
d.add(e.Dot().at((3.5, 7.25)))
mnu = fet(d, "n", 3.5, 6.0, True, "MNU", um(q["wnsw"], q["lnsw"]))
mnud = fet(d, "n", 8.5, 6.0, False, "MNUD", um(q["wnsw"], q["lnsw"]))
text(d, (mnu.absanchors["gate"][0] - 0.05, mnu.absanchors["gate"][1]), "DN", ORANGE, loc="left")
text(d, (mnud.absanchors["gate"][0] + 0.05, mnud.absanchors["gate"][1]), "DNb", ORANGE)
line(d, mpud.absanchors["drain"], (8.5, 6.0))
line(d, mnu.absanchors["source"], (3.5, 4.0), (8.5, 4.0), mnud.absanchors["source"])
d.add(e.Dot().at((5, 4.0)))
text(d, (5.05, 4.25), "y", fs=10)
mns = fet(d, "n", 5, 4.0, False, "MNS", um(q["wns"], q["lns"]))
line(d, mns.absanchors["source"], (5, YG)); gnd(d, (5, YG))
# nb along the bottom to MNS and MNSr
line(d, (-4, 4.4), (-2.0, 4.4), (-2.0, 1.8), (6.6, 1.8), (6.6, mns.absanchors["gate"][1]), mns.absanchors["gate"], color=BLUE)
d.add(e.Dot().at((6.6, 1.8)).color(BLUE))

# Vctrl and the loop filter
line(d, (3.5, 7.25), (-0.5, 7.25))
text(d, (2.0, 7.55), "Vctrl", BLUE, fs=11)
d.add(e.Capacitor().at((1.2, 7.25)).down().length(2).label("C2\n0.72 pF", loc="bottom", fontsize=9))
d.add(e.Dot().at((1.2, 7.25))); gnd(d, (1.2, 5.25))
d.add(e.Resistor().at((-0.5, 7.25)).down().length(2).label("R\n64 kΩ", loc="top", fontsize=9))
d.add(e.Capacitor().at((-0.5, 5.25)).down().length(1.5).label("C1\n9.28 pF", loc="top", fontsize=9))
gnd(d, (-0.5, 3.75))
text(d, (-1.3, 8.3), "loop filter", fs=9)

# dummy node and its buffer (unity-gain follower)
line(d, (8.5, 7.25), (12.6, 7.25))
d.add(e.Dot().at((8.5, 7.25)))
text(d, (9.2, 7.55), "dummy", BLUE, fs=11)
d.add(e.Capacitor().at((10.3, 7.25)).down().length(1.0).label(f"Cdum\n{q['cdum']*1e12:g} pF", loc="bottom", fontsize=9))
d.add(e.Dot().at((10.3, 7.25))); gnd(d, (10.3, 6.25))
ob = d.add(e.Opamp().right().at((12.6, 7.25)).anchor("in1").label("dummy\nbuffer", loc="center", fontsize=8))
line(d, ob.absanchors["out"], (ob.absanchors["out"][0] + 0.4, ob.absanchors["out"][1]), (ob.absanchors["out"][0] + 0.4, 8.3), (12.2, 8.3), (12.2, 7.25))
d.add(e.Dot().at((12.2, 7.25)))
line(d, ob.absanchors["in2"], (ob.absanchors["in2"][0] - 0.5, ob.absanchors["in2"][1]))
text(d, (ob.absanchors["in2"][0] - 0.5, ob.absanchors["in2"][1]), "Vctrl", BLUE, loc="left")

# replica: 1/rs of one UP path on one DN path, always on
XR = 19.0
vdd(d, (XR, YT))
mpsr = fet(d, "p", XR, YT, True, "MPSr", um(q["wps"] / r, q["lps"]))
line(d, mpsr.absanchors["drain"], (XR, 10.0))
mpur = fet(d, "p", XR, 10.0, True, "MPUr", um(q["wpsw"] / r, q["lpsw"]))
text(d, (mpur.absanchors["gate"][0] - 0.05, mpur.absanchors["gate"][1]), "0 V (on)", loc="left", fs=9)
line(d, mpur.absanchors["drain"], (XR, 7.0))
d.add(e.Dot().at((XR, 7.75)))
mnur = fet(d, "n", XR, 7.0, True, "MNUr", um(q["wnsw"] / r, q["lnsw"]))
text(d, (mnur.absanchors["gate"][0] - 0.05, mnur.absanchors["gate"][1]), "1.2 V (on)", loc="left", fs=9)
line(d, mnur.absanchors["source"], (XR, 4.0))
mnsr = fet(d, "n", XR, 4.0, True, "MNSr", um(q["wns"] / r, q["lns"]))
line(d, mnsr.absanchors["source"], (XR, YG)); gnd(d, (XR, YG))
line(d, (6.6, 1.8), (16.9, 1.8), (16.9, mnsr.absanchors["gate"][1]), mnsr.absanchors["gate"], color=BLUE)
text(d, (14.0, 2.05), "nb", BLUE)
text(d, (XR + 0.1, 7.95), "rep", BLUE, fs=11)
d.add(e.Label().right().at((XR, 12.9)).label(f"replica: 1/{r:g} size, always on", fontsize=10, color=BLUE))

# replica amplifier: + = rep, − = Vctrl, out = pb
line(d, (XR, 7.75), (21.6, 7.75))
orp = d.add(e.Opamp().right().at((21.6, 7.75)).anchor("in2").label("replica\namp", loc="center", fontsize=8))
line(d, orp.absanchors["in1"], (orp.absanchors["in1"][0] - 0.5, orp.absanchors["in1"][1]))
text(d, (orp.absanchors["in1"][0] - 0.5, orp.absanchors["in1"][1]), "Vctrl", BLUE, loc="left")
# pb: amplifier out -> over the top -> both PMOS source gates
line(d, orp.absanchors["out"], (orp.absanchors["out"][0] + 0.4, orp.absanchors["out"][1]), (orp.absanchors["out"][0] + 0.4, 13.6), (13.5, 13.6), (13.5, mps.absanchors["gate"][1]),
     color=ORANGE)
line(d, mps.absanchors["gate"], mpsr.absanchors["gate"], color=ORANGE)
d.add(e.Dot().at((13.5, mps.absanchors["gate"][1])).color(ORANGE))
text(d, (9.5, 11.55), "pb", ORANGE, fs=11)
text(d, (-4.5, 15.4), "Current-steering charge pump with a dummy buffer and a replica-bias loop "
     "(sim/cp/cplib.py, W/L in µm)", fs=12)
text(d, (-4.5, 14.8), "Amplifiers: 3.3 V (VAPWR) hv input stage, output stage on 1.2 V. "
     "Matched switches swap the PMOS current between Vctrl and dummy.", fs=9)
d.save(os.path.join(HERE, "cp_schematic.png"), dpi=150, transparent=False)

# ------------------------------------------------------------------ the amplifier
def amp(a, sz=None, pins=("in−", "in+", "out")):
    """Draw bufnet on drawing a. sz: a size dict to label every device with (None: names only)."""
    z = lambda w, l: f"{sz[w]:g}/{sz[l]:g}" if sz else ""
    YA, YG = 11.0, 1.0
    text(a, (-4.0, YA + 0.4), "VAPWR 3.3 V", fs=10)
    line(a, (-4.0, YA), (12.0, YA))
    # tail: diode MTR fed by I_tail to ground, copy MT (gates facing)
    mtr = fet(a, "p", -3.0, YA, False, "MTR", z("wtl", "ltl"))
    line(a, mtr.absanchors["gate"], (mtr.absanchors["gate"][0], 9.1), (-3.0, 9.1)); a.add(e.Dot().at((-3.0, 9.1)))
    line(a, mtr.absanchors["drain"], (-3.0, 8.5))
    a.add(e.SourceI().at((-3.0, 8.5)).down().length(2.5).label("I_tail" + (f"\n{sz['itail']*1e6:g} µA" if sz else ""), loc="bottom", fontsize=9))
    gnd(a, (-3.0, 6.0))
    mt = fet(a, "p", 2.0, YA, True, "MT", z("wtl", "ltl"))
    line(a, mtr.absanchors["gate"], mt.absanchors["gate"])
    line(a, mt.absanchors["drain"], (2.0, 9.0)); a.add(e.Dot().at((2.0, 9.0))); text(a, (2.1, 9.25), "t", fs=10)
    line(a, (-0.5, 9.0), (4.5, 9.0))
    mi1 = fet(a, "p", -0.5, 9.0, True, "MI1", z("wpin", "lpin"))
    mi2 = fet(a, "p", 4.5, 9.0, False, "MI2", z("wpin", "lpin"))
    text(a, (mi1.absanchors["gate"][0] - 0.05, mi1.absanchors["gate"][1]), pins[0], ORANGE, loc="left")
    text(a, (mi2.absanchors["gate"][0] + 0.05, mi2.absanchors["gate"][1]), pins[1], ORANGE)
    line(a, mi1.absanchors["drain"], (-0.5, 5.0)); line(a, mi2.absanchors["drain"], (4.5, 5.0))
    # NMOS mirror load (gates facing), ML1 diode-connected
    ml1 = fet(a, "n", -0.5, 5.0, False, "ML1", z("wnl", "lnl"))
    ml2 = fet(a, "n", 4.5, 5.0, True, "ML2", z("wnl", "lnl"))
    line(a, ml1.absanchors["gate"], ml2.absanchors["gate"])
    line(a, ml1.absanchors["gate"], (ml1.absanchors["gate"][0], 5.6), (-0.5, 5.6)); a.add(e.Dot().at((-0.5, 5.6)))
    line(a, ml1.absanchors["source"], (-0.5, YG)); line(a, ml2.absanchors["source"], (4.5, YG))
    # o1 -> MO gate (MO's source on the 1.2 V rail)
    a.add(e.Dot().at((4.5, 6.2))); text(a, (4.0, 6.45), "o1", BLUE, loc="left", fs=10)
    vdd(a, (8.5, 9.8))
    mo = fet(a, "p", 8.5, 9.8, True, "MO", z("wpo", "lpo"), note="source on 1.2 V")
    line(a, (4.5, 6.2), (6.6, 6.2), (6.6, mo.absanchors["gate"][1]), mo.absanchors["gate"], color=BLUE)
    line(a, mo.absanchors["drain"], (8.5, 5.0))
    a.add(e.Dot().at((8.5, 6.2))); text(a, (8.65, 6.45), pins[2], BLUE)
    # sink: MS copies diode MSR, which I_sink feeds from VAPWR (gates facing)
    ms = fet(a, "n", 8.5, 5.0, False, "MS", z("wno", "lno"))
    msr = fet(a, "n", 11.0, 5.0, True, "MSR", z("wno", "lno"))
    line(a, ms.absanchors["gate"], msr.absanchors["gate"])
    line(a, msr.absanchors["gate"], (msr.absanchors["gate"][0], 5.6), (11.0, 5.6)); a.add(e.Dot().at((11.0, 5.6)))
    a.add(e.SourceI().at((11.0, YA)).down().length(3).label("I_sink" + (f"\n{sz['isink']*1e6:g} µA" if sz else ""), loc="bottom", fontsize=9))
    line(a, (11.0, YA - 3), (11.0, 5.0))
    line(a, ms.absanchors["source"], (8.5, YG)); line(a, msr.absanchors["source"], (11.0, YG))
    line(a, (-4.0, YG), (12.0, YG)); gnd(a, (2.0, YG))
    # Miller compensation: o1 -> Rz -> Cc -> out
    a.add(e.Dot().at((5.5, 6.2)))
    a.add(e.Resistor().at((5.5, 6.2)).down().length(2.6).color(ORANGE).label("Rz" + (f"\n{sz['rz']/1e3:g} kΩ" if sz else ""), loc="bottom", fontsize=11, color=ORANGE))
    cc = a.add(e.Capacitor().at((5.5, 3.6)).right().length(1.6).color(ORANGE)
              .label("Cc (Miller)" + (f" {sz['cc']*1e12:g} pF" if sz else ""), loc="bottom", fontsize=11, color=ORANGE))
    line(a, cc.absanchors["end"], (7.8, 3.6), (7.8, 6.2), (8.5, 6.2), color=ORANGE)
    a.add(e.Dot().at((7.8, 6.2)).color(ORANGE))


a = schemdraw.Drawing(show=False)
amp(a)
text(a, (-4.0, 13.4), "Two-stage amplifier (sim/cp/cplib.py bufnet): hv PMOS input pair on 3.3 V, "
     "output stage hung from 1.2 V", fs=12)
rows = [("", "dummy buffer (Matt, 2026-12-21)", "replica amp (AI first cut)")]
R = dict(B, **P["repamp"])
for k, lab, f in (("itail", "I_tail", lambda v: f"{v*1e6:g} µA"), ("wpin", "MI1, MI2", None),
                  ("wtl", "MT, MTR", None), ("wnl", "ML1, ML2", None), ("wpo", "MO", None),
                  ("wno", "MS, MSR", None), ("isink", "I_sink", lambda v: f"{v*1e6:g} µA"),
                  ("cc", "Cc", lambda v: f"{v*1e12:g} pF"), ("rz", "Rz", lambda v: f"{v/1e3:g} kΩ")):
    pair = {"wpin": "lpin", "wtl": "ltl", "wnl": "lnl", "wpo": "lpo", "wno": "lno"}
    g = (lambda s: f"{s[k]:g}/{s[pair[k]]:g} µm") if k in pair else (lambda s: f(s[k]))
    rows.append((lab, g(B), g(R)))
for i, (c0, c1, c2) in enumerate(rows):
    y = 12.4 - 0.42 * i
    text(a, (13.5, y), c0, fs=9)
    text(a, (15.6, y), c1, fs=9, color=BLUE if i else "black")
    text(a, (20.0, y), c2, fs=9, color=ORANGE if i else "black")
text(a, (13.5, 12.4 - 0.42 * len(rows) - 0.2), "follower: in− = out = dummy, in+ = Vctrl\n"
     "replica: in+ = rep, in− = Vctrl, out = pb", fs=9)
a.save(os.path.join(HERE, "cp_amp_schematic.png"), dpi=150, transparent=False)


# the replica amplifier on its own, with its sizes and its connections
ra = schemdraw.Drawing(show=False)
amp(ra, R, pins=("Vctrl", "rep", "pb"))
text(ra, (-4.0, 13.4), "Replica amplifier (AI first cut, sim/cp/cplib.py P['repamp']): W/L in µm, hv devices", fs=12)
text(ra, (-4.0, 12.8), "in+ = rep (replica middle node), in− = Vctrl, out = pb (gate of MPS and MPSr). "
     "Slow first stage (2 µA, 10 pF), strong output stage (200 µA)", fs=9)
ra.save(os.path.join(HERE, "cp_repamp_schematic.png"), dpi=150, transparent=False)
print("wrote cp_schematic.png, cp_amp_schematic.png, cp_repamp_schematic.png")
