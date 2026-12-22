#!/usr/bin/env python3
"""
Phase-domain model of the 433.92 MHz QPSK PLL (phase-locked loop): sets each block's noise budget before the blocks
are designed. Linear, small-signal, in lock; no spurs, no cycle slips.

Loop: reference -> PFD (phase/frequency detector) + charge pump (Icp) -> 3rd-order passive loop filter (R, C1, C2)
      -> ring VCO at 4 x carrier (Kvco) -> /4 to the carrier -> fractional-N divider (N_total = f_vco / f_ref,
      sigma-delta modulated) back to the PFD.

Noise sources, each shaped by the loop and summed at the carrier (after /4, which takes 20 log 4 = 12 dB off):
  reference   flat floor + 1/f corner, at f_ref; low-passed and multiplied by N_total
  pfd_cp      in-band floor from the PLL figure of merit: FOM_pll + 10 log f_ref + 20 log N_total
  vco         ring: L(df) = FOM_vco + 20 log(f_vco/df) - 10 log(P/1 mW), with a 1/f^3 corner; high-passed
  sigma_delta MASH-1-1-1 quantisation of the divide ratio; low-passed
  r_thermal   4kTR of the loop-filter resistor through Kvco

Outputs: carrier phase noise per source, rms phase error and QPSK EVM (error vector magnitude) over the band
[f_lo, f_hi], a contribution table, a loop-bandwidth sweep, and the frequency-step settling time.

    tools/osic-mac python3 model/pll_model.py                      # the defaults below
    tools/osic-mac python3 model/pll_model.py --bw 500e3 --vco-fom -145 --ref-floor -110

Every default is an assumption, flagged in the README of this folder; replace each with a measured or simulated
number as the blocks are designed.
"""
import argparse
import json
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import signal

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(REPO, "docs", "img")
K_B, T = 1.380649e-23, 300.0
COLS = {"reference": "#1f77b4", "pfd_cp": "#ff7f0e", "vco": "black", "sigma_delta": "#1f77b4",
        "r_thermal": "#ff7f0e", "total": "black"}
STY = {"reference": "-", "pfd_cp": "-", "vco": "--", "sigma_delta": "-.", "r_thermal": ":", "total": "-"}


def args_():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--f-carrier", type=float, default=433.92e6)
    a.add_argument("--f-ref", type=float, default=25e6, help="reference (RP2350 clock output)")
    a.add_argument("--post-div", type=int, default=4, help="VCO = post_div x carrier")
    a.add_argument("--bw", type=float, default=1e6, help="loop bandwidth (unity open-loop gain), Hz")
    a.add_argument("--pm", type=float, default=60, help="phase margin, degrees")
    a.add_argument("--kvco", type=float, default=41.3e6,
                   help="fine-tuning VCO gain at the VCO, Hz/V (41.3 MHz/V: sim/pn/isf.py, code 16, tt)")
    a.add_argument("--icp", type=float, default=None, help="charge-pump current, A (default: from --c-total)")
    a.add_argument("--c-total", type=float, default=50e-12, help="C1 + C2 when --icp is not given, F")
    a.add_argument("--vco-file", default=os.path.join(REPO, "sim", "pn", "results", "ring_pn_bf.json"),
                   help="simulated ring phase noise (sim/pn/isf.py JSON with a curve); 'none' uses --vco-fom")
    a.add_argument("--vco-fom", type=float, default=-150, help="ring FOM at 1 MHz, dBc/Hz (GF180 ring: -145 .. -156)")
    a.add_argument("--vco-power", type=float, default=0.3e-3, help="VCO power, W (about 250 uA x 1.2 V)")
    a.add_argument("--vco-corner", type=float, default=200e3, help="VCO 1/f^3 corner, Hz")
    a.add_argument("--ref-floor", type=float, default=-140, help="reference phase-noise floor at f_ref, dBc/Hz")
    a.add_argument("--ref-corner", type=float, default=1e3, help="reference 1/f corner, Hz")
    a.add_argument("--pll-fom", type=float, default=-205, help="PFD + charge pump figure of merit, dBc/Hz")
    a.add_argument("--cp-noise", default=None,
                   help="simulated charge-pump noise (sim/cp/results/cp_noise.json) instead of --pll-fom")
    a.add_argument("--cp-key", default="ss_0.84", help="which run in --cp-noise (corner_Vctrl; ss_0.84 is the worst)")
    a.add_argument("--sd-step", type=float, default=1.0,
                   help="divider step in VCO periods (1 = whole cycles; 0.1 = a 10-phase divider): SD noise x step^2")
    a.add_argument("--sd-order", type=int, default=3, help="MASH sigma-delta order (0 = integer-N, no SD noise)")
    a.add_argument("--f-lo", type=float, default=1e3, help="lower edge of the phase-error integral, Hz")
    a.add_argument("--f-hi", type=float, default=None, help="upper edge (default f_ref / 2)")
    a.add_argument("--tag", default="", help="suffix for the figure names")
    return a.parse_args()


