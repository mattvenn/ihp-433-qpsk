#!/usr/bin/env python3
"""How far do the TSPC dynamic nodes go outside the rails, and what does it cost? (Claude, 2026-12-29, for the ss stall
report, layout/pll_pex_notes.md.) The divider and quad_div4, as schematic and as magic C-only extraction, each alone on
an ideal 1.7357 GHz clock with the extracted clock tap's ss edges (78.8 / 69.1 ps 10-90 %), ss 1.16 V 40 C, p bits low.
Prints per block the nodes furthest outside 0 ... VDD after 3 ns, and for the worst ones the forward junction charge
per clock cycle (PSP103 operating-point currents ijs / ijd of every device whose source or drain is that node) against
the charge the node stores (extracted C + about 1 fF per um of gate it drives; an estimate).

    tools/osic-mac python3 sim/pll/diag/tspc_swing.py [quad|div] [sch|pex]
"""
import os, re, subprocess, sys
import numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
VDD, F = 1.16, 1.7357e9
T, TR, TF = 1 / F, 78.8e-12 / 0.8, 69.1e-12 / 0.8
TSTOP, T0 = 8e-9, 3e-9
blk, kind = sys.argv[1], sys.argv[2]
b = os.path.join(REPO, "build", "tspc_swing", f"{blk}_{kind}"); os.makedirs(b, exist_ok=True)
open(os.path.join(b, ".spiceinit"), "w").write(re.sub(r"num_threads=\d+", "num_threads=1", open(os.path.join(REPO, ".spiceinit")).read()))
cell = {"quad": "quad_div4", "div": "divider"}[blk]
if kind == "pex":
    txt = open(os.path.join(REPO, "layout", "pex", cell + ".spice")).read()
else:
    top = open(os.path.join(REPO, "build", "xschem", "pll_top.spice")).read()
    txt = "\n".join(m.group(0) for m in re.finditer(r"^\.subckt (?!pll_top\b).*?^\.ends", top, re.M | re.S))
pins = "ck ta tb tc td vdd 0" if blk == "quad" else "ck 0 0 0 0 0 0 mo1 mo6 q6 vdd 0"


def deck(save, name):
    return f"""* {blk} {kind}
.lib cornerMOSlv.lib mos_ss
.include /foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice
.temp 40
.options rshunt=1e12
{txt}
Vdd vdd 0 {VDD}
Vck ck 0 PULSE(0 {VDD} 0.1n {TR:.4g} {TF:.4g} {T / 2 - (TR + TF) / 2:.6g} {T:.8g})
xb {pins} {cell}
.control
save {save}
tran 2p {TSTOP:g} 0 2p
write {name}.raw
.endc
.end
"""


def run(save, name):
    open(os.path.join(b, name + ".spice"), "w").write(deck(save, name))
    p = subprocess.run(["ngspice", "-b", name + ".spice"], cwd=b, capture_output=True, text=True)
    log = p.stdout + p.stderr; open(os.path.join(b, name + ".log"), "w").write(log)
    if "too small" in log or "singular" in log: print("LOG PROBLEM", name)
    d = open(os.path.join(b, name + ".raw"), "rb").read(); i = d.index(b"Binary:\n"); h = d[:i].decode().splitlines()
    nv = next(int(x.split(":")[1]) for x in h if x.startswith("No. Variables")); k = h.index("Variables:")
    nm = [h[k + 1 + j].split()[1].lower() for j in range(nv)]
    a = np.frombuffer(d[i + 8:], "<f8"); a = a[:len(a) // nv * nv].reshape(-1, nv)
    return {n: a[:, j] for j, n in enumerate(nm)}


r = run("all", "all"); t = r["time"]; m = t > T0
rows = []
for n, y in r.items():
    if n == "time" or "#branch" in n or re.search(r"nsg13|#(noi|gp|si|di|bp|bs|bd|bi)", n): continue
    rows.append((max(-y[m].min(), y[m].max() - VDD), n, y[m].min(), y[m].max()))
rows.sort(reverse=True)
print(f"== {cell} {kind}: ss {VDD} V 40 C, {F / 1e9:.4f} GHz; {len(t)} points; furthest outside the rails after {T0 * 1e9:g} ns")
for x in rows[:12]: print(f"   {x[1]:28s} min {x[2]:+.3f}  max {x[3]:+.3f} V")
if kind == "pex":
    dev = {}
    for ln in txt.splitlines():
        q = ln.split()
        if q and q[0][0] in "Xx" and "mos" in ln: dev[q[0].lower()] = (q[1].lower(), q[2].lower(), q[3].lower(), q[5], float(re.search(r" w=([\d.]+)u", ln).group(1)))
    worst = [x[1] for x in rows if x[1].startswith("xb.") or x[1].startswith("v(xb.")][:6]
    worst = [re.sub(r"^v\((.*)\)$", r"\1", w)[3:] for w in worst]
    # both junctions of every such device are summed: an upper bound, whichever end the model calls the drain
    sel = [(w, x, o) for w in worst for x in dev if w in (dev[x][0], dev[x][2]) for o in ("ijs", "ijd")]
    vec = lambda x, o: f"@n.xb.{x}.n{dev[x][3]}[{o}]"  # noqa: E731
    r2 = run(" ".join(f"v(xb.{w})" for w in worst) + " " + " ".join(sorted({vec(x, o) for _, x, o in sel})), "junc")
    t2 = r2["time"]; m2 = t2 > T0; ncyc = (t2[-1] - T0) * F
    trap = np.trapezoid if hasattr(np, "trapezoid") else np.trapz
    cap = {}
    for ln in txt.splitlines():
        q = ln.split()
        if q and q[0][0] == "C":
            c = float(q[3].rstrip("f"))
            for z in (q[1].lower(), q[2].lower()): cap[z] = cap.get(z, 0) + c
    print("   node: peak junction current, junction charge per clock cycle (upper bounds), charge stored (C x VDD, estimate)")
    for w in worst:
        i = sum(np.abs(r2[f"i({vec(x, o)})"]) for ww, x, o in sel if ww == w)
        c = cap.get(w, 0) + sum(d[4] for d in dev.values() if d[1] == w)
        print(f"   {w:24s} {np.abs(i[m2]).max() * 1e9:10.3g} nA {trap(np.abs(i[m2]), t2[m2]) / ncyc * 1e18:10.3g} aC   {c * VDD * 1e3:10.4g} aC")
