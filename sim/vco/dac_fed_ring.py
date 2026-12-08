#!/usr/bin/env python3
"""5-stage ring fed by an ideal current source on its bottom rail vg: I = base + code * LSB (base 30 uA, 6-bit code,
LSB 7 uA). Frequency against code at ss / tt / ff, 27 C, 1.2 V. A check of the hand sizing before any real DAC is drawn.

Run from the repo root (tools/osic-mac starts the pinned tools image with ihp-sg13g2):
    tools/osic-mac python3 sim/vco/dac_fed_ring.py            (REPLOT=1 re-measures and re-plots the existing build/dac_fed_ring/ data, no ngspice)
vg carries 100 fF to ground: about what the 160/0.5 um starver's drain puts there at its bias (cgdol 68 fF + junction
~40 fF, PSP op point), standing in for the real DAC's output capacitance. Corners run in parallel.
"""
import os, shutil, subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

VDD, BASE, LSB, NBITS, CVG = 1.2, 30e-6, 7e-6, 6, 100e-15
CODES = np.arange(2 ** NBITS)
CORNERS = ["ss", "tt", "ff"]
COLS = {"ss": "#1f77b4", "tt": "black", "ff": "#ff7f0e"}
STY = {"ss": "--", "tt": "-", "ff": "-."}
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IMG = os.path.join(REPO, "docs", "img")
BUILD = os.path.join(REPO, "build", "dac_fed_ring")
os.makedirs(BUILD, exist_ok=True)
shutil.copy(os.path.join(REPO, ".spiceinit"), BUILD)


def tstop(i):
    f_est = 0.6 * i * 1e6 * 7e6          # pessimistic: 60 % of ~7 MHz/uA
    return min(max(60e-9, 10e-9 + 14 / f_est), 400e-9)


def deck(corner):
    d = f"""* ring fed by an ideal current source, {corner}, 27C
.lib cornerMOSlv.lib mos_{corner}
.temp 27
.param cwire=2f
Vdd vdd 0 {VDD}
Itail vg 0 {BASE}
Cvg vg 0 {CVG}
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
.ic v(n1)=0 v(n2)=1.2 v(n3)=0 v(n4)=1.2 v(n5)=0 v(vg)=0.2
.control
save v(n1) v(vg) i(Vdd)
"""
    for c in CODES:
        i = BASE + c * LSB
        ts = tstop(i)
        d += f"alter Itail dc={i:.4e}\ntran {ts/30000:.3e} {ts:.4e} uic\nwrdata {corner}_{c}.dat v(n1) v(vg) i(Vdd)\ndestroy all\n"
    return d + ".endc\n.end\n"


def measure(fname, ts):
    a = np.loadtxt(os.path.join(BUILD, fname))
    t, n1, vg, idd = a[:, 0], a[:, 1], a[:, 3], -a[:, 5]
    late = t > ts / 2
    lo, hi = n1[late].min(), n1[late].max()
    if hi - lo < 0.2:
        return None
    mid = (lo + hi) / 2
    k = np.where((n1[:-1] < mid) & (n1[1:] >= mid))[0]
    tc = t[k] + (mid - n1[k]) / (n1[k + 1] - n1[k]) * (t[k + 1] - t[k])
    tc = tc[tc > ts - (ts - 10e-9) * 0.75]          # skip the first quarter after 10 ns
    if len(tc) < 11:
        return None
    t0, t1 = tc[-11], tc[-1]
    w = (t >= t0) & (t <= t1)
    return dict(f=10 / (t1 - t0), i=np.trapezoid(idd[w], t[w]) / (t1 - t0),
                vg=np.trapezoid(vg[w], t[w]) / (t1 - t0), vgpp=vg[w].max() - vg[w].min())


