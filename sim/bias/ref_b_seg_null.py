#!/usr/bin/env python3
"""Ring temperature null of bias B with the layout's segmented resistors (Claude, 2026-12-29, for Matt).

The bench that found the null (sim/dac/bias_dac_ring.py main(): bias B inline + inline DAC with bit gates straight on
vb, no filters, so no start-up kick on vbbf + the ideal-source ring), at code 16, 1.2 V, resistors typical, 20 and
40 C, ss / tt / ff, with four versions of bias B:
  single  the bench's own netlist: R1 rppd 0.5 x 96 um, RC 0.5 x 175 um, one piece each
  seg     the same with R1 = 6 and RC = 11 series segments of 0.5 x 16 um (the layout's split, Matt accepted 2026-12-29)
  sch     the xschem sheet bias_ref_b (segments + layout dummies; 13 / 12 fingers fixed)
  pex     its layout extraction layout/pex/bias_b.spice (magic C only; 13 / 12 fixed)
single / seg are swept over the CTAT copy fingers (c list, default 12); the PTAT copies stay 13.

    MAXPAR=4 tools/osic-mac python3 sim/bias/ref_b_seg_null.py [c list, e.g. 11,12,13] [--ptat 13]
Results: sim/bias/results/ref_b_seg_null.txt (overwritten with the last run's table).
"""
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
sys.argv = [sys.argv[0]] + sys.argv[1:]
ARGV = sys.argv[1:]
sys.argv = [sys.argv[0]]                     # keep bias_dac_ring's own argument parsing quiet
sys.path.insert(0, os.path.join(REPO, "sim", "dac"))
import biaslib  # noqa: E402
import bias_dac_ring as bdr  # noqa: E402
from biaslib import build_dir, header, ring_freq, run  # noqa: E402

CODE = 16
PT = int(ARGV[ARGV.index("--ptat") + 1]) if "--ptat" in ARGV else 13
pos = [a for i, a in enumerate(ARGV) if not a.startswith("--") and (i == 0 or ARGV[i - 1] != "--ptat")]
CS = tuple(int(x) for x in pos[0].split(",")) if pos else (12,)
CORNERS, TEMPS = ("ss", "tt", "ff"), (20, 40)
bdr.CODE = CODE
bdr.AP = PT


def seg(body):
    body = re.sub(r"^XR1 .*$", "".join(f"XR1_{i} {a} {b} 0 rppd w=0.5e-6 l=16e-6\n" for i, (a, b) in
                  enumerate(zip(["nr"] + [f"r1_{k}" for k in range(1, 6)], [f"r1_{k}" for k in range(1, 6)] + ["0"]))).rstrip(),
                  body, flags=re.M)
    body = re.sub(r"^XRC .*$", "".join(f"XRC_{i} {a} {b} 0 rppd w=0.5e-6 l=16e-6\n" for i, (a, b) in
                  enumerate(zip(["xc"] + [f"rc_{k}" for k in range(1, 11)], [f"rc_{k}" for k in range(1, 11)] + ["0"]))).rstrip(),
                  body, flags=re.M)
    assert body.count("rppd") == 17, body
    return body


def block(kind):
    if kind == "sch":
        t = open(os.path.join(REPO, "build/xschem/bias_ref_b.spice")).read()
        t = re.sub(r"^\*\*\.subckt", ".subckt", t, flags=re.M)
        t = re.sub(r"^\*\*\.ends", ".ends", t, flags=re.M)
        t = re.sub(r"^\.end\s*$", "", t, flags=re.M)
        return t + "\nXb vdd 0 vb vbb bicp bhv bias_ref_b\n"   # charge-pump outputs (2026-12-30) left open
    return open(os.path.join(REPO, "layout/pex/bias_b.spice")).read() + "\nXb vdd 0 vb vbb bicp bhv bias_b\n"   # outputs open (relayout 2026-12-30)


def body(kind, ac):
    full = bdr.circuit(ac, CODE)
    if kind == "single":
        return full
    if kind == "seg":
        return seg(full)
    return block(kind) + full[full.index("XMD "):]     # the bias replaced; the DAC (MD, MDB, bits, base) kept


def deck(kind, ac, c, t, name):
    return f"""* bias ({kind}) + dac + ring {c} {t} C, c = {ac}, code {CODE}
{header(c)}.temp {t}
Vdd vdd 0 1.2
{body(kind, ac)}{bdr.RING}.nodeset v(vg)=0.2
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


jobs = [(k, ac) for ac in CS for k in ("single", "seg")]
if PT == 13 and 12 in CS:
    jobs += [("sch", 12), ("pex", 12)]
b = build_dir("ref_b_seg_null")
decks = [(f"{k}_p{PT}_c{ac}_{c}_{t}", deck(k, ac, c, t, f"{k}_p{PT}_c{ac}_{c}_{t}"))
         for k, ac in jobs for c in CORNERS for t in TEMPS]
logs = run(b, decks)
bad = [f"{n}: {w}" for n, lg in logs.items() for w in ("singular", "Transient op started", "too small", "rror") if w in lg]
out = [f"Bias B + inline DAC + ring (sim/dac/bias_dac_ring.py circuit), code {CODE}, 1.2 V, resistors typical; "
       f"{PT} PTAT + c CTAT copy fingers",
       f"{'c':>3} {'bias':>6} {'corner':>6} {'f20 MHz':>9} {'f40 MHz':>9} {'20-40 C MHz':>12} {'vg20 V':>7}"]
for k, ac in jobs:
    for c in CORNERS:
        f, vg = {}, {}
        for t in TEMPS:
            f[t], vg[t] = ring_freq(b, f"{k}_p{PT}_c{ac}_{c}_{t}")
        out.append(f"{ac:3d} {k:>6} {c:>6} {f[20]/1e6:9.1f} {f[40]/1e6:9.1f} {(f[40]-f[20])/1e6:+12.2f} {vg[20]:7.3f}")
out.append("ngspice logs: " + ("clean" if not bad else "PROBLEMS: " + "; ".join(bad)))
txt = "\n".join(out) + "\n"
print(txt)
open(os.path.join(REPO, "sim", "bias", "results", "ref_b_seg_null.txt"), "w").write(txt)
