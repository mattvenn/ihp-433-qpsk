#!/usr/bin/env python3
"""
Transmitted spectrum of the QPSK transmitter: phase-switched carrier through a limiting output stage and the
Tiny Tapeout analog pad path, at 433.92 MHz.

The output stage is a limiter (a digital buffer to the pad), so the transmitted signal is constant-envelope:
s(t) = exp(j phi(t)) around the carrier. Schemes, all at the same symbol rate:
  qpsk           phase jumps of 0, +-90 or 180 degrees at each symbol edge (taps switched by a 4:1 mux)
  oqpsk          Q delayed by half a symbol: a +-90 degree jump at most, every half symbol
  qpsk_pi<N>     phase interpolator: the weights of two neighbouring taps step 0 -> 1 in N sub-steps over the
                 transition time; a 180 degree move goes through the 90 degree tap in between
  oqpsk_pi<N>    the same on offset QPSK (only neighbouring taps, never through a middle one)
The limited sum of two taps weighted (1-w, w) has phase atan2(w, 1-w): a staircase in w is not quite linear in phase.

Pad path (Thevenin source -> tile wiring C -> TT analog switch R -> bus C + pad cell C + bond-pad C -> bond wire L ->
package + board C -> 50 Ohm load). The switch R and the pad cell C are simulated (sim/pad/); the rest are
assumptions, see model/README.md.

    tools/osic-mac python3 model/tx_spectrum.py
    tools/osic-mac python3 model/tx_spectrum.py --r-mux 50 --t-tr 0.5
"""
import argparse
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import signal

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(REPO, "docs", "img")
BLUE, ORANGE, BLACK = "#1f77b4", "#ff7f0e", "black"


def args_():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--fc", type=float, default=433.92e6)
    a.add_argument("--rs", type=float, default=25e3, help="symbol rate, symbols/s")
    a.add_argument("--sps", type=int, default=128, help="samples per symbol")
    a.add_argument("--nsym", type=int, default=8000)
    a.add_argument("--t-tr", type=float, default=0.4, help="phase-interpolator transition time, fraction of a symbol")
    a.add_argument("--band", type=float, nargs=2, default=[433.05e6, 434.79e6], help="allowed band edges, Hz")
    # pad path
    a.add_argument("--r-src", type=float, default=50, help="output stage source resistance, Ohm")
    a.add_argument("--c-tile", type=float, default=0.85e-12,
                   help="tile wiring 0.25 pF (assumed) + the switch's own C when on, 0.60 pF (simulated), F")
    a.add_argument("--r-mux", type=float, default=12.6, help="TT tt_asw_3v3 on-resistance at 0.6 V, Ohm (simulated)")
    a.add_argument("--c-bus", type=float, default=1e-12, help="analog bus wiring + other projects' off switches (0.16 pF each, simulated), F (assumed)")
    a.add_argument("--c-pad", type=float, default=0.26e-12, help="sg13g2_IOPadAnalog, F (simulated)")
    a.add_argument("--c-bondpad", type=float, default=0.2e-12, help="bond-pad metal, F (assumed)")
    a.add_argument("--l-bond", type=float, default=1.5e-9, help="bond wire + package lead, H (assumed)")
    a.add_argument("--c-board", type=float, default=3e-12, help="package pin + board trace, F (assumed)")
    a.add_argument("--r-load", type=float, default=50)
    a.add_argument("--rc-tau", type=float, default=1e-6, help="RC time constant on each tap weight, s")
    a.add_argument("--seed", type=int, default=1)
    a.add_argument("--tag", default="", help="suffix for the figure name")
    return a.parse_args()


def interp_phase(p0, p1, n, steps):
    """Phase along one 90 degree segment p0 -> p1 (radians, |p1 - p0| = pi/2) with an n-step weight staircase,
    sampled at `steps` points. n = 0: continuous weights."""
    u = (np.arange(steps) + 0.5) / steps
    w = u if n == 0 else np.minimum(np.floor(u * n + 1e-9) + 1, n) / n
    return p0 + np.sign(p1 - p0) * np.arctan2(w, 1 - w)


