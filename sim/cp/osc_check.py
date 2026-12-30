#!/usr/bin/env python3
"""Which amplifier oscillates? 20-cycle transient at tt, VDD 1.2 V, Vctrl 0.6 V, dt = 0, with one amplifier real and the
other ideal; prints the dummy node's and pb's swing in the last cycle. Plus the replica loop's gain (broken at the
amplifier's + input with 1 GH / 1 F) for the real replica amplifier.

    tools/osic-mac python3 sim/cp/osc_check.py [--p cc=4e-12,...] [--rep itail=5e-6,...]
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import build_dir, run, LIBS, cpnet, bufnet, pexnet, P, B   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--p", default="", help="charge-pump overrides")
ap.add_argument("--rep", default="", help="replica-amplifier overrides")
ap.add_argument("--buf", default="", help="buffer overrides")
ap.add_argument("--only-ac", action="store_true")
ap.add_argument("--bias", default="real", choices=["real", "ideal"], help="schematic decks: cplib bias (real: Matt's "
                "bias B outputs and mirrors, 2026-12-30; ideal: the old ideal current sources)")
ap.add_argument("--corner", default="tt")
ap.add_argument("--vdd", type=float, default=1.2)
ap.add_argument("--vctrl", type=float, default=0.6)
ap.add_argument("--temp", type=float, default=27)
ap.add_argument("--no-gate-load", action="store_true",
                help="old loop break: MI2's gate load left off rep (results before 2026-12-23)")
ap.add_argument("--tag", default="", help="own build directory (parallel runs)")
ap.add_argument("--bufreal", action="store_true", help="loop-gain decks with the real dummy buffer (not Edum)")
ap.add_argument("--pexfile", default="", help="--pex with this extracted netlist (what-if copies)")
ap.add_argument("--ccr-mos", default="", help="with --pex: Cc_r as an NMOS capacitor, gate on pb, S/D on cz_r, body 0: "
                "'W,L,m' in um (Matt, 2026-12-30: 10,2,240, the laid-out 10 um fingers)")
ap.add_argument("--ccr-pex", default="", help="with --pex: Cc_r as this extracted cc_r cell (subckt cc_r cz_r pb vss, "
                "layout/gen/cc_r.py; Claude 2026-12-30)")
ap.add_argument("--pex", action="store_true", help="loop gain of the extracted layout (real buffer inside; implies "
                "--only-ac, Middlebrook break at MI2_r's gates as the schematic deck)")
A = ap.parse_args()
if A.pex:
    A.only_ac, A.bufreal = True, True
kv = lambda s: {k: float(v) for k, v in (x.split("=") for x in s.split(",") if x)}
PO, RO, BO = kv(A.p), kv(A.rep), kv(A.buf)
PO["repamp"] = dict(P["repamp"], **RO)
PO["bias"] = A.bias
b = build_dir("osc_check" + (f"_{A.tag}" if A.tag else ""))
v, vc, T, TR, TRST = A.vdd, A.vctrl, 40e-9, 30e-12, 200e-12
pul = lambda lo, hi: f"PULSE({lo} {hi} 1n {TR} {TR} {TRST - TR} {T})"
HEAD = f"""{LIBS.format(c=A.corner)}.temp {A.temp:g}
Vdd vdd 0 {v}
Vap vapwr 0 {3.3 * v / 1.2:.3f}
Vc vctrl 0 {vc}
"""
decks = []
if not A.only_ac:
    for name, rep, buf in (("repideal_bufreal", "ideal", "real"), ("repreal_bufideal", "real", "ideal")):
        decks.append((name, f"""* which oscillates
{HEAD}{"Edum dummy 0 vctrl 0 1" if buf == "ideal" else bufnet(BO, bias=A.bias)}
Vup up 0 {pul(0, v)}
Vupb upb 0 {pul(v, 0)}
Vdn dn 0 {pul(0, v)}
Vdnb dnb 0 {pul(v, 0)}
{cpnet(PO, replica=rep)}.nodeset v(pb)=0.78
.options method=gear reltol=1e-4 abstol=1e-13
.control
tran 5p 801n 0 10p
meas tran dmax max v(dummy) from=761n to=800n
meas tran dmin min v(dummy) from=761n to=800n
meas tran pmax max v(pb) from=761n to=800n
meas tran pmin min v(pb) from=761n to=800n
let ic = i(Vc)
meas tran q integ ic from=760.5n to=800.5n
echo "S $&dmin $&dmax $&pmin $&pmax $&q"
.endc
.end
"""))
# replica loop gain. Default (2026-12-23): Middlebrook double injection at MI2's gate (the wire rep -> MI2 gate is
# broken by a 0 V source Vinj, so every load stays in place, MI2's gate capacitance included): run V injects a voltage
# in series (Tv = -v(rep)/v(xg)), run I injects a current into rep (Ti = i_y / i_x); T = (Tv Ti - 1) / (Tv + Ti + 2).
# --no-gate-load: the old break (input fed from rep through 1 GH, MI2's gate load off rep).
if A.no_gate_load:
    net = cpnet(dict(PO), replica="real").replace("XMI2_r o1_r rep ", "XMI2_r o1_r repin ")
    assert "repin" in net
    decks.append(("repac", f"""* replica loop gain
{HEAD}Edum dummy 0 vctrl 0 1
Vup up 0 0
Vupb upb 0 {v}
Vdn dn 0 0
Vdnb dnb 0 {v}
{net}Lb rep repin 1G
Cb repin acs 1
Vac acs 0 dc 0 ac 1
.nodeset v(pb)=0.78
.control
ac dec 40 1e3 1e10
let t = -v(rep)/v(repin)
wrdata repac.dat mag(t) ph(t)
.endc
.end
"""))
else:
    if A.pex:
        net = pexnet(path=A.pexfile or None, break_mi2=True, rep=RO, buf=BO, cp=kv(A.p), cc_r=(open(A.ccr_pex).read() + "Xccr cz_r pb 0 cc_r") if A.ccr_pex else
                     (lambda w, l, m: f"XCcr cz_r pb cz_r 0 sg13_lv_nmos w={w}u l={l}u ng=1 m={int(m)}")(*A.ccr_mos.split(","))
                     if A.ccr_mos else P["repamp"]["cc"] if "cc" not in RO else RO["cc"]).replace(
            " xg charge_pump", " xg rep charge_pump").replace(".subckt charge_pump ", ".subckt charge_pump_b ", 1)
        net = net.replace(" xg\n", " xg rep\n", 1).replace(" charge_pump\n", " charge_pump_b\n")
    else:
        net = cpnet(dict(PO), replica="real").replace("XMI2_r o1_r rep ", "XMI2_r o1_r xg ")
    assert " xg " in net
    for run_, vac, iac in (("V", 1, 0), ("I", 0, 1)):
        decks.append((f"rep{run_}", f"""* replica loop gain, Middlebrook {run_} injection
{HEAD}{bufnet(BO, bias=A.bias) if A.bufreal and not A.pex else "" if A.pex else "Edum dummy 0 vctrl 0 1"}
Vup up 0 0
Vupb upb 0 {v}
Vdn dn 0 0
Vdnb dnb 0 {v}
{net}Vinj xg rep dc 0 ac {vac}
Iinj 0 rep dc 0 ac {iac}
.nodeset v(pb)=0.78
.control
ac dec 40 1e3 1e10
wrdata rep{run_}.dat v(rep) v(xg) i(Vinj)
.endc
.end
"""))
logs = run(b, decks)
print("overrides: cp", {k: v for k, v in PO.items() if k != "repamp"}, "replica amp", RO, "buffer", BO)
for n in ("repideal_bufreal", "repreal_bufideal"):
    if n in logs:
        s = [l for l in logs[n].splitlines() if l.startswith("S ")]
        if s:
            x = [float(t) for t in s[0].split()[1:]]
            print(f"{n:>18}: last cycle dummy {x[0]:.4f}-{x[1]:.4f} V, pb {x[2]:.4f}-{x[3]:.4f} V, Q {x[4]*1e15:+.2f} fC")
        else:
            print(n, "FAILED")
if A.no_gate_load:
    d = np.loadtxt(os.path.join(b, "repac.dat"))
    f, mag, ph = d[:, 0], d[:, 1], np.degrees(np.unwrap(d[:, 3]))
else:
    # wrdata of complex vectors: f, re, im per vector (the frequency column repeats per vector)
    dv = np.loadtxt(os.path.join(b, "repV.dat")); di = np.loadtxt(os.path.join(b, "repI.dat"))
    cv = lambda d, k: d[:, 3 * k + 1] + 1j * d[:, 3 * k + 2]
    f = dv[:, 0]
    Tv = -cv(dv, 0) / cv(dv, 1)
    ix = -cv(di, 2)                    # into the MI2 side: from rep through Vinj to xg
    Ti = (1 - ix) / ix                 # i_y = 1 - i_x (1 A injected into rep)
    T = (Tv * Ti - 1) / (Tv + Ti + 2)
    np.savetxt(os.path.join(b, "repac.dat"), np.column_stack([f, np.abs(T), f, np.angle(T)]))
    mag, ph = np.abs(T), np.degrees(np.unwrap(np.angle(T)))
k = np.where(mag < 1)[0]
if len(k):
    k = k[0]
    fu = f[k]
    print(f"replica loop: A0 {20*np.log10(mag[0]):.1f} dB, f_u {fu/1e6:.1f} MHz, PM {180 + ph[k] - 360*(ph[0] > 90):.1f} deg")
else:
    print("replica loop: no unity crossing below 10 GHz")
