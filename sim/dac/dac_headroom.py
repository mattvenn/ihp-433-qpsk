#!/usr/bin/env python3
"""DAC headroom knee (Claude, 2026-12-29, Matt: "what happens when headroom runs out?"): the coarse DAC's current into
vg against vg, 0.05-0.30 V, at ss 40 C and tt 27 C, codes 22 / 24 / 29 (the ff / tt / ss lock codes), on the xschem
sheet and the R+C layout extraction (layout/pex/coarse_dac_rc.spice). Ideal 24 uA into vb and vbb as coarse_dac.py.
Prints the current, its slope (output conductance, uA/mV) and the slope as ring frequency (6.6 MHz/uA, KRING of
ref_b_mc.py), and the vg where the current is 1 % and 5 % below its value at 0.3 V.
    tools/osic-mac python3 sim/dac/dac_headroom.py > sim/dac/results/dac_headroom.txt
"""
import os, re, subprocess, sys
import numpy as np
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
from biaslib import build_dir, run, header
KR = 6.6
xs = os.path.join(REPO, "build", "dac_headroom", "xs"); os.makedirs(xs, exist_ok=True)
subprocess.run(["xschem", "-n", "-s", "-q", "-x", "-o", xs, "coarse_dac.sch"], cwd=os.path.join(REPO, "xschem"),
               check=True, capture_output=True)
t = open(os.path.join(xs, "coarse_dac.spice")).read()
t = re.sub(r"^\*\*\.subckt", ".subckt", t, flags=re.M); t = re.sub(r"^\*\*\.ends", ".ends", t, flags=re.M)
t = re.sub(r"^\.end\s*$", "", t, flags=re.M)
sch = os.path.join(xs, "coarse_dac_sub.spice"); open(sch, "w").write(t)
NETS = {"sch": sch, "rc": os.path.join(REPO, "layout", "pex", "coarse_dac_rc.spice")}
COND = [("ss", 40), ("tt", 27)]
CODES = [22, 24, 29]
VG = np.round(np.arange(0.05, 0.3001, 0.005), 3)
decks = []
for var, path in NETS.items():
    for c, T in COND:
        for code in CODES:
            src = "".join(f"Vb{j} b{j} 0 {1.2 if (code >> j) & 1 else 0}\nVbn{j} bn{j} 0 {0 if (code >> j) & 1 else 1.2}\n"
                          for j in range(6))
            decks.append((f"{var}_{c}_{code}", f"* dac headroom\n{header(c)}.temp {T}\n.include {path}\n"
                          f"Ir 0 vb 24u\nIrb 0 vbb 24u\nVg vg 0 0.3\n{src}"
                          "Xdac vb vbb b0 b1 b2 b3 b4 b5 bn0 bn1 bn2 bn3 bn4 bn5 vg 0 coarse_dac\n"
                          ".control\ndc Vg 0.05 0.30 0.005\nprint i(Vg)\n.endc\n.end\n"))
logs = run(build_dir("dac_headroom"), decks)
print("Coarse DAC current into vg against vg; ideal 24 uA references; ring scale 6.6 MHz/uA")
for c, T in COND:
    for code in CODES:
        for var in NETS:
            lg = logs[f"{var}_{c}_{code}"]
            vals = [float(m.group(2)) for m in re.finditer(r"^\s*(\d+)\s+[-\d.e+]+\s+([-\d.e+]+)\s*$", lg, re.M)]
            i = -np.array(vals[:len(VG)])
            if len(i) != len(VG):
                print(f"{c} code {code} {var}: parse failed ({len(i)} points)"); continue
            g = np.gradient(i, VG) * 1e-3   # A per mV
            i30 = i[-1]
            k1 = VG[np.argmax(i >= 0.99 * i30)]; k5 = VG[np.argmax(i >= 0.95 * i30)]
            row = lambda v: (i[np.argmin(abs(VG - v))], g[np.argmin(abs(VG - v))])
            s = " | ".join(f"vg {v:.2f}: {row(v)[0]*1e6:6.1f} uA, {row(v)[1]*1e9:6.1f} nA/mV = {row(v)[1]*1e6*KR*1e3:5.2f} kHz/mV"
                           for v in (0.10, 0.12, 0.14, 0.16, 0.20, 0.30))
            print(f"{c} {T}C code {code} {var:>3}: 1 % below I(0.3 V) at vg {k1:.3f} V, 5 % at {k5:.3f} V | {s}")
bad = [k for k, v in logs.items() for w in ("singular", "rror", "too small") if w in v]
print("ngspice logs: " + ("clean" if not bad else "PROBLEMS in " + ", ".join(bad)))
