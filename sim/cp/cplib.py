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
from biaslib import build_dir, run, grab, nm, pm, _fing, dev   # noqa: E402,F401

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RESULTS = os.path.join(REPO, "sim", "cp", "results")
IMG = os.path.join(REPO, "docs", "img")
LIBS = ".lib cornerMOSlv.lib mos_{c}\n.lib cornerMOShv.lib mos_{c}\n"

# sizes (um): sources from cp_size.py (VDSsat about 0.13 V), switches from Matt's hand sizing (2026-12-20)
P = dict(icp=178e-6, wps=320, lps=0.5, wns=160, lns=1.0, wpsw=24, lpsw=0.13, wnsw=20, lnsw=0.13, cdum=2e-12, rs=4,
         # replica amplifier: bufnet with a slow first stage and a fast output stage (the replica transistor adds
         # 30-40 dB of loop gain; first cut, Claude 2026-12-20): PM 65 deg at tt
         repamp=dict(wpin=20, lpin=1.0, wtl=20, itail=2e-6, cc=20e-12, rz=1e3, isink=200e-6, wpo=200, wno=80))
# replica Cc 10 -> 20 pF (2026-12-29, layout first cut): Matt's choice of 2026-12-23 (STATUS roadmap 6), already in the
# schematic xschem/charge_pump.sch; results before 2026-12-29 were run with 10 pF.


def hn(name, d, g, s, w, l, m=1, b="0"):
    w, m = _fing(w, m)
    return dev(name, d, g, s, b, "sg13_hv_nmos", w, l, m)


def hp(name, d, g, s, w, l, m=1, b="vapwr"):
    w, m = _fing(w, m)
    return dev(name, d, g, s, b, "sg13_hv_pmos", w, l, m)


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


# ------------------------------------------------------------------ extracted layout (2026-12-29, Claude)
PEX = os.path.join(REPO, "layout", "pex", "charge_pump.spice")
PEX_PORTS = "up upb dn dnb vctrl vdd vapwr 0 nb tb sb tb_r sb_r cz_r pb"


def float_ties(txt):
    """magic names each rppd body region (type pres) as a node with capacitors only: tie every node that no device
    touches to ground through 1 TOhm, so the DC operating point is not singular."""
    dev, cap = set(), set()
    lines = txt.splitlines()
    for ln in lines:
        t = ln.split()
        if not t or t[0][0] in "*.+":
            continue
        (cap if t[0][0] in "Cc" else dev).update(x for x in t[1:5] if "=" not in x)
    fl = sorted(n for n in cap - dev if n.startswith("a_"))
    i = max(k for k, ln in enumerate(lines) if ln.lower().startswith(".ends"))
    lines[i:i] = [f"Rfloat{k} {n} vss 1e12" for k, n in enumerate(fl)]
    return "\n".join(lines) + "\n"


def pexnet(path=PEX, break_mi2=False, cc_r=None):
    """Drop-in for bufnet() + cpnet(replica="real"): the magic C-only extraction of layout/charge_pump.gds as subckt
    Xcp, plus what the layout leaves outside: the ideal current sources (I_nref 178 uA, I_tref 40 uA, I_sref 50 uA,
    I_tref_r 2 uA, I_sref_r 200 uA, as the schematic) and Cc_r (20 pF, ideal: not laid out). Internal nodes are
    xcp.<name>. break_mi2: the replica amplifier's MI2_r gates moved from rep to a new port xg (Middlebrook loop
    break of osc_check.py, at the same place as the schematic bench)."""
    q = P["repamp"]
    txt = open(path or PEX).read()
    ports = PEX_PORTS
    if break_mi2:
        out = []
        for ln in txt.splitlines():
            t = ln.split()
            if ln.lower().startswith(".subckt"):
                ln += " xg"
            elif t and t[0][0] in "Xx" and "sg13_hv_pmos" in ln and "o1_r" in (t[1], t[3]) and "t_r" in (t[1], t[3]) and t[2] == "rep":
                t[2] = "xg"
                ln = " ".join(t)
            out.append(ln)
        n = sum(1 for ln in out if " xg " in ln and "sg13_hv_pmos" in ln)
        assert n > 0, "MI2_r fingers not found"
        txt = "\n".join(out) + "\n"
        ports += " xg"
    s = ".lib cornerRES.lib res_typ\n" + float_ties(txt)
    s += f"Xcp {ports} charge_pump\n"
    s += (f"I_nref vdd nb {P['icp']}\nI_tref tb 0 {B['itail']}\nI_sref vapwr sb {B['isink']}\n"
          f"I_tref_r tb_r 0 {q['itail']}\nI_sref_r vapwr sb_r {q['isink']}\n")
    # cc_r: a value (ideal capacitor) or a device line (e.g. the NMOS capacitor, osc_check.py --ccr-mos)
    s += (cc_r if isinstance(cc_r, str) else f"Cc_r cz_r pb {cc_r or q['cc']}") + "\n"
    return s
