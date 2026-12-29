#!/usr/bin/env python3
"""LVS references for the ring VCO and the coarse DAC, derived from the xschem netlists of their sheets
(Claude, 2026-12-29). Netlists each sheet headless (xschem), then rewrites it for the IHP KLayout LVS reader.

    tools/osic-mac python3 layout/gen/rdref.py      # writes layout/ref/ring_vco.spice, coarse_dac.spice, ring_dac.spice
"""
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def ref_from_xschem(sch, name, drop=r"C\w*", out=None):
    """LVS reference from the xschem netlist of xschem/<sch>.sch: MOS as M lines (the IHP reader maps only M lines
    onto its MOS classes), rhigh / rppd as 3-terminal R lines; lines whose element name matches <drop> are left
    out (the wiring-estimate capacitors). Returns the text and writes <out> (default layout/ref/<name>.spice)."""
    xs = os.path.join(REPO, "build", "ring_dac", "xs")
    os.makedirs(xs, exist_ok=True)
    subprocess.run(["xschem", "-n", "-s", "-q", "-x", "-o", xs, sch + ".sch"], cwd=os.path.join(REPO, "xschem"),
                   check=True, capture_output=True)
    src = open(os.path.join(xs, sch + ".spice")).read()
    lines = [f"* {name}: LVS reference from the xschem netlist of xschem/{sch}.sch (layout/gen/rdref.py)"]
    dropped = []
    for ln in src.splitlines():
        s = ln.strip()
        if s.startswith("**.subckt"):
            lines.append(".subckt " + name + " " + " ".join(s.split()[2:]))
        elif s.startswith("**.ends"):
            lines.append(".ends")
        elif not s or s.startswith(("*", ".")):
            continue
        elif re.fullmatch(drop, s.split()[0]):
            dropped.append(s)
        elif s.startswith("X") and len(set(s.split()[1:5])) == 1 and "sg13_" in s:
            dropped.append(s + " (every terminal on one net: KLayout's extraction leaves such a device out)")
        elif s.startswith("X"):
            t = s.split()
            model = next(x for x in t[1:] if "=" not in x and x.startswith(("sg13_", "rppd", "rhigh")))
            i = t.index(model)
            nets, params = t[1:i], t[i + 1:]
            if model.startswith("sg13_"):
                lines.append(f"M{t[0][1:]} {' '.join(nets)} {model} {' '.join(params)}")
            else:
                p = dict(x.split("=") for x in params)
                lines.append(f"R{t[0][1:]} {' '.join(nets)} {model} w={float(p['w']) * 1e6:g}u "
                             f"l={float(p['l']) * 1e6:g}u m={p.get('m', 1)} b={p.get('b', 0)}")
        else:
            sys.exit(f"unexpected line in {sch}: {s}")
    out = out or os.path.join(REPO, "layout", "ref", name + ".spice")
    txt = "\n".join(lines) + "\n"
    if dropped:
        txt = txt.replace("\n.subckt", "\n* left out (not devices): " + "; ".join(dropped) + "\n.subckt", 1)
    open(out, "w").write(txt)
    print("wrote", out)
    return txt


if __name__ == "__main__":
    # ring_vco: Cw1-5 / Cvg are wiring estimates (the sheet says: delete for LVS); Cc is built as a Metal1-3 comb,
    # not a device: the extraction has it as coupling, LVS cannot see it
    ref_from_xschem("ring_vco", "ring_vco", drop=r"C\w+")
    ref_from_xschem("coarse_dac", "coarse_dac", drop=r"$^")
    # ring_dac: both blocks, joined on vg and vss (the LVS flattens the subcircuits)
    a = open(os.path.join(REPO, "layout", "ref", "ring_vco.spice")).read()
    b = open(os.path.join(REPO, "layout", "ref", "coarse_dac.spice")).read()
    ports = "vg ck ck4 vdd vss vb vbb " + " ".join(f"b{j}" for j in range(6)) + " " + " ".join(f"bn{j}" for j in range(6))
    top = (f".subckt ring_dac {ports}\nXring vg ck ck4 vdd vss ring_vco\n"
           f"Xdac vb vbb {' '.join(f'b{j}' for j in range(6))} {' '.join(f'bn{j}' for j in range(6))} vg vss coarse_dac\n.ends\n")
    open(os.path.join(REPO, "layout", "ref", "ring_dac.spice"), "w").write(
        "* ring_dac: ring_vco + coarse_dac on one vg (layout/gen/rdref.py)\n" + a + b + top)
    print("wrote layout/ref/ring_dac.spice")
