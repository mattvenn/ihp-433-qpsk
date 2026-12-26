#!/usr/bin/env python3
"""Loop-filter MOS capacitor: sg13_lv_nmos, gate on Vctrl, source / drain / body to ground (Matt, 2026-12-26), fingers
W = 2 um x L = 5 um (Matt: 5 um long), 10 fingers = 100 um^2. Over Vctrl 0.3-1.0 V at ss / tt / ff, 20 and 40 C:
C per um^2 from a 1 MHz AC current (C = Im(I) / 2 pi f) and the DC gate leakage per um^2. Bench by Claude.

    MAXPAR=2 tools/osic-mac python3 sim/lf/lf_moscap.py > sim/lf/results/lf_moscap.txt
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run, grab  # noqa: E402

AREA = 100.0                      # um^2: 10 fingers of 2 x 5 um
VS = [0.30, 0.34, 0.40, 0.45, 0.50, 0.54, 0.60, 0.64, 0.70, 0.74, 0.80, 0.93, 1.00]
b = build_dir("lf_moscap")
decks = []
for c in ("ss", "tt", "ff"):
    for t in (20, 40):
        decks.append((f"{c}_{t}", f"""* loop-filter MOS cap
.lib cornerMOSlv.lib mos_{c}
.temp {t}
Vg g 0 dc 0.6 ac 1
XN 0 g 0 0 sg13_lv_nmos w=2u l=5u ng=1 m=10
.control
foreach v {' '.join(f'{v:.2f}' for v in VS)}
  alter Vg dc=$v
  op
  let ig = -i(Vg)
  echo "L $v $&ig"
  ac lin 1 1meg 1meg
  let cc = imag(i(Vg)) / (2 * 3.14159265 * 1e6)
  echo "R $v $&cc"
end
.endc
.end
"""))
logs = run(b, decks)
print(__doc__.split("\n\n")[0])
res = {}
for n, log in logs.items():
    lk = {round(r[0], 2): abs(r[1]) / AREA for r in grab(log, "L")}
    res[n] = {round(r[0], 2): (abs(r[1]) / AREA * 1e15, lk[round(r[0], 2)]) for r in grab(log, "R")}
print("\nC (fF/um^2), and as % of the same case at 1.0 V")
print("Vctrl " + "".join(f"{n:>16}" for n in res))
for v in VS:
    print(f"{v:5.2f} " + "".join(f"{res[n][v][0]:8.2f} ({100 * res[n][v][0] / res[n][1.0][0]:3.0f} %)" for n in res))
print("\ngate leakage (pA/um^2)")
print("Vctrl " + "".join(f"{n:>10}" for n in res))
for v in VS:
    print(f"{v:5.2f} " + "".join(f"{res[n][v][1] * 1e12:10.3f}" for n in res))
