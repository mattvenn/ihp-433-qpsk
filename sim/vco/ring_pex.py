#!/usr/bin/env python3
"""Extracted ring against the schematic: how much slower is the laid-out ring, and what does that leave on vg?

The current-fed bench of nmos_width_sweep.py (ideal current source on vg, 100 fF on vg, 27 C), its measurement
(frequency over the last 10 periods of n1 at the middle of its actual swing; vg averaged over the same periods), run on:
  sch     : the schematic ring, NMOS 2.5/0.13 um, PMOS 5/0.13 um, 2 fF wiring per node (as nmos_width_sweep.py)
  pex     : layout/pex/ring5.spice (magic R + C, coupling double count fixed; layout/pex.sh), as extracted, with
            the model's pre_layout flag as written (default 1)
  pex_pl0 : the same with pre_layout=0 on every device (the model's own allowance for layout overlap and
            fringe capacitance switched off: the lower bound if the extraction already holds all of it). Not like
            for like with sch / pex: under investigation separately.
The layout is v2 (layout/gen/ring5.py default: each PMOS folded into two fingers sharing one drain). The v1 results
(one finger per PMOS, layout/gen/ring5.py -rd foldp=0), from the same script and bench, are appended to the
results file for comparison (V1 below).
at ss / 1.14 V and tt / 1.2 V, the feed current stepped 160-320 uA. The current and vg for 1.74 GHz come from
interpolation; the slowdown is f_sch / f_pex at the same current.

Run from the repo root (tools/osic-mac starts the pinned tools image with ihp-sg13g2):
    tools/osic-mac python3 sim/vco/ring_pex.py          (REPLOT=1 re-measures build/ring_pex/ without ngspice)
Text results: sim/vco/results/ring_pex.txt; figure build/ring_pex/ring_pex.png.
"""
import os, re, shutil, subprocess
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CVG, TS = 100e-15, 40e-9
CURR = np.arange(160e-6, 321e-6, 10e-6)
TARGET = 1.74e9
CORNERS = [("ss", 1.14), ("tt", 1.2)]
VARIANTS = ["sch", "pex", "pex_pl0"]
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PEX = os.path.join(REPO, "layout", "pex", "ring5.spice")
BUILD = os.path.join(REPO, "build", "ring_pex")
RES = os.path.join(REPO, "sim", "vco", "results", "ring_pex.txt")
os.makedirs(BUILD, exist_ok=True)
# v1 layout (one finger per PMOS, cell 7.03 x 12.14 um), this script's results of 2026-12-09, kept for comparison
V1 = """At 1.74 GHz:
    corner  netlist    I uA    vg V  MHz/uA
 ss 1.14 V      sch   219.5   0.150    6.06
 ss 1.14 V   pex_v1   227.9   0.136    5.82
 ss 1.14 V  pex_pl0   164.0   0.208    8.32
  tt 1.2 V      sch   205.6   0.285    6.46
  tt 1.2 V   pex_v1   213.4   0.272    6.20
  tt 1.2 V  pex_pl0   160.0   0.331    8.74   OUT OF SWEEP: the target lies beyond the end, value clamped

Slowdown at equal current (f_sch / f_pex), at the current the schematic needs for 1.74 GHz and at 220 uA:
  ss   pex_v1: at 219 uA 1.740 / 1.691 GHz = 1.0289; at 220 uA 1.0289; extra current for 1.74 GHz +8.4 uA, vg change -13.8 mV
  ss  pex_pl0: at 219 uA 1.740 / 2.182 GHz = 0.7975; at 220 uA 0.7975; extra current for 1.74 GHz -55.5 uA, vg change +58.5 mV
  tt   pex_v1: at 206 uA 1.740 / 1.692 GHz = 1.0286; at 220 uA 1.0286; extra current for 1.74 GHz +7.8 uA, vg change -12.7 mV
  tt  pex_pl0: at 206 uA 1.740 / 2.197 GHz = 0.7918; at 220 uA 0.7914; extra current for 1.74 GHz -45.6 uA, vg change +46.1 mV

Extracted capacitance per ring node (fF), v1:
 node  total  to VDD  to VSS  to vg  to ring   ring neighbours
   a1   2.57    0.85    0.80   0.39     0.53   a2 0.23, a3 0.04, a4 0.04, a5 0.23
   a2   2.23    1.05    0.25   0.48     0.44   a1 0.23, a3 0.22
   a3   2.23    1.05    0.23   0.48     0.47   a1 0.04, a2 0.22, a4 0.22
   a4   2.23    1.05    0.23   0.48     0.47   a1 0.04, a3 0.22, a5 0.22
   a5   2.24    1.05    0.25   0.48     0.45   a1 0.23, a4 0.22
PMOS drain junction per stage, v1: AD 1.70 pum^2, PD 10.68 um (in the device lines, not in the C above).
"""
shutil.copy(os.path.join(REPO, ".spiceinit"), BUILD)

