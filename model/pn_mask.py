#!/usr/bin/env python3
"""PLL phase noise and reference spurs against the ETSI EN 300 220-1 masks (model/etsi_mask.py's limit()), for two
transmit powers: about -3 dBm (driver on the 1.2 V core) and about +5 dBm (3.3 V VAPWR driver, hv devices; scaled
from the GF180 FSK radio's +6.3 dBm and the sky130 OOK radio's +3.2..+4 dBm). Phase noise from pll_model.py (default
loop: 10 pF, 1 MHz, 60 deg, whole-cycle and tenth-cycle divider steps); spurs from cp_spurs.py's results.
Power in the limit's bandwidth: P + L(df) + 10 log10(RBW), integrated over the RBW.

    tools/osic-mac python3 model/pn_mask.py > model/results/pn_mask.txt
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pll_model as pm                                     # noqa: E402

POWERS = {"1.2 V core, about -3 dBm": -3.0, "3.3 V VAPWR, about +5 dBm": 5.0}
SPURS = {"leakage, ff 40 C, Vctrl 0.93 V": -56.1, "leakage, tt 27 C, Vctrl 0.93 V": -68.6, "mismatch 2 %": -83.8}


def carrier_l(sd_step):
    sys.argv = [sys.argv[0], "--c-total", "10e-12", "--sd-step", str(sd_step)]
    p = pm.args_()
    p.f_vco = p.post_div * p.f_carrier
    n = p.f_vco / p.f_ref
    lf = pm.loop_filter(p.bw, p.pm, p.kvco, n, p.icp, p.c_total)
    f = np.logspace(2, np.log10(p.f_ref / 2), 6000)
    out, _ = pm.noise(f, p, lf, n)
    tot = sum(out.values()) / p.post_div ** 2 / 2          # L(df), linear, per Hz, at the carrier
    return f, tot


def main():
    import etsi_mask as em                                 # after pll_model: it trims sys.argv
    print("PLL phase noise and reference spurs against ETSI EN 300 220-1 (433.05-434.79 MHz, carrier 433.92 MHz)")
    print("loop: C 10 pF, I_cp 178 uA, BW 1 MHz, PM 60 deg; margin = limit - power in the limit's RBW (negative fails)\n")
    for ocw in (200e3, 100e3):
        offs = np.unique(np.concatenate([np.linspace(0.5 * ocw + 1e3, 2.5 * ocw, 60), np.logspace(np.log10(2.5 * ocw),
                                         np.log10(12.4e6), 200)]))
        print(f"Operating channel width {ocw/1e3:.0f} kHz (phase noise only, both sides of the carrier):")
        print(f"{'divider step':>14} {'TX':>26} {'worst margin':>13} {'at offset':>10} {'RBW':>6} "
              f"{'margin at 1 MHz':>16} {'at 10 MHz':>10}")
        for step in (1.0, 0.1):
            f, l = carrier_l(step)
            for name, pdbm in POWERS.items():
                rows = []
                for df in offs:
                    for sgn in (1, -1):
                        lim, rbw = em.limit(sgn * df, ocw)
                        if lim is None:
                            continue
                        ff = np.linspace(df - rbw / 2, df + rbw / 2, 41)
                        pw = pdbm + 10 * np.log10(np.trapezoid(np.interp(ff, f, l), ff))
                        rows.append((lim - pw, df, rbw))
                w = min(rows)
                at = lambda x: min(r[0] for r in rows if abs(r[1] - x) / x < 0.03)
                print(f"{'whole cycle' if step == 1 else 'tenth cycle':>14} {name:>26} {w[0]:10.1f} dB "
                      f"{w[1]/1e3:8.0f} k {w[2]/1e3:4.0f} k {at(1e6):13.1f} dB {at(10e6):7.1f} dB")
        print()
    print("Reference spurs at +/-25 MHz (spurious domain, -36 dBm in 100 kHz):")
    print(f"{'source':>32} {'dBc':>7} " + " ".join(f"{n:>28}" for n in POWERS))
    for s, dbc in SPURS.items():
        print(f"{s:>32} {dbc:7.1f} " + " ".join(f"{dbc + p:9.1f} dBm, margin {-36 - dbc - p:5.1f} dB" for p in POWERS.values()))
    print("\nNot included: fractional spurs (not modelled yet), the modulation's own spectrum (etsi_mask.py), harmonics "
          "(board filter), the power limit itself (ERC/REC 70-03: 10 mW e.r.p.).")


if __name__ == "__main__":
    main()
