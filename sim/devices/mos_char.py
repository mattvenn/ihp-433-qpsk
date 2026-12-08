#!/usr/bin/env python3
"""Characterise IHP SG13G2 LV MOSFETs (sg13_lv_nmos / sg13_lv_pmos), tt, 27 C, W = 1 um.

Run from the repo root (tools/osic-mac starts the pinned tools image with ihp-sg13g2):
    tools/osic-mac python3 sim/devices/mos_char.py
Pass 1: ID-VGS sweeps at |VDS| = 0.2 and 0.6 V -> Vth (constant current, 0.1 uA * W/L, at |VDS| = 0.6 V).
Pass 2: ID-VDS sweeps at |VGS| = Vth + 0.1/0.2/0.3 V, using that Vth. The saturation marker is where
|VDS| first reaches the PSP model's own saturation voltage (op output vdss), saved during the sweep.
Figures: <dev>_idvg.png, <dev>_idvd.png, <dev>_gmid.png. Colours blue / orange / black only.
"""
import os, shutil, subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

W = 1.0                        # um
LS = [0.13, 0.3, 0.5]          # um
OVS = [0.1, 0.2, 0.3]          # V
VDS_LIN, VDS_SAT = 0.2, 0.6    # V
VMAX = 1.2
COLS = ["#1f77b4", "#ff7f0e", "black"]   # blue, orange, black (colourblind-safe, no red/green)
STYLES = ["-", "--", "-."]
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IMG = os.path.join(REPO, "docs", "img")
BUILD = os.path.join(REPO, "build", "mos_char")
os.makedirs(BUILD, exist_ok=True)
shutil.copy(os.path.join(REPO, ".spiceinit"), BUILD)

HEAD = """* {dev} characterisation, tt, 27C
.lib cornerMOSlv.lib mos_tt
.temp 27
.options gmin=1e-15
"""


def ngspice(name, deck):
    with open(os.path.join(BUILD, name + ".spice"), "w") as f:
        f.write(deck)
    r = subprocess.run(["/foss/tools/bin/ngspice", "-b", name + ".spice"], cwd=BUILD,
                       capture_output=True, text=True)
    log = r.stdout + r.stderr
    open(os.path.join(BUILD, name + ".log"), "w").write(log)
    for bad in ("rror", "singular", "Transient op started"):
        if bad in log:
            raise SystemExit(f"{name}: '{bad}' in ngspice log, see {BUILD}/{name}.log")


def load(fname):
    d = np.loadtxt(os.path.join(BUILD, fname))
    return np.abs(d[:, 0]), np.abs(d[:, 1::2])      # |sweep|, |I| per device (wrdata: x y x y ...)


def cross(x, y, level):
    """First x where y rises through level (log interpolation)."""
    i = np.where((y[:-1] < level) & (y[1:] >= level))[0][0]
    ly0, ly1 = np.log(y[i]), np.log(y[i + 1])
    return x[i] + (np.log(level) - ly0) / (ly1 - ly0) * (x[i + 1] - x[i])


def vdsat(vds, idd, vdss):
    """Saturation point: first |VDS| that reaches the model's |VDSsat| (PSP vdss) at that bias."""
    i = np.where(vds >= vdss)[0][0]
    return vds[i], idd[i]


