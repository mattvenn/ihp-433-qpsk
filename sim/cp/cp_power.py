#!/usr/bin/env python3
"""Charge-pump supply currents (tt, 27 C, VDD 1.2 V, VAPWR 3.3 V, Vctrl 0.6 V, both off: the sources steered to the
dummy node), split by block by removing each amplifier in turn (replaced by its ideal version).

    tools/osic-mac python3 sim/cp/cp_power.py > sim/cp/results/cp_power.txt
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import build_dir, run, grab, LIBS, cpnet, bufnet   # noqa: E402

b = build_dir("cp_power")
decks = []
for name, rep, buf in (("all real", "real", "real"), ("ideal replica amp", "ideal", "real"),
                       ("ideal buffer", "real", "ideal"), ("both ideal", "ideal", "ideal")):
    decks.append((name.replace(" ", "_"), f"""* cp power
{LIBS.format(c='tt')}.temp 27
Vdd vdd 0 1.2
Vap vapwr 0 3.3
Vc vctrl 0 0.6
{"Edum dummy 0 vctrl 0 1" if buf == "ideal" else bufnet()}
Vup up 0 1.2
Vupb upb 0 0
Vdn dn 0 0
Vdnb dnb 0 1.2
{cpnet(replica=rep).replace("Vup up 0 1.2", "")}.nodeset v(pb)=0.78
.control
alter Vup dc=0
alter Vupb dc=1.2
op
let idd = -i(Vdd)
let iap = -i(Vap)
echo "P $&idd $&iap"
.endc
.end
"""))
logs = run(b, decks)
print("Charge pump supply current, tt 27 C, VDD 1.2 V, VAPWR 3.3 V, Vctrl 0.6 V, idle (both sources to the dummy node)")
print("Includes the ideal bias reference currents (178 uA per source reference; the amplifiers' bias references).")
for n, _ in decks:
    r = grab(logs[n], "P")
    print(f"{n.replace('_', ' '):>18}: VDD {r[0][0]*1e6:7.1f} uA ({r[0][0]*1.2e3:.3f} mW), VAPWR {r[0][1]*1e6:7.1f} uA "
          f"({r[0][1]*3.3e3:.3f} mW)" if r else n + " FAILED")
