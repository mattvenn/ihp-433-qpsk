#!/usr/bin/env python3
"""Charge-pump output current noise and what it adds to the PLL's in-band phase noise (Claude, 2026-12-22).

Both switches on (as during the PFD's reset overlap: upb low, dn high), the real replica amplifier and dummy buffer
(cplib.cpnet), Vctrl held by a source through a noiseless 1 ohm (noisy=0: its own 4kT/R would read 129 pA/rtHz): the noise voltage across the 1 ohm is the noise current into the
loop filter. The pump only connects its sources to Vctrl for the overlap time t_on of each reference period T, so the
average noise into the filter is S_i x t_on / T (the sources are always on; the steering pair just routes them).
In-band phase noise at the VCO (1.74 GHz): L = 10 log(S_i d / (Icp / 2 pi)^2 / 2) + 20 log N, with d = t_on / T;
12 dB lower at the carrier (/4). model/pll_model.py --cp-noise reads the saved spectrum (input-referred).

Limits: the 178 uA references are ideal (noiseless); a real bias network adds its own noise through the same duty
cycle. t_on from the latch PFD's UP / DN pulse (sim/cp/results/cp_pfd_nov.txt): 292 / 358 / 435 ps (ff / tt / ss).

    tools/osic-mac python3 sim/cp/cp_noise.py > sim/cp/results/cp_noise.txt
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cplib import build_dir, run, LIBS, cpnet, bufnet, P, RESULTS   # noqa: E402

V, T, N = 1.2, 40e-9, 1735.68 / 25
TON = dict(ff=292e-12, tt=358e-12, ss=435e-12)
FREQS = [10e3, 100e3, 300e3, 1e6]
b = build_dir("cp_noise")


def deck(c, vc, name):
    return f"""* charge pump output current noise, both switches on
{LIBS.format(c=c)}.temp 27
Vdd vdd 0 {V}
Vap vapwr 0 3.3
Vc vcs 0 dc {vc} ac 1
Rm vctrl vcs 1 noisy=0
Vupb upb 0 0
Vup up 0 {V}
Vdn dn 0 {V}
Vdnb dnb 0 0
{bufnet()}{cpnet(replica="real")}.nodeset v(pb)={V - 0.5}
.control
op
let idc = i(Vc)
print idc
noise v(vctrl,vcs) Vc dec 20 1k 100Meg
setplot noise1
wrdata {name}.txt onoise_spectrum
.endc
.end
"""


keys, decks = [], []
for c in ("tt", "ss", "ff"):
    for vc in (0.36, 0.6, 0.84):
        n = f"{c}_{vc:.2f}"
        keys.append((c, vc, n))
        decks.append((n, deck(c, vc, n)))
logs = run(b, decks)

icp = P["icp"]
print("Charge-pump output current noise, both switches on (real replica + dummy buffer, ideal 178 uA references),")
print(f"27 C, VDD 1.2 V. In-band L at the VCO = S_i x d / (Icp/2pi)^2 / 2 x N^2, Icp {icp*1e6:.0f} uA, N {N:.1f}")
print("(carrier: 12 dB lower), d = t_on / T from the latch PFD. Columns: sqrt(S_i) in pA/rtHz, then L at the VCO in")
print("dBc/Hz, at each offset.\n")
hdr = " ".join(f"{f/1e3:>7.0f}k" for f in FREQS)
print(f"{'corner':>6} {'Vctrl':>5} {'d %':>5} | pA/rtHz {hdr} | L VCO   {hdr}")
out = {}
for c, vc, n in keys:
    d = np.loadtxt(os.path.join(b, n + ".txt"))
    f, vn = d[:, 0], d[:, 1]                       # V/rtHz across 1 ohm = A/rtHz
    duty = TON[c] / T
    si = np.interp(FREQS, f, vn) ** 2
    lin = [10 * math.log10(s * duty / (icp / 2 / math.pi) ** 2 / 2) + 20 * math.log10(N) for s in si]
    # s_phi: input-referred phase noise, rad^2/Hz (= S_i d / (Icp/2pi)^2), over the whole simulated band
    out[n] = dict(f=FREQS, in_pa=[math.sqrt(s) * 1e12 for s in si], L_vco=lin, duty=duty, icp=icp,
                  spectrum=dict(f=f.tolist(), s_phi=(vn ** 2 * duty / (icp / 2 / math.pi) ** 2).tolist()))
    print(f"{c:>6} {vc:5.2f} {duty*100:5.2f} |         " + " ".join(f"{math.sqrt(s)*1e12:8.1f}" for s in si)
          + " |          " + " ".join(f"{x:8.1f}" for x in lin))
import json   # noqa: E402
json.dump(out, open(os.path.join(RESULTS, "cp_noise.json"), "w"), indent=1)