def loop_filter(bw, pm_deg, kvco, n, icp, c_total):
    """Classic 3rd-order design: zero and pole placed symmetrically about the bandwidth for the wanted margin."""
    pm = np.radians(pm_deg)
    # tan(PM) = (b) / (2 sqrt(b + 1)),  b = C1 / C2  ->  solve for b
    t = np.tan(pm)
    b = 2 * t**2 + 2 * t * np.sqrt(t**2 + 1)        # from (b/(2 sqrt(b+1)))^2 = t^2
    wc = 2 * np.pi * bw
    wz, wp = wc / np.sqrt(b + 1), wc * np.sqrt(b + 1)
    kv = 2 * np.pi * kvco                            # rad/s per V
    # |G(j wc)| = 1 with G = Icp/(2 pi) * Kv / (N s^2 Ct) * (1 + s/wz)/(1 + s/wp)
    mag = np.sqrt(1 + (wc / wz) ** 2) / np.sqrt(1 + (wc / wp) ** 2)
    k = wc**2 / (kvco / n * mag)                     # Icp / Ct that puts unity gain at wc
    if icp is None:
        icp = k * c_total
    ct = icp / k
    c2 = ct / (b + 1)
    c1 = ct - c2
    r = 1 / (wz * c1)
    return dict(icp=icp, c1=c1, c2=c2, r=r, fz=wz / 2 / np.pi, fp=wp / 2 / np.pi, b=b)


def transfer(f, lf, kvco, n):
    s = 2j * np.pi * f
    ct = lf["c1"] + lf["c2"]
    z = (1 + s * lf["r"] * lf["c1"]) / (s * ct * (1 + s * lf["r"] * lf["c1"] * lf["c2"] / ct))
    g = lf["icp"] / (2 * np.pi) * z * (2 * np.pi * kvco) / s / n      # open-loop gain
    return g, z


def vco_l(f, p):
    """Free-running VCO L(df), linear. From the simulated ring curve if given, else the FOM formula."""
    if p.vco_file and p.vco_file != "none":
        d = json.load(open(p.vco_file))
        c = d["curve"]
        fs = np.array(c["f"])
        # the ring run assumed a 100 kOhm resistor on Vctrl; this model adds the real loop-filter R itself
        lin = 10 ** (np.array(c["total"]) / 10) - 10 ** (np.array(c["Vctrl (R 100 kOhm, assumed)"]) / 10)
        ldb = 10 * np.log10(lin) + 20 * np.log10(p.f_vco / d["f0"])     # scale from the simulated f0
        lf_ = np.log10(f)
        y = np.interp(lf_, np.log10(fs), ldb)
        lo = lf_ < np.log10(fs[0])                                       # below 1 kHz: extend at the first decade's slope
        k = (ldb[40] - ldb[0]) / (np.log10(fs[40]) - np.log10(fs[0]))
        y[lo] = ldb[0] + k * (lf_[lo] - np.log10(fs[0]))
        return 10 ** (y / 10)
    return 10 ** ((p.vco_fom + 20 * np.log10(p.f_vco / f) - 10 * np.log10(p.vco_power / 1e-3)) / 10) \
        * (1 + p.vco_corner / f)


