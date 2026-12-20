#!/usr/bin/env python3
"""Reference-spur estimate against the loop-filter capacitance, at a fixed loop bandwidth.

For each C_total the loop filter is redesigned (pll_model.loop_filter: same bandwidth and phase margin, so I_cp scales
with C). Each error source puts a charge packet onto Vctrl every reference cycle; a train of narrow packets of average
current I_avg has a fundamental of 2 I_avg at f_ref, which the filter turns into a ripple V1 = 2 I_avg |Z(j 2 pi f_ref)|.
That ripple frequency-modulates the VCO: sideband = K_vco V1 / (2 f_ref) (narrowband FM), and the /4 to the carrier
takes 12 dB off.

Error sources (each alone; all are first-order estimates):
  leakage    MOS-capacitor gate current, nA per pF from sim/bias/moscap_leak.py (scales with C, so with I_cp)
  mismatch   up / down current mismatch eps during the PFD reset pulse t_rst: I_avg = eps I_cp t_rst / T_ref
  injection  a fixed charge per cycle that does not scale with I_cp (minimum-size switches, coupling), Q_fix

    tools/osic-mac python3 model/cp_spurs.py
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pll_model as pm

F_REF, F_VCO, KVCO, BW, PM = 25e6, 4 * 433.92e6, 41.3e6, 1e6, 60
N = F_VCO / F_REF
LEAK = {"tt 27 C, Vctrl 0.6 V": 0.99e-9 / 0.91e-12, "tt 27 C, Vctrl 0.93 V": 9.3e-9 / 0.91e-12,
        "ff 40 C, Vctrl 0.93 V": 39.3e-9 / 0.91e-12}         # A per F, from sim/bias/results/moscap_leak.txt
EPS, T_RST, Q_FIX = 0.02, 200e-12, 1e-15                       # assumptions: 2 % mismatch, 200 ps reset, 1 fC


def spur_dbc(i_avg, lf):
    _, z = pm.transfer(np.array([F_REF]), lf, KVCO, N)
    v1 = 2 * i_avg * abs(z[0])
    beta = KVCO * v1 / F_REF
    return 20 * np.log10(beta / 2 + 1e-30) - 20 * np.log10(4), v1


print(f"Reference spur at the 433.92 MHz carrier (+/-25 MHz), BW {BW/1e6:g} MHz, PM {PM} deg, K_vco {KVCO/1e6:.1f} MHz/V")
print(f"assumptions: mismatch {EPS*100:g} %, reset pulse {T_RST*1e12:g} ps, fixed charge {Q_FIX*1e15:g} fC per cycle\n")
hdr = f"{'C total':>8} {'I_cp':>8} {'C2':>7} {'R':>8} {'area':>9} |"
for k in LEAK:
    hdr += f" {'leak ' + k[:5] + k[-6:]:>18}"
hdr += f" {'mismatch':>10} {'fixed 1 fC':>11}"
print(hdr)
for ct in (10e-12, 20e-12, 50e-12):
    lf = pm.loop_filter(BW, PM, KVCO, N, None, ct)
    row = f"{ct*1e12:6.0f} pF {lf['icp']*1e6:6.0f} uA {lf['c2']*1e12:5.2f}p {lf['r']/1e3:6.1f} k {ct/9.1e-15*1e-0:7.0f}u2 |"
    for k, a_per_f in LEAK.items():
        s, _ = spur_dbc(a_per_f * ct, lf)
        row += f" {s:15.1f} dBc"
    s_mm, _ = spur_dbc(EPS * lf["icp"] * T_RST * F_REF, lf)
    s_fx, _ = spur_dbc(Q_FIX * F_REF, lf)
    row += f" {s_mm:7.1f} dBc {s_fx:8.1f} dBc"
    print(row)
print("\nLeakage also sets a static phase offset: the charge pump must replace I_leak T_ref each cycle, an on-time of")
for ct in (10e-12, 50e-12):
    lf = pm.loop_filter(BW, PM, KVCO, N, None, ct)
    for k, a_per_f in LEAK.items():
        print(f"  C {ct*1e12:.0f} pF, {k}: {a_per_f*ct/lf['icp']*(1/F_REF)*1e12:6.1f} ps per 40 ns cycle")
