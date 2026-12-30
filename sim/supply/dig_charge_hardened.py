#!/usr/bin/env python3
"""Supply-current waveform of the hardened pll_digital macro, for the ripple model (sim/supply/pdn_ripple.py), from
the hardened power runs instead of the synthesis-level estimate (dig_charge.py). Written by Claude (2026-12-30).

Input: build/harden/power/<run>/nodef/pnr_vcd.edge.csv (verilog/harden/power_summary.py): per clock domain (clk,
mod6, cnta = the counter's clock), the current after the domain's rising clock edge in 50 ps bins, from OpenSTA
power per cell (locked-state gate-level VCD, extracted wires, corrected liberty) spread over each cell's arrival
window; the clock network's half on the falling edge sits at T/2. Logic reached from two domains (the crossings) is
not in it (under 1 uW).
Each domain's profile is wrapped onto one 40 ns period and placed at its own phase, as dig_charge.py does: all three
rising edges together (the worst case) and the median of each harmonic over 2000 random phases of mod6 and mod1 to
the project clock.

    tools/osic-mac python3 sim/supply/dig_charge_hardened.py <run> [<gated run>] <out.npz>
e.g. main cg -> sim/supply/results/dig_charge_hard_main.npz (i_aligned = main, i_aligned_gated = cg).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..")
T = 40e-9
F = 1 / T
DT = 5e-12
DOMS = ["clk", "mod6", "cnta"]


def profile(run):
    f = os.path.join(REPO, "build", "harden", "power", run, "nodef", "pnr_vcd.edge.csv")
    d = np.genfromtxt(f, delimiter=",", names=True)
    t = np.arange(0, T, DT)
    out = {}
    for k in DOMS:
        i = np.zeros_like(t)
        for tn, ma in zip(d["t_ns"], d[f"{k}_mA"]):
            # each 50 ps bin spread over its 10 samples of 5 ps, wrapped onto one period
            j0 = int(round((tn * 1e-9 % T) / DT))
            for j in range(10):
                i[(j0 + j) % len(t)] += ma * 1e-3
        out[k] = i
    return t, out


def place(prof, ph):
    i = 0.0
    for k in DOMS:
        i = i + np.roll(prof[k], int(round(ph[k] / DT)))
    return i


def harmonics(i, n=4):
    X = np.fft.rfft(i) / len(i)
    return np.array([2 * abs(X[h]) for h in range(1, n + 1)])


def waveforms(run):
    t, prof = profile(run)
    al = place(prof, {"clk": 0.0, "mod6": 0.0, "cnta": 0.0})
    rng = np.random.default_rng(1)
    phs = [{"clk": 0.0, "mod6": rng.uniform(0, T), "cnta": rng.uniform(0, T)} for _ in range(2000)]
    hs = np.array([harmonics(place(prof, p)) for p in phs])
    med = place(prof, phs[int(np.argsort(hs[:, 0])[len(hs) // 2])])
    q = {k: prof[k].sum() * DT for k in DOMS}
    return t, al, med, np.median(hs, axis=0), q


def main():
    a = sys.argv[1:]
    run, grun, out = (a[0], a[1], a[2]) if len(a) == 3 else (a[0], a[0], a[1])
    t, al, med, hmed, q = waveforms(run)
    _, alg, medg, hmedg, qg = waveforms(grun)
    for name, aa, h, qq in ((run, al, hmed, q), (grun, alg, hmedg, qg)):
        print(f"{name:12s} Q per cycle (pC): " + ", ".join(f"{k} {qq[k] * 1e12:.2f}" for k in DOMS) +
              f", sum {sum(qq.values()) * 1e12:.2f}; I avg {sum(qq.values()) * F * 1e6:.0f} uA; peak (5 ps) "
              f"{aa.max() * 1e3:.1f} mA")
        print(f"{'':12s} harmonics aligned (uA): " + ", ".join(f"{x * 1e6:.0f}" for x in harmonics(aa)) +
              "; random phases, median: " + ", ".join(f"{x * 1e6:.0f}" for x in h))
    np.savez(out, t=t, i_aligned=al, i_median=med, T=T, i_aligned_gated=alg, i_median_gated=medg, h_med=hmed,
             h_med_gated=hmedg, i_avg=sum(q.values()) * F)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
