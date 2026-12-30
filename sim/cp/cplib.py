#!/usr/bin/env python3
"""Shared netlist for the current-steering charge pump (sim/cp/).

Topology (Matt's, 2026-12-20): PMOS source MPS (always on) -> node x -> steering pair: MPU to vctrl (gate upb) and MPUD
to the dummy node (gate up); NMOS source MNS -> node y -> MNU from vctrl (gate dn) and MNUD from dummy (gate dnb).
The dummy node is held at Vctrl by a unity-gain buffer: 'ideal' (a VCVS) or 'real' (bufnet(), 3.3 V, hv devices, its
output stage hung from the 1.2 V rail). Devices from 2 um fingers (biaslib's narrow-width fix). Sizes: see P.

Bias (P["bias"]):
  'real' (default since 2026-12-30, Matt's decided charge-pump bias, STATUS "Charge-pump bias"): bias B (subckt
    cpbiasb, the bench copy of xschem/bias_ref_b.sch with the DAC's two diodes as loads) has two more outputs of 2/4 um
    lv PMOS fingers, icp_ref (9 PTAT + 9 CTAT, about 18 uA) and hv_ref (8 + 8, about 16 uA). icp_ref feeds the lv NMOS
    diode MNR (8 x 2/4 um since 2026-12-30, was 2/1); MNS (the DN sink) is a 68-finger base plus 8- and 16-finger groups, each group in series with
    an lv NMOS switch to ground on icp_trim0 / icp_trim1 (P["trim"], reset code 2 = 84 fingers); MNSr (replica sink) is
    17 + 2 + 4 fingers on the same bits, 1/4 of MNS at every code (Matt's option B, 2026-12-30). hv_ref feeds the hv NMOS diode MHR (8 x 2/4 um, was 2/1; about 2 uA a finger, its gate line is
    "hb" in Matt's words), which every hv sink mirrors: MS (25, dummy buffer output), MS_r (100, replica amplifier
    output) and MTS / MTS_r (20 / 1, pulling the tail references out of MTR / MTR_r). Fingers = itail or isink / 2 uA.
  'ideal' (the old benches up to 2026-12-30): ideal I_nref 178 uA into MNR (80 fingers), I_tref / I_sref (and _r) into
    the diodes MTR / MSR. Kept for the benches that sweep a bias current as a number (buf_sweep.py, buf_verify.py,
    buf_check.py: bufnet alone). The extracted layout (pexnet below) has the real bias since its relayout of 2026-12-30.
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
         repamp=dict(wpin=20, lpin=1.0, wtl=20, itail=2e-6, cc=30e-12, rz=1e3, isink=200e-6, wpo=200, wno=80),
         # real bias (2026-12-30, Matt): finger counts; trim = icp_trim[1:0] (reset 2). Matt's option B (2026-12-30):
         # MNS 68 + 8 + 16, MNSr 17 + 2 + 4 on the same bits (exactly 1/4 of MNS at every code: x0.85 / 0.95 / 1.05 /
         # 1.15 of 80). wtsw = trim-switch fingers (lv NMOS 2/0.13 um) per sink finger, 0.5 for MNS and MNSr alike
         # (Claude's sizing, sim/cp/results/cp_bias_real.txt)
         bias="real", trim=2, nmr=8, nbase=68, ngrp=(8, 16), nsr=17, nsrgrp=(2, 4), nhr=8, wtsw=0.5, res="res_typ",
         # mirror lengths in real mode (Matt, 2026-12-30: 1 -> 4 um against channel-length modulation): lmir for the lv
         # MNR / MNS / MNSr fingers (2/4 um), lhv for the hv MHR / MS / MS_r / MTS / MTS_r fingers (2/4 um)
         lmir=4.0, lhv=4.0,
         bfing=dict(icp=(9, 9), hv=(8, 8)))
IHVF = 2e-6     # nominal current per hv NMOS finger (2/4 um) in the hv mirror: hv_ref 16 uA / MHR 8 fingers
# replica Cc 10 -> 20 pF (2026-12-29, layout first cut): Matt's choice of 2026-12-23 (STATUS roadmap 6), already in the
# schematic xschem/charge_pump.sch; results before 2026-12-29 were run with 10 pF. 20 -> 30 pF (Matt, 2026-12-30): the 4 um
# mirrors' MNSr r_o pulled the replica stack's pole down (sim/cp/results/cp_bias_real.txt item 8).


def hn(name, d, g, s, w, l, m=1, b="0"):
    w, m = _fing(w, m)
    return dev(name, d, g, s, b, "sg13_hv_nmos", w, l, m)


def hp(name, d, g, s, w, l, m=1, b="vapwr"):
    w, m = _fing(w, m)
    return dev(name, d, g, s, b, "sg13_hv_pmos", w, l, m)


def hv_fingers(i):
    """hv NMOS sink fingers (2/4 um) for a nominal current i from the MHR mirror (2 uA a finger)."""
    n = i / IHVF
    assert abs(n - round(n)) < 1e-6 and n >= 1, f"{i} A is not a whole number of {IHVF} A fingers"
    return int(round(n))


def trimmed_sink(name, d, g, base, groups, l, code, wsw, tag=""):
    """lv NMOS sink of 2/l um fingers: a base (source on ground) plus switched groups; group k's sources go to ground
    through an lv NMOS switch (gate icp_trim<k>, wsw fingers of 2/0.13 um per sink finger, at least 1). The trim bits
    are tied by 0 V sources (Vtrim<k>, bench stimulus: not part of the block) to vdd or ground from code."""
    s = nm(name, d, g, "0", 2 * base, l)
    for k, n in enumerate(groups):
        src = f"ts{tag}{k}"
        s += nm(f"{name}{n}", d, g, src, 2 * n, l)
        s += nm(f"MSW{tag}{k}", src, f"icp_trim{k}", "0", 2 * max(1, round(wsw * n)), 0.13)
    if not tag:
        s += "".join(f"Vtrim{k} icp_trim{k} {'vdd' if (code >> k) & 1 else '0'} 0\n" for k in range(len(groups)))
    return s


# bias B as the PLL has it (xschem/bias_ref_b.sch: sim/dac/bias_dac_ring.py circuit(12, code) with R1 / RC as the
# layout's 6 / 11 series rppd 0.5 x 16 um unit segments, RC 176 um; the segments' end resistance lowers the currents
# about 2 % against one 96 / 175 um device each, sim_check.py dac), the DAC's diodes MD / MDB as the vb / vbb loads, and
# the charge pump's two outputs (Matt, 2026-12-30). Device names inside the subckt keep the sheet's; the layout's dummy
# devices (all terminals on a rail) are left out.
def biasnet(q=None):
    q = dict(P, **(q or {}))
    (ip, ic), (hp_, hc) = q["bfing"]["icp"], q["bfing"]["hv"]
    s = ".subckt cpbiasb vdd icp_ref hv_ref\n"
    seg = lambda name, a, n: "".join(f"X{name}_{i + 1} {([a] + [f'{name.lower()}_{k}' for k in range(1, n)] + ['0'])[i]} "
                                     f"{([a] + [f'{name.lower()}_{k}' for k in range(1, n)] + ['0'])[i + 1]} 0 rppd "
                                     f"w=0.5e-6 l=16e-6\n" for i in range(n))
    s += nm("MN1", "n1", "n1", "0", 2, 4) + nm("MN2", "n2", "n1", "nr", 2, 4, m=4) + seg("R1", "nr", 6)
    s += pm("MP1", "n1", "n2", "vdd", 2, 4, m=2) + pm("MP2", "n2", "n2", "vdd", 2, 4, m=2)
    s += pm("MS1", "x", "0", "vdd", 0.15, 40) + nm("MS2", "x", "n1", "0", 4, 0.13) + nm("MS3", "n2", "x", "n1", 0.5, 0.13)
    s += nm("MA", "yc", "xc", "0", 20, 1) + nm("MB", "zc", "yc", "xc", 20, 0.5)  + seg("RC", "xc", 11)
    s += pm("MPB", "zc", "zc", "vdd", 2, 4, m=2) + pm("MPA", "yc", "zc", "vdd", 2, 4, m=2)
    s += pm("MS4", "sc", "0", "vdd", 0.15, 40) + nm("MS5", "sc", "yc", "0", 4, 0.13) + nm("MS6", "zc", "sc", "0", 0.5, 0.13)
    for tag, node in (("A", "vb"), ("B", "vbb")):
        s += pm(f"MCP{tag}", node, "n2", "vdd", 2, 4, m=13) + pm(f"MCC{tag}", node, "zc", "vdd", 2, 4, m=12)
    s += nm("MD", "vb", "vb", "0", 2, 5, m=56) + nm("MDB", "vbb", "vbb", "0", 2, 2, m=18)      # the DAC's diodes
    s += pm("MCPI", "icp_ref", "n2", "vdd", 2, 4, m=ip) + pm("MCCI", "icp_ref", "zc", "vdd", 2, 4, m=ic)
    s += pm("MCPH", "hv_ref", "n2", "vdd", 2, 4, m=hp_) + pm("MCCH", "hv_ref", "zc", "vdd", 2, 4, m=hc)
    return s + ".ends cpbiasb\nXcpbias vdd icp_ref hv_ref cpbiasb\n"


def cpnet(p=None, replica=None):
    """replica: None (pb from a PMOS diode reference), 'ideal' (a high-gain VCVS sets pb so the replica's middle node
    equals Vctrl) or 'real' (bufnet as that amplifier). The replica is a 1/RS copy of one UP and one DN path, always on."""
    q = dict(P, **(p or {}))
    real = q["bias"] == "real"
    nb = "icp_ref" if real else "nb"      # the lv diode's line (the sheet's port icp_ref)
    if real:
        s = (f".lib cornerRES.lib {q['res']}\n" if q["res"] else "") + biasnet(q)
        s += nm("MNR", nb, nb, "0", 2 * q["nmr"], q["lmir"])
        s += hn("MHR", "hv_ref", "hv_ref", "0", 2 * q["nhr"], q["lhv"])
        s += trimmed_sink("MNS", "y", nb, q["nbase"], q["ngrp"], q["lmir"], q["trim"], q["wtsw"])
    else:
        s = f"I_nref vdd nb {q['icp']}\n"
    if replica is None:
        s += f"I_pref pb 0 {q['icp']}\n" + pm("MPR", "pb", "pb", "vdd", q["wps"], q["lps"])
    else:
        r = q["rs"]
        s += pm("MPSr", "xr", "pb", "vdd", q["wps"] / r, q["lps"])
        s += pm("MPUr", "rep", "0", "xr", q["wpsw"] / r, q["lpsw"])
        s += nm("MNUr", "rep", "vdd", "yr", q["wnsw"] / r, q["lnsw"])
        if not real:
            s += nm("MNSr", "yr", nb, "0", q["wns"] / r, q["lns"])
        else:
            s += trimmed_sink("MNSr", "yr", nb, q["nsr"], q["nsrgrp"], q["lmir"], q["trim"], q["wtsw"], tag="r")
        if replica == "ideal":
            # gain 1e3 with a dominant pole (1 MEG x 100 pF, unity gain about 1.6 MHz): stable, and slow enough that
            # pb stays at its operating point through a transient
            s += "Brep pbi 0 V = max(0, min(v(vdd), 0.6 + 1e3 * (v(rep) - v(vctrl))))\nRrep pbi pb 1MEG\nCrep pb 0 100p\n"
        else:
            s += bufnet(dict(B, **q["repamp"]), inp="rep", inn="vctrl", out="pb", tag="_r", bias=q["bias"])
    if q.get("cpb"):
        s += f"Cpb pb vdd {q['cpb']}\n"
    s += pm("MPS", "x", "pb", "vdd", q["wps"], q["lps"])
    s += pm("MPU", "vctrl", "upb", "x", q["wpsw"], q["lpsw"])
    s += pm("MPUD", "dummy", "up", "x", q["wpsw"], q["lpsw"])
    if not real:
        s += nm("MNR", "nb", "nb", "0", q["wns"], q["lns"])
        s += nm("MNS", "y", "nb", "0", q["wns"], q["lns"])
    s += nm("MNU", "vctrl", "dn", "y", q["wnsw"], q["lnsw"])
    s += nm("MNUD", "dummy", "dnb", "y", q["wnsw"], q["lnsw"])
    if q["cdum"]:
        s += f"Cdum dummy 0 {q['cdum']}\n"
    return s


def meter(net, dev, k, name):
    """Put a 0 V source in series with terminal k of device X<dev>; i(Vm_<name>) > 0 for current into the device's
    source from the rail (PMOS) or out of it to ground (NMOS)."""
    lines = net.splitlines()
    for i, ln in enumerate(lines):
        t = ln.split()
        if t and t[0] == f"X{dev}":
            old = t[k]
            t[k] = f"m_{name}"
            lines[i] = " ".join(t)
            pmos = "pmos" in ln
            lines.insert(i + 1, f"Vm_{name} {old} m_{name} 0" if pmos else f"Vm_{name} m_{name} {old} 0")
            return "\n".join(lines) + "\n"
    raise KeyError(dev)


# real buffer: PMOS-input (hv) OTA on VAPWR, NMOS (hv) mirror load, output stage an hv PMOS common source with its
# source on the 1.2 V rail and an hv NMOS sink; Miller compensation. Follower: output (dummy) to the inverting input.
# The output stage only supplies the average current, because a capacitor on the dummy node (cdum in P) absorbs each
# cycle's +/-178 uA for up to about 1 ns. Input pair, tail and Cc: Matt's choice from buf_sweep.py (2026-12-21), so that
# the buffer settles between pulses (f_u 17 MHz, PM 58 deg). The rest is the first cut (Claude, 2026-12-20).
B = dict(itail=40e-6, wpin=40, lpin=0.45, wnl=20, lnl=2.0, wpo=50, lpo=0.45, wno=20, lno=1.0, isink=50e-6,
         cc=2e-12, rz=2e3, wtl=40, ltl=1.0)
B_FIRST = dict(itail=20e-6, wpin=20, lpin=1.0, wtl=20)      # what the first cut had instead (7 MHz, 75 deg)


def bufnet(p=None, inp="vctrl", inn="dummy", out="dummy", tag="", bias=None):
    """Two-stage amplifier: out rises with inp - inn. As the dummy buffer: inp vctrl, inn = out = dummy (follower).
    bias 'real' (default P["bias"]): the tail reference and the output sink are hv NMOS mirrors of MHR on hv_ref
    (emitted by cpnet, so the deck needs cpnet too); 'ideal': I_tref / I_sref into MTR / MSR (bufnet alone)."""
    q = dict(B, **(p or {}))
    real = (bias or P["bias"]) == "real"
    t, o1, o1a, tb, sb, cz = (f"{n}{tag}" for n in ("t", "o1", "o1a", "tb", "sb", "cz"))
    if real:
        assert q["lno"] == 1.0, "hv sinks mirror MHR (2 um fingers, length P['lhv']): lno is not used, leave it 1 um"
        s = hn(f"MTS{tag}", tb, "hv_ref", "0", 2 * hv_fingers(q["itail"]), P["lhv"])
    else:
        s = f"I_tref{tag} {tb} 0 {q['itail']}\nI_sref{tag} vapwr {sb} {q['isink']}\n"
    s += hp(f"MTR{tag}", tb, tb, "vapwr", q["wtl"], q["ltl"])
    s += hp(f"MT{tag}", t, tb, "vapwr", q["wtl"], q["ltl"])
    # inp up -> MI2 conducts less -> o1 falls -> MO turns on harder -> out rises
    s += hp(f"MI1{tag}", o1a, inn, t, q["wpin"], q["lpin"], b=t)
    s += hp(f"MI2{tag}", o1, inp, t, q["wpin"], q["lpin"], b=t)
    s += hn(f"ML1{tag}", o1a, o1a, "0", q["wnl"], q["lnl"])
    s += hn(f"ML2{tag}", o1, o1a, "0", q["wnl"], q["lnl"])
    s += hp(f"MO{tag}", out, o1, "vdd", q["wpo"], q["lpo"], b="vdd")     # output stage hung from 1.2 V
    if real:
        s += hn(f"MS{tag}", out, "hv_ref", "0", 2 * hv_fingers(q["isink"]), P["lhv"])
    else:
        s += hn(f"MSR{tag}", sb, sb, "0", q["wno"], q["lno"])
        s += hn(f"MS{tag}", out, sb, "0", q["wno"], q["lno"])
    s += f"Rz{tag} {o1} {cz} {q['rz']}\nCc{tag} {cz} {out} {q['cc']}\n"
    return s


# ------------------------------------------------------------------ extracted layout (2026-12-29, Claude)
# relaid out 2026-12-30 (Claude) with Matt's real bias: the extraction's ports are the sheet's (no ideal sources); only
# Cc_r stays outside (cz_r, pb).
PEX = os.path.join(REPO, "layout", "pex", "charge_pump.spice")
PEX_PORTS = "up upb dn dnb vctrl vdd vapwr 0 icp_ref hv_ref icp_trim0 icp_trim1 cz_r pb"
BIAS_PEX = os.path.join(REPO, "layout", "pex", "bias_b.spice")
# the coarse DAC's two input diodes as bias B's vb / vbb loads (as cpbiasb and xschem/gen/sim_check.py case_cp)
DAC_DIODES = "XMD vb vb 0 0 sg13_lv_nmos w=2u l=5u ng=1 m=56\nXMDB vbb vbb 0 0 sg13_lv_nmos w=2u l=2u ng=1 m=18\n"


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


def pexnet(path=PEX, break_mi2=False, cc_r=None, rep=None, buf=None, cp=None, bias="bench", trim=None):
    """Drop-in for bufnet() + cpnet(replica="real") on the extracted layout: the magic C-only extraction of
    layout/charge_pump.gds as subckt Xcp (relaid out 2026-12-30 with bias B's icp_ref / hv_ref currents and the I_cp trim),
    plus bias B, the trim bits and Cc_r (the one part the layout leaves outside: P repamp cc, 30 pF since 2026-12-30,
    ideal unless given as a value or a device / subckt line). bias: 'bench' = the bench copy of bias B (biasnet(),
    subckt cpbiasb, the DAC's diodes as its vb / vbb loads; the schematic benches use the same), 'pex' = bias B's own
    extraction (layout/pex/bias_b.spice) with the DAC's two diodes on vb / vbb, 'none' = the caller drives icp_ref /
    hv_ref. trim: icp_trim[1:0] code (default P["trim"]), tied by 0 V sources Vtrim<k>. Internal nodes are xcp.<name>.
    break_mi2: the replica amplifier's MI2_r gates moved from rep to a new port xg (Middlebrook loop break of
    osc_check.py, at the same place as the schematic bench). rep / buf / cp: the old ideal-source overrides; with the
    real bias the currents come from the mirrors, so only rep['cc'] (Cc_r) is accepted."""
    for o in (rep, buf, cp):
        assert not {k for k in (o or {}) if k != "cc"}, f"pexnet: bias currents are set by the mirrors now, not {o}"
    q = dict(P["repamp"], **(rep or {}))
    code = P["trim"] if trim is None else trim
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
    if bias == "bench":
        s += biasnet()
    elif bias == "pex":
        s += float_ties(open(BIAS_PEX).read()) + "Xbias vdd 0 vb vbb icp_ref hv_ref bias_b\n" + DAC_DIODES
    else:
        assert bias == "none", bias
    s += "".join(f"Vtrim{k} icp_trim{k} {'vdd' if (code >> k) & 1 else '0'} 0\n" for k in range(2))
    # cc_r: a value (ideal capacitor) or a device line (e.g. the NMOS capacitor, osc_check.py --ccr-mos)
    s += (cc_r if isinstance(cc_r, str) else f"Cc_r cz_r pb {cc_r or q['cc']}") + "\n"
    return s
