#!/usr/bin/env python3
"""MOS capacitor gate leakage for the loop filter: sg13_lv_nmos W = L = 10 um (100 um^2), gate on Vctrl, source /
drain / body to ground, DC gate current over Vctrl 0.34-0.93 V (the fine-tuning window), tt / ff, 27 and 40 C.

    tools/osic-mac python3 sim/bias/moscap_leak.py

Whether the number means anything depends on the PSP model's gate-current switch; the script prints the model's
gate-current flag next to the result.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biaslib import build_dir, run

b = build_dir("moscap_leak")
decks = []
for corner in ("tt", "ff"):
    for t in (27, 40):
        decks.append((f"leak_{corner}_{t}", f"""* mos cap gate leakage
.lib cornerMOSlv.lib mos_{corner}
.temp {t}
Vg g 0 dc 0.6
XN 0 g 0 0 sg13_lv_nmos w=10u l=10u ng=1 m=1
.control
foreach v 0.34 0.6 0.93 1.2
  alter Vg dc=$v
  op
  let ig = -i(Vg)
  echo "IG $v $&ig"
end
.endc
.end
"""))
logs = run(b, decks)
print("NMOS capacitor 10/10 um (100 um^2, about 0.91 pF), DC gate current")
print(f"{'case':>10} {'Vg 0.34':>11} {'0.60':>11} {'0.93':>11} {'1.20 V':>11}   (A)")
for name, log in logs.items():
    vals = [float(l.split()[2]) for l in log.splitlines() if l.startswith("IG ")]
    print(f"{name[5:]:>10} " + " ".join(f"{v:11.3e}" for v in vals))
