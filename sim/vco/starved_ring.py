#!/usr/bin/env python3
"""Current-starved 5-stage ring: one shared starving NMOS (W = 160 um, L = 0.5 um) from the ring's bottom rail vg
to ground. Sweeps the control voltage (its gate) at ss / tt / ff, 27 C, 1.2 V.

Run from the repo root (tools/osic-mac starts the pinned tools image with ihp-sg13g2):
    tools/osic-mac python3 sim/vco/starved_ring.py
Measures, per control voltage: frequency over the last 10 cycles at the middle of the actual swing on n1
(vg ... VDD, not 0.6 V), average supply current and power, average vg (= the starver's VDS). VCO gain is the slope
of frequency against control voltage.
"""
import os, shutil, subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

VDD = 1.2
CTRL = np.round(np.arange(0.25, 0.6001, 0.025), 3)
CORNERS = ["ss", "tt", "ff"]
COLS = {"ss": "#1f77b4", "tt": "black", "ff": "#ff7f0e"}     # blue / black / orange only
STY = {"ss": "--", "tt": "-", "ff": "-."}
STARVER = "w=160u l=0.5u ng=16"          # 16 fingers of 10 um: a realistic layout, sensible drain area
TSTOP, TSTEP = 60e-9, 2e-12
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IMG = os.path.join(REPO, "docs", "img")
BUILD = os.path.join(REPO, "build", "starved_ring")
os.makedirs(BUILD, exist_ok=True)
shutil.copy(os.path.join(REPO, ".spiceinit"), BUILD)


def deck(corner):
    d = f"""* current-starved 5-stage ring, {corner}, 27C
.lib cornerMOSlv.lib mos_{corner}
.temp 27
.param cwire=2f
Vdd vdd 0 {VDD}
Vctrl ctrl 0 0.4
.subckt inv in out vdd vg
XMN out in vg  0   sg13_lv_nmos w=2.5u l=0.13u ng=1
XMP out in vdd vdd sg13_lv_pmos w=5u   l=0.13u ng=1
Cw  out 0 {{cwire}}
.ends
X1 n1 n2 vdd vg inv
X2 n2 n3 vdd vg inv
X3 n3 n4 vdd vg inv
X4 n4 n5 vdd vg inv
X5 n5 n1 vdd vg inv
* starving transistor: vg to ground, gate = control
XMS vg ctrl 0 0 sg13_lv_nmos {STARVER}
.ic v(n1)=0 v(n2)=1.2 v(n3)=0 v(n4)=1.2 v(n5)=0 v(vg)=0
.control
save v(n1) v(vg) i(Vdd)
"""
    for k, c in enumerate(CTRL):
        d += f"alter Vctrl dc={c}\ntran {TSTEP} {TSTOP} uic\nwrdata {corner}_{k}.dat v(n1) v(vg) i(Vdd)\ndestroy all\n"
    return d + ".endc\n.end\n"


def measure(fname):
    a = np.loadtxt(os.path.join(BUILD, fname))
    t, n1, vg, idd = a[:, 0], a[:, 1], a[:, 3], -a[:, 5]
    late = t > TSTOP / 2
    lo, hi = n1[late].min(), n1[late].max()
    if hi - lo < 0.2:
        return None                                   # not oscillating
    mid = (lo + hi) / 2
    i = np.where((n1[:-1] < mid) & (n1[1:] >= mid))[0]
    tc = t[i] + (mid - n1[i]) / (n1[i + 1] - n1[i]) * (t[i + 1] - t[i])
    tc = tc[tc > 10e-9]                               # skip start-up
    if len(tc) < 11:
        return None
    t0, t1 = tc[-11], tc[-1]                          # last 10 cycles
    w = (t >= t0) & (t <= t1)
    iavg = np.trapezoid(idd[w], t[w]) / (t1 - t0)
    vgavg = np.trapezoid(vg[w], t[w]) / (t1 - t0)
    return dict(f=10 / (t1 - t0), i=iavg, p=iavg * VDD, vg=vgavg, lo=lo, hi=hi, vgmin=vg[w].min(), vgmax=vg[w].max())