table = []
for dev, s in (("sg13_lv_nmos", 1), ("sg13_lv_pmos", -1)):
    # ---------------- pass 1: ID-VGS ----------------
    deck = HEAD.format(dev=dev) + "Vg g 0 0\nVd d 0 0\n"
    for k, L in enumerate(LS):
        deck += f"Va{k} d d{k} 0\nXM{k} d{k} g 0 0 {dev} w={W}u l={L}u ng=1\n"
    amm = " ".join(f"i(Va{k})" for k in range(len(LS)))
    deck += f""".control
alter Vd dc={s*VDS_LIN}
dc Vg 0 {s*VMAX} {s*0.001}
wrdata idvg_lin.dat {amm}
alter Vd dc={s*VDS_SAT}
dc Vg 0 {s*VMAX} {s*0.001}
wrdata idvg_sat.dat {amm}
.endc
.end
"""
    ngspice(f"{dev}_idvg", deck)
    os.replace(f"{BUILD}/idvg_lin.dat", f"{BUILD}/{dev}_idvg_lin.dat")
    os.replace(f"{BUILD}/idvg_sat.dat", f"{BUILD}/{dev}_idvg_sat.dat")
    vg, i_lin = load(f"{dev}_idvg_lin.dat")
    _, i_sat = load(f"{dev}_idvg_sat.dat")

    icrit = [0.1e-6 * W / L for L in LS]
    vth_lin = [cross(vg, i_lin[:, k], icrit[k]) for k in range(len(LS))]
    vth_sat = [cross(vg, i_sat[:, k], icrit[k]) for k in range(len(LS))]

    # ---------------- pass 2: ID-VDS at Vth + Vov ----------------
    deck = HEAD.format(dev=dev) + "Vd d 0 0\n"
    for k, L in enumerate(LS):
        deck += f"Vg{k} g{k} 0 0\nVa{k} d d{k} 0\nXM{k} d{k} g{k} 0 0 {dev} w={W}u l={L}u ng=1\n"
    vdss = " ".join(f"@n.xm{k}.n{dev}[vdss]" for k in range(len(LS)))
    deck += f".control\nsave all {vdss}\n"
    for j, ov in enumerate(OVS):
        for k in range(len(LS)):
            deck += f"alter Vg{k} dc={s*(vth_sat[k]+ov):.5f}\n"
        deck += f"dc Vd 0 {s*VMAX} {s*0.002}\nwrdata {dev}_idvd_{j}.dat {amm} {vdss}\n"
    deck += ".endc\n.end\n"
    ngspice(f"{dev}_idvd", deck)
    idvd = [load(f"{dev}_idvd_{j}.dat") for j in range(len(OVS))]

    pol = "|" if s < 0 else ""
    tag = "PMOS" if s < 0 else "NMOS"

    # ---------------- figure 1: ID/W vs VGS ----------------
    fig, axs = plt.subplots(2, 1, figsize=(8, 9.5), sharex=True)
    for ax, logy in zip(axs, (False, True)):
        for k, L in enumerate(LS):
            for ii, vds, ls, vth, mfc in ((i_sat, VDS_SAT, "-", vth_sat, COLS[k]),
                                         (i_lin, VDS_LIN, "--", vth_lin, "white")):
                ax.plot(vg, ii[:, k] / W * 1e6, ls, color=COLS[k],
                        label=f"L={L} µm, {pol}VDS{pol}={vds} V")
                ax.plot(vth[k], icrit[k] / W * 1e6, "o", ms=7, color=COLS[k], mfc=mfc, zorder=5)
        if logy:
            ax.set_yscale("log")
            ax.set_ylim(1e-5, None)
        ax.set_xlabel(f"{pol}VGS{pol} (V)")
        ax.set_ylabel(f"{pol}ID{pol}/W (µA/µm)")
        ax.grid(True, which="both", alpha=0.3)
        ax.set_title(f"{tag} {dev}, tt 27 °C, W = {W} µm ({'log' if logy else 'linear'})")
    axs[0].legend(fontsize=8)
    axs[0].tick_params(labelbottom=True)     # stacked panels: keep VGS numbers on the top one too
    fig.text(0.5, 0.005, "Circles mark Vth (ID = 0.1 µA × W/L): filled at |VDS| = 0.6 V, "
             "hollow at |VDS| = 0.2 V", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(IMG, f"{dev}_idvg.png"), dpi=150)
    plt.close(fig)

    # ---------------- figure 2: ID vs VDS ----------------
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.6))
    for k, L in enumerate(LS):
        ax = axs[k]
        for j, ov in enumerate(OVS):
            vd, ii = idvd[j]
            idd = ii[:, k] * 1e6
            nl = len(LS)
            ax.plot(vd, idd, STYLES[j], color=COLS[j],
                    label=f"{pol}VGS{pol} = Vth+{ov} = {vth_sat[k]+ov:.3f} V")
            x, y = vdsat(vd, idd, ii[:, nl + k])
            ax.plot(x, y, "D", ms=7, color=COLS[j], mfc="white", mew=1.8, zorder=5)
            ax.annotate(f"{x:.2f} V", (x, y), textcoords="offset points", xytext=(6, -12), fontsize=8)
        ax.set_title(f"{tag} L = {L} µm (Vth = {vth_sat[k]:.3f} V)")
        ax.set_xlabel(f"{pol}VDS{pol} (V)")
        ax.set_ylabel(f"{pol}ID{pol} (µA), W = {W} µm")
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=8, loc="lower right")
    fig.text(0.5, 0.005, f"Diamonds: saturation point, where {pol}VDS{pol} reaches the model's own "
             f"{pol}VDSsat{pol} (PSP op output vdss) at that bias", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(IMG, f"{dev}_idvd.png"), dpi=150)
    plt.close(fig)

    # ---------------- figure 3: gm/ID vs ID/W ----------------
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for k, L in enumerate(LS):
        idd = i_sat[:, k]
        gm = np.gradient(idd, vg)
        m = idd > 1e-12
        ax.semilogx(idd[m] / W * 1e6, gm[m] / idd[m], STYLES[k], color=COLS[k], label=f"L = {L} µm")
    ax.set_xlim(1e-4, None)
    ax.set_ylim(0, None)
    ax.set_xlabel(f"{pol}ID{pol}/W (µA/µm)")
    ax.set_ylabel("gm/ID (1/V)")
    ax.set_title(f"{tag} {dev}, tt 27 °C, {pol}VDS{pol} = {VDS_SAT} V")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, f"{dev}_gmid.png"), dpi=150)
    plt.close(fig)

    for k, L in enumerate(LS):
        idw = [np.interp(vth_sat[k] + ov, vg, i_sat[:, k]) / W * 1e6 for ov in OVS]
        table.append((tag, L, vth_lin[k], vth_sat[k], *idw))

print("\nIHP SG13G2 LV MOSFETs, tt, 27 C, W = 1 um. Vth = VGS at ID = 0.1 uA * W/L (magnitudes for PMOS).")
print("ID/W at VGS = Vth(|VDS|=0.6 V) + Vov, |VDS| = 0.6 V.\n")
print(f"{'dev':5} {'L(um)':>6} {'Vth@0.2V':>9} {'Vth@0.6V':>9} | "
      + " ".join(f"{'ID/W@'+str(ov):>10}" for ov in OVS) + "   (uA/um)")
for r in table:
    print(f"{r[0]:5} {r[1]:6.2f} {r[2]:9.3f} {r[3]:9.3f} | " + " ".join(f"{v:10.1f}" for v in r[4:]))