def phase_track(kind, n_pi, p):
    rng = np.random.default_rng(p.seed)
    sps = p.sps
    bits = rng.integers(0, 2, size=(p.nsym, 2)) * 2 - 1        # I, Q in {-1, +1}
    oq = kind.startswith("oqpsk")
    if oq:
        # I changes at symbol edges, Q half a symbol later: phase changes every half symbol, by 90 degrees at most
        half = sps // 2
        i_t = np.repeat(bits[:, 0], sps)
        q_t = np.roll(np.repeat(bits[:, 1], sps), half)
        seg = half
        ph_levels = np.angle(i_t[::seg] + 1j * q_t[::seg])
    else:
        seg = sps
        ph_levels = np.angle(bits[:, 0] + 1j * bits[:, 1])
    ph_levels = np.unwrap(ph_levels)                              # moves of 0, +-90, (+-)180 degrees
    if n_pi is None:
        return np.repeat(ph_levels, seg)
    ntr = max(2, int(round(p.t_tr * sps)))
    if oq:
        ntr = min(ntr, seg)
    out = np.repeat(ph_levels, seg).astype(float)
    for k in range(1, len(ph_levels)):
        d = ph_levels[k] - ph_levels[k - 1]
        if abs(d) < 1e-6:
            continue
        start = k * seg
        if abs(abs(d) - np.pi / 2) < 1e-6:
            out[start:start + ntr] = interp_phase(ph_levels[k - 1], ph_levels[k], n_pi, ntr)
        else:                                                     # 180 degrees: two 90 degree segments
            mid = ph_levels[k - 1] + np.sign(d) * np.pi / 2
            h = ntr // 2
            out[start:start + h] = interp_phase(ph_levels[k - 1], mid, n_pi, h)
            out[start + h:start + ntr] = interp_phase(mid, ph_levels[k], n_pi, ntr - h)
    return out


def tap_weights(n_pi, p, tau, kind="qpsk", t_tr=None):
    """Phase interpolator as four tap weights (0, 90, 180, 270 degrees), each smoothed by a first-order RC of time
    constant tau, summed as phasors and limited. kind qpsk: I and Q change together at the symbol edge (a 180 degree
    move goes through the middle tap, in the same time); oqpsk: Q changes half a symbol after I, 90 degrees at most.
    Returns the limited output z (complex, I = Re, Q = Im), and the ideal I and Q bits."""
    t_tr = p.t_tr if t_tr is None else t_tr
    rng = np.random.default_rng(p.seed)
    sps = p.sps
    bits = rng.integers(0, 2, size=(p.nsym, 2)) * 2 - 1
    if kind == "oqpsk":
        seg_len = sps // 2
        i_t = np.repeat(bits[:, 0], sps)
        q_t = np.roll(np.repeat(bits[:, 1], sps), seg_len)
        lv_seq = np.angle(i_t[::seg_len] + 1j * q_t[::seg_len])
    else:
        seg_len = sps
        lv_seq = np.angle(bits[:, 0] + 1j * bits[:, 1])
    lv = np.unwrap(lv_seq) - np.pi / 4                                   # symbols on the taps 0, 90, 180, 270
    tap = lambda ph: int(round(ph / (np.pi / 2))) % 4
    nseg = len(lv)
    w_all = np.zeros((nseg * seg_len, 4))
    for k in range(nseg):
        w_all[k * seg_len:(k + 1) * seg_len, tap(lv[k])] = 1
    ntr = min(max(2, int(round(t_tr * sps))), seg_len)

    def seg(r0, m, p0, p1):
        u = (np.arange(m) + 0.5) / m
        w = u if n_pi == 0 else np.minimum(np.floor(u * n_pi + 1e-9) + 1, n_pi) / n_pi
        w_all[r0:r0 + m] = 0
        w_all[r0:r0 + m, tap(p0)] = 1 - w
        w_all[r0:r0 + m, tap(p1)] = w

    for k in range(1, nseg):
        d = lv[k] - lv[k - 1]
        if abs(d) < 1e-6:
            continue
        st = k * seg_len
        if abs(abs(d) - np.pi / 2) < 1e-6:
            seg(st, ntr, lv[k - 1], lv[k])
        else:
            mid = lv[k - 1] + np.sign(d) * np.pi / 2
            h = ntr // 2
            seg(st, h, lv[k - 1], mid)
            seg(st + h, ntr - h, mid, lv[k])
    if tau > 0:
        a = 1 - np.exp(-1 / (p.rs * sps * tau))
        w_all = signal.lfilter([a], [1, a - 1], w_all, axis=0, zi=w_all[:1] * (1 - a))[0]
    x = w_all @ np.exp(1j * np.arange(4) * np.pi / 2)
    z = x / np.abs(x) * np.exp(1j * np.pi / 4)                          # limited, back on the I/Q axes
    return z, bits


