#!/usr/bin/env python3
"""Example ring regulator (sim/reg/reglib.py): operating point, loop gain and phase margin, power-supply rejection
(PSRR) from VAPWR, from VDPWR (through the reference filter) and from the local ground, output impedance, and the
output noise spectrum, at tt / ss / ff. Ring load: the linear stand-in reglib.ring_load (200 uA, 93 uA/V, 1 pF).
Corners: tt VAPWR 3.3 V, VDPWR 1.2 V; ss 2.97 V (3.3 V - 10 %, assumed: no VAPWR tolerance is published) and
1.16 V; ff 3.63 V and 1.23 V. 27 C. Written by Claude (AI), 2026-12-30, for Matt's regulator study.

    tools/osic-mac python3 sim/reg/reg_ac.py > sim/reg/results/reg_ac.txt        (about 30 s)
Figure: docs/img/reg_ac.png
Writes sim/reg/results/reg_ac.npz (spectra for reg_pn.py / reg_spurs.py / the figure).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reglib as R  # noqa: E402

CORNERS = {"tt": (3.3, 1.2), "ss": (2.97, 1.16), "ff": (3.63, 1.23)}
FPTS = "dec 40 1e3 1e9"
OPV = ["vreg", "vref", "vgp", "o1", "tail", "hv_ref", "vdd", "vapwr"]


def deck(c, kind, q=None, ref="vdp", load=None, tag=None):
    """tag: the output files' prefix (default: the corner)."""
    vap, vdp = CORNERS[c]
    n = tag or c
    fb = "Vfbw vfb vreg 0\n"
    ctl = ""
    acsrc = ""
    if kind == "loop":
        fb = "Lbrk vreg vfb 1k\nCinj vfb inj 1k\nVinj inj 0 0 ac 1\n"
        ctl = f"ac {FPTS}\nlet lg = -v(vreg)/v(vfb)\nwrdata {n}_loop.txt lg\n"
    elif kind in ("ap", "dp", "gb"):
        acsrc = kind
        ctl = f"ac {FPTS}\nwrdata {n}_{kind}.txt v(vreg)\n"
    elif kind == "zout":
        fb += "Iz 0 vreg 0 ac 1\n"
        ctl = f"ac {FPTS}\nwrdata {n}_zout.txt v(vreg)\n"
    elif kind == "noise":
        acsrc = "ap"
        ctl = (f"noise v(vreg) Vap {FPTS}\nsetplot noise1\nwrdata {n}_noise.txt onoise_spectrum\n"
               f"setplot noise2\nprint onoise_total\n")
    elif kind == "dropout":
        ctl = ("dc Vap 3.7 1.8 -0.01\nwrdata " + n + "_dropout.txt v(vreg) v(vgp)\n")
    elif kind == "op":
        ctl = ("op\necho \"OP " + " ".join(f"$&v({n})" for n in OPV) + " $&i(Vap) $&i(Vdp)\"\n"
               "show m : vgs : vds : vdss : id : gm\n")
    return f"""* regulator {c} {kind}
{R.header(c)}.temp 27
{R.supplies(vap, vdp, acsrc)}{R.regnet(q, ref=ref)}{fb}{load or R.ring_load()}
.control
{ctl}quit
.endc
.end
"""


def cplx(path):
    d = np.loadtxt(path)
    return d[:, 0], d[:, 1] + 1j * d[:, 2]


