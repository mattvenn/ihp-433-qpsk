#!/usr/bin/env python3
"""Ripple on the ring oscillator's supply from our own switching blocks, through a lumped model of the power delivery
network (PDN), and the spurs it makes at the 433.92 MHz carrier. Written by Claude (2026-12-30).

Sources (harmonic amplitudes at 25 / 50 / 75 / 100 MHz): pll_digital in the locked state (dig_charge.npz: project
clock + its clock tree + idle registers + the sigma-delta on mod6 + the counter's clock pins on mod1) and the
transistor-level blocks (blocks_iq.npz: divider, PFD with switch drivers, reference buffer; the ÷4 has no 25 MHz
line). Their relative phases are unknown: the harmonics are summed in magnitude (worst case) and in power (random
phases).

PDN, VDD and VSS (VGND) sides each, from the board to the ring (values and sources in PARAMS below):
  board regulator + decoupling -> board trace / package (bond wires) -> chip pad -> chip-level grid -> [VDD only:
  Tiny Tapeout's power gate] -> the TopMetal1 stripes over our project -> our Metal4 straps -> blocks.
  Chip-level capacitance between VDPWR and VGND sits before the gate (C_CHIP), our project's own after it (C_PROJ).
Cases:
  a  digital and ring on one Metal4 strap pair (R_SHARED per rail between the TopMetal1 crossing and the branch)
  b  separate straps / a dedicated ring trunk back to the TopMetal1 stripes (shared: the gate, the stripes, upstream)
  c  b + X pF of decap at the ring behind its own trunk (R_RING_TRUNK per rail)
  d  b + an RC feed for the digital: a resistor R_DIG in its VDD feed into C_DIG of decap (MOS capacitors) across the
     digital's own VDD / VSS (its pulses are then supplied locally, and only the filtered current crosses the shared
     impedance; DC drop R_DIG x 0.26 mA)
Spur: a sine ripple of amplitude V at f_m on a ring of K_VDD Hz/V gives sidebands 20 log(beta / 2) dBc at the ring,
beta = K_VDD V / f_m, 12 dB lower at the carrier (÷4); in dBm at P_OUT (+5 dBm, the 3.3 V VAPWR driver).

    tools/osic-mac python3 sim/supply/pdn_ripple.py > sim/supply/results/pdn_ripple.txt
Figure: docs/img/supply_ripple.png
Optional arguments (2026-12-30, Claude, for the clock-gating rerun): the digital's waveform file in place of
results/dig_charge.npz (e.g. the hardened macro's, sim/supply/dig_charge_hardened.py) and the figure path.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..")
K_VDD = 563e6          # Hz/V, ring frequency against its supply (CLAUDE.md)
P_OUT = 5.0            # dBm
F0 = 25e6
HARM = [1, 2, 3, 4]
CARRIER = 433.92e6

# PDN parameters: (value, source / basis)
PARAMS = {
    "R_REG":    (0.02,    "board regulator output resistance at 25-100 MHz, behind its decoupling (assumed)"),
    "C_BULK":   (10e-6,   "board bulk capacitor (assumed)"),
    "C_BOARD":  (100e-9,  "board ceramic at the chip (assumed); ESR 20 mOhm, ESL 0.5 nH"),
    "L_PKG":    (1.0e-9,  "board trace + bond wires per rail: 2 pads in parallel of about 1.5 nH each, + 0.25 nH trace (assumed; QFN)"),
    "R_PKG":    (0.05,    "bond wires per rail, 2 in parallel (assumed)"),
    "R_CHIP":   (0.3,     "chip-level grid from the pads to our tile per rail: 30 um TopMetal1 core ring + 12 um stripes, 18 mOhm/sq (estimate)"),
    "C_CHIP":   (1e-9,    "VDPWR-VGND capacitance of the whole chip before the gates: TT controller, muxes, fill (assumed; unpowered projects are behind their gates)"),
    "R_GATE":   (0.455,   "tt_pg_1v5_hp_2 switch PMOS, tt 1.2 V 27 C (sim/supply/results/pg_ron.txt); ll_2: 0.82"),
    "R_GATE_M": (0.05,    "the gate's own metal (assumed)"),
    "R_TM1":    (0.08,    "TopMetal1 stripes over the project to the crossing nearest the blocks per rail: about 4 stripes 12 um wide, 18 mOhm/sq, half the 404 um width"),
    "C_PROJ":   (20e-12,  "our project's own VDD-VSS capacitance at the shared point: cell and device junctions (estimate)"),
    "R_SHARED": (0.5,     "case a: shared Metal4 strap per rail from the TopMetal1 crossing to the branch (2.4-5 um strap, 88 mOhm/sq, 15-30 um)"),
    "R_RING_TRUNK": (1.0, "the ring's own trunk per rail (Metal4, about 30 um of 2.4 um)"),
    "R_DIG_TRUNK":  (1.0, "the digital's own trunk per rail"),
}
P = {k: v[0] for k, v in PARAMS.items()}
# Tiny Tapeout's published figure, about 0.1 V of drop at 20 mA (5 ohm in all, CLAUDE.md / the skill): R_CHIP raised
# until the DC loop resistance (both rails, regulator to the stripes) is 5 ohm
_dc = P["R_REG"] + 2 * P["R_PKG"] + P["R_GATE"] + P["R_GATE_M"] + 2 * P["R_TM1"]
P_TT = dict(P, R_CHIP=(5.0 - _dc) / 2)


def Z_C(c, f, esr=0.0, esl=0.0):
    w = 2 * np.pi * f
    return esr + 1j * w * esl + 1 / (1j * w * c)


def par(*z):
    return 1 / sum(1 / x for x in z)


def transfer(f, case, X=0.0, R_DIG=0.0, C_DIG=0.0, p=None):
    """Ripple at the ring (V_DD - V_SS) per amplitude of current drawn by the digital (V/A), for one frequency.
    The network is a ladder: both rails are folded into one loop (series elements counted on both rails)."""
    p = p or P
    w = 2 * np.pi * f
    # upstream of the chip pad: regulator || bulk || ceramic, then package (both rails)
    z_board = par(p["R_REG"] + 1j * w * 5e-9, Z_C(p["C_BULK"], f, 0.005, 2e-9), Z_C(p["C_BOARD"], f, 0.02, 0.5e-9))
    z = z_board + 2 * (p["R_PKG"] + 1j * w * p["L_PKG"])
    z = z + 2 * p["R_CHIP"]                               # to our tile, both rails
    z = par(z, Z_C(p["C_CHIP"], f))                        # chip-level capacitance (taken at our tile: optimistic)
    z = z + p["R_GATE"] + p["R_GATE_M"] + 2 * p["R_TM1"]   # gate on VDD only, stripes on both
    z = par(z, Z_C(p["C_PROJ"], f))
    if case == "a":
        return z + 2 * p["R_SHARED"]
    if case in ("b", "c"):
        return z                                            # ring and digital branch at the stripes
    if case == "d":
        # digital: source behind 2 R_DIG into C_DIG: the current reaching the shared node is I x Zc / (Zc + 2 R_DIG)
        zc = Z_C(C_DIG, f, 0.0)
        return z * zc / (zc + R_DIG + 2 * p["R_DIG_TRUNK"])
    raise ValueError(case)


def ring_filter(f, X, p=None):
    """case c: decap X at the ring behind its own trunk: the shared-node ripple reaches the ring divided by this."""
    p = p or P
    if X <= 0:
        return 1.0
    zc = Z_C(X, f, 0.0)
    return zc / (zc + 2 * p["R_RING_TRUNK"])


def spur_dbc(v, fm):
    beta = K_VDD * v / fm
    return 20 * np.log10(np.maximum(beta / 2, 1e-30)) - 12


def limit(fm):
    """ETSI EN 300 220-1 transmitter spurious limit at carrier +/- fm (dBm): -54 dBm in 47-74, 87.5-118, 174-230 and
    470-694 MHz (470-862 in older
    versions), -36 dBm elsewhere below 1 GHz (to confirm against the version that applies)."""
    out = []
    for s in (-1, 1):
        fx = CARRIER + s * fm
        band = any(a <= fx / 1e6 <= b for a, b in ((47, 74), (87.5, 118), (174, 230), (470, 694)))
        out.append(-54.0 if band else -36.0)
    return out


dig = np.load(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "results", "dig_charge.npz"))
FIG = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, "docs", "img", "supply_ripple.png")


def harm_of(i, n=4):
    X = np.fft.rfft(i) / len(i)
    return np.array([2 * abs(X[h]) for h in range(1, n + 1)])


# typical: the median over random clock phases of each harmonic on its own (dig_charge.py section 5)
src = {"digital (aligned edges)": harm_of(dig["i_aligned"]), "digital (median phases)": dig["h_med"]}
gated = (harm_of(dig["i_aligned_gated"]), dig["h_med_gated"])
try:
    blk = np.load(os.path.join(HERE, "results", "blocks_iq.npz"))
    for bn in ("divider", "pfd", "ref_buf"):
        k = f"{bn}_tt_per"
        if k in blk:
            src[bn] = harm_of(blk[k])
except OSError:
    blk = None

print(__doc__.split("\n\n")[0] + "\n")
print("PDN parameters (per rail unless stated):")
for k, (v, s) in PARAMS.items():
    print(f"  {k:<13} {v:<10.3g} {s}")
print("\nSource current harmonics (uA, amplitude):")
print(f"  {'source':<26} " + " ".join(f"{h * 25:>6d} MHz" for h in HARM))
for k, h in src.items():
    print(f"  {k:<26} " + " ".join(f"{x * 1e6:10.1f}" for x in h))
others = [h for k, h in src.items() if not k.startswith("digital")]
i_worst = src["digital (aligned edges)"] + (sum(others) if others else 0)
i_rss = np.sqrt(src["digital (median phases)"] ** 2 + (sum(o ** 2 for o in others) if others else 0))
print(f"  {'all, worst (magnitudes)':<26} " + " ".join(f"{x * 1e6:10.1f}" for x in i_worst))
print(f"  {'all, typical (rss)':<26} " + " ".join(f"{x * 1e6:10.1f}" for x in i_rss))
print("  (the transistor blocks are taken at the same point as the digital in every case: in b-d they keep their own\n"
      "   straps too, so their share crosses only the shared impedance)")

fs = np.array(HARM) * F0
cases = [("a", "shared strap pair", {}), ("b", "separate straps / ring trunk", {}),
         ("c", "b + 100 pF at the ring", {"X": 100e-12}), ("c", "b + 1 nF at the ring", {"X": 1e-9}),
         ("d", "b + digital RC feed 100 ohm, 200 pF", {"R_DIG": 100.0, "C_DIG": 200e-12}),
         ("d", "b + digital RC feed 200 ohm, 300 pF", {"R_DIG": 200.0, "C_DIG": 300e-12}),
         ("b", "b, project clock gated (idle regs)", {"gated": True}),
         ("a", "a, TT's 5 ohm PDN figure", {"p": P_TT}), ("b", "b, TT's 5 ohm PDN figure", {"p": P_TT}),
         ("d", "d 200 ohm 300 pF, TT's 5 ohm figure", {"R_DIG": 200.0, "C_DIG": 300e-12, "p": P_TT})]
print(f"\nDC loop resistance regulator -> stripes: {_dc + 2 * P['R_CHIP']:.2f} ohm with these values; "
      f"TT's figure (0.1 V at 20 mA) is 5 ohm: the '5 ohm' rows set R_CHIP = {P_TT['R_CHIP']:.2f} ohm per rail.")
print(f"\nShared impedance |Z| (ohm) and ripple at the ring (uV, amplitude), worst / typical source sum:")
print(f"  {'case':<40} " + " ".join(f"{'|Z| ' + str(h * 25):>9}" for h in HARM) + "   " +
      " ".join(f"{'V ' + str(h * 25) + ' MHz':>17}" for h in HARM))
res = []
for c, name, kw in cases:
    X = kw.get("X", 0.0)
    pp = kw.get("p", P)
    dw, dt = (gated if kw.get("gated") else (src["digital (aligned edges)"], src["digital (median phases)"]))
    so = sum(others) if others else 0
    so2 = sum(o ** 2 for o in others) if others else 0
    z = np.array([abs(transfer(f, c, R_DIG=kw.get("R_DIG", 0), C_DIG=kw.get("C_DIG", 0), p=pp) * ring_filter(f, X, pp)) for f in fs])
    # the transistor blocks are not behind the digital's RC: in case d their current crosses the plain case-b Z
    zo = np.array([abs(transfer(f, "b", p=pp)) for f in fs]) if c == "d" else z
    vw = z * dw + zo * so
    vt = np.sqrt((z * dt) ** 2 + zo ** 2 * so2)
    res.append((c, name, z, vw, vt))
    print(f"  {c + ' ' + name:<40} " + " ".join(f"{x:9.3f}" for x in z) + "   " +
          " ".join(f"{a * 1e6:8.0f} /{b * 1e6:7.0f}" for a, b in zip(vw, vt)))

print(f"\nSpurs at the carrier (dBc), worst / typical, and the margin to the ETSI limit at {P_OUT:+.0f} dBm (dB, the tighter"
      " side: -36 dBm, or -54 dBm where carrier +/- f falls in a broadcast band):")
lims = [min(limit(f)) for f in fs]
print(f"  limits: " + ", ".join(f"+/-{h * 25} MHz: {', '.join(f'{x:.0f}' for x in limit(f))} dBm (lower, upper)" for h, f in zip(HARM, fs)))
print(f"  {'case':<40} " + " ".join(f"{str(h * 25) + ' MHz dBc':>17}" for h in HARM) + "  " + " ".join(f"{'margin ' + str(h * 25):>11}" for h in HARM))
for c, name, z, vw, vt in res:
    dw, dt = spur_dbc(vw, fs), spur_dbc(vt, fs)
    mg = [l - (d + P_OUT) for l, d in zip(lims, dw)]
    print(f"  {c + ' ' + name:<40} " + " ".join(f"{a:8.1f} /{b:7.1f}" for a, b in zip(dw, dt)) + "  " + " ".join(f"{m:11.1f}" for m in mg))

print("\nSensitivity (case b, 25 MHz and 50 MHz worst-case ripple, uV), one parameter at a time:")
base = [abs(transfer(f, "b")) for f in fs[:2]]
for k, lo, hi in (("R_GATE", 0.35, 0.96), ("R_CHIP", 0.1, 1.0), ("C_CHIP", 0.2e-9, 5e-9), ("L_PKG", 0.5e-9, 3e-9),
                  ("R_PKG", 0.02, 0.2), ("C_PROJ", 5e-12, 500e-12)):
    line = []
    for v in (lo, hi):
        pp = dict(P, **{k: v})
        line.append([abs(transfer(f, "b", p=pp)) * i for f, i in zip(fs[:2], i_worst[:2])])
    print(f"  {k:<8} {lo:<9.3g} -> {line[0][0] * 1e6:6.0f} / {line[0][1] * 1e6:6.0f}     {hi:<9.3g} -> "
          f"{line[1][0] * 1e6:6.0f} / {line[1][1] * 1e6:6.0f}    (base {base[0] * i_worst[0] * 1e6:.0f} / {base[1] * i_worst[1] * 1e6:.0f})")

# what a regulator for the ring would need: ripple allowed for 10 dB margin at each harmonic
print("\nRipple allowed at the ring for 10 dB of margin to the limit at +5 dBm (uV), and the rejection a ring regulator from\n"
      "VAPWR would need against case b's worst-case VDPWR ripple if it were fed from VDPWR, or against VAPWR's own\n"
      "ripple (not modelled: the TX driver's 12 mA) if fed from VAPWR:")
for h, f, l, v in zip(HARM, fs, lims, res[1][3]):
    dbc_ok = l - 10 - P_OUT
    vok = 2 * 10 ** ((dbc_ok + 12) / 20) * f / K_VDD
    need = 20 * np.log10(max(v / vok, 1e-9))
    print(f"  {h * 25:4d} MHz: limit {l:.0f} dBm -> {dbc_ok:.0f} dBc -> {vok * 1e6:7.0f} uV allowed; case b gives "
          f"{v * 1e6:6.0f} uV ({'needs ' + format(need, '.1f') + ' dB' if need > 0 else 'met, ' + format(-need, '.1f') + ' dB spare'})")

# frequency sweep of |Z| for the figure
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ff = np.logspace(6, 9.5, 400)
fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
td = dig["t"] * 1e9
ax[0].plot(td, dig["i_aligned"] * 1e3, "-", color="tab:blue", label=f"locked, edges aligned (I avg {dig['i_avg'] * 1e6:.0f} uA)")
ax[0].plot(td, dig["i_aligned_gated"] * 1e3, "--", color="tab:orange", label="project clock gated off idle registers")
ax[0].set_xlabel("time in one 40 ns cycle (ns)")
ax[0].set_ylabel("pll_digital supply current (mA)")
ax[0].set_title("Fig. 1a: digital current, one cycle")
ax[0].set_xlim(-1, 25)
ax[0].legend(fontsize=7)
ax[0].grid(True, alpha=0.3)
for (c, name, kw), st, col in zip(cases[:4], ["-", "--", "-.", ":"], ["tab:blue", "tab:orange", "black", "tab:blue"]):
    zz = [abs(transfer(f, c) * ring_filter(f, kw.get("X", 0.0))) for f in ff]
    ax[1].loglog(ff / 1e6, zz, st, color=col, label=f"{c}: {name}")
zz = [abs(transfer(f, "d", R_DIG=200.0, C_DIG=300e-12)) for f in ff]
ax[1].loglog(ff / 1e6, zz, "-", color="tab:orange", lw=2.5, alpha=0.6, label="d: b + digital RC 200 ohm, 300 pF")
zz = [abs(transfer(f, "b", p=P_TT)) for f in ff]
ax[1].loglog(ff / 1e6, zz, "--", color="black", lw=1, label="b with TT's 5 ohm figure")
for h in HARM:
    ax[1].axvline(h * 25, color="black", lw=0.5, ls=":")
ax[1].set_xlabel("frequency (MHz)")
ax[1].set_ylabel("|Z| digital current -> ring supply (ohm)")
ax[1].set_title("Fig. 1b: shared impedance, lumped PDN")
ax[1].legend(fontsize=7)
ax[1].grid(True, which="both", alpha=0.3)
x = np.arange(len(HARM))
BOT = -80
sel = [res[0], res[1], res[8], res[5]]
for k, ((c, name, z, vw, vt), col, hatch) in enumerate(zip(sel, ["tab:blue", "tab:orange", "white", "black"], ["", "//", "xx", ""])):
    val = spur_dbc(vw, fs) + P_OUT
    ax[2].bar(x + (k - 1.5) * 0.2, val - BOT, 0.2, bottom=BOT, color=col, hatch=hatch, label=f"{c}: {name}", edgecolor="black")
ax[2].plot(x, lims, "k_", ms=40, mew=2.5, label="ETSI limit (tighter side)")
ax[2].set_xticks(x, [f"±{h * 25} MHz" for h in HARM])
ax[2].set_ylim(BOT, -25)
ax[2].set_ylabel(f"spur at the antenna (dBm, {P_OUT:+.0f} dBm carrier)")
ax[2].set_title("Fig. 1c: supply-ripple spurs, worst-case sum")
ax[2].legend(fontsize=7, loc="upper right")
ax[2].grid(True, axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig(FIG, dpi=130, facecolor="white")
print(f"\nFigure: {os.path.relpath(FIG, REPO)}")