def decision_margin(z, bits, p, kind="qpsk", at=0.75):
    """Read I at `at` of each I symbol and Q at `at` of each Q symbol (half a symbol later for oqpsk); return the
    shortfall of the sign-corrected value against the ideal 1/sqrt(2), in percent: rms and worst."""
    sps = p.sps
    k = np.arange(2, p.nsym - 2)
    off = sps // 2 if kind == "oqpsk" else 0
    vi = z.real[k * sps + int(at * sps)] * bits[k, 0]
    vq = z.imag[k * sps + off + int(at * sps)] * bits[k, 1]          # Q symbol k starts half a symbol late
    sh = np.maximum(0, 100 * (1 - np.concatenate([vi, vq]) * np.sqrt(2)))   # above the ideal is extra margin
    return np.sqrt(np.mean(sh ** 2)), np.max(sh)


def pad_h(f, p):
    """Voltage transfer source -> load of the pad ladder."""
    w = 2j * np.pi * f
    z = p.r_load + 0 * w
    z = 1 / (1 / z + w * p.c_board)
    z = z + w * p.l_bond
    zc_pad = 1 / (w * (p.c_pad + p.c_bondpad + p.c_bus))
    z_padnode = 1 / (1 / z + 1 / zc_pad)
    z_mux = z_padnode + p.r_mux
    z_tile = 1 / (1 / z_mux + w * p.c_tile)
    v_tile = z_tile / (z_tile + p.r_src)
    v_pad = v_tile * z_padnode / z_mux
    v_load = v_pad * (1 / (1 / p.r_load + w * p.c_board)) / z
    return v_load


def psd(x, fs):
    f, s = signal.welch(x, fs=fs, nperseg=16384, return_onesided=False, window="blackmanharris")
    i = np.argsort(f)
    return f[i], s[i]


def band_power(f, s, lo, hi):
    m = (f >= lo) & (f < hi)
    return np.trapezoid(s[m], f[m])


