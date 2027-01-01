#!/usr/bin/env python3
"""Example ring regulator (sim/reg/reglib.py) in the time domain. Written by Claude (AI), 2026-12-30.

  A  start-up: VAPWR and VDPWR ramp together from 0 in 10 us (bias B's own start-up circuit included), the ring as
     a current sink with 0.1 V of headroom switched on at 100 us (0 -> 200 uA in about 10 ns, as the DAC enables),
     then a coarse-code step 200 -> 300 uA at 120 us and back at 140 us: settling, overshoot, load regulation, power
  B  the real ring and its feed (sim/pn/isf.py's circuit: bias B, DAC code 16, fine leg at Vctrl 0.61 V, the
     filtered DAC gates held) on the regulated rail, 40 ns: the rail's ripple at 1.7 GHz and its harmonics, the ring
     frequency against an ideal 1.2 V rail (sim/reg/results/ring_split_<corner>.txt)
Corners as reg_ac.py (ss: VAPWR 2.97 V, VDPWR 1.16 V; ff 3.63 / 1.23 V). gear integration (the skill's habit for
RC-filtered nodes).

    tools/osic-mac python3 sim/reg/reg_tran.py > sim/reg/results/reg_tran.txt       (about 3-4 min)
Figure: docs/img/reg_tran.png
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "sim", "pn"))
import reglib as R  # noqa: E402
import isf  # noqa: E402

CORNERS = {"tt": (3.3, 1.2), "ss": (2.97, 1.16), "ff": (3.63, 1.23)}
F_IDEAL = {"tt": 1705.6e6, "ss": 1681.3e6, "ff": 1723.6e6}       # ring_split_<c>.txt, ideal 1.2 V rail
RING_R = isf.RING.replace(" vdd vg inv", " vreg vg inv")


T_ON, T_UP, T_DN, T_END = 100e-6, 120e-6, 140e-6, 160e-6


def deck_a(c):
    """Ring stand-in: a current sink that needs about 0.1 V of headroom (as the DAC does), 0 -> 200 uA at T_ON,
    +100 uA at T_UP, back at T_DN, plus the ring's 93 uA/V once it is on."""
    vap, vdp = CORNERS[c]
    on = f"(1/(1+exp(-(time-{T_ON})/2n)))"
    cur = (f"(200u*{on} + 100u*(1/(1+exp(-(time-{T_UP})/2n))) - 100u*(1/(1+exp(-(time-{T_DN})/2n))))"
           f"*(1-exp(-max(v(vreg),0)/0.1)) + 93u*(v(vreg)-1.2)*{on}")
    return f"""* regulator start-up and load steps {c}
{R.header(c)}.temp 27
.options method=gear reltol=1e-4
Vgb bg 0 0
Vap vapwr bg PWL(0 0 10u {vap})
Vdp vdd bg PWL(0 0 10u {vdp})
{R.regnet()}Vfbw vfb vreg 0
Bring vreg 0 I={{{cur}}}
Cring vreg 0 1p
.control
tran 5n {T_END} uic
wrdata {c}_a.txt v(vreg) v(vgp) v(vref) i(Vap) i(Vdp)
quit
.endc
.end
"""


