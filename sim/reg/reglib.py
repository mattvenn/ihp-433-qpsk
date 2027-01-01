#!/usr/bin/env python3
"""Example ring-supply regulator (a low-dropout regulator, LDO) from the 3.3 V VAPWR rail: netlist and helpers.
Written by Claude (AI), 2026-12-30, as a study for Matt to learn from and decide on: not the final design.

  bias B (sim/cp/cplib.py biasnet, its hv_ref output, about 16 uA)
    -> MHR: hv NMOS diode, 8 x 2/4 um (the charge pump's own MHR: its gate line "hb" would be shared)
  reference:  VDPWR itself through a low-pass: R_F (rhigh 0.5 x 620 um, about 2 MOhm) into C_F (hv NMOS capacitors
              10/10 um x 12, about 5 pF) -> vref. VDPWR is the board regulator's 1.2 V +/- 2 %; its ripple from our digital is
              at 25 MHz and up, where this filter takes it down by about 70 dB.
              Option ref='biasb' (for comparison): MRN (hv NMOS, 5 x 2/4 um from hb, about 10 uA) out of the hv PMOS
              diode MRP; MRC copies it into R_REF (rppd, 0.5 um wide, N_REF segments of 16 um) -> vr0, then the
              same low-pass
  error amplifier: five-transistor operational transconductance amplifier (OTA) on VAPWR, hv devices:
              NMOS input pair M1 (vref) / M2 (vreg), 2 x 2/1 um each; PMOS mirror load M3 (diode) / M4, 2/2 um;
              tail MT from hb, 1 x 2/4 um (about 2 uA); output vgp (the pass device's gate)
  compensation: C_G (hv NMOS capacitors 10/10 um x M_CG, 4.4 fF/um2) from vgp to ground: the dominant pole, set low on purpose
              (unity gain about 0.3 MHz): the regulator's own noise then falls where the PLL loop removes it
  pass device: MPASS hv NMOS source follower, 40 x 2/0.45 um, drain on VAPWR, source = vreg
  output:     C_OUT (lv NMOS capacitors 10/10 um x M_CO, 12.7 fF/um2: 22 = 28 pF) at the ring; bleed MBL (hv NMOS, 2 x 2/4 um
              from hb, about 4 uA) so the output has a load before the ring runs
Everything on the local ground (node 0, the chip's VGND at the ring). The board is node "bg": VAPWR and VDPWR are
sources from bg, and Vgb (bg to 0) is the ground bounce of the local ground against the board (AC tests).
"""
import os
import re
import shutil
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "sim", "cp"))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
import cplib  # noqa: E402
from biaslib import nm, pm, dev  # noqa: E402,F401

RESULTS = os.path.join(REPO, "sim", "reg", "results")
IMG = os.path.join(REPO, "docs", "img")

# sizes (um / counts): the example's choices (Claude), explained in sim/reg/results/summary.md
Q = dict(n_hr=8, n_rn=5, n_ref=14, l_rf=620.0, m_cf=12,
         w_in=2.0, l_in=1.0, m_in=2, l_ld=2.0, m_ld=1, n_tail=1,
         m_cg=10, w_pass=2.0, l_pass=0.45, m_pass=40, m_co=22, n_bl=2)


def hn(name, d, g, s, w, l, m=1, b="0"):
    return dev(name, d, g, s, b, "sg13_hv_nmos", w, l, m)


def hp(name, d, g, s, w, l, m=1, b="vapwr"):
    return dev(name, d, g, s, b, "sg13_hv_pmos", w, l, m)


def rseg(name, a, b, typ, w, l, n):
    """n equal resistor segments in series from a to b (body on ground)."""
    nodes = [a] + [f"{name.lower()}_{k}" for k in range(1, n)] + [b]
    return "".join(f"X{name}_{i + 1} {nodes[i]} {nodes[i + 1]} 0 {typ} w={w}e-6 l={l}e-6\n" for i in range(n))


