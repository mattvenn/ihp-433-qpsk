#!/usr/bin/env python3
"""Closed-loop lock with the transistor-level charge pump (both amplifiers real) and the real loop filter.

Everything else is behavioural:
- PFD: XSPICE D flip-flops with an AND reset, 200 ps reset delay, 30 ps edges at the charge-pump gates.
- VCO + divider: one integrator holds the divided clock's phase relative to the reference, in cycles:
  d(pe)/dt = f_vco / N - f_ref, f_vco = f0 + Kvco (Vctrl - 0.6 V). The divider output is a square wave at
  phase 25 MHz * t + pe. N is continuous (no sigma-delta), so this shows lock and settling, not fractional spurs.
Sequence: supplies ramp 0 -> 1.2 / 3.3 V in 200 ns with Vctrl's capacitors empty; the reference and divider start at
0.4 us (start-up and acquisition); N steps +0.4 (VCO +10 MHz, carrier +2.5 MHz) at 8 us, to -0.4 at 14 us and back
to the centre at 20 us (adjust), so Vctrl visits about 0.84, 0.36 and 0.6 V.

    tools/osic-mac python3 sim/cp/cp_lock.py [--tstop 26e-6] [--corner tt] [--vdd 1.2]
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cplib import build_dir, run, LIBS, cpnet, bufnet, B_FIRST, RESULTS   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--tstop", type=float, default=26e-6)
ap.add_argument("--corner", default="tt")
ap.add_argument("--vdd", type=float, default=1.2)
ap.add_argument("--temp", type=float, default=27)
ap.add_argument("--kvco", type=float, default=41.3e6)
ap.add_argument("--analyse-only", action="store_true")
ap.add_argument("--locked", action="store_true",
                help="start in lock: supplies on, Vctrl and C1 at 0.6 V (op solved with .ic), clocks at 40 ns, no steps")
ap.add_argument("--tmax", type=float, default=200e-12, help="largest time step")
ap.add_argument("--reltol", type=float, default=1e-4)
ap.add_argument("--keep", type=float, default=0.5e-6, help="full-resolution data saved for the last this many s")
ap.add_argument("--tag", default="")
ap.add_argument("--first-cut", action="store_true", help="the first-cut dummy buffer instead of the chosen one")
A = ap.parse_args()

F_REF, F_VCO = 25e6, 4 * 433.92e6
N0 = F_VCO / F_REF
C1, C2, R = 9.28e-12, 0.718e-12, 64.0e3          # model/pll_model.py loop_filter(1 MHz, 60 deg, C_total 10 pF)
T_ON = 40e-9 if A.locked else 0.4e-6
STEPS = [] if A.locked else [(8e-6, +0.4), (14e-6, -0.4), (20e-6, 0.0)]
v = A.vdd
name = f"cp_lock_{A.corner}_{v}" + ("" if A.temp == 27 else f"_{A.temp:g}C") + ("_locked" if A.locked else "") + A.tag
b = build_dir("cp_lock")

pwl_n = f"0 {N0}"
prev = 0.0
for t, d in STEPS:
    pwl_n += f" {t} {N0 + prev} {t + 1e-9} {N0 + d}"
    prev = d
# clocks enabled smoothly 15-5 ns before T_ON, in the low half of a cycle (no edge from the enable)
EN = f"min(1, max(0, (time - {T_ON - 15e-9}) / 10e-9))"
sq = "0.6 + 0.6 * tanh(sin(2 * pi * ({ph})) / 0.01)"      # about 30 ps edges at 25 MHz

deck = f"""* closed-loop lock: transistor charge pump, behavioural PFD / VCO / divider
{LIBS.format(c=A.corner)}.temp {A.temp:g}
{f"Vdd vdd 0 {v}" if A.locked else f"Vdd vdd 0 PWL(0 0 200n {v})"}
{f"Vap vapwr 0 {3.3 * v / 1.2:.4f}" if A.locked else f"Vap vapwr 0 PWL(0 0 200n {3.3 * v / 1.2:.4f})"}
* loop filter (third order, model/pll_model.py): C2 on Vctrl, R + C1 in series
C2f vctrl 0 {C2}
Rf vctrl c1n {R}
C1f c1n 0 {C1}
{bufnet(B_FIRST if A.first_cut else None)}
{cpnet(replica="real")}
* VCO + divider as a phase integrator (cycles), N as a voltage
Vn nn 0 PWL({pwl_n})
* switched on over 1 ns: a hard step at T_ON can stop the solver (timestep too small)
Bpe 0 pe I = min(1, max(0, (time - {T_ON}) / 1n)) * (({F_VCO} + {A.kvco} * (min(max(v(vctrl), 0), 1.2) - 0.6)) / v(nn) - {F_REF})
Cpe pe 0 1
Rpe pe 0 1e15
Bref refa0 0 V = {EN} * ({sq.format(ph=f'{F_REF} * time')})
Bdiv diva0 0 V = {EN} * ({sq.format(ph=f'{F_REF} * time + v(pe)')})
* 10 ps RC on each clock: the capacitor makes the solver's error control put timepoints on the edges, so the
* adc_bridge sees each crossing within a few ps (without it, edges snap to the next timepoint: +-100 ps blips)
Rref refa0 refa 1k
Cref refa 0 10f
Rdiv diva0 diva 1k
Cdiv diva 0 10f
* PFD: two D flip-flops (D = 1), reset = AND of both outputs after 200 ps
Aadc [refa diva] [refd divd] adc1
Ahi hi pull1
Alo lo pull0
Aff1 hi refd lo rst qu qub dff1
Aff2 hi divd lo rst qd qdb dff1
Aand [qu qd] rst and1
Adac [qu qub qd qdb] [up upb dn dnb] dac1
.model adc1 adc_bridge(in_low=0.55 in_high=0.65)
.model pull1 d_pullup
.model pull0 d_pulldown
.model dff1 d_dff(clk_delay=10p set_delay=10p reset_delay=10p rise_delay=10p fall_delay=10p)
.model and1 d_and(rise_delay=180p fall_delay=10p)
.model dac1 dac_bridge(out_low=0 out_high={v} t_rise=30p t_fall=30p)
{".ic v(vctrl)=0.6 v(c1n)=0.6 v(pe)=0" if A.locked else ".ic v(vctrl)=0 v(c1n)=0 v(pe)=0"}
.options method=gear reltol={A.reltol} abstol=1e-13 chgtol=1e-17
.control
save v(vctrl) v(c1n) v(dummy) v(pb) v(rep) v(pe) v(up) v(dn) v(nn) i(Vdd) i(Vap)
tran {min(20e-12, A.tmax)} {A.tstop} 0 {A.tmax}{"" if A.locked else " uic"}
wrdata {name}.dat v(vctrl) v(c1n) v(dummy) v(pb) v(rep) v(pe) v(up) v(dn) v(nn) i(Vdd) i(Vap)
echo "DONE"
.endc
.end
"""

if not A.analyse_only:
    log = run(b, [(name, deck)])[name]
    print(log[-1500:])

# ---------------------------------------------------------------- analysis: one value per reference cycle
d = np.loadtxt(os.path.join(b, name + ".dat"))
t = d[:, 0]
cols = ["vctrl", "c1n", "dummy", "pb", "rep", "pe", "up", "dn", "nn", "idd", "iap"]
w = {k: d[:, 2 * i + 1] for i, k in enumerate(cols)}
edges = np.arange(T_ON, t[-1] - 1 / F_REF, 1 / F_REF)
cyc = []
for t0 in edges:
    g = np.linspace(t0, t0 + 1 / F_REF, 8001)     # resample: the solver's steps don't land on the cycle edges
    if g[-1] > t[-1]:
        break
    wi = {k: np.interp(g, t, w[k]) for k in w}
    up_w = np.trapezoid(wi["up"] > v / 2, g)
    dn_w = np.trapezoid(wi["dn"] > v / 2, g)
    avg = {k: np.trapezoid(wi[k], g) * F_REF for k in ("vctrl", "dummy", "pb", "rep", "pe", "nn", "idd", "iap")}
    f_vco = F_VCO + A.kvco * (avg["vctrl"] - 0.6)
    cyc.append(dict(t=t0, up=up_w, dn=dn_w, f_err=f_vco - avg["nn"] * F_REF, **avg))
out = {k: [c[k] for c in cyc] for k in cyc[0]}
zm = t > t[-1] - A.keep                      # full resolution for the last 0.5 us (the zoom figure)
json.dump(dict(t=t[zm].tolist(), **{k: w[k][zm].tolist() for k in ("vctrl", "dummy", "pb", "rep", "up", "dn")},
               cyc=out, steps=STEPS, t_on=T_ON, n0=N0, kvco=A.kvco),
          open(os.path.join(RESULTS, name + ".json"), "w"))

# lock time after each event: last cycle with |f_err| > 100 kHz (VCO) or |up - dn| > 5 ps
ct = np.array(out["t"])
fe = np.array(out["f_err"])
pe_ps = (np.array(out["up"]) - np.array(out["dn"])) * 1e12
print(f"closed loop at {A.corner}, VDD {v} V, {A.temp:g} C, Kvco {A.kvco/1e6:.1f} MHz/V, C1 {C1*1e12:.2f} pF C2 {C2*1e12:.3f} pF "
      f"R {R/1e3:.0f} kOhm, Icp from the transistor pump")
events = [(T_ON, "start")] + [(s, f"N {'+' if dn_ >= 0 else ''}{dn_:.1f}") for s, dn_ in STEPS]
for i, (ts, lab) in enumerate(events):
    te = events[i + 1][0] if i + 1 < len(events) else ct[-1]
    m = (ct >= ts) & (ct < te - 1e-9)
    bad_f = np.where(m & (np.abs(fe) > 100e3))[0]
    bad_p = np.where(m & (np.abs(pe_ps) > 5))[0]
    tf = (ct[bad_f[-1]] - ts) * 1e6 if len(bad_f) else 0
    tp = (ct[bad_p[-1]] - ts) * 1e6 if len(bad_p) else 0
    tail = m & (ct > te - 1e-6)
    print(f"{lab:8s} at {ts*1e6:5.1f} us: f within 100 kHz after {tf:5.2f} us, |phase err| < 5 ps after {tp:5.2f} us; "
          f"last us: Vctrl {np.mean(np.array(out['vctrl'])[tail]):.3f} V, f_err {np.mean(fe[tail])/1e3:+7.1f} kHz, "
          f"UP-DN {np.mean(pe_ps[tail]):+5.2f} ps, dummy-Vctrl "
          f"{(np.mean(np.array(out['dummy'])[tail]) - np.mean(np.array(out['vctrl'])[tail]))*1e3:+5.2f} mV, "
          f"rep-Vctrl {(np.mean(np.array(out['rep'])[tail]) - np.mean(np.array(out['vctrl'])[tail]))*1e3:+5.2f} mV, "
          f"pb {np.mean(np.array(out['pb'])[tail]):.3f} V")
