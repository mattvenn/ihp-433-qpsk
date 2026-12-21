#!/usr/bin/env python3
"""Shared netlist for the current-steering charge pump (sim/cp/).

Topology (Matt's, 2026-12-20): PMOS source MPS (always on) -> node x -> steering pair: MPU to vctrl (gate upb) and MPUD
to the dummy node (gate up); NMOS source MNS -> node y -> MNU from vctrl (gate dn) and MNUD from dummy (gate dnb).
The dummy node is held at Vctrl by a unity-gain buffer: 'ideal' (a VCVS) or 'real' (bufnet(), 3.3 V, hv devices, its
output stage hung from the 1.2 V rail). Sources are 1:1 copies of diode-connected references fed by ideal 178 uA.
Devices from 2 um fingers (biaslib's narrow-width fix). Sizes: see P.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run, grab, nm, pm, _fing   # noqa: E402,F401

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RESULTS = os.path.join(REPO, "sim", "cp", "results")
IMG = os.path.join(REPO, "docs", "img")
LIBS = ".lib cornerMOSlv.lib mos_{c}\n.lib cornerMOShv.lib mos_{c}\n"

# sizes (um): sources from cp_size.py (VDSsat about 0.13 V), switches from Matt's hand sizing (2026-12-20)
P = dict(icp=178e-6, wps=320, lps=0.5, wns=160, lns=1.0, wpsw=24, lpsw=0.13, wnsw=20, lnsw=0.13, cdum=2e-12, rs=4,
         # replica amplifier: bufnet with a slow first stage and a fast output stage (the replica transistor adds
         # 30-40 dB of loop gain; first cut, Claude 2026-12-20): PM 65 deg at tt
         repamp=dict(wpin=20, lpin=1.0, wtl=20, itail=2e-6, cc=10e-12, rz=1e3, isink=200e-6, wpo=200, wno=80))


def hn(name, d, g, s, w, l, m=1, b="0"):
    w, m = _fing(w, m)
    return f"X{name} {d} {g} {s} {b} sg13_hv_nmos w={w}u l={l}u ng=1 m={m:g}\n"


def hp(name, d, g, s, w, l, m=1, b="vapwr"):
    w, m = _fing(w, m)
    return f"X{name} {d} {g} {s} {b} sg13_hv_pmos w={w}u l={l}u ng=1 m={m:g}\n"


def cpnet(p=None, replica=None):
    """replica: None (pb from a PMOS diode reference), 'ideal' (a high-gain VCVS sets pb so the replica's middle node
    equals Vctrl) or 'real' (bufnet as that amplifier). The replica is a 1/RS copy of one UP and one DN path, always on."""
    q = dict(P, **(p or {}))
    s = f"I_nref vdd nb {q['icp']}\n"
    if replica is None:
        s += f"I_pref pb 0 {q['icp']}\n" + pm("MPR", "pb", "pb", "vdd", q["wps"], q["lps"])
    else:
        r = q["rs"]
        s += pm("MPSr", "xr", "pb", "vdd", q["wps"] / r, q["lps"])
        s += pm("MPUr", "rep", "0", "xr", q["wpsw"] / r, q["lpsw"])
        s += nm("MNUr", "rep", "vdd", "yr", q["wnsw"] / r, q["lnsw"])
        s += nm("MNSr", "yr", "nb", "0", q["wns"] / r, q["lns"])
        if replica == "ideal":
            # gain 1e3 with a dominant pole (1 MEG x 100 pF, unity gain about 1.6 MHz): stable, and slow enough that
            # pb stays at its operating point through a transient
            s += "Brep pbi 0 V = max(0, min(v(vdd), 0.6 + 1e3 * (v(rep) - v(vctrl))))\nRrep pbi pb 1MEG\nCrep pb 0 100p\n"
        else:
            s += bufnet(dict(B, **q["repamp"]), inp="rep", inn="vctrl", out="pb", tag="_r")
    if q.get("cpb"):
        s += f"Cpb pb vdd {q['cpb']}\n"
    s += pm("MPS", "x", "pb", "vdd", q["wps"], q["lps"])
    s += pm("MPU", "vctrl", "upb", "x", q["wpsw"], q["lpsw"])
    s += pm("MPUD", "dummy", "up", "x", q["wpsw"], q["lpsw"])
    s += nm("MNR", "nb", "nb", "0", q["wns"], q["lns"])
    s += nm("MNS", "y", "nb", "0", q["wns"], q["lns"])
    s += nm("MNU", "vctrl", "dn", "y", q["wnsw"], q["lnsw"])
    s += nm("MNUD", "dummy", "dnb", "y", q["wnsw"], q["lnsw"])
    if q["cdum"]:
        s += f"Cdum dummy 0 {q['cdum']}\n"
    return s


# real buffer: PMOS-input (hv) OTA on VAPWR, NMOS (hv) mirror load, output stage an hv PMOS common source with its
# source on the 1.2 V rail and an hv NMOS sink; Miller compensation. Follower: output (dummy) to the inverting input.
# The output stage only supplies the average current, because a capacitor on the dummy node (cdum in P) absorbs each
# cycle's +/-178 uA for up to about 1 ns. Input pair, tail and Cc: Matt's choice from buf_sweep.py (2026-12-21), so that
# the buffer settles between pulses (f_u 17 MHz, PM 58 deg). The rest is the first cut (Claude, 2026-12-20).
B = dict(itail=40e-6, wpin=40, lpin=0.45, wnl=20, lnl=2.0, wpo=50, lpo=0.45, wno=20, lno=1.0, isink=50e-6,
         cc=2e-12, rz=2e3, wtl=40, ltl=1.0)
B_FIRST = dict(itail=20e-6, wpin=20, lpin=1.0, wtl=20)      # what the first cut had instead (7 MHz, 75 deg)


def bufnet(p=None, inp="vctrl", inn="dummy", out="dummy", tag=""):
    """Two-stage amplifier: out rises with inp - inn. As the dummy buffer: inp vctrl, inn = out = dummy (follower)."""
    q = dict(B, **(p or {}))
    t, o1, o1a, tb, sb, cz = (f"{n}{tag}" for n in ("t", "o1", "o1a", "tb", "sb", "cz"))
    s = f"I_tref{tag} {tb} 0 {q['itail']}\nI_sref{tag} vapwr {sb} {q['isink']}\n"
    s += hp(f"MTR{tag}", tb, tb, "vapwr", q["wtl"], q["ltl"])
    s += hp(f"MT{tag}", t, tb, "vapwr", q["wtl"], q["ltl"])
    # inp up -> MI2 conducts less -> o1 falls -> MO turns on harder -> out rises
    s += hp(f"MI1{tag}", o1a, inn, t, q["wpin"], q["lpin"], b=t)
    s += hp(f"MI2{tag}", o1, inp, t, q["wpin"], q["lpin"], b=t)
    s += hn(f"ML1{tag}", o1a, o1a, "0", q["wnl"], q["lnl"])
    s += hn(f"ML2{tag}", o1, o1a, "0", q["wnl"], q["lnl"])
    s += hp(f"MO{tag}", out, o1, "vdd", q["wpo"], q["lpo"], b="vdd")     # output stage hung from 1.2 V
    s += hn(f"MSR{tag}", sb, sb, "0", q["wno"], q["lno"])
    s += hn(f"MS{tag}", out, sb, "0", q["wno"], q["lno"])
    s += f"Rz{tag} {o1} {cz} {q['rz']}\nCc{tag} {cz} {out} {q['cc']}\n"
    return s