SCH_RING = """.param cwire=2f
.subckt inv in out vdd vg
XMN out in vg  0   sg13_lv_nmos w=2.5u l=0.13u ng=1
XMP out in vdd vdd sg13_lv_pmos w=5u l=0.13u ng=1
Cw  out 0 {cwire}
.ends
X1 n1 n2 vdd vg inv
X2 n2 n3 vdd vg inv
X3 n3 n4 vdd vg inv
X4 n4 n5 vdd vg inv
X5 n5 n1 vdd vg inv
"""
# layout/pex/ring5.spice ports: a1..a5 vg VDD VSS; stage k drives a(k+1) from a(k), as X<k> n<k> n<k+1> above
PEX_RING = "Xring n1 n2 n3 n4 n5 vg vdd 0 ring5\n"


def pl0_copy():
    """layout/pex/ring5.spice with pre_layout=0 on every device line."""
    out = os.path.join(BUILD, "ring5_pl0.spice")
    with open(out, "w") as fh:
        for ln in open(PEX):
            if re.match(r"^X\S* .* sg13_lv_[np]mos ", ln):
                ln = ln.rstrip("\n") + " pre_layout=0\n"
            fh.write(ln)
    return out


def deck(var, corner, vdd):
    ring = SCH_RING if var == "sch" else (
        f".include {PEX if var == 'pex' else pl0_copy()}\n" + PEX_RING)
    d = f"""* ring {var}, ideal current feed, {corner}, {vdd} V, 27C
.lib cornerMOSlv.lib mos_{corner}
.temp 27
Vdd vdd 0 {vdd}
Itail vg 0 300u
Cvg vg 0 {CVG}
{ring}.ic v(n1)=0 v(n2)={vdd} v(n3)=0 v(n4)={vdd} v(n5)=0 v(vg)=0.2
.control
save v(n1) v(vg)
"""
    for k, i in enumerate(CURR):
        d += f"alter Itail dc={i:.4e}\ntran 2p {TS} uic\nwrdata {var}_{corner}_{k}.dat v(n1) v(vg)\ndestroy all\n"
    return d + ".endc\n.end\n"


def measure(fname):
    """As nmos_width_sweep.py: n1 crossings at mid-swing (second half), last 10 periods; vg averaged over them."""
    a = np.loadtxt(os.path.join(BUILD, fname))
    t, n1, vg = a[:, 0], a[:, 1], a[:, 3]
    late = t > TS / 2
    mid = (n1[late].min() + n1[late].max()) / 2
    k = np.where((n1[:-1] < mid) & (n1[1:] >= mid))[0]
    tc = t[k] + (mid - n1[k]) / (n1[k + 1] - n1[k]) * (t[k + 1] - t[k])
    tc = tc[tc > 10e-9]
    t0, t1 = tc[-11], tc[-1]
    w = (t >= t0) & (t <= t1)
    return 10 / (t1 - t0), np.trapezoid(vg[w], t[w]) / (t1 - t0)


