#!/usr/bin/env python3
"""Temperature coefficients for a PTAT + CTAT bias reference: VGS of a diode-connected lv NMOS at fixed currents, and
the IHP resistors rsil / rppd / rhigh, at 17 / 27 / 37 C (tt).

    tools/osic-mac python3 sim/devices/tempco.py > sim/devices/results/tempco.txt
"""
import os, shutil, subprocess
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(REPO, "build", "tempco"); os.makedirs(B, exist_ok=True)
shutil.copy(os.path.join(REPO, ".spiceinit"), B)
TEMPS = [17, 27, 37]
IDS = [0.1e-6, 1e-6, 10e-6]
W, L = 10, 1
deck = f"""* tempco: diode-connected sg13_lv_nmos {W}/{L} um at fixed currents; resistors w=1u l=10u
.lib cornerMOSlv.lib mos_tt
.lib cornerRES.lib res_typ
"""
for k, i in enumerate(IDS):
    deck += f"I{k} 0 d{k} {i}\nXM{k} d{k} d{k} 0 0 sg13_lv_nmos w={W}u l={L}u ng=1\n"
for r in ("rsil", "rppd", "rhigh"):
    deck += f"V{r} t{r} 0 1\nX{r} t{r} 0 0 {r} w=1e-6 l=10e-6\n"
deck += ".control\n"
for tp in TEMPS:
    deck += f"set temp={tp}\nop\n"
    deck += "".join(f"echo vgs {tp} {i} $&v(d{k})\n" for k, i in enumerate(IDS))
    deck += "".join(f"echo res {tp} {r} $&i(V{r})\n" for r in ("rsil", "rppd", "rhigh"))
deck += ".endc\n.end\n"
open(os.path.join(B, "tempco.spice"), "w").write(deck)
out = subprocess.run(["/foss/tools/bin/ngspice", "-b", "tempco.spice"], cwd=B, capture_output=True, text=True).stdout
vgs, res = {}, {}
for line in out.splitlines():
    p = line.split()
    if len(p) == 4 and p[0] == "vgs":
        vgs[(int(p[1]), float(p[2]))] = float(p[3])
    elif len(p) == 4 and p[0] == "res":
        res[(int(p[1]), p[2])] = 1 / abs(float(p[3]))
if not vgs:
    print(out[-3000:])
print(f"Diode-connected sg13_lv_nmos {W}/{L} um, tt: VGS at fixed current")
print(f"{'I uA':>6} " + " ".join(f"{t:>8} C" for t in TEMPS) + f" {'mV/C':>8}")
for i in IDS:
    v = [vgs[(t, i)] for t in TEMPS]
    print(f"{i*1e6:6.1f} " + " ".join(f"{x:10.4f}" for x in v) + f" {(v[-1]-v[0])/(TEMPS[-1]-TEMPS[0])*1e3:8.2f}")
print(f"\nResistors w 1 um, l 10 um, res_typ: value and temperature coefficient")
print(f"{'type':>6} " + " ".join(f"{t:>8} C" for t in TEMPS) + f" {'ppm/C':>8}")
for r in ("rsil", "rppd", "rhigh"):
    v = [res[(t, r)] for t in TEMPS]
    print(f"{r:>6} " + " ".join(f"{x/1e3:8.3f}k " for x in v) + f" {(v[-1]-v[0])/v[1]/(TEMPS[-1]-TEMPS[0])*1e6:8.0f}")