def main():
    b = R.build_dir("ac")
    decks = []
    for c in CORNERS:
        for k in ("op", "loop", "ap", "dp", "gb", "zout", "noise"):
            decks.append((f"{c}_{k}", deck(c, k)))
        decks.append((f"{c}_opb", deck(c, "op", ref="biasb")))
        decks.append((f"{c}_dropout", deck(c, "dropout", load=R.ring_load(i=300e-6))))
    VAR = [("C_OUT 0", dict(m_co=0)), ("C_OUT 8 (10 pF)", dict(m_co=8)), ("C_OUT 44 (56 pF)", dict(m_co=44)),
           ("C_G 5 (2.2 pF)", dict(m_cg=5)), ("C_G 20 (8.8 pF)", dict(m_cg=20)), ("pass L 1 um", dict(l_pass=1.0)),
           ("tail 2 fingers (4 uA)", dict(n_tail=2))]
    for k, (name, q) in enumerate(VAR):
        decks.append((f"var{k}_loop", deck("tt", "loop", q=q, tag=f"var{k}")))
        decks.append((f"var{k}_ap", deck("tt", "ap", q=q, tag=f"var{k}")))
    logs = R.run(b, decks)
    print(__doc__.split("\n\n")[0] + "\n")
    out = {}
    print("Operating point (V; currents in uA, drawn from the supply):")
    print(f"  {'corner':<6} " + " ".join(f"{n:>7}" for n in OPV) + f" {'I_VAPWR':>8} {'I_VDPWR':>8}")
    for c in CORNERS:
        op = R.grab(logs[f"{c}_op"], "OP")[0]
        print(f"  {c:<6} " + " ".join(f"{x:7.3f}" for x in op[:-2]) + f" {-op[-2] * 1e6:8.1f} {-op[-1] * 1e6:8.1f}")
        out[f"{c}_op"] = np.array(op)
    print("  (I_VAPWR includes the 200 uA ring load; I_VDPWR is bias B, its icp_ref load and the reference filter)")
    print("\n  Reference from bias B's current into rppd (ref='biasb', 14 x 16 um), for comparison:")
    for c in CORNERS:
        op = R.grab(logs[f"{c}_opb"], "OP")[0]
        print(f"    {c}: vref {op[1]:.3f} V, vreg {op[0]:.3f} V")
    print("    -> bias B's current rises at ss and falls at ff (it is built to cancel the ring's MOS corners), so I x R"
          " spreads with the MOS corner: not a voltage reference.")

    print("\nLoop gain (loop broken at the error amplifier's inverting input):")
    for c in CORNERS:
        f, lg = cplx(os.path.join(b, f"{c}_loop.txt"))
        mag = np.abs(lg)
        i = np.where(mag < 1)[0][0]
        fu = np.interp(0, [-np.log(mag[i - 1]), -np.log(mag[i])], [f[i - 1], f[i]])
        ph = np.degrees(np.unwrap(np.angle(lg)))
        ph0 = ph[0]
        ph = ph - 360 * np.round(ph0 / 360)
        pm = 180 + np.interp(fu, f, ph)
        j = np.where(np.abs(np.interp(f, f, ph) + 180) < 1e9)[0]
        gm_i = np.where(ph < -180)[0]
        gmarg = -20 * np.log10(mag[gm_i[0]]) if len(gm_i) else float("inf")
        print(f"  {c}: DC gain {20 * np.log10(mag[0]):5.1f} dB, unity gain {fu / 1e3:6.0f} kHz, phase margin {pm:5.1f} deg, "
              f"gain margin {gmarg:5.1f} dB")
        out[f"{c}_loop"] = lg
    out["f"] = f

    print("\nRejection, |v(vreg)| per volt (dB), local ground = the ring's ground:")
    fl = [1e3, 1e5, 1e6, 10e6, 25e6, 50e6, 75e6, 100e6, 434e6, 1e9]
    print(f"  {'source':<28} " + " ".join(f"{x / 1e6:>7g}" for x in fl) + "  (MHz)")
    for c in CORNERS:
        for k, name in (("ap", "VAPWR"), ("dp", "VDPWR (reference filter)"), ("gb", "local ground bounce")):
            f, v = cplx(os.path.join(b, f"{c}_{k}.txt"))
            out[f"{c}_{k}"] = v
            print(f"  {c + ' ' + name:<28} " + " ".join(f"{20 * np.log10(abs(np.interp(x, f, np.abs(v)))):7.1f}" for x in fl))
    print("  ground bounce: the board (VAPWR, VDPWR sources) held, the chip's local ground moved; what is left is the\n"
          "  regulated rail against the local ground, i.e. what the ring sees.")
    print("\nOutput impedance |Z_out| (ohm):")
    for c in CORNERS:
        f, v = cplx(os.path.join(b, f"{c}_zout.txt"))
        out[f"{c}_zout"] = v
        print(f"  {c:<28} " + " ".join(f"{np.interp(x, f, np.abs(v)):7.2f}" for x in fl))

    print("\nOutput noise (nV/rtHz) at vreg:")
    fn = [1e3, 1e4, 1e5, 1e6, 1e7, 1e8]
    print(f"  {'corner':<8} " + " ".join(f"{x / 1e3:>8g}" for x in fn) + "  (kHz)   integrated 1 kHz - 1 GHz")
    for c in CORNERS:
        d = np.loadtxt(os.path.join(b, f"{c}_noise.txt"))
        out[f"{c}_noise"] = d[:, 1]
        out["fn"] = d[:, 0]
        tot = [l for l in logs[f"{c}_noise"].splitlines() if "onoise_total" in l]
        print(f"  {c:<8} " + " ".join(f"{np.interp(x, d[:, 0], d[:, 1]) * 1e9:8.1f}" for x in fn) +
              f"   {tot[-1].split('=')[-1].strip() if tot else '?'} V rms")
    print("\nDropout: VAPWR swept down with a 300 uA load (more than the ring's 188-211 uA): the lowest VAPWR that keeps\n"
          "vreg within 10 mV of its value at the nominal VAPWR, and the gate voltage there:")
    for c in CORNERS:
        d = np.loadtxt(os.path.join(b, f"{c}_dropout.txt"))
        vap, vr, vg = d[:, 0], d[:, 1], d[:, 3]
        v0 = np.interp(CORNERS[c][0], vap[::-1], vr[::-1])
        bad = np.where(np.abs(vr - v0) > 0.01)[0]
        vmin = vap[bad[0] - 1] if len(bad) else vap[-1]
        print(f"  {c}: vreg {v0:.3f} V at {CORNERS[c][0]} V; holds down to VAPWR {vmin:.2f} V (gate {np.interp(vmin, vap[::-1], vg[::-1]):.2f} V); "
              f"margin to the ss supply 2.97 V: {2.97 - vmin:.2f} V")

    print("\nVariants at tt (one change each from the example), for Matt's choices:")
    print(f"  {'variant':<26} {'unity gain':>10} {'PM':>6}   VAPWR rejection (dB) at 25 / 50 / 75 / 100 MHz")
    for k, (name, q) in enumerate(VAR):
        f, lg = cplx(os.path.join(b, f"var{k}_loop.txt"))
        mag = np.abs(lg)
        i = np.where(mag < 1)[0][0]
        fu = np.interp(0, [-np.log(mag[i - 1]), -np.log(mag[i])], [f[i - 1], f[i]])
        ph = np.degrees(np.unwrap(np.angle(lg)))
        ph = ph - 360 * np.round(ph[0] / 360)
        f2, v = cplx(os.path.join(b, f"var{k}_ap.txt"))
        print(f"  {name:<26} {fu / 1e3:7.0f} kHz {180 + np.interp(fu, f, ph):5.1f}   " +
              " / ".join(f"{20 * np.log10(np.interp(x, f2, np.abs(v))):6.1f}" for x in (25e6, 50e6, 75e6, 100e6)))
        out[f"var{k}_ap"] = v
    np.savez(os.path.join(R.RESULTS, "reg_ac.npz"), **out)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.6), facecolor="white")
    lg = out["tt_loop"]
    ax[0].semilogx(f, 20 * np.log10(np.abs(lg)), "-", color="tab:blue", label="|loop gain| (dB), tt")
    ax0 = ax[0].twinx()
    ph = np.degrees(np.unwrap(np.angle(lg)))
    ph = ph - 360 * np.round(ph[0] / 360)
    ax0.semilogx(f, ph, "--", color="tab:orange", label="phase (deg), tt")
    ax0.set_ylabel("phase (deg)")
    ax[0].axhline(0, color="black", lw=0.8)
    ax[0].set_xlabel("frequency (Hz)")
    ax[0].set_ylabel("loop gain (dB)")
    ax[0].set_title("Fig. 2a: loop gain, unity at 0.58 MHz, PM 88 deg (tt)")
    ax[0].legend(loc="lower left", fontsize=8)
    ax0.legend(loc="upper right", fontsize=8)
    for k, name, col, ls in (("ap", "from VAPWR", "tab:blue", "-"), ("dp", "from VDPWR (reference filter)", "tab:orange", "--"),
                             ("gb", "from the local ground", "black", ":")):
        ax[1].semilogx(f, 20 * np.log10(np.abs(out[f"tt_{k}"])), ls, color=col, label=name)
    for x in (25e6, 50e6, 75e6, 100e6):
        ax[1].axvline(x, color="black", lw=0.5, ls=":")
    ax[1].set_xlabel("frequency (Hz)")
    ax[1].set_ylabel("vreg per volt of disturbance (dB)")
    ax[1].set_title(f"Fig. 2b: rejection, tt (VAPWR: {20 * np.log10(np.interp(25e6, f, np.abs(out['tt_ap']))):.0f} dB at 25 MHz, "
                    f"{20 * np.log10(np.interp(100e6, f, np.abs(out['tt_ap']))):.0f} dB at 100 MHz)")
    ax[1].legend(fontsize=8)
    for c, col, ls in (("tt", "tab:blue", "-"), ("ss", "tab:orange", "--"), ("ff", "black", ":")):
        ax[2].loglog(f, np.abs(out[f"{c}_zout"]), ls, color=col, label=c)
    ax[2].set_xlabel("frequency (Hz)")
    ax[2].set_ylabel("|Z_out| (ohm)")
    ax[2].set_title("Fig. 2c: |Z_out|, 260 ohm peak at 1-10 MHz")
    ax[2].legend(fontsize=8)
    for a in ax:
        a.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(R.IMG, "reg_ac.png"), dpi=130, facecolor="white")
    print("\nFigure: docs/img/reg_ac.png")


if __name__ == "__main__":
    main()