def noise(f, p, lf, n):
    """Phase noise at the VCO, rad^2/Hz (single-sideband L = S/2 in linear terms), per source."""
    g, z = transfer(f, lf, p.kvco, n)
    h_lp = n * g / (1 + g)            # reference / PFD / divider noise to the output: x N inside the bandwidth
    h_hp = 1 / (1 + g)                # VCO noise to the output
    out = {}
    lref = 10 ** (p.ref_floor / 10) * (1 + p.ref_corner / f)
    out["reference"] = 2 * lref * np.abs(h_lp) ** 2
    if p.cp_noise:
        # simulated pump: input-referred S_phi (rad^2/Hz, already x the on-time fraction), x N^2 in band. Outside
        # the simulated band (1 kHz - 100 MHz): flat. The PFD's own timing jitter is not in it.
        c = json.load(open(p.cp_noise))[p.cp_key]["spectrum"]
        s_phi = np.interp(np.log10(f), np.log10(c["f"]), c["s_phi"])
        out["pfd_cp"] = s_phi * np.abs(h_lp) ** 2
    else:
        lpfd = 10 ** ((p.pll_fom + 10 * np.log10(p.f_ref) + 20 * np.log10(n)) / 10)
        out["pfd_cp"] = 2 * lpfd * np.abs(g / (1 + g)) ** 2   # the in-band floor already includes the x N^2
    lvco = vco_l(f, p)
    out["vco"] = 2 * lvco * np.abs(h_hp) ** 2
    if p.sd_order > 0:
        # divide-ratio quantisation (MASH-m): phase noise referred to the output, low-passed by the loop
        s_sd = (2 * np.pi) ** 2 / (12 * p.f_ref) * (2 * np.sin(np.pi * f / p.f_ref)) ** (2 * (p.sd_order - 1))
        out["sigma_delta"] = s_sd * p.sd_step ** 2 * np.abs(g / (1 + g)) ** 2
    else:
        out["sigma_delta"] = np.zeros_like(f)
    # resistor thermal noise: voltage on the VCO input = 4kTR shaped by the filter's divider, x Kvco / f
    s = 2j * np.pi * f
    vr = 4 * K_B * T * lf["r"] * np.abs(1 / (1 + s * lf["r"] * lf["c2"] * lf["c1"] / (lf["c1"] + lf["c2"]))
                                       * lf["c1"] / (lf["c1"] + lf["c2"])) ** 2
    out["r_thermal"] = vr * (p.kvco / f) ** 2 * np.abs(h_hp) ** 2
    return out, g


def hz(x):
    return f"{x/1e6:g} MHz" if x >= 1e6 else f"{x/1e3:g} kHz"


def integrate(f, s_rad2, lo, hi):
    m = (f >= lo) & (f <= hi)
    return np.sqrt(np.trapezoid(s_rad2[m], f[m]))        # rms phase, rad


def settle(lf, kvco, n, f_ref, step_hz=1e6, tol_hz=1e3):
    """Time for the VCO frequency to settle within tol after a step of step_hz in the target (linear model)."""
    ct = lf["c1"] + lf["c2"]
    r, c1, c2, icp = lf["r"], lf["c1"], lf["c2"], lf["icp"]
    # G(s) = A (1 + s R C1) / (s^2 (1 + s tau2)), tau2 = R C1 C2 / Ct, A = Icp Kvco / (N Ct) (the 2 pi's cancel)
    a = icp * kvco / (n * ct)
    tau2 = r * c1 * c2 / ct
    cl = signal.TransferFunction([a * r * c1, a], [tau2, 1, a * r * c1, a])   # G / (1 + G)
    t = np.linspace(0, 60 / (2 * np.pi * lf["fz"]), 20000)
    t, y = signal.step(cl, T=t)
    err = np.abs(1 - y) * step_hz
    out = np.where(err > tol_hz)[0]
    return (t[out[-1]] if len(out) else 0.0), t, y