def deck_b(c, hold, op):
    """op: reg_ac.py's operating point with the linear ring load (vreg, vref, vgp, o1, ...): the regulator's slow
    nodes start there (C_G slews at about 0.5 V/us, far longer than this run), the ring nodes from a fixed state."""
    vap, vdp = CORNERS[c]
    feed = isf.feed(hold=hold)
    ic = f"v(vreg)={op[0]:.5f} v(vref)={op[1]:.5f} v(vgp)={op[2]:.5f} v(o1)={op[3]:.5f} v(tail)={op[4]:.5f} "
    return f"""* regulator + ring {c}
{R.header(c)}.temp 27
.options reltol=1e-5
{R.supplies(vap, vdp)}{R.regnet()}Vfbw vfb vreg 0
{feed}{RING_R}.nodeset v(vg)=0.29
.ic {ic}v(n1r)=0 v(n2r)={op[0]:.4f} v(n3r)=0 v(n4r)={op[0]:.4f} v(n5r)=0
.control
tran 1p 40n
meas tran amin MIN v(n1r) FROM=10n TO=40n
meas tran amax MAX v(n1r) FROM=10n TO=40n
let vth = (amin + amax) / 2
meas tran t1 WHEN v(n1r)=$&vth RISE=1 TD=10n
meas tran t41 WHEN v(n1r)=$&vth RISE=41 TD=10n
echo "B $&t1 $&t41"
wrdata {c}_b.txt v(vreg) v(n1r) i(Vap)
quit
.endc
.end
"""