res = {}
for c in CORNERS:
    name = f"starved_{c}"
    open(os.path.join(BUILD, name + ".spice"), "w").write(deck(c))
    r = subprocess.run(["/foss/tools/bin/ngspice", "-b", name + ".spice"], cwd=BUILD, capture_output=True, text=True)
    log = r.stdout + r.stderr
    open(os.path.join(BUILD, name + ".log"), "w").write(log)
    for bad in ("rror", "singular", "Transient op started", "too small"):
        if bad in log:
            raise SystemExit(f"{name}: '{bad}' in the ngspice log, see {BUILD}/{name}.log")
    res[c] = [measure(f"{c}_{k}.dat") for k in range(len(CTRL))]

# ---------------- table ----------------
print("\nCurrent-starved 5-stage ring, starver W/L = 160/0.5 um (ng=16), 27 C, VDD 1.2 V")
print("f over the last 10 of 60 ns at the middle of the actual swing on n1; vg = the starver's VDS (average, min..max)\n")
for c in CORNERS:
    print(f"--- {c} ---")
    print(f"{'ctrl V':>7} {'f GHz':>7} {'Kvco MHz/10mV':>14} {'I uA':>7} {'P uW':>7} {'vg avg':>7} {'vg min..max':>13} {'n1 swing':>12}")
    rs = res[c]
    for k, (v, r) in enumerate(zip(CTRL, rs)):
        if r is None:
            print(f"{v:7.3f}   no oscillation"); continue
        nb = [j for j in (k - 1, k + 1) if 0 <= j < len(CTRL) and rs[j]]
        kv = (rs[max(nb)]["f"] - rs[min(nb)]["f"]) / (CTRL[max(nb)] - CTRL[min(nb)]) / 1e6 / 100 if len(nb) == 2 else np.nan
        print(f"{v:7.3f} {r['f']/1e9:7.3f} {kv:14.0f} {r['i']*1e6:7.0f} {r['p']*1e6:7.0f} {r['vg']:7.3f}"
              f" {r['vgmin']:6.3f}..{r['vgmax']:5.3f} {r['lo']:5.2f}..{r['hi']:4.2f}")

# ---------------- figure ----------------
fig, axs = plt.subplots(3, 1, figsize=(8, 11), sharex=True)
for c in CORNERS:
    ok = [(v, r) for v, r in zip(CTRL, res[c]) if r]
    v = np.array([o[0] for o in ok])
    f = np.array([o[1]["f"] for o in ok]) / 1e9
    axs[0].plot(v, f, STY[c], marker="o", ms=4, color=COLS[c], label=c)
    axs[1].plot(v, [o[1]["i"] * 1e6 for o in ok], STY[c], marker="o", ms=4, color=COLS[c], label=c)
    axs[2].plot(v, [o[1]["vg"] for o in ok], STY[c], marker="o", ms=4, color=COLS[c], label=c)
axs[0].axhspan(1.3, 2.3, color="0.85", zorder=0, label="tuning range 1.3-2.3 GHz")
axs[0].axhline(1.74, color="0.4", lw=0.8, ls=":")
axs[0].plot(0.33, 1.0, "D", ms=9, mfc="white", mec="black", mew=1.8, label="Matt's prediction (0.33 V, ~1 GHz)")
axs[0].set_ylabel("frequency (GHz)")
axs[1].set_ylabel("average supply current (µA)")
axs[2].set_ylabel("vg average (V) = starver VDS")
axs[2].axhline(0.2, color="0.4", lw=0.8, ls=":")
axs[2].set_xlabel("control voltage (starver gate) (V)")
axs[0].set_title("Current-starved 5-stage ring, starver 160/0.5 µm, 27 °C, 1.2 V")
for ax in axs:
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    ax.tick_params(labelbottom=True)
fig.tight_layout()
fig.savefig(os.path.join(IMG, "starved_ring_sweep.png"), dpi=150)