procs = {}
for c in ([] if os.environ.get("REPLOT") else CORNERS):
    name = f"dac_{c}"
    open(os.path.join(BUILD, name + ".spice"), "w").write(deck(c))
    procs[c] = subprocess.Popen(["/foss/tools/bin/ngspice", "-b", name + ".spice"], cwd=BUILD,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
res = {}
for c in CORNERS:
    if c in procs:
        open(os.path.join(BUILD, f"dac_{c}.log"), "w").write(procs[c].communicate()[0])
    log = open(os.path.join(BUILD, f"dac_{c}.log")).read()
    for bad in ("rror", "singular", "Transient op started", "too small"):
        if bad in log:
            raise SystemExit(f"dac_{c}: '{bad}' in the ngspice log, see {BUILD}/dac_{c}.log")
    res[c] = [measure(f"{c}_{k}.dat", tstop(BASE + k * LSB)) for k in CODES]

print(f"\nRing fed by an ideal current: {BASE*1e6:.0f} uA + code x {LSB*1e6:.0f} uA, {NBITS} bits, "
      f"{CVG*1e15:.0f} fF on vg, 27 C, VDD 1.2 V\n")
print(f"{'':6}" + "".join(f"{c:>34}" for c in CORNERS))
print(f"{'code':>4} {'I uA':>5}" + "   f GHz  step MHz  vg V  vg p-p mV" * 3)
for k in CODES:
    row = f"{k:4d} {(BASE + k*LSB)*1e6:5.0f}"
    for c in CORNERS:
        r, rp = res[c][k], res[c][k - 1] if k else None
        if r is None:
            row += f"{'no osc':>34}"; continue
        st = (r["f"] - rp["f"]) / 1e6 if rp else float("nan")
        row += f"   {r['f']/1e9:6.3f}  {st:8.1f}  {r['vg']:4.2f}  {r['vgpp']*1e3:9.0f}"
    print(row)

print("\nCodes for 1.3 / 1.74 / 2.3 GHz (first code at or above):")
for c in CORNERS:
    f = np.array([r["f"] if r else np.nan for r in res[c]])
    out = []
    for tgt in (1.3e9, 1.74e9, 2.3e9):
        k = np.where(f >= tgt)[0]
        out.append(f"{k[0]:2d}" if len(k) else "--")
    print(f"  {c}: " + " / ".join(out) + f"   (code 0: {f[0]/1e9:.2f} GHz, code 63: {f[-1]/1e9:.2f} GHz)")

fig, axs = plt.subplots(3, 1, figsize=(8, 12), sharex=True)
for c in CORNERS:
    f = np.array([r["f"] if r else np.nan for r in res[c]]) / 1e9
    axs[0].plot(CODES, f, STY[c], marker="o", ms=3, color=COLS[c], label=c)
    axs[1].plot(CODES[1:], np.diff(f) * 1e3, STY[c], marker="o", ms=3, color=COLS[c], label=c)
    axs[2].plot(CODES, [r["vg"] if r else np.nan for r in res[c]], STY[c], marker="o", ms=3, color=COLS[c], label=c)
axs[0].axhspan(1.3, 2.3, color="0.85", zorder=0, label="tuning range 1.3-2.3 GHz")
axs[0].axhline(1.74, color="0.4", lw=0.8, ls=":")
axs[0].set_ylabel("frequency (GHz)")
axs[1].set_ylabel("step per code (MHz)")
axs[2].axhline(0.14, color="0.3", lw=1, ls=":", label="≈ 0.14 V a real DAC transistor needs (V_ov 0.1 V)")
axs[2].set_ylabel("vg average (V) = voltage left for the DAC")
axs[2].set_xlabel(f"coarse code (current = {BASE*1e6:.0f} µA + code × {LSB*1e6:.0f} µA)")
axs[0].set_title(f"Ring fed by an ideal current, {NBITS}-bit coarse DAC, 27 °C, 1.2 V")
for ax in axs:
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    ax.tick_params(labelbottom=True)
fig.tight_layout()
fig.savefig(os.path.join(IMG, "dac_fed_ring.png"), dpi=150)