def main():
    p = args_()
    p.f_vco = p.post_div * p.f_carrier
    n = p.f_vco / p.f_ref
    f_hi = p.f_hi or p.f_ref / 2
    lf = loop_filter(p.bw, p.pm, p.kvco, n, p.icp, p.c_total)
    f = np.logspace(2, np.log10(p.f_ref / 2), 3000)
    out, g = noise(f, p, lf, n)
    post = 1 / p.post_div ** 2                               # /4 divides phase by 4: power by 16
    car = {k: v * post for k, v in out.items()}
    car["total"] = sum(car.values())

    pm_check = 180 + np.degrees(np.angle(g[np.argmin(np.abs(np.abs(g) - 1))]))
    print(f"\nPLL phase-domain model: carrier {p.f_carrier/1e6:.2f} MHz, VCO {p.f_vco/1e9:.4f} GHz (/{p.post_div}), "
          f"f_ref {p.f_ref/1e6:.1f} MHz, N_total {n:.3f}")
    print(f"Loop: BW {p.bw/1e3:.0f} kHz, PM {p.pm:.0f} deg (check {pm_check:.1f}), Kvco {p.kvco/1e6:.0f} MHz/V at the VCO")
    print(f"      Icp {lf['icp']*1e6:.1f} uA, C1 {lf['c1']*1e12:.1f} pF, C2 {lf['c2']*1e12:.2f} pF, "
          f"R {lf['r']/1e3:.2f} kOhm, zero {lf['fz']/1e3:.0f} kHz, pole {lf['fp']/1e3:.0f} kHz")
    vco_txt = (f"VCO from {os.path.relpath(p.vco_file, REPO)}" if p.vco_file != "none" else
               f"VCO FOM {p.vco_fom} dBc/Hz at {p.vco_power*1e3:.2f} mW (1/f^3 corner {p.vco_corner/1e3:.0f} kHz)")
    print(f"Assumptions: {vco_txt}, "
          f"ref floor {p.ref_floor} dBc/Hz, "
          + (f"charge pump simulated ({p.cp_key})" if p.cp_noise else f"PLL FOM {p.pll_fom} dBc/Hz")
          + f", MASH-{p.sd_order}\n")

    print(f"Carrier phase noise L(df), dBc/Hz:")
    offs = [1e3, 10e3, 100e3, 1e6, 10e6]
    print(f"{'source':>12} " + " ".join(f"{o/1e3:>9.0f}k" for o in offs))
    for k in ["reference", "pfd_cp", "vco", "sigma_delta", "r_thermal", "total"]:
        vals = [10 * np.log10(np.interp(o, f, car[k]) / 2 + 1e-30) for o in offs]
        print(f"{k:>12} " + " ".join(f"{v:10.1f}" for v in vals))

    tot = integrate(f, car["total"], p.f_lo, f_hi)
    print(f"\nrms phase error at the carrier, {hz(p.f_lo)} - {hz(f_hi)}: "
          f"{np.degrees(tot):.2f} deg -> QPSK EVM about {100*tot:.1f} %")
    print(f"{'source':>12} {'deg rms':>8} {'share of power':>15}")
    for k in ["reference", "pfd_cp", "vco", "sigma_delta", "r_thermal"]:
        e = integrate(f, car[k], p.f_lo, f_hi)
        print(f"{k:>12} {np.degrees(e):8.2f} {100*(e/tot)**2:14.0f} %")

    ts, t, y = settle(lf, p.kvco, n, p.f_ref)
    print(f"\nSettling (linear) of a 1 MHz frequency step to within 1 kHz: {ts*1e6:.1f} us")

    # ---- bandwidth sweep ----
    bws = np.logspace(np.log10(100e3), np.log10(min(3e6, p.f_ref / 8)), 25)
    sweep = {k: [] for k in ["reference", "pfd_cp", "vco", "sigma_delta", "r_thermal", "total"]}
    for bw in bws:
        lf_b = loop_filter(bw, p.pm, p.kvco, n, None if p.icp is None else p.icp, p.c_total)
        o, _ = noise(f, p, lf_b, n)
        o = {k: v * post for k, v in o.items()}
        o["total"] = sum(o.values())
        for k in sweep:
            sweep[k].append(np.degrees(integrate(f, o[k], p.f_lo, f_hi)))
    best = bws[int(np.argmin(sweep["total"]))]
    print(f"Bandwidth sweep: lowest total {min(sweep['total']):.2f} deg rms at {best/1e3:.0f} kHz")

    # ---- figures ----
    fig, axs = plt.subplots(2, 1, figsize=(8, 10))
    for k in ["reference", "pfd_cp", "vco", "sigma_delta", "r_thermal", "total"]:
        axs[0].semilogx(f, 10 * np.log10(car[k] / 2 + 1e-30), STY[k], color=COLS[k],
                        lw=2.2 if k == "total" else 1.3, label="vco, after the loop" if k == "vco" else k)
    axs[0].semilogx(f, 10 * np.log10(vco_l(f, p) * post), ":", color="0.5", lw=1.5,
                    label="ring alone, free-running (no loop)")
    axs[0].axvline(p.bw, color="0.5", ls=":", lw=0.8)
    axs[0].set_ylim(-170, -30)
    axs[0].set_xlabel("offset from the carrier (Hz)")
    axs[0].set_ylabel("L(Δf) at the carrier (dBc/Hz)")
    axs[0].set_title(f"PLL phase noise at {p.f_carrier/1e6:.2f} MHz: BW {p.bw/1e3:.0f} kHz, "
                     f"{np.degrees(tot):.2f}° rms, EVM ≈ {100*tot:.1f} %")
    axs[0].legend(fontsize=8, handlelength=3.5)
    for k in ["reference", "pfd_cp", "vco", "sigma_delta", "r_thermal", "total"]:
        axs[1].loglog(bws / 1e3, sweep[k], STY[k], color=COLS[k], lw=2.2 if k == "total" else 1.3, label=k)
    axs[1].axvline(p.bw / 1e3, color="0.5", ls=":", lw=0.8)
    axs[1].set_xlabel("loop bandwidth (kHz)")
    axs[1].set_ylabel(f"rms phase error, {hz(p.f_lo)} - {hz(f_hi)} (degrees)")
    axs[1].set_title("Bandwidth sweep: each source's rms phase error")
    axs[1].legend(fontsize=8, handlelength=3.5)
    for ax in axs:
        ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, f"model_phase_noise{p.tag}.png"), dpi=150)


if __name__ == "__main__":
    main()