def main():
    b = R.build_dir("tran")
    isf.BUILD = b
    isf.MAXPAR = 1
    print(__doc__.split("\n\n")[0] + "\n")
    decks = [(f"{c}_a", deck_a(c)) for c in CORNERS]
    ac = np.load(os.path.join(R.RESULTS, "reg_ac.npz"))
    for c in CORNERS:
        isf.CORNER = c
        hold = isf.dc_op()
        decks.append((f"{c}_b", deck_b(c, hold, ac[f"{c}_op"])))
    logs = R.run(b, decks)
    figd = {}
    recs = {}
    print(f"A. Start-up (supplies 0 -> full in 10 us) and load steps (ring on at {T_ON * 1e6:.0f} us; 200 -> 300 uA at "
          f"{T_UP * 1e6:.0f} us, back at {T_DN * 1e6:.0f} us)")
    print(f"  {'corner':<6} {'vreg before':>12} {'t to 1 %':>9} {'peak':>7} {'dip ring-on':>12} {'step +100uA':>12} "
          f"{'recover 1 mV':>13} {'DC load reg':>12} {'I_VAPWR':>8} {'P_VAPWR':>8}")
    for c in CORNERS:
        d = np.loadtxt(os.path.join(b, f"{c}_a.txt"))
        t, v, ia = d[:, 0], d[:, 1], -d[:, 7]
        figd[c + "_a"] = (t, v, d[:, 3])
        v29 = np.interp(T_ON - 1e-6, t, v)
        ok = np.where(np.abs(v - v29) > 0.01 * v29)[0]
        ok = ok[t[ok] < T_ON - 1e-6]
        t1 = t[ok[-1]] if len(ok) else 0
        pk = v[t < T_ON].max()
        w = (t > T_ON) & (t < T_UP - 1e-6)
        dip = v29 - v[w].min()
        v44 = np.interp(T_UP - 1e-6, t, v)
        w2 = (t > T_UP) & (t < T_DN - 1e-6)
        dip2 = v44 - v[w2].min()
        v59 = np.interp(T_DN - 1e-6, t, v)
        rec = t[w2][np.where(np.abs(v[w2] - v59) > 1e-3)[0][-1]] - T_UP
        rec_on = t[w][np.where(np.abs(v[w] - v44) > 1e-3)[0][-1]] - T_ON
        lr = (v44 - v59) / 100e-6
        i44 = np.interp(T_UP - 1e-6, t, ia)
        recs[c] = rec_on
        print(f"  {c:<6} {v29:12.4f} {t1 * 1e6:7.1f}us {pk:7.3f} {dip * 1e3:9.1f} mV {dip2 * 1e3:9.1f} mV "
              f"{rec * 1e6:10.2f} us {lr:9.2f} ohm {i44 * 1e6:6.0f}uA {i44 * CORNERS[c][0] * 1e3:6.2f}mW")
    print("  (t to 1 %: from 0 s; vreg tracks VDPWR through the 10 us reference filter. I_VAPWR just before the step:\n"
          "   200 uA ring + the regulator's own. DC load reg: vreg change per A of extra load. Recovery to within 1 mV\n"
          "   of the final value after ring-on: " + ", ".join(f"{k} {v * 1e6:.1f} us" for k, v in recs.items()) + ")")
    print("\nB. The real ring and feed on the regulated rail, 40 ns (10-40 ns measured):")
    print(f"  {'corner':<6} {'f ring':>9} {'ideal 1.2V':>10} {'vreg avg':>9} {'ripple pp':>10} "
          f"{'line 1f':>8} {'2f':>7} {'5f':>7} {'below 1f (1-500 MHz)':>21}")
    for c in CORNERS:
        bb = R.grab(logs[f"{c}_b"], "B")
        d = np.loadtxt(os.path.join(b, f"{c}_b.txt"))
        t, v = d[:, 0], d[:, 1]
        if not bb:
            print(f"  {c}: no ring measurement (see build/reg/tran/{c}_b.log)")
            continue
        t1, t41 = bb[0]
        f0 = 40 / (t41 - t1)
        tu = np.linspace(t1, t41, 1 << 14, endpoint=False)
        vu = np.interp(tu, t, v)
        X = np.fft.rfft(vu - vu.mean()) / len(vu) * 2
        fx = np.fft.rfftfreq(len(vu), tu[1] - tu[0])
        line = lambda k: np.abs(X[np.argmin(np.abs(fx - k * f0))]) * 1e6
        lo = (fx > 1e6) & (fx < 500e6)
        figd[c + "_b"] = (t, v, d[:, 3])
        print(f"  {c:<6} {f0 / 1e6:7.1f}M {F_IDEAL[c] / 1e6:8.1f}M {vu.mean():9.4f} {(vu.max() - vu.min()) * 1e3:7.2f} mV "
              f"{line(1):6.1f}uV {line(2):5.1f}uV {line(5):5.1f}uV {np.abs(X[lo]).max() * 1e6:15.1f} uV (max bin)")
    print("  (ring nodes start from a fixed state; the rail's lines at the ring frequency and its harmonics are coherent\n"
          "   with the carrier (no spur offset); 'below 1f' is the start-up settling in a 25 MHz-wide bin grid)")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.6), facecolor="white")
    for c, col, ls in (("tt", "tab:blue", "-"), ("ss", "tab:orange", "--"), ("ff", "black", ":")):
        t, v, vr = figd[c + "_a"]
        ax[0].plot(t * 1e6, v, ls, color=col, label=f"vreg {c}")
        m = (t > T_ON - 2e-6) & (t < T_END)
        ax[1].plot(t[m] * 1e6, (v[m] - np.interp(T_ON - 1e-6, t, v)) * 1e3, ls, color=col, label=f"{c}")
        if c + "_b" in figd:
            t, v, n1 = figd[c + "_b"]
            ax[2].plot(t * 1e9, (v - v[t > 10e-9].mean()) * 1e3, ls, color=col, lw=1, label=f"vreg {c}")
    ax[0].set_xlabel("time (µs)")
    ax[0].set_ylabel("vreg (V)")
    ax[0].set_title(f"Fig. 4a: start-up (supplies ramp 0-10 µs), ring on at {T_ON * 1e6:.0f} µs")
    ax[1].set_xlabel("time (µs)")
    ax[1].set_ylabel("vreg - vreg(99 µs) (mV)")
    ax[1].set_title("Fig. 4b: ring on (0 → 200 µA), code step ±100 µA")
    ax[2].set_xlabel("time (ns)")
    ax[2].set_ylabel("vreg - mean (mV)")
    ax[2].set_title("Fig. 4c: rail with the real ring running")
    for a in ax:
        a.grid(True, alpha=0.3)
        a.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(REPO, "docs", "img", "reg_tran.png"), dpi=130, facecolor="white")
    print("\nFigure: docs/img/reg_tran.png")


if __name__ == "__main__":
    main()
