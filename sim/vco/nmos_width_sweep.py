#!/usr/bin/env python3
"""Does a wider ring NMOS leave more headroom (vg) for the DAC at 2.3 GHz?

Same ring as dac_fed_ring.py (ideal current source on vg, 100 fF on vg, PMOS 5/0.13 um, 2 fF wiring per node), with
the ring NMOS width swept (2.5 / 3 / 4 um, L 0.13 um). For each width and corner the current is stepped from 220 to
480 uA; the current for 2.3 GHz and the vg left there are found by interpolation.

Run from the repo root (tools/osic-mac starts the pinned tools image with ihp-sg13g2):
    tools/osic-mac python3 sim/vco/nmos_width_sweep.py        (env: VDD, WN, CORNERS, TARGET, TAG; REPLOT=1 re-measures and re-plots the existing build/nmos_width_sweep*/ data, no ngspice)
"""
import os, shutil, subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

VDD = float(os.environ.get("VDD", 1.2))
CVG, TS = 100e-15, 40e-9
WN = [float(w) for w in os.environ.get("WN", "2.5 3.0 4.0").split()]
CORNERS = os.environ.get("CORNERS", "ss tt").split()
CURR = np.arange(220e-6, 481e-6, 20e-6)
TARGET = float(os.environ.get("TARGET", 2.3e9))
TAG = os.environ.get("TAG", "")
COLS = {2.5: "black", 3.0: "#1f77b4", 4.0: "#ff7f0e"}
STY = {"ss": "--", "tt": "-"}
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IMG = os.path.join(REPO, "docs", "img")
BUILD = os.path.join(REPO, "build", "nmos_width_sweep" + TAG)
os.makedirs(BUILD, exist_ok=True)
shutil.copy(os.path.join(REPO, ".spiceinit"), BUILD)


def deck(corner, wn):
    d = f"""* ring NMOS width {wn} um, ideal current feed, {corner}, 27C
.lib cornerMOSlv.lib mos_{corner}
.temp 27
.param cwire=2f
Vdd vdd 0 {VDD}
Itail vg 0 300u
Cvg vg 0 {CVG}
.subckt inv in out vdd vg
XMN out in vg  0   sg13_lv_nmos w={wn}u l=0.13u ng=1
XMP out in vdd vdd sg13_lv_pmos w=5u l=0.13u ng=1
Cw  out 0 {{cwire}}
.ends
X1 n1 n2 vdd vg inv
X2 n2 n3 vdd vg inv
X3 n3 n4 vdd vg inv
X4 n4 n5 vdd vg inv
X5 n5 n1 vdd vg inv
.ic v(n1)=0 v(n2)=1.2 v(n3)=0 v(n4)=1.2 v(n5)=0 v(vg)=0.2
.control
save v(n1) v(vg)
"""
    for k, i in enumerate(CURR):
        d += f"alter Itail dc={i:.4e}\ntran 2p {TS} uic\nwrdata {corner}_{wn}_{k}.dat v(n1) v(vg)\ndestroy all\n"
    return d + ".endc\n.end\n"


def measure(fname):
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


jobs = {}
for c in ([] if os.environ.get("REPLOT") else CORNERS):
    for wn in WN:
        name = f"wn_{c}_{wn}"
        open(os.path.join(BUILD, name + ".spice"), "w").write(deck(c, wn))
        jobs[(c, wn)] = subprocess.Popen(["/foss/tools/bin/ngspice", "-b", name + ".spice"], cwd=BUILD,
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
res = {}
for c, wn in [(c, wn) for c in CORNERS for wn in WN]:
    if (c, wn) in jobs:
        open(os.path.join(BUILD, f"wn_{c}_{wn}.log"), "w").write(jobs[(c, wn)].communicate()[0])
    log = open(os.path.join(BUILD, f"wn_{c}_{wn}.log")).read()
    for bad in ("rror", "singular", "Transient op started", "too small"):
        if bad in log:
            raise SystemExit(f"wn_{c}_{wn}: '{bad}' in the ngspice log")
    m = np.array([measure(f"{c}_{wn}_{k}.dat") for k in range(len(CURR))])
    res[(c, wn)] = m

print(f"\nRing NMOS width sweep, ideal current feed, PMOS 5/0.13 um, 27 C, VDD {VDD} V. At {TARGET/1e9:.2f} GHz:\n")
print(f"{'corner':>6} {'NMOS W um':>9} {'I for target uA':>17} {'vg there V':>11} {'MHz per uA':>11}")
for c in CORNERS:
    for wn in WN:
        f, vg = res[(c, wn)][:, 0], res[(c, wn)][:, 1]
        i23 = np.interp(TARGET, f, CURR)
        vg23 = np.interp(TARGET, f, vg)
        slope = np.interp(TARGET, f[1:], np.diff(f) / np.diff(CURR)) / 1e6 / 1e6
        print(f"{c:>6} {wn:9.1f} {i23*1e6:17.0f} {vg23:11.3f} {slope:11.2f}")

fig, axs = plt.subplots(2, 1, figsize=(8, 8.5))
for c in CORNERS:
    for wn in WN:
        f, vg = res[(c, wn)][:, 0], res[(c, wn)][:, 1]
        lab = f"NMOS {wn} µm, {c} ({'dashed' if c == 'ss' else 'solid'})"
        axs[0].plot(CURR * 1e6, f / 1e9, STY[c], marker="o", ms=3, color=COLS[wn], label=lab)
        axs[1].plot(f / 1e9, vg, STY[c], marker="o", ms=3, color=COLS[wn], label=lab)
axs[0].axhline(TARGET / 1e9, color="0.4", lw=0.8, ls=":")
axs[0].set_xlabel("ring current (µA)")
axs[0].set_ylabel("frequency (GHz)")
axs[1].axvline(TARGET / 1e9, color="0.4", lw=0.8, ls=":")
axs[1].axhline(0.14, color="0.3", lw=1, ls=":", label="≈ 0.14 V a DAC transistor needs")
axs[1].set_xlabel("frequency (GHz)")
axs[1].set_ylabel("vg average (V) = voltage left for the DAC")
axs[0].set_title(f"Ring NMOS width: current and headroom, ideal current feed, 27 °C, VDD {VDD} V")
for ax in axs:
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7, handlelength=4.5)
fig.tight_layout()
fig.savefig(os.path.join(IMG, f"nmos_width_sweep{TAG}.png"), dpi=150)