def node_caps():
    """Total extracted C per ring node (sub-nodes a1.n0 ... folded into a1), split by the other terminal."""
    base = lambda n: re.sub(r"\.[nt]\d+$", "", n)
    c = defaultdict(lambda: defaultdict(float))
    for ln in open(PEX):
        if ln.startswith("C"):
            t = ln.split()
            a, b, v = base(t[1]), base(t[2]), float(t[3].rstrip("f"))
            c[a][b] += v
            c[b][a] += v
    return c


jobs = {}
for corner, vdd in ([] if os.environ.get("REPLOT") else CORNERS):
    for var in VARIANTS:
        name = f"{var}_{corner}"
        open(os.path.join(BUILD, name + ".spice"), "w").write(deck(var, corner, vdd))
        jobs[name] = subprocess.Popen(["/foss/tools/bin/ngspice", "-b", name + ".spice"], cwd=BUILD,
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
res = {}
for corner, vdd in CORNERS:
    for var in VARIANTS:
        name = f"{var}_{corner}"
        if name in jobs:
            open(os.path.join(BUILD, name + ".log"), "w").write(jobs[name].communicate()[0])
        log = open(os.path.join(BUILD, name + ".log")).read()
        for bad in ("rror", "singular", "Transient op started", "too small"):
            if bad in log:
                raise SystemExit(f"{name}: '{bad}' in the ngspice log")
        res[(var, corner)] = np.array([measure(f"{var}_{corner}_{k}.dat") for k in range(len(CURR))])

L = []
L.append("Extracted ring (layout/ring5.gds -> layout/pex/ring5.spice) against the schematic (2 fF per node).")
L.append("Layout v2: each PMOS folded into two fingers (2 x 2.5 um) sharing one drain; v1 (one finger) at the end.")
L.append(f"Ideal current feed on vg, 100 fF on vg, 27 C; feed current {CURR[0]*1e6:.0f}-{CURR[-1]*1e6:.0f} uA.")
L.append("sch = schematic; pex = extraction as written by magic (pre_layout as written, default 1);")
L.append("pex_pl0 = the same with pre_layout=0 on every device (not physical: drops gate overlap C that no extractor adds back (settled 2026-12-09, keep pre_layout=1)).\n")
L.append(f"At {TARGET/1e9:.2f} GHz:")
L.append(f"{'corner':>10} {'netlist':>8} {'I uA':>7} {'vg V':>7} {'MHz/uA':>7}")
at = {}
for corner, vdd in CORNERS:
    for var in VARIANTS:
        f, vg = res[(var, corner)][:, 0], res[(var, corner)][:, 1]
        assert np.all(np.diff(f) > 0), f"{var} {corner}: f not monotonic in I"
        i_t = np.interp(TARGET, f, CURR)
        vg_t = np.interp(TARGET, f, vg)
        slope = np.interp(TARGET, f[1:], np.diff(f) / np.diff(CURR)) / 1e12
        at[(var, corner)] = (i_t, vg_t)
        edge = "" if f[0] < TARGET < f[-1] else "   OUT OF SWEEP: the target lies beyond the end, value clamped"
        L.append(f"{corner + ' ' + str(vdd) + ' V':>10} {var:>8} {i_t*1e6:7.1f} {vg_t:7.3f} {slope:7.2f}{edge}")
L.append("\nSlowdown at equal current (f_sch / f_pex), at the current the schematic needs for "
         f"{TARGET/1e9:.2f} GHz and at 220 uA:")
for corner, vdd in CORNERS:
    i_s = at[("sch", corner)][0]
    for var in VARIANTS[1:]:
        fs = lambda i, v: np.interp(i, CURR, res[(v, corner)][:, 0])
        L.append(f"  {corner} {var:>8}: at {i_s*1e6:.0f} uA {fs(i_s, 'sch')/1e9:.3f} / {fs(i_s, var)/1e9:.3f} GHz = "
                 f"{fs(i_s, 'sch')/fs(i_s, var):.4f}; at 220 uA {fs(220e-6, 'sch')/fs(220e-6, var):.4f}; "
                 f"extra current for {TARGET/1e9:.2f} GHz {(at[(var, corner)][0]-i_s)*1e6:+.1f} uA, "
                 f"vg change {(at[(var, corner)][1]-at[('sch', corner)][1])*1e3:+.1f} mV")

L.append("\nExtracted capacitance per ring node (fF; total = everything on the node, coupling included), "
         "against the schematic's 2 fF to ground:")
c = node_caps()
ring = [f"a{i}" for i in range(1, 6)]
L.append(f"{'node':>5} {'total':>6} {'to VDD':>7} {'to VSS':>7} {'to vg':>6} {'to ring':>8}   ring neighbours")
for n in ring:
    rn = {m: v for m, v in c[n].items() if m in ring}
    L.append(f"{n:>5} {sum(c[n].values()):6.2f} {c[n]['VDD']:7.2f} {c[n]['VSS']:7.2f} {c[n]['vg']:6.2f} "
             f"{sum(rn.values()):8.2f}   " + ", ".join(f"{m} {v:.2f}" for m, v in sorted(rn.items())))
L.append("Node a(k) is stage k's input (gate pad) and stage k-1's output (drain); a1 also carries the Metal3 "
         "loop return.")
dev = [ln.split() for ln in open(PEX) if re.match(r"^X\S* .* sg13_lv_pmos ", ln)]
dj = defaultdict(lambda: [0.0, 0.0])   # PMOS drain junction per ring node (the shared terminal of the fingers)
for t in dev:
    kv = dict(x.split("=") for x in t[6:] if "=" in x)
    for term, a, p in ((t[1], "ad", "pd"), (t[3], "as", "ps")):
        n = re.sub(r"\.[nt]\d+$", "", term)
        if n in ring:
            dj[n][0] += float(kv[a].rstrip("p"))
            dj[n][1] += float(kv[p].rstrip("u"))
L.append("PMOS drain junction per stage, v2: " + ", ".join(f"{n} AD {v[0]:.2f} pum^2 PD {v[1]:.2f} um"
                                                       for n, v in sorted(dj.items()))
         + " (in the device lines, not in the C above).")
L.append("\n--- v1 layout (one finger per PMOS, cell 7.03 x 12.14 um; same script and bench) ---")
L.append(V1.rstrip())
txt = "\n".join(L) + "\n"
print(txt)
open(RES, "w").write(txt)

COL = {"sch": "black", "pex": "#1f77b4", "pex_pl0": "#ff7f0e"}
LAB = {"sch": "schematic, 2 fF per node", "pex": "extracted (v2, folded PMOS)",
       "pex_pl0": "extracted (v2), pre_layout=0"}
STY = {"ss": "--", "tt": "-"}
fig, axs = plt.subplots(2, 1, figsize=(8, 8.5))
for corner, vdd in CORNERS:
    for var in VARIANTS:
        f, vg = res[(var, corner)][:, 0], res[(var, corner)][:, 1]
        lab = f"{LAB[var]}, {corner} {vdd} V ({'dashed' if corner == 'ss' else 'solid'})"
        axs[0].plot(CURR * 1e6, f / 1e9, STY[corner], marker="o", ms=3, color=COL[var], label=lab)
        axs[1].plot(f / 1e9, vg, STY[corner], marker="o", ms=3, color=COL[var], label=lab)
axs[0].axhline(TARGET / 1e9, color="0.4", lw=0.8, ls=":")
axs[0].set_xlabel("ring current (µA)")
axs[0].set_ylabel("frequency (GHz)")
axs[1].axvline(TARGET / 1e9, color="0.4", lw=0.8, ls=":")
axs[1].axhline(0.14, color="0.3", lw=1, ls=":", label="≈ 0.14 V a DAC transistor needs")
axs[1].set_xlabel("frequency (GHz)")
axs[1].set_ylabel("vg average (V) = voltage left for the DAC")
axs[0].set_title("Extracted ring against the schematic, ideal current feed, 27 °C")
for ax in axs:
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7, handlelength=4.5)
fig.tight_layout()
fig.savefig(os.path.join(BUILD, "ring_pex.png"), dpi=150)
