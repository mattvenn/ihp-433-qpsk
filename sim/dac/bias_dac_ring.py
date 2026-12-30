#!/usr/bin/env python3
"""Bias reference B + coarse DAC + ring, all transistor level (Matt's sizing, 2026-12-15): two sets of summing copies
(13 PTAT + c CTAT fingers of 2/4 um each): set A into MD (14 units of 4 x 2/5 um), set B into the base diode MDB
(18 x 2/2 um); bits 4 x 2/5 um per unit, gates on vb (bit on) or ground (off); base 120 x 2/2 um; all DAC drains on the
ring's vg directly. Ring frequency at ss / tt / ff, 20 / 30 / 40 C, 1.2 V, fixed code CODE; sweep c for the null.

    tools/osic-mac python3 sim/dac/bias_dac_ring.py [code] [c list, e.g. 11,12,13]
    tools/osic-mac python3 sim/dac/bias_dac_ring.py --pex [code] [c]

--pex (Claude, 2026-12-29): the same bias B (inline, c CTAT fingers, default 12: the null chosen 2026-12-15) feeding
three versions of DAC + ring, code 37 by default, ss / tt / ff at 20 and 40 C, 1.2 V: "bench" (this file's inline
DAC and ring: bit gates straight on vb, no tap), "xschem" (the coarse_dac and ring_vco sheets: switches, RF / CF,
RB / CBB, clock tap) and "pex" (layout/pex/ring_dac.spice, the two laid out and wired together, magic C only).
xschem against pex is the layout's effect. Also prints vbbf at the op and at the end (the filters hold a start-up
kick for tens of us, STATUS 0s). Results: sim/dac/results/bias_dac_ring_pex.txt.
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
import biaslib
from biaslib import build_dir, header, nm, pm, res, ring_freq, run

AP = 13
CORNERS, TEMPS = ("ss", "tt", "ff"), (20, 30, 40)
RING = biaslib.RING.replace("Fring vg 0 Vo -1\n", "")
PEX = "--pex" in sys.argv
VGIC = {}       # --vgic ss=0.137,tt=0.215,ff=0.299: vg held there during the op, so the transient starts with vg at
                # its running value and the filtered gates see no start-up step (the fix of STATUS 0s, sim/pll/dacstart.py)
if "--vgic" in sys.argv:
    VGIC = dict((k, float(v)) for k, v in (x.split("=") for x in sys.argv[sys.argv.index("--vgic") + 1].split(",")))
ARGS = [a for i, a in enumerate(sys.argv[1:], 1) if a not in ("--pex", "--vgic") and sys.argv[i - 1] != "--vgic"]
if __name__ == "__main__":
    CODE = int(ARGS[0]) if len(ARGS) > 0 else 37
    CS = tuple(int(x) for x in ARGS[1].split(',')) if len(ARGS) > 1 else ((12,) if PEX else (8, 9, 10, 11, 12))


def circuit(ac, code):
    s = nm("MN1", "n1", "n1", "0", 2, 4) + nm("MN2", "n2", "n1", "nr", 2, 4, m=4) + res("R1", "nr", "0", "rppd", 0.5, 96)
    s += pm("MP1", "n1", "n2", "vdd", 2, 4, m=2) + pm("MP2", "n2", "n2", "vdd", 2, 4, m=2)
    s += pm("MS1", "x", "0", "vdd", 0.15, 40) + nm("MS2", "x", "n1", "0", 4, 0.13) + nm("MS3", "n2", "x", "n1", 0.5, 0.13)
    s += nm("MA", "yc", "xc", "0", 20, 1) + nm("MB", "zc", "yc", "xc", 20, 0.5) + res("RC", "xc", "0", "rppd", 0.5, 175)
    s += pm("MPB", "zc", "zc", "vdd", 2, 4, m=2) + pm("MPA", "yc", "zc", "vdd", 2, 4, m=2)
    s += pm("MS4", "sc", "0", "vdd", 0.15, 40) + nm("MS5", "sc", "yc", "0", 4, 0.13) + nm("MS6", "zc", "sc", "0", 0.5, 0.13)
    for tag, node in (("A", "vb"), ("B", "vbb")):
        s += pm(f"MCP{tag}", node, "n2", "vdd", 2, 4, m=AP) + pm(f"MCC{tag}", node, "zc", "vdd", 2, 4, m=ac)
    s += nm("MD", "vb", "vb", "0", 2, 5, m=56) + nm("MDB", "vbb", "vbb", "0", 2, 2, m=18)
    for j in range(6):
        g = "vb" if (code >> j) & 1 else "0"
        s += nm(f"MBIT{j}", "vg", g, "0", 2, 5, m=4 * (1 << j))
    s += nm("MBASE", "vg", "vbb", "0", 2, 2, m=120)
    return s


def deck(ac, c, t, name):
    return f"""* bias + dac + ring {c} {t} C, c = {ac}
{header(c)}.temp {t}
Vdd vdd 0 1.2
{circuit(ac, CODE)}{RING}.nodeset v(vg)=0.2
.ic v(n1r)=0 v(n2r)=1.2 v(n3r)=0 v(n4r)=1.2 v(n5r)=0
.control
op
echo "VB $&v(vb) $&v(vbb) $&i(Vdd)"
save v(n1r) v(vg)
tran 2p {biaslib.TS}
wrdata {name}.dat v(n1r) v(vg)
.endc
.end
"""


def sheet_sub(name):
    """xschem netlist of xschem/<name>.sch as a real subcircuit."""
    import re
    import subprocess
    xs = os.path.join(REPO, "build", "ring_dac", "xs")
    os.makedirs(xs, exist_ok=True)
    subprocess.run(["xschem", "-n", "-s", "-q", "-x", "-o", xs, name + ".sch"], cwd=os.path.join(REPO, "xschem"),
                   check=True, capture_output=True)
    t = open(os.path.join(xs, name + ".spice")).read()
    t = re.sub(r"^\*\*\.subckt", ".subckt", t, flags=re.M)
    t = re.sub(r"^\*\*\.ends", ".ends", t, flags=re.M)
    t = re.sub(r"^\.end\s*$", "", t, flags=re.M)
    p = os.path.join(xs, name + "_sub.spice")
    open(p, "w").write(t)
    return p


def pex_main():
    b = build_dir(f"bias_dac_ring_pex_{CODE}" + ("_vgic" if VGIC else ""))
    bits = "".join(f"Vb{j} b{j} 0 {1.2 if (CODE >> j) & 1 else 0}\nVbn{j} bn{j} 0 {0 if (CODE >> j) & 1 else 1.2}\n"
                   for j in range(6))
    bl = " ".join(f"b{j}" for j in range(6)) + " " + " ".join(f"bn{j}" for j in range(6))
    sch = (f".include {sheet_sub('coarse_dac')}\n.include {sheet_sub('ring_vco')}\n{bits}"
           f"Xdac vb vbb {bl} vg 0 coarse_dac\nXring vg ck ck4 vdd 0 ring_vco\n")
    pex = (f".include {os.path.join(REPO, 'layout', 'pex', 'ring_dac.spice')}\n{bits}"
           f"Xrd vg ck ck4 vdd 0 vb vbb {bl} ring_dac\n")
    V = {"bench": (None, "n1r", None), "xschem": (sch, "xring.n1", "xdac"), "pex": (pex, "xrd.n1", "xrd")}
    temps = (20, 40)
    decks = []
    for ac in CS:
        bias = circuit(ac, CODE)
        bias = bias[:bias.index("XMD ")] if "XMD " in bias else bias
        for var, (blk, n1, dh) in V.items():
            for c in CORNERS:
                for t in temps:
                    name = f"{var}_c{ac}_{c}_{t}"
                    if var == "bench":
                        body, ics, fl = circuit(ac, CODE) + RING, "v(n1r)=0 v(n2r)=1.2 v(n3r)=0 v(n4r)=1.2 v(n5r)=0", ""
                    else:
                        r = n1[:-1]
                        body = bias + blk
                        ics = " ".join(f"v({r}{k})={0 if k % 2 else 1.2}" for k in range(1, 6))
                        if c in VGIC:
                            ics += f" v(vg)={VGIC[c]}"
                        fl = f'echo "FILT0 $&v({dh}.vbf) $&v({dh}.vbbf)"\n'
                    tail = (f"wrdata {name}_f.dat v({dh}.vbf) v({dh}.vbbf)\n" if dh else "")
                    decks.append((name, f"""* bias + dac + ring {var} {c} {t} C, c = {ac}, code {CODE}
{header(c)}.temp {t}
Vdd vdd 0 1.2
{body}.nodeset v(vg)=0.2
.ic {ics}
.control
op
{fl}echo "VB $&v(vb) $&v(vbb) $&i(Vdd)"
save v({n1}) v(vg){f" v({dh}.vbf) v({dh}.vbbf)" if dh else ""}
tran 2p {biaslib.TS}
wrdata {name}.dat v({n1}) v(vg)
{tail}.endc
.end
"""))
    logs = run(b, decks)
    import numpy as np
    out = [f"Bias B (13 PTAT + c CTAT fingers, inline) + coarse DAC + ring, code {CODE}, 1.2 V, resistors typical",
           "bench = this file's inline DAC + ring (bit gates on vb, no filters, no tap); xschem = the coarse_dac + "
           "ring_vco sheets; pex = layout/pex/ring_dac.spice (magic C only)",
           f"{'c':>3} {'corner':>6} {'netlist':>7} {'f20 MHz':>9} {'f40 MHz':>9} {'20-40 C MHz':>12} {'vg20 V':>7} "
           f"{'vbbf: op -> end of tran (mV)':>30}"]
    bad = []
    for ac in CS:
        for c in CORNERS:
            for var, (blk, n1, dh) in V.items():
                f, vg, dr = {}, {}, ""
                for t in temps:
                    name = f"{var}_c{ac}_{c}_{t}"
                    lg = logs[name]
                    bad += [f"{name}: {w}" for w in ("singular", "Transient op started", "too small", "rror") if w in lg]
                    f[t], vg[t] = ring_freq(b, name)
                    if dh and t == 20:
                        a = np.loadtxt(os.path.join(b, name + "_f.dat"))
                        v0 = float([ln for ln in lg.splitlines() if ln.startswith("FILT0")][0].split()[2])
                        dr = f"{v0 * 1e3:.2f} -> {a[-1, 3] * 1e3:.2f}"
                out.append(f"{ac:3d} {c:>6} {var:>7} {f[20]/1e6:9.1f} {f[40]/1e6:9.1f} {(f[40]-f[20])/1e6:+12.2f} "
                           f"{vg[20]:7.3f} {dr:>30}")
    out.append("ngspice logs: " + ("clean" if not bad else "PROBLEMS: " + "; ".join(bad)))
    txt = "\n".join(out) + "\n"
    print(txt)
    if VGIC:
        out.insert(2, "vg held during the op at " + ", ".join(f"{k} {v} V" for k, v in VGIC.items())
                   + " (xschem / pex only): the transient starts with vg at its running value")
        txt = "\n".join(out) + "\n"
    open(os.path.join(REPO, "sim", "dac", "results", "bias_dac_ring_pex" + ("_vgic" if VGIC else "") + ".txt"),
         "w").write(txt)


def main():
    b = build_dir(f"bias_dac_ring_{CODE}")
    decks = [(f"c{ac}_{c}_{t}", deck(ac, c, t, f"c{ac}_{c}_{t}")) for ac in CS for c in CORNERS for t in TEMPS]
    run(b, decks)
    print(f"Bias B + DAC + ring, all transistor level, code {CODE}, 1.2 V, resistors typical; {AP} PTAT + c CTAT fingers")
    print(f"{'c':>3} {'corner':>6} {'f20 MHz':>9} {'f30 MHz':>9} {'f40 MHz':>9} {'MHz/C':>7} {'20-40 C MHz':>12} {'vg30 V':>7}")
    for ac in CS:
        for c in CORNERS:
            f, vg = {}, {}
            for t in TEMPS:
                f[t], vg[t] = ring_freq(b, f"c{ac}_{c}_{t}")
            d = f[40] - f[20]
            print(f"{ac:3d} {c:>6} {f[20]/1e6:9.1f} {f[30]/1e6:9.1f} {f[40]/1e6:9.1f} {d/20/1e6:+7.3f} {d/1e6:+12.2f} "
                  f"{vg[30]:7.3f}")


if __name__ == "__main__":
    pex_main() if PEX else main()
