#!/usr/bin/env python3
"""
Transmit spectrum against the ETSI EN 300 220-1 V3.1.1 (2017-02) masks, 433.05-434.79 MHz, carrier at 433.92 MHz.

Limits (from the standard):
  Table 15 / Fig. 5   out-of-band (OOB) domain of the operating channel: 0 dBm / 1 kHz at fc +- 0.5 OCW, falling
                      (straight line in dB) to -36 dBm / 1 kHz at fc +- 2.5 OCW
  Table 15 / Fig. 6   OOB domain of the operational band: 0 dBm / 1 kHz at the band edges, -36 dBm / 1 kHz from 200 kHz
                      outside, -36 dBm / 10 kHz from 400 kHz outside
  Table 19 / 20       spurious domain (beyond fc +- 2.5 OCW), TX, below 1 GHz: -36 dBm, measured in 1 kHz up to
                      n = max(4 OCW, 100 kHz) from fc, 10 kHz up to m = max(10 OCW, 500 kHz), 100 kHz beyond;
                      above 1 GHz -30 dBm (harmonics: checked from tx_spectrum.py's pad results, not here)
  Clause 5.6          99 % occupied bandwidth inside the declared operating channel (width OCW)
The power limit itself (e.r.p., duty cycle) comes from ERC/REC 70-03 and EN 300 220-2, not from this check.

    tools/osic-mac python3 model/etsi_mask.py > model/results/etsi_mask.txt
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = sys.argv[:1]
import tx_spectrum as t                                    # noqa: E402

BAND = (433.05e6, 434.79e6)
FC = 433.92e6


def limit(df, ocw):
    """Limit (dBm) and its measurement bandwidth (Hz) at offset df from the carrier; None inside the channel."""
    a = abs(df)
    lims = []
    if a <= 0.5 * ocw:
        return None, None
    if a <= 2.5 * ocw:
        lims.append((-36 * (a - 0.5 * ocw) / (2 * ocw), 1e3))
    else:
        n, m = max(4 * ocw, 100e3), max(10 * ocw, 500e3)
        lims.append((-36.0, 1e3 if a <= n else 10e3 if a <= m else 100e3))
    edge = (BAND[1] - FC) if df > 0 else (FC - BAND[0])
    out = a - edge
    if out > 0:
        if out <= 200e3:
            lims.append((-36 * out / 200e3, 1e3))
        elif out <= 400e3:
            lims.append((-36.0, 1e3))
        else:
            lims.append((-36.0, 10e3))
    # the strictest: compare as power density so different bandwidths are comparable
    return min(lims, key=lambda x: x[0] - 10 * np.log10(x[1]))


def check(name, f, sn, ocw, p_dbm):
    df = f[1] - f[0]
    worst = (1e9, 0, 0, 0)
    curve = []
    for k, fo in enumerate(f):
        lim, rbw = limit(fo, ocw)
        if lim is None:
            curve.append((fo, np.nan, np.nan))
            continue
        h = max(1, int(round(rbw / df / 2)))
        pw = np.sum(sn[max(0, k - h):k + h]) * df                      # fraction of the total in the RBW
        meas = p_dbm + 10 * np.log10(pw + 1e-30)
        curve.append((fo, meas - 10 * np.log10(rbw / 1e3), lim - 10 * np.log10(rbw / 1e3)))
        if lim - meas < worst[0]:
            worst = (lim - meas, fo, meas, rbw)
    c = np.cumsum(sn) * df
    obw = f[np.searchsorted(c, 0.995)] - f[np.searchsorted(c, 0.005)]
    return worst, obw, np.array(curve)


def main():
    p = t.args_()
    fs = p.rs * p.sps
    runs = [("qpsk", lambda: np.exp(1j * t.phase_track("qpsk", None, p)), 500e3),
            ("qpsk_pi8_rc 4us", lambda: t.tap_weights(8, p, 4e-6, "qpsk")[0], 200e3),
            ("oqpsk abrupt + RC 4us", lambda: t.tap_weights(1, p, 4e-6, "oqpsk", t_tr=0.02)[0], 200e3),
            ("oqpsk abrupt + RC 4us", lambda: t.tap_weights(1, p, 4e-6, "oqpsk", t_tr=0.02)[0], 100e3)]
    print(f"\nETSI EN 300 220-1 V3.1.1 masks, {BAND[0]/1e6:.2f}-{BAND[1]/1e6:.2f} MHz, carrier {FC/1e6:.2f} MHz, "
          f"{p.rs/1e3:.0f} k symbols/s; model span +-{fs/2e6:.1f} MHz")
    print(f"{'scheme':>24} {'OCW kHz':>8} {'99% OBW':>8} {'OBW in OC':>9} {'P dBm':>6} {'worst margin dB':>16} "
          f"{'at kHz':>8} {'RBW':>6}")
    res = []
    for name, gen, ocw in runs:
        z = gen()
        f, s = t.psd(z, fs)
        sn = s / t.band_power(f, s, -fs / 2, fs / 2)
        for pdbm in (0, 10):
            (mg, fo, meas, rbw), obw, curve = check(name, f, sn, ocw, pdbm)
            ok = "yes" if obw <= ocw else "NO"
            print(f"{name:>24} {ocw/1e3:8.0f} {obw/1e3:8.0f} {ok:>9} {pdbm:6.0f} {mg:16.1f} {fo/1e3:8.0f} "
                  f"{rbw/1e3:5.0f}k")
            if pdbm == 10:
                res.append((name, ocw, curve))
    print("Margin = limit - measured power in the limit's bandwidth; negative fails. Harmonics (above 1 GHz, -30 dBm) "
          "and 2 x fc (868 MHz, -36 dBm) are not in this span: see tx_spectrum.py and the board filter.")

    fig, ax = plt.subplots(figsize=(8, 5))
    sty = [("black", "-"), ("#1f77b4", "-"), ("#ff7f0e", "-"), ("#ff7f0e", "--")]
    for (name, ocw, curve), (col, ls) in zip(res, sty):
        ax.plot(curve[:, 0] / 1e3, curve[:, 1], ls, color=col, lw=1.2, label=f"{name}, OCW {ocw/1e3:.0f} kHz")
        ax.plot(curve[:, 0] / 1e3, curve[:, 2], ls, color=col, lw=0.8, alpha=0.6)
    for e in BAND:
        ax.axvline((e - FC) / 1e3, color="0.4", ls=":", lw=1)
    ax.set_xlim(-fs / 2e3, fs / 2e3)
    ax.set_ylim(-110, 10)
    ax.set_xlabel("offset from 433.92 MHz (kHz)")
    ax.set_ylabel("dBm per 1 kHz (measured in the limit's RBW)")
    ax.set_title("EN 300 220-1 masks (thin) vs model spectra (thick) at +10 dBm\n(dotted grey: band edges)",
                 fontsize=10)
    ax.legend(fontsize=7, handlelength=3.5)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(t.IMG, "etsi_mask.png"), dpi=150)


if __name__ == "__main__":
    main()