def main():
    p = args_()
    fs = p.rs * p.sps
    schemes = [("qpsk", None, BLACK, "-", 2.0), ("oqpsk", None, ORANGE, "--", 1.6),
               ("qpsk_pi2", 2, BLUE, ":", 1.3), ("qpsk_pi4", 4, BLUE, "-.", 1.3), ("qpsk_pi8", 8, BLUE, "-", 1.3),
               ("oqpsk_pi8", 8, ORANGE, "-", 1.3), ("qpsk_pi_cont", 0, BLACK, ":", 1.3),
               ("qpsk_pi8_rc", 8, BLACK, "--", 1.6), ("oqpsk_pi8_rc", 8, ORANGE, "-.", 1.6)]
    lo_edge, hi_edge = p.band[0] - p.fc, p.band[1] - p.fc
    print(f"\nQPSK transmit spectrum: {p.rs/1e3:.0f} k symbols/s at {p.fc/1e6:.2f} MHz, limiting output, "
          f"interpolator transition {p.t_tr:.2f} symbol")
    print(f"Allowed band {p.band[0]/1e6:.2f}-{p.band[1]/1e6:.2f} MHz: edges at {lo_edge/1e3:+.0f} / {hi_edge/1e3:+.0f} kHz\n")
    offs = [50e3, 100e3, 200e3, 500e3]
    print(f"{'scheme':>14} {'99% BW kHz':>10} " + " ".join(f"{'ACP' + f'{o/1e3:.0f}k':>8}" for o in offs)
          + f" {'out of band':>12}")
    print(f"{'':>14} {'':>10} " + " ".join(f"{'dBc':>8}" for o in offs) + f" {'dBc':>12}")
    res = {}
    for name, n, col, ls, lw in schemes:
        if name.endswith("_rc"):
            z, _ = tap_weights(n, p, p.rc_tau, "oqpsk" if name.startswith("oqpsk") else "qpsk")
            ph = np.unwrap(np.angle(z))
        else:
            ph = phase_track("oqpsk" if name.startswith("oqpsk") else "qpsk", n, p)
        x = np.exp(1j * ph)
        f, s = psd(x, fs)
        tot = band_power(f, s, -fs / 2, fs / 2)
        sn = s / tot
        c = np.cumsum(sn) * (f[1] - f[0])
        bw99 = f[np.searchsorted(c, 0.995)] - f[np.searchsorted(c, 0.005)]
        acp = [10 * np.log10(band_power(f, sn, o - 12.5e3, o + 12.5e3)) for o in offs]
        oob = 10 * np.log10(band_power(f, sn, -fs / 2, lo_edge) + band_power(f, sn, hi_edge, fs / 2))
        res[name] = (f, sn, col, ls, lw, ph)
        print(f"{name:>14} {bw99/1e3:10.0f} " + " ".join(f"{a:8.1f}" for a in acp) + f" {oob:12.1f}")
    print("ACP: power in 25 kHz centred at +offset, relative to the total. Out of band: power outside the band "
          "edges within +-" f"{fs/2e6:.1f} MHz.")

    # RC on the weights: sweep tau for QPSK and offset QPSK; out-of-band power and the decision margin
    print(f"\nRC on each tap weight, 8 steps over {p.t_tr:.2f} symbol ({p.t_tr/p.rs*1e6:.0f} us). Shortfall: I and Q "
          f"read at 0.75 of their own symbol, against the ideal (Q half a symbol later for oqpsk)")
    print(f"{'scheme':>6} {'tau us':>7} {'corner kHz':>10} {'ACP500k':>8} {'out of band':>12} {'short rms %':>12} "
          f"{'short max %':>12}")
    for kind in ("qpsk", "oqpsk"):
        for tau in (0, 0.5e-6, 1e-6, 2e-6, 4e-6, 8e-6):
            z, bits = tap_weights(8, p, tau, kind)
            f, s = psd(z, fs)
            sn = s / band_power(f, s, -fs / 2, fs / 2)
            oob = 10 * np.log10(band_power(f, sn, -fs / 2, lo_edge) + band_power(f, sn, hi_edge, fs / 2))
            acp = 10 * np.log10(band_power(f, sn, 487.5e3, 512.5e3))
            er, em = decision_margin(z, bits, p, kind)
            fc_k = 1 / (2 * np.pi * tau) / 1e3 if tau > 0 else np.inf
            print(f"{kind:>6} {tau*1e6:7.2f} {fc_k:10.0f} {acp:8.1f} {oob:12.1f} {er:12.2f} {em:12.2f}")

    # pad path
    fr = np.logspace(7, np.log10(6e9), 2000)
    h = pad_h(fr, p)
    hdb = 20 * np.log10(np.abs(h))
    hc = 20 * np.log10(np.abs(pad_h(np.array([p.fc]), p)))[0]
    across = 20 * np.log10(np.abs(pad_h(np.array([p.fc + hi_edge, p.fc + lo_edge]), p)))
    print(f"\nPad path (Rsrc {p.r_src:.0f}, Ctile {p.c_tile*1e15:.0f} fF, Rmux {p.r_mux:.1f}, Cbus {p.c_bus*1e12:.1f} pF, Cpad {p.c_pad*1e15:.0f}"
          f"+{p.c_bondpad*1e15:.0f} fF, L {p.l_bond*1e9:.1f} nH, Cboard {p.c_board*1e12:.1f} pF, load {p.r_load:.0f}):")
    print(f"  at the carrier {hc:.1f} dB (0 dB = source open-circuit voltage); "
          f"across the band edges {across[0]-across[1]:+.3f} dB (upper minus lower)")
    for k in (3, 5, 7):
        hk = 20 * np.log10(np.abs(pad_h(np.array([k * p.fc]), p)))[0]
        # a square wave's k-th harmonic is 1/k of the fundamental: 20 log k below, before the pad
        print(f"  harmonic {k} ({k*p.fc/1e9:.2f} GHz): pad {hk - hc:+.1f} dB relative to the carrier, "
              f"square wave {-20*np.log10(k):.1f} dB -> {hk - hc - 20*np.log10(k):.1f} dBc at the load")

    # ---- figures ----
    fig, axs = plt.subplots(4, 1, figsize=(8, 17))
    groups = [(("qpsk", "oqpsk", "qpsk_pi_cont"), "abrupt switching vs a smooth (continuous) interpolator"),
              (("qpsk_pi4", "qpsk_pi8", "oqpsk_pi8", "qpsk_pi8_rc", "oqpsk_pi8_rc"),
               f"interpolator, N weight steps (_rc: RC τ = {p.rc_tau*1e6:g} µs on the weights)")]
    for ax, (names, ttl) in zip(axs[:2], groups):
        for name in names:
            f, sn, col, ls, lw, ph = res[name]
            k = max(1, int(round(25e3 / (f[1] - f[0]))))
            sm = np.convolve(sn, np.ones(k) / k, mode="same")            # 25 kHz moving average (one channel)
            ax.plot(f / 1e3, 10 * np.log10(sm * 1e3 + 1e-30), ls, color=col, lw=lw, label=name)
        for e in (lo_edge, hi_edge):
            ax.axvline(e / 1e3, color="0.4", ls=":", lw=1)
        ax.set_xlim(-fs / 2e3, fs / 2e3)
        ax.set_ylim(-110, -10)
        ax.set_xlabel("offset from the carrier (kHz)")
        ax.set_ylabel("power in 1 kHz rel. total (dB)")
        ax.set_title(f"{p.rs/1e3:.0f} k symbols/s, limiting output: {ttl}\n(dotted grey: band edges; 25 kHz moving average)",
                     fontsize=10)
        ax.legend(fontsize=8, handlelength=3.5)
    t = np.arange(8 * p.sps) / p.sps
    for name in ("qpsk", "oqpsk", "qpsk_pi4", "oqpsk_pi8", "qpsk_pi8_rc"):
        f, sn, col, ls, lw, ph = res[name]
        axs[2].plot(t, np.degrees(ph[:len(t)] - ph[0]), ls, color=col, lw=lw, label=name)
    axs[2].set_xlabel("time (symbols)")
    axs[2].set_ylabel("carrier phase (degrees)")
    axs[2].set_title("Phase against time, first 8 symbols")
    axs[2].set_yticks(np.arange(-360, 541, 90))
    axs[2].legend(fontsize=8, handlelength=3.5)
    axs[3].semilogx(fr, hdb, "-", color=BLACK, lw=1.6, label="source -> 50 Ω load")
    for k, ls in ((1, "-"), (3, "--"), (5, "-."), (7, ":")):
        axs[3].axvline(k * p.fc, color=BLUE, ls=ls, lw=1, label=f"{k} × carrier")
    axs[3].set_xlabel("frequency (Hz)")
    axs[3].set_ylabel("|V_load / V_source| (dB)")
    axs[3].set_title(f"Pad path (R_mux {p.r_mux:.1f} Ω, C_bus {p.c_bus*1e12:.1f} pF, L {p.l_bond*1e9:.1f} nH): {hc:.1f} dB at the carrier")
    axs[3].legend(fontsize=8, handlelength=3.5)
    for ax in axs:
        ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, f"tx_spectrum{p.tag}.png"), dpi=150)


if __name__ == "__main__":
    main()