def regnet(q=None, ref="vdp"):
    """The regulator (output vreg), bias B included.
    ref = 'vdp': vref is VDPWR through the low-pass R_F / C_F (the example's choice, summary.md);
          'biasb': bias B's current into R_REF, then the same low-pass (the corner spread is in reg_ac.txt)."""
    q = dict(Q, **(q or {}))
    s = cplib.biasnet()                                               # bias B on vdd (VDPWR), outputs icp_ref, hv_ref
    s += nm("MNR", "icp_ref", "icp_ref", "0", 2, 4, m=8)              # icp_ref's own load (the charge pump's MNR)
    s += hn("MHR", "hv_ref", "hv_ref", "0", 2, 4, m=q["n_hr"])        # hb
    if ref == "biasb":
        s += hn("MRN", "rp", "hv_ref", "0", 2, 4, m=q["n_rn"])
        s += hp("MRP", "rp", "rp", "vapwr", 2, 4, m=2)
        s += hp("MRC", "vr0", "rp", "vapwr", 2, 4, m=2)
        s += rseg("RREF", "vr0", "0", "rppd", 0.5, 16, q["n_ref"])
        src = "vr0"
    else:
        src = "vdd"
    # thick-oxide (hv) NMOS capacitors: the thin-oxide lv ones leak about 0.2 uA at 1 V over 2200 um2, which drops
    # 0.2 V across 1 MOhm (first try, 2026-12-30)
    s += f"XRF {src} vref 0 rhigh w=0.5e-6 l={q['l_rf']}e-6\n"
    if q["m_cf"]:
        s += f"XCF 0 vref 0 0 sg13_hv_nmos w=10u l=10u ng=1 m={q['m_cf']}\n"
    s += hn("MT", "tail", "hv_ref", "0", 2, 4, m=q["n_tail"])
    s += hn("M1", "o1", "vref", "tail", q["w_in"], q["l_in"], m=q["m_in"])
    s += hn("M2", "vgp", "vfb", "tail", q["w_in"], q["l_in"], m=q["m_in"])
    s += hp("M3", "o1", "o1", "vapwr", 2, q["l_ld"], m=q["m_ld"])
    s += hp("M4", "vgp", "o1", "vapwr", 2, q["l_ld"], m=q["m_ld"])
    if q["m_cg"]:
        s += f"XCG 0 vgp 0 0 sg13_hv_nmos w=10u l=10u ng=1 m={q['m_cg']}\n"
    s += hn("MPASS", "vapwr", "vgp", "vreg", q["w_pass"], q["l_pass"], m=q["m_pass"])
    if q["m_co"]:
        s += f"XCO 0 vreg 0 0 sg13_lv_nmos w=10u l=10u ng=1 m={q['m_co']}\n"
    s += hn("MBL", "vreg", "hv_ref", "0", 2, 4, m=q["n_bl"])
    return s


def header(c, res="res_typ"):
    return cplib.LIBS.format(c=c) + f".lib cornerRES.lib {res}\n"


def supplies(vap=3.3, vdp=1.2, ac=""):
    """Board-referenced supplies; ac = 'ap', 'dp' or 'gb' puts the AC 1 source on VAPWR, VDPWR or the ground."""
    a = lambda k: " ac 1" if ac == k else ""
    return (f"Vgb bg 0 0{a('gb')}\nVap vapwr bg {vap}{a('ap')}\nVdp vdd bg {vdp}{a('dp')}\n")


def ring_load(i=200e-6, g=93e-6, c="1p", v0=1.2):
    """Linear stand-in for the ring + its sinks on vreg (sim/reg/results/ring_split_*.txt: 188-211 uA at 1.2 V,
    81-105 uA/V). i can be a SPICE expression of time (load steps)."""
    return f"Bring vreg 0 I={{{i} + {g}*(v(vreg)-{v0})}}\nCring vreg 0 {c}\n"


def build_dir(name):
    b = os.path.join(REPO, "build", "reg", name)
    os.makedirs(b, exist_ok=True)
    txt = open(os.path.join(REPO, ".spiceinit")).read()
    open(os.path.join(b, ".spiceinit"), "w").write(re.sub(r"set num_threads=\d+", "set num_threads=1", txt))
    return b


def run(bdir, decks):
    """decks: list of (name, text), run one at a time (one ngspice on the Mac). Returns {name: log}."""
    logs = {}
    ng = shutil.which("ngspice") or "/foss/tools/bin/ngspice"
    for name, text in decks:
        open(os.path.join(bdir, name + ".spice"), "w").write(text)
        t0 = time.time()
        p = subprocess.run([ng, "-b", name + ".spice"], cwd=bdir, capture_output=True, text=True)
        log = p.stdout + p.stderr
        open(os.path.join(bdir, name + ".log"), "w").write(log)
        low = log.lower()
        for bad in ("singular", "timestep too small", "no convergence"):
            if bad in low:
                print(f"WARNING {name}: {bad}")
        print(f"  [{name}: {time.time() - t0:.1f} s]", file=sys.stderr)
        logs[name] = log
    return logs


def grab(log, key):
    out = []
    for line in log.splitlines():
        p = line.split()
        if p and p[0] == key:
            try:
                out.append([float(x) for x in p[1:]])
            except ValueError:
                pass
    return out
