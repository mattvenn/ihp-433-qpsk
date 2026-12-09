#!/usr/bin/env python3
"""Candidate A: constant-gm (beta multiplier, K = 4) with a resistor of rsil + rppd in series; the rsil fraction is
swept to null the drift of the ring frequency (reference current x the ring's MHz/uA plus the ring's own tempco) at
tt over 20-40 C, then ss / ff are checked at 20 and 40 C with that fraction kept.

Two forms:
  A   NMOS input, as first specified (MN1 diode, MN2 = 4 x MN1 with the source resistor, PMOS mirror). The NMOS
      body is the substrate, so MN2 sees body effect. Null search only (DC); it has no null (see results).
  Ap  PMOS input (MP2 = 4 x MP1 in its own n-well, bulk tied to its source; NMOS mirror). Null search, then the full
      trimmed characterisation (biaslib.characterise).

    tools/osic-mac python3 sim/bias/cgm_rmix.py > sim/bias/results/cgm_rmix.txt
Needs sim/bias/results/ring_map.json (sim/bias/ring_map.py).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biaslib import (FILT_DEFAULT, REPO, RESULTS, Timer, area, build_dir, characterise, dc_deck, grab, out_stage,
                     r_lengths, ref_A, ref_Ap, report, ring_model, run)

TARGET = 220e-6          # DAC current at tt, 30 C
TEMPS = [20, 30, 40]
FRACS = [0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
model, kI = ring_model()
tm = Timer()


def search(tag, ref_fn, extra, r0):
    """For each rsil fraction: find the total R giving TARGET at 30 C (two passes, log-log secant), then the
    current at 20 / 30 / 40 C and the predicted ring drift f(40) - f(20) from the tt ring map."""
    b = build_dir(f"{tag}_search")
    rguess = {fr: [r0 * 0.8, r0 * 1.25] for fr in FRACS}
    res = {}
    for pas in range(3):
        decks = []
        for fr in FRACS:
            for k, r in enumerate(rguess[fr]):
                ls, lp = r_lengths(r, fr)
                body = ref_fn(dict(extra, lsil=ls, lppd=lp)) + out_stage()
                decks.append((f"{tag}_{fr}_{k}", dc_deck(body, "tt", TEMPS)))
        logs = run(b, decks)
        for fr in FRACS:
            pts = []
            for k, r in enumerate(rguess[fr]):
                d = grab(logs[f"{tag}_{fr}_{k}"], "DC")
                pts.append((r, [-x[2] for x in d]))
            res[fr] = pts
            (r1, i1), (r2, i2) = pts
            # log-log secant on I(30 C) -> R for TARGET
            sl = np.log(i2[1] / i1[1]) / np.log(r2 / r1)
            rn = r1 * np.exp(np.log(TARGET / i1[1]) / sl)
            rguess[fr] = [rn, rn * 1.03]
    rows = []
    for fr in FRACS:
        r, i = res[fr][0]
        f = [model(ii, t) for ii, t in zip(i, TEMPS)]
        tci = (i[2] - i[0]) / i[1] / 20 * 1e6
        rows.append(dict(frac=fr, r=r, i=i, f=f, tci=tci, df=f[2] - f[0], ls=r_lengths(r, fr)[0], lp=r_lengths(r, fr)[1]))
    print(f"\n{tag}: rsil fraction sweep, tt, R set for {TARGET*1e6:.0f} uA at 30 C; ring drift predicted from the tt map")
    print(f"{'rsil frac':>9} {'R kOhm':>7} {'rsil um':>8} {'rppd um':>8} {'I20 uA':>8} {'I30':>8} {'I40':>8} "
          f"{'I tc ppm/C':>10} {'f40-f20 MHz':>11}")
    for w in rows:
        print(f"{w['frac']:9.2f} {w['r']/1e3:7.2f} {w['ls']:8.1f} {w['lp']:8.1f} " + " ".join(f"{x*1e6:8.2f}" for x in w["i"])
              + f" {w['tci']:10.0f} {w['df']/1e6:11.2f}")
    return rows


import numpy as np   # noqa: E402

# ---- A: NMOS input, as specified
rows_A = search("A", ref_A, {}, 8.6e3)
dfA = [w["df"] for w in rows_A]
print("A (NMOS input): " + ("no sign change of the drift over the fraction range: no null; best is "
                           f"rsil fraction {rows_A[int(np.argmin(np.abs(dfA)))]['frac']:.1f}"
                           if min(dfA) > 0 or max(dfA) < 0 else "null inside the range"))

# ---- Ap: PMOS input
rows_P = search("Ap", ref_Ap, {}, 10e3)
dfP = np.array([w["df"] for w in rows_P])
k = np.where(np.sign(dfP[:-1]) != np.sign(dfP[1:]))[0]
if len(k):
    k = k[0]
    fr0 = FRACS[k] + (0 - dfP[k]) * (FRACS[k + 1] - FRACS[k]) / (dfP[k + 1] - dfP[k])
    r0 = np.interp(fr0, FRACS, [w["r"] for w in rows_P])
else:
    raise SystemExit("Ap: no null in the fraction range")
# refine: R for TARGET at the null fraction, then one secant step on the fraction
b = build_dir("Ap_refine")


def evalp(fr, r):
    ls, lp = r_lengths(r, fr)
    d = grab(run(b, [("p", dc_deck(ref_Ap(dict(lsil=ls, lppd=lp)) + out_stage(), "tt", TEMPS))])["p"], "DC")
    i = [-x[2] for x in d]
    return i, model(i[2], 40) - model(i[0], 20)


for it in range(3):
    i, df = evalp(fr0, r0)
    r0 *= (i[1] / TARGET) ** (1 / 1.4)            # I ~ R^-1.4 near here
    i2, df2 = evalp(fr0 + 0.02, r0)
    fr0 = fr0 - df * 0.02 / (df2 - df)
i, df = evalp(fr0, r0)
ls, lp = r_lengths(r0, fr0)
print(f"\nAp null (tt): rsil fraction {fr0:.3f}, R {r0/1e3:.2f} kOhm: rsil 0.5 x {ls:.1f} um, rppd 0.5 x {lp:.1f} um; "
      f"I 20/30/40 C = " + " / ".join(f"{x*1e6:.2f}" for x in i) + f" uA; predicted f40-f20 {df/1e6:+.2f} MHz")
P = dict(lsil=ls, lppd=lp)
json.dump(dict(rows_A=[{k: (v if not isinstance(v, np.ndarray) else v.tolist()) for k, v in w.items()} for w in rows_A],
               rows_P=[{k: (v if not isinstance(v, np.ndarray) else v.tolist()) for k, v in w.items()} for w in rows_P],
               null=dict(frac=fr0, r=r0, lsil=ls, lppd=lp)),
          open(os.path.join(RESULTS, "cgm_rmix_search.json"), "w"), default=float)
print(f"search run time {tm}")


def body(filt):
    return ref_Ap(P) + out_stage(filt, **(FILT_DEFAULT if filt else {}))


nt, nr, at_, ar = area(ref_Ap(P))
print(f"\nAp counts (reference only, output stage excluded): {nt} transistors, {nr} resistors; "
      f"transistor W*L {at_:.0f} um^2, resistor w*l {ar:.0f} um^2")
o = characterise("Ap", body)
report("Ap (PMOS-input constant-gm, rsil + rppd)", o, kI(220e-6, 30))
o["counts"] = (nt, nr, at_, ar)
o["null"] = dict(frac=fr0, r=r0, lsil=ls, lppd=lp)
import pickle  # noqa: E402
pickle.dump(o, open(os.path.join(REPO, "build", "bias", "cgm_rmix.pkl"), "wb"))
print(f"\ntotal run time {tm}")
