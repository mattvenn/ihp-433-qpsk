#!/usr/bin/env python3
"""ngspice "timestep too small" from a digital event that lands on the solver's time grid: smallest reproduction of the
cause (Claude, 2026-12-29; layout/pll_pex_notes.md "The timestep stall"). No PLL block and no extraction: an adc_bridge
(100 ps), a digital buffer (800 ps, in place of the sigma-delta) and a dac_bridge, beside a 5-inverter ring that keeps
Newton busy. Prints the smallest time step ngspice accepted. 900 ps is exactly 450 steps of 2 ps, so the event differs
from a grid point by rounding only; when it falls just after one, ngspice steps by that rounding error (about 5e-22 s).
The small circuit usually survives that step; the full PLL does not. No event on the grid -> smallest step about 1e-13 s.

    tools/osic-mac python3 sim/pll/diag/grid_event.py        (under a minute)
"""
import os, re, subprocess
import numpy as np
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
b = os.path.join(REPO, "build", "grid_event"); os.makedirs(b, exist_ok=True)
open(os.path.join(b, ".spiceinit"), "w").write(re.sub(r"num_threads=\d+", "num_threads=1", open(os.path.join(REPO, ".spiceinit")).read()))


def predict(tev, h, d):
    """Event time minus the nearest grid point, the grid built by adding h step by step as the solver does (s)."""
    t = tev
    for _ in range(round(d / h)): t += h
    return (tev + 100e-12) + (d - 100e-12) - t


def deck(t0, h, d2, opt, card):
    inv = "\n".join(f"x{k} n{k % 5 + 1} n{k} vdd 0 sg13g2_inv_1\nC{k} n{k} 0 10f" for k in range(1, 6))
    tr = f"tran {h:g} {t0 + 2e-9:.6g} 0 {h:g}"
    return f"""* digital event on the time grid
.lib cornerMOSlv.lib mos_tt
.include /foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice
{opt}
Vdd vdd 0 1.2
V1 a 0 PWL(0 0 {t0:.6g} 0 {t0 + 20e-12:.8g} 1.2 1 1.2)
{inv}
Aadc [a] [d] adcb
Abuf d e dly
Adac [e] [p] dacb
xp po p vdd 0 sg13g2_inv_1
Cd n3 p 1f
.model adcb adc_bridge(in_low=0.59 in_high=0.61 rise_delay=100p fall_delay=100p)
.model dly d_buffer(rise_delay={d2:g} fall_delay={d2:g})
.model dacb dac_bridge(out_low=0 out_high=1.2 out_undef=0.6 t_rise=100p t_fall=100p)
.ic v(n1)=0 v(n2)=1.2 v(n3)=0 v(n4)=1.2 v(n5)=0
{"." + tr if card else ""}
.control
save v(p)
{"run" if card else tr}
write out.raw
.endc
.end
"""


print(f"{'case':44s} {'smallest step, s':>17s}   event - grid predicted, s")
for name, t0, h, d2, opt, card in (
        ("2 ps, 0.8 ns, edge at 10 ns", 10e-9, 2e-12, 0.8e-9, "", 0), ("2 ps, 0.8 ns, edge at 21 ns", 21e-9, 2e-12, 0.8e-9, "", 0),
        ("2 ps, 0.8 ns, edge at 28 ns", 28e-9, 2e-12, 0.8e-9, "", 0), ("2 ps, 0.8 ns, edge at 40 ns", 40e-9, 2e-12, 0.8e-9, "", 0),
        ("2 ps, 0.8 ns, edge at 400 ns", 400e-9, 2e-12, 0.8e-9, "", 0), ("2 ps, 0.8 ns, edge at 511 ns", 511e-9, 2e-12, 0.8e-9, "", 0),
        ("0.5 ps, 0.8 ns, edge at 21 ns", 21e-9, 0.5e-12, 0.8e-9, "", 0),
        ("0.801 ns (the fix), edge at 21 ns", 21e-9, 2e-12, 0.801e-9, "", 0),
        ("0.801 ns (the fix), edge at 511 ns", 511e-9, 2e-12, 0.801e-9, "", 0),
        ("minbreak=1e-16, tran in .control, 21 ns", 21e-9, 2e-12, 0.8e-9, ".options minbreak=1e-16", 0),
        ("minbreak=1e-16, .tran card + run, 21 ns", 21e-9, 2e-12, 0.8e-9, ".options minbreak=1e-16", 1)):
    open(os.path.join(b, "d.spice"), "w").write(deck(t0, h, d2, opt, card))
    raw = os.path.join(b, "out.raw")
    if os.path.exists(raw): os.remove(raw)
    log = subprocess.run(["ngspice", "-b", "d.spice"], cwd=b, capture_output=True, text=True); log = log.stdout + log.stderr
    x = open(raw, "rb").read(); i = x.index(b"Binary:\n"); nv = int(re.search(rb"No. Variables: (\d+)", x).group(1))
    a = np.frombuffer(x[i + 8:], "<f8"); t = a[:len(a) // nv * nv].reshape(-1, nv)[:, 0]
    dt = np.diff(t[t > t0]); on = abs(round((100e-12 + d2) / h) * h - 100e-12 - d2) < 1e-15
    print(f"{name:44s} {dt.min():17.2e}   " + (f"{predict(t0 + 10e-12, h, 100e-12 + d2):+.1e}" if on else "off the grid")
          + ("   STALLED" if "too small" in log else ""), flush=True)
