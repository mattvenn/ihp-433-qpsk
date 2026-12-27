#!/usr/bin/env python3
"""Monte Carlo (mismatch) of bias reference B's temperature null (Claude, 2026-12-27; Matt asked for it).

Circuit: bias B + coarse DAC exactly as sim/dac/bias_dac_ring.py (13 PTAT + 12 CTAT fingers per copy set), code CODE,
with the ring replaced by a voltage source holding vg at its running value (the ring's own tempco is the same on every
chip, so it drops out of the chip-to-chip spread). One chip per ngspice process with its own seed; every finger its own
instance (MC_EXPAND=1). MOS and resistor mismatch libraries on (mos_<c>_mismatch, res_typ_mismatch); --nomm turns them
off and every chip must come out identical.

Per chip: the current into vg at 20, 30 and 40 C (one process, so one draw at all three temperatures). Reported:
- I(30 C): absolute spread (the coarse calibration removes it);
- dI = I(40) - I(20): the drift; against the nominal chip's dI it gives the extra drift the mismatch adds,
  converted to ring frequency with KRING = 6.6 MHz/uA (the ring's current gain at the operating point).

    MAXPAR=2 tools/osic-mac python3 sim/bias/ref_b_mc.py [--corner tt] [--n 200] [--nomm] \
        > sim/bias/results/ref_b_mc_tt.txt
"""
import argparse
import json
import os
import re
import statistics as st
import sys

os.environ["MC_EXPAND"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "sim", "dac"))
from biaslib import build_dir, run   # noqa: E402
import bias_dac_ring   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--corner", default="tt")
ap.add_argument("--vdd", type=float, default=1.2)
ap.add_argument("--code", type=int, default=None)
ap.add_argument("--vg", type=float, default=None)
ap.add_argument("--n", type=int, default=200)
ap.add_argument("--seed0", type=int, default=1)
ap.add_argument("--nomm", action="store_true")
ap.add_argument("--analyse-only", action="store_true")
A = ap.parse_args()

# operating points from the fixed open-loop sweep (STATUS 0s): code, vg
OPS = {"tt": (24, 0.2805), "ss": (29, 0.1646), "ff": (22, 0.3875)}
c = A.corner
code = A.code if A.code is not None else OPS[c][0]
vg = A.vg if A.vg is not None else OPS[c][1]
AC = 12
TEMPS = (20, 30, 40)
KRING = 6.6   # MHz per uA: codes 23 -> 25 at tt, 1724.1 -> 1748.3 MHz for 3.66 uA (open-loop sweep)
mos = c if A.nomm else f"{c}_mismatch"
res = "res_typ" if A.nomm else "res_typ_mismatch"
TAG = f"{c}_{A.vdd:.2f}" + ("_nomm" if A.nomm else "")
b = build_dir("ref_b_mc_" + TAG)
body = bias_dac_ring.circuit(AC, code)


def deck(k):
    ctl = "".join(f'set temp={t}\nop\necho "MC {t} $&i(Vvg) $&v(vb) $&v(vbb)"\n' for t in TEMPS)
    return f"""* bias B + DAC mc chip {k}
.options seed={A.seed0 + k}
.lib cornerMOSlv.lib mos_{mos}
.lib cornerRES.lib {res}
Vdd vdd 0 {A.vdd}
Vvg vg 0 {vg}
{body}.control
{ctl}.endc
.end
"""


decks = [(f"c{k}", deck(k)) for k in range(A.n)]
if not A.analyse_only:
    logs = run(b, decks)
else:
    logs = {n: open(os.path.join(b, n + ".log")).read() for n, _ in decks}

rows = []
bad = 0
for k in range(A.n):
    log = logs[f"c{k}"]
    if re.search(r"singular|Transient op started|timestep too small", log, re.I):
        bad += 1
    m = dict((int(t), (float(i), float(vb), float(vbb)))
             for t, i, vb, vbb in re.findall(r"^MC\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)", log, re.M))
    if set(m) != set(TEMPS):
        print(f"chip {k}: missing MC lines", file=sys.stderr)
        bad += 1
        continue
    i = {t: -m[t][0] * 1e6 for t in TEMPS}   # i(Vvg) < 0: the DAC sinks current out of vg; report it positive
    rows.append(dict(k=k, i20=i[20], i30=i[30], i40=i[40], vb30=m[30][1], vbb30=m[30][2]))

dups = len(rows) - len({(round(r["i20"], 6), round(r["i30"], 6)) for r in rows})
i30 = [r["i30"] for r in rows]
di = [r["i40"] - r["i20"] for r in rows]
print(f"Bias B + coarse DAC Monte Carlo, {len(rows)} chips, {c}{' (mismatch OFF)' if A.nomm else ''}, "
      f"VDD {A.vdd} V, code {code}, vg held at {vg} V; 20 / 30 / 40 C")
print(f"bad logs {bad}, duplicate chips {dups}")
mu30, sd30 = st.mean(i30), (st.stdev(i30) if len(i30) > 1 else 0.0)
mud, sdd = st.mean(di), (st.stdev(di) if len(di) > 1 else 0.0)
print(f"I(30 C) into vg:   mean {mu30:.3f} uA, sigma {sd30:.3f} uA ({100 * sd30 / abs(mu30):.2f} %), "
      f"range {min(i30):.3f} .. {max(i30):.3f}")
print(f"dI = I(40) - I(20): mean {mud:+.4f} uA, sigma {sdd:.4f} uA, range {min(di):+.4f} .. {max(di):+.4f}")
print("  (the nominal chip's dI is what the ring's own tempco cancels at the null; the sigma is what mismatch adds)")
print(f"  as ring frequency (x {KRING} MHz/uA): mean {mud * KRING:+.3f} MHz, sigma {sdd * KRING:.3f} MHz, "
      f"4 sigma {4 * sdd * KRING:.3f} MHz over 20 C")
print(f"  per C: mean {mud / 20 / abs(mu30) * 1e6:+.0f} ppm/C, sigma {sdd / 20 / abs(mu30) * 1e6:.0f} ppm/C")
print("\n  chip   I20 uA   I30 uA   I40 uA   dI uA   vb30 V  vbb30 V")
for r in rows[:20]:
    print(f"  {r['k']:4d} {r['i20']:8.3f} {r['i30']:8.3f} {r['i40']:8.3f} {r['i40'] - r['i20']:+7.4f} "
          f"{r['vb30']:8.4f} {r['vbb30']:8.4f}")
if len(rows) > 20:
    print(f"  ... {len(rows) - 20} more in the json")
json.dump(dict(corner=c, vdd=A.vdd, code=code, vg=vg, nomm=A.nomm, rows=rows),
          open(os.path.join(REPO, "sim", "bias", "results", f"ref_b_mc_{TAG}.json"), "w"), indent=1)
