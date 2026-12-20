#!/usr/bin/env python3
"""Ring phase noise by the impulse sensitivity function (ISF, Hajimiri & Lee, JSSC 1998), ported from the GF180 radio
(gf-433-oscillator sim/pn/isf.py and cfed_noise.py) to the IHP SG13G2 ring with its real feed. ngspice has no
PSS / pnoise and no device noise in transient, so the noise is assembled from four kinds of run:

  A. reference transients: f0, power, mid-swing level, average vg; and, by central differences, the frequency
     sensitivities K_I = df/dI (a small DC current sunk from vg, as extra feed current), K_vdd = df/dVDD (whole
     circuit, bias reference included) and K_vctrl = df/dVctrl (fine leg).
  B. ISF: inject a small charge dq into ring node n3r at M phases across one period; the permanent shift of a later
     n1r edge (crossing at mid-swing) gives g(phi) = dphi/dq (= Gamma / q_max), in rad/C. Two sets, because the
     NMOS sources sit on vg, a shared node of the ring: charge from ground (the PMOS noise path, VDD = AC ground)
     also ends up on vg and shifts every stage (on the flat-low phases g = -2 pi K_I, the vg path alone), while the
     NMOS noise current flows between the node and vg and adds no net charge, so its ISF is taken with the charge
     drawn from vg. Without this split the ring NMOS terms would repeat the feed term.
  C. ring device noise: .noise of one inverter's NMOS (source on vg) and PMOS with the drain at mid-swing ->
     drain current PSD S_i(f) = white + flicker. Two gate biases: "on" (gate at the far rail of the swing, the
     device driving the transition; used for the total) and "sw" (gate = drain = mid-swing; reported).
  D. feed: .noise of the whole feed (bias reference B, vb / vbb filters, DAC bits, base, fine leg) into vg held at
     its average voltage -> sink-current PSD S_I(f), split per device by ngspice's per-generator output; and an AC
     run VDD -> feed current H(f), so the supply term follows the filters.
  combine (one-sided PSDs; L(f) = S_phi / 2):
     S_phi = 5 * sum_{N,P} [ rms(g_x)^2 S_w,x + mean(g_x)^2 S_fl,x(f) ] / (2 pi f)^2          ring devices
           + K_I^2 S_I(f) / f^2                                                               feed current noise
           + K_vctrl^2 4kT R_VCTRL / f^2                                                      Vctrl (assumed)
           + |K_vdd,ring + K_I H(f)|^2 S_VDD / f^2                                            VDD (assumed)
     g_x = g where device x conducts (node rising -> PMOS, falling -> NMOS, sampled just before the pulse).
     K_vdd,ring = K_vdd - K_I H(0): the ring's own supply sensitivity with the feed current held.
  This is the GF180 project's normalisation. Hajimiri's paper form, L = Gamma_rms^2 / q_max^2 S_i / (4 dw^2), is
  3 dB lower for the same numbers; the form here follows from phi = int g(t) i(t) dt with one-sided S_i.

Circuit (no redesign): sim/bias/biaslib.py RING (5 inverters, NMOS 2.5/0.13, PMOS 5/0.13, 2 fF per node, Cvg 100 fF)
fed from sim/dac/bias_dac_ring.py circuit(ac=12, code=16) with the 2026-12-19 filters (sim/dac/vbf_settling.py,
STATUS.md "Filters"): vb -> vbf rhigh 0.5 x 31 um (about 100 kOhm) + C_f NMOS 10/10 um x 11 (gate on vbf); bits' gates
on vbf (on) or ground (off); vbb -> vbbf rhigh 0.5 x 114 um (about 370 kOhm) to the base gate, MDB on vb's side.
Fine leg as sim/fine/fine_leg_full.py (rppd 0.5 x 14 um), Vctrl = 0.61 V (middle of the tt window).

Assumptions: R_VCTRL = 100 kOhm (thermal only) for the loop filter's noise on Vctrl, the loop filter isn't designed
yet; S_VDD = (100 nV/rtHz)^2 white on VDD (both as the GF180 script). tt, 27 C, 1.2 V, res_typ. Schematic only.

Usage (repo root):  tools/osic-mac python3 sim/pn/isf.py [--m 30] [--fresh]
Writes build/pn/ring/ (decks, logs, isf.csv, stage json caches), sim/pn/results/ring_pn.txt and .json,
docs/img/ring_pn.png. Stage results are cached in build/pn/ring/; --fresh re-runs every simulation.
At most MAXPAR = 2 ngspice processes at once, each with num_threads = 1.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
from biaslib import header, nm, pm, res  # noqa: E402
import biaslib  # noqa: E402

BUILD = os.path.join(REPO, "build", "pn", "ring")
RESULTS = os.path.join(REPO, "sim", "pn", "results")
IMG = os.path.join(REPO, "docs", "img")
MAXPAR = 2
VDD, TEMP, CORNER = 1.2, 27, "tt"
CODE, AC, VCTRL = 16, 12, 0.61
KT = 1.380649e-23 * (273.15 + TEMP)
R_VCTRL = 100e3              # assumed loop-filter resistance seen by Vctrl (thermal noise only)
S_VDD = (100e-9) ** 2        # assumed VDD noise, V^2/Hz, white
NODES = 5
INJ, OUT = "n3r", "n1r"
TSTOP_A, TD_A = 21e-9, 8e-9   # stage A: measure 20 periods after TD_A
TSTEP_A, TSTEP = "1p", "0.5p"  # max time step: stage A, ISF (stage B)

RING = biaslib.RING.replace("Fring vg 0 Vo -1\n", "")


# ---------------------------------------------------------------- netlist
def feed(code=CODE, ac=AC, hold=None):
    """Bias reference B + filters + coarse DAC + base + fine leg, drains on vg. From sim/dac/bias_dac_ring.py
    circuit(ac, code) (copied: that script runs its sweep on import) with the 2026-12-19 filters added.
    hold = (vbf, vbbf): transient decks only. The filtered gate nodes are held by ideal sources at their DC values
    instead of R + C. Why: the ring's start-up step on vg couples through the DAC devices' gate-drain capacitance
    onto the filter nodes (+10 mV on vbf, +43 mV on vbbf in a first run) and the 1-2 us RC holds that kick through
    the whole ns-long run (2.48 GHz instead of about 1.72). At the ring frequency both nodes are AC ground anyway;
    their low-frequency noise and supply paths are taken from the stage D .noise / .ac, which has the real R + C."""
    s = nm("MN1", "n1", "n1", "0", 2, 4) + nm("MN2", "n2", "n1", "nr", 2, 4, m=4) + res("R1", "nr", "0", "rppd", 0.5, 96)
    s += pm("MP1", "n1", "n2", "vdd", 2, 4, m=2) + pm("MP2", "n2", "n2", "vdd", 2, 4, m=2)
    s += pm("MS1", "x", "0", "vdd", 0.15, 40) + nm("MS2", "x", "n1", "0", 4, 0.13) + nm("MS3", "n2", "x", "n1", 0.5, 0.13)
    s += nm("MA", "yc", "xc", "0", 20, 1) + nm("MB", "zc", "yc", "xc", 20, 0.5) + res("RC", "xc", "0", "rppd", 0.5, 175)
    s += pm("MPB", "zc", "zc", "vdd", 2, 4, m=2) + pm("MPA", "yc", "zc", "vdd", 2, 4, m=2)
    s += pm("MS4", "sc", "0", "vdd", 0.15, 40) + nm("MS5", "sc", "yc", "0", 4, 0.13) + nm("MS6", "zc", "sc", "0", 0.5, 0.13)
    for tag, node in (("A", "vb"), ("B", "vbb")):
        s += pm(f"MCP{tag}", node, "n2", "vdd", 2, 4, m=13) + pm(f"MCC{tag}", node, "zc", "vdd", 2, 4, m=ac)
    s += nm("MD", "vb", "vb", "0", 2, 5, m=56) + nm("MDB", "vbb", "vbb", "0", 2, 2, m=18)
    # filters (Matt, 2026-12-19)
    if hold:
        s += f"Vholdf vbf 0 {hold[0]:.6f}\nVholdb vbbf 0 {hold[1]:.6f}\n"
    else:
        s += res("RF", "vb", "vbf", "rhigh", 0.5, 31)
        s += "XCF 0 vbf 0 0 sg13_lv_nmos w=10u l=10u ng=1 m=11\n"
        s += res("RB", "vbb", "vbbf", "rhigh", 0.5, RB_L)
        if CBB_M:
            s += f"XCBB 0 vbbf 0 0 sg13_lv_nmos w=10u l=10u ng=1 m={CBB_M}\n"
    for j in range(6):
        g = "vbf" if (code >> j) & 1 else "0"
        s += nm(f"MBIT{j}", "vg", g, "0", 2, 5, m=4 * (1 << j))
    s += nm("MBASE", "vg", "vbbf", "0", 2, 2, m=120)
    # fine leg (sim/fine/fine_leg_full.py, rppd 0.5 x 14 um)
    s += f"Vc vc 0 {VCTRL}\n"
    s += "XFM1 fd vc fs 0 sg13_lv_nmos w=2u l=0.5u ng=1\nXFR fs 0 0 rppd w=0.5e-6 l=14e-6\n"
    s += "XFPD fd fd vdd vdd sg13_lv_pmos w=2u l=0.5u ng=1 m=10\nXFPC fm fd vdd vdd sg13_lv_pmos w=2u l=0.5u ng=1 m=1\n"
    s += "XFND fm fm 0 0 sg13_lv_nmos w=2u l=0.5u ng=1\nXFNO vg fm 0 0 sg13_lv_nmos w=2u l=0.5u ng=1\n"
    return s


GROUPS = [  # contributor groups of the feed (top-level instance names, lower case)
    ("bias reference B (core + copies + MD/MDB)", r"x(mn1|mn2|r1|mp1|mp2|ms\d|ma|mb|rc|mpb|mpa|mcp[ab]|mcc[ab]|md|mdb)$"),
    ("R_f vb->vbf (100 kOhm)", r"xrf$"),
    ("C_f / C_bb MOS caps", r"x(cf|cbb)$"),
    ("R vbb->base", r"xrb$"),
    ("DAC bit legs", r"xmbit\d$"),
    ("base leg", r"xmbase$"),
    ("fine leg", r"xf(m1|r|pd|pc|nd|no)$"),
]


HOLD = None   # (vbf, vbbf) DC values, set by dc_op()
RB_L, CBB_M, TAG, WP = 114.0, 0, "", 5.0   # base filter: rhigh 0.5 x RB_L um, extra NMOS cap 10/10 um x CBB_M (--rbl, --cbbm)


def dc_op():
    """DC of the feed alone (vg held at 0.29 V): vb = vbf and vbb = vbbf (no DC current in the filters)."""
    global HOLD
    d = f"""* feed op
{header(CORNER)}.temp {TEMP}
Vdd vdd 0 {VDD}
{feed()}Vhold vg 0 0.29
.control
op
echo "OPDC $&v(vbf) $&v(vbbf)"
quit
.endc
.end
"""
    m = re.search(r"^OPDC (\S+) (\S+)", run({"op_dc": d})["op_dc"], re.M)
    HOLD = (float(m.group(1)), float(m.group(2)))
    return HOLD


def deck_ring(name, extra_ctl="", extra_net="", tstop=TSTOP_A):
    return f"""* {name}: bias B + filters + DAC code {CODE} + fine leg (Vctrl {VCTRL}) + ring, {CORNER} {TEMP} C
{header(CORNER)}.temp {TEMP}
.options reltol=1e-5
Vdd vdd 0 {VDD}
{feed(hold=HOLD)}{RING}{extra_net}.nodeset v(vg)=0.29
.ic v(n1r)=0 v(n2r)={VDD} v(n3r)=0 v(n4r)={VDD} v(n5r)=0
.control
{extra_ctl}tran {TSTEP_A} {tstop}
meas tran amin MIN v({OUT}) FROM={TD_A} TO={tstop}
meas tran amax MAX v({OUT}) FROM={TD_A} TO={tstop}
let vth = (amin + amax) / 2
meas tran t1 WHEN v({OUT})=$&vth RISE=1 TD={TD_A}
meas tran t21 WHEN v({OUT})=$&vth RISE=21 TD={TD_A}
meas tran vga AVG v(vg) FROM=t1 TO=t21
meas tran idd AVG i(Vdd) FROM=t1 TO=t21
meas tran vbfa AVG v(vbf) FROM=t1 TO=t21
echo "A $&t1 $&t21 $&amin $&amax $&vga $&idd $&vbfa"
quit
.endc
.end
"""


# ---------------------------------------------------------------- runner
def setup():
    os.makedirs(BUILD, exist_ok=True)
    txt = open(os.path.join(REPO, ".spiceinit")).read()
    open(os.path.join(BUILD, ".spiceinit"), "w").write(re.sub(r"set num_threads=\d+", "set num_threads=1", txt))


def run(decks):
    """decks: {name: text}; at most MAXPAR ngspice at once. Returns {name: log}; warns on solver trouble."""
    for n, t in decks.items():
        open(os.path.join(BUILD, n + ".spice"), "w").write(t)

    def one(n):
        t0 = time.time()
        p = subprocess.run(["ngspice", "-b", n + ".spice"], cwd=BUILD, capture_output=True, text=True)
        log = p.stdout + p.stderr
        open(os.path.join(BUILD, n + ".log"), "w").write(log)
        print(f"  {n}: {time.time() - t0:.1f} s", flush=True)
        return n, log
    with ThreadPoolExecutor(MAXPAR) as ex:
        logs = dict(ex.map(one, list(decks)))
    for n, log in logs.items():
        low = log.lower()
        for bad in ("singular", "timestep too small", "no convergence"):
            if bad in low:
                print(f"WARNING {n}: {bad}")
    return logs


def cached(name, fresh, fn):
    path = os.path.join(BUILD, name + ".json")
    if not fresh and os.path.exists(path):
        return json.load(open(path))
    r = fn()
    json.dump(r, open(path, "w"), indent=1)
    return r


def parse_a(log):
    m = re.search(r"^A (\S+) (\S+) (\S+) (\S+) (\S+) (\S+) (\S+)$", log, re.M)
    if not m:
        sys.exit("stage A: no result line, see the log in " + BUILD)
    t1, t21, amin, amax, vga, idd, vbf = map(float, m.groups())
    return dict(f=20 / (t21 - t1), t1=t1, amin=amin, amax=amax, vg=vga, idd=-idd, vbf=vbf)


# ---------------------------------------------------------------- stage A
DI, DV, DVC = 1.5e-6, 0.02, 0.05


def stage_a():
    d = {"a_ref": deck_ring("ref"),
         "a_i_hi": deck_ring("i_hi", extra_net=f"Iinj vg 0 {DI}\n"),
         "a_i_lo": deck_ring("i_lo", extra_net=f"Iinj vg 0 {-DI}\n"),
         "a_vdd_hi": deck_ring("vdd_hi", f"alter Vdd dc={VDD + DV}\n"),
         "a_vdd_lo": deck_ring("vdd_lo", f"alter Vdd dc={VDD - DV}\n"),
         "a_vc_hi": deck_ring("vc_hi", f"alter Vc dc={VCTRL + DVC}\n"),
         "a_vc_lo": deck_ring("vc_lo", f"alter Vc dc={VCTRL - DVC}\n")}
    t0 = time.time()
    r = {k[2:]: parse_a(l) for k, l in run(d).items()}
    a = dict(r["ref"])
    a["T"] = 1 / a["f"]
    a["vmid"] = (a["amin"] + a["amax"]) / 2
    a["P"] = a["idd"] * VDD
    a["K_I"] = (r["i_hi"]["f"] - r["i_lo"]["f"]) / (2 * DI)
    a["K_vdd"] = (r["vdd_hi"]["f"] - r["vdd_lo"]["f"]) / (2 * DV)
    a["K_vctrl"] = (r["vc_hi"]["f"] - r["vc_lo"]["f"]) / (2 * DVC)
    a["runs"] = r
    a["hold"] = HOLD
    a["time_s"] = time.time() - t0
    return a


# ---------------------------------------------------------------- stage B: ISF
DQ_AMP = 0.2e-3    # A; 0.5 ps rise + 1 ps flat + 0.5 ps fall -> 0.3 fC (a few % of the node's charge swing)


def stage_b(a, m, src="0"):
    """src: the node the charge comes from. "0": ground -> n3r (PMOS noise: VDD to the node, VDD being AC ground).
    "vg": vg -> n3r (NMOS noise flows between the node and vg, so it adds no net charge to vg)."""
    T, vth = a["T"], a["vmid"]
    t0 = a["t1"]
    tmeas = t0 + 12 * T
    tstop = tmeas + 3 * T
    tw = tmeas - 0.3 * T
    dq = DQ_AMP * 1.5e-12
    chunks = [list(range(i, m, MAXPAR)) for i in range(MAXPAR)]
    decks = {}
    for c, js in enumerate(chunks):
        ctl = f"""tran {TSTEP} {tstop:.4e}
meas tran trf TRIG AT={tw:.9e} TARG v({OUT}) VAL={vth:.5f} RISE=1 TD={tw:.9e}
echo "REF $&trf"
destroy all
"""
        for j in js:
            td = t0 + j * T / m
            ctl += f"""alter @iinj[pulse] [ 0 {DQ_AMP} {td:.6e} 0.5p 0.5p 1p 1 ]
tran {TSTEP} {tstop:.4e}
meas tran tpf TRIG AT={tw:.9e} TARG v({OUT}) VAL={vth:.5f} RISE=1 TD={tw:.9e}
meas tran va FIND v({INJ}) AT={td - 3e-12:.6e}
meas tran vb FIND v({INJ}) AT={td:.6e}
echo "ISF {j} $&tpf $&va $&vb"
destroy all
"""
        d = deck_ring(f"isf chunk {c}", extra_net=f"Iinj {src} {INJ} PULSE(0 0 1 0.5p 0.5p 1p 1)\n")
        d = d[:d.index(".control")] + ".control\n" + ctl + "quit\n.endc\n.end\n"
        decks[f"b_isf_{src}_{c}"] = d
    t_0 = time.time()
    logs = run(decks)
    rows = []
    for l in logs.values():
        tr = tw + float(re.search(r"^REF (\S+)", l, re.M).group(1))
        for mm in re.finditer(r"^ISF (\d+) (\S+) (\S+) (\S+)", l, re.M):
            j = int(mm.group(1))
            tp, va, vb = map(float, mm.groups()[1:])
            dphi = -2 * math.pi * (tw + tp - tr) / T      # earlier edge = phase advance
            rows.append([j, j / m * 2 * math.pi, dphi / dq, va, vb])
    rows.sort()
    with open(os.path.join(BUILD, f"isf_{src}.csv"), "w") as f:
        f.write("j,phi,g_rad_per_C,v_before,v_at_td\n")
        f.writelines(f"{r[0]},{r[1]:.5f},{r[2]:.6e},{r[3]:.4f},{r[4]:.4f}\n" for r in rows)
    if len(rows) != m:
        sys.exit(f"stage B: {len(rows)} of {m} phases, see b_isf_*.log")
    return dict(rows=rows, time_s=time.time() - t_0, dq=dq)


# ---------------------------------------------------------------- stage C: ring device noise
SWEEP = "dec 20 1k 1G"


def stage_c(a):
    vmid, vg, lo = a["vmid"], a["vg"], a["amin"]
    decks = {}
    for dev in ("N", "P"):
        for bias in ("on", "sw"):
            if dev == "N":
                fet = "XD dd gg vg 0 sg13_lv_nmos w=2.5u l=0.13u ng=1\n"
                vgate = VDD if bias == "on" else vmid
            else:
                fet = f"XD dd gg vdd vdd sg13_lv_pmos w={WP:g}u l=0.13u ng=1\n"
                vgate = lo if bias == "on" else vmid
            decks[f"c_{dev}_{bias}"] = f"""* inverter {dev} {bias}
{header(CORNER)}.temp {TEMP}
Vdd vdd 0 {VDD}
Vvg vg 0 {vg}
Vgg gg 0 {vgate}
{fet}Vsn dd d 0
Vd d 0 {vmid} ac 1
Hs no 0 Vsn 1
.control
op
print i(Vsn)
noise v(no) Vd {SWEEP}
setplot noise1
wrdata c_{dev}_{bias}.dat onoise_spectrum
quit
.endc
.end
"""
    run(decks)
    out = {}
    for k in decks:
        x = np.loadtxt(os.path.join(BUILD, k + ".dat"))
        out[k[2:]] = [x[:, 0].tolist(), (x[:, 1] ** 2).tolist()]   # A^2/Hz (1 V/A)
    return out


# ---------------------------------------------------------------- stage D: feed noise and supply transfer
def read_raw_ascii(path):
    """ngspice ASCII raw file (one plot) -> {name: np.array}; names may contain spaces."""
    lines = open(path).read().split("\n")
    i = next(k for k, l in enumerate(lines) if l.startswith("No. Variables"))
    nv = int(lines[i].split(":")[1])
    npts = int(lines[i + 1].split(":")[1])
    j = next(k for k, l in enumerate(lines) if l.startswith("Variables:"))
    names = []
    for l in lines[j + 1:j + 1 + nv]:
        p = l.split("\t") if "\t" in l else l.split()
        p = [x for x in p if x != ""]
        names.append(" ".join(p[1:-1]))
    k = next(k for k, l in enumerate(lines) if l.startswith("Values:")) + 1
    vals = []
    for l in lines[k:]:
        for t in l.split():
            vals.append(t)
    data = np.zeros((npts, nv))
    it = iter(vals)
    for r in range(npts):
        next(it)                       # point index
        for c in range(nv):
            data[r, c] = float(next(it).split(",")[0])
    return {n: data[:, c] for c, n in enumerate(names)}


def stage_d(a):
    body = feed()
    d = f"""* feed noise into vg held at {a['vg']:.4f} V
{header(CORNER)}.temp {TEMP}
Vdd vdd 0 {VDD} ac 1
{body}Vhold vg 0 {a['vg']:.5f}
Hn no 0 Vhold 1
.control
op
echo "OP $&i(Vhold) $&i(Vdd) $&v(vb) $&v(vbf) $&v(vbb) $&v(vbbf) $&v(fm)"
noise v(no) Vdd {SWEEP} 1
setplot noise1
set filetype=ascii
write d_noise.raw all
ac {SWEEP}
wrdata d_ac.dat i(Vhold)
quit
.endc
.end
"""
    t0 = time.time()
    log = run({"d_feed": d})["d_feed"]
    op = [float(x) for x in re.search(r"^OP (.*)$", log, re.M).group(1).split()]
    raw = read_raw_ascii(os.path.join(BUILD, "d_noise.raw"))
    f = raw["frequency"]
    tot = raw["onoise_spectrum"] ** 2
    # per-instance totals: onoise_<inst> where other vectors are onoise_<inst>_<source>
    keys = [k for k in raw if k.startswith("onoise_") and k != "onoise_spectrum"]
    inst = [k for k in keys if any(o.startswith(k + "_") for o in keys)]
    inst += [k for k in keys if k not in inst and not any(k.startswith(i + "_") for i in inst)]
    groups = {g: np.zeros_like(f) for g, _ in GROUPS}
    groups["other"] = np.zeros_like(f)
    per = {}
    for k in inst:
        top = k[len("onoise_"):].split(".")[1]     # n.<top>.<inner>
        per[top] = per.get(top, 0) + raw[k] ** 2
    for top, s in per.items():
        for g, pat in GROUPS:
            if re.fullmatch(pat, top):
                groups[g] += s
                break
        else:
            groups["other"] += s
    acd = np.loadtxt(os.path.join(BUILD, "d_ac.dat"))
    H = -(acd[:, 1] + 1j * acd[:, 2])       # sink current per volt of VDD
    return dict(f=f.tolist(), total=tot.tolist(), groups={g: s.tolist() for g, s in groups.items()},
                per={k: float(np.exp(np.interp(np.log(1e6), np.log(f), np.log(v)))) for k, v in per.items() if v[0] > 0},
                sum_check=float((sum(groups.values()) / tot)[np.argmin(abs(f - 1e6))]),
                H_re=H.real.tolist(), H_im=H.imag.tolist(),
                op=dict(i_sink=-op[0], idd=-op[1], vb=op[2], vbf=op[3], vbb=op[4], vbbf=op[5], vfm=op[6]),
                time_s=time.time() - t0)


# ---------------------------------------------------------------- combine
def isf_stats(rows, rows_vg):
    """PMOS: ground-referred injection on rising phases; NMOS: vg-referred injection on falling phases."""
    gp = np.array([r[2] if r[4] >= r[3] else 0.0 for r in rows])
    gn = np.array([r[2] if r[4] < r[3] else 0.0 for r in rows_vg])
    g = np.array([r[2] for r in rows])
    return dict(P=dict(rms2=float(np.mean(gp ** 2)), dc=float(np.mean(gp))),
                N=dict(rms2=float(np.mean(gn ** 2)), dc=float(np.mean(gn))),
                all=dict(rms2=float(np.mean(g ** 2)), dc=float(np.mean(g)), max=float(np.max(abs(g)))))


def logi(fx, y, f):
    return np.exp(np.interp(np.log(f), np.log(fx), np.log(np.maximum(y, 1e-300))))


def combine(a, st, cdev, dfeed, f, bias="on"):
    w = 2 * np.pi * f
    terms = {}
    for dev in ("N", "P"):
        fx, s = map(np.array, cdev[f"{dev}_{bias}"])
        s_w = logi(fx, s, 100e6)                       # white level at 100 MHz
        s_fl = np.maximum(logi(fx, s, f) - s_w, 0.0)
        terms[f"ring {dev}MOS thermal"] = NODES * st[dev]["rms2"] * s_w / w ** 2 * np.ones_like(f)
        terms[f"ring {dev}MOS flicker"] = NODES * st[dev]["dc"] ** 2 * s_fl / w ** 2
    ff = np.array(dfeed["f"])
    for g, s in dfeed["groups"].items():
        s = np.array(s)
        if s.max() > 0:
            terms[f"feed: {g}"] = a["K_I"] ** 2 * logi(ff, s, f) / f ** 2
    terms["Vctrl (R 100 kOhm, assumed)"] = a["K_vctrl"] ** 2 * 4 * KT * R_VCTRL / f ** 2
    H = np.array(dfeed["H_re"]) + 1j * np.array(dfeed["H_im"])
    # K_vdd (stage A) has the filtered gates held: ring + fine leg + the DAC's drains. The filtered bias paths come
    # from H(f); its part left at 100 MHz (filters 1000 x down) is the fast part K_vdd already holds.
    h_fast = complex(np.interp(1e8, ff, H.real), np.interp(1e8, ff, H.imag))
    k_ring = a["K_vdd"]
    Hf = np.interp(f, ff, H.real) + 1j * np.interp(f, ff, H.imag) - h_fast
    terms["VDD (100 nV/rtHz, assumed)"] = abs(k_ring + a["K_I"] * Hf) ** 2 * S_VDD / f ** 2
    tot = sum(terms.values())
    return terms, tot, k_ring


def db(x):
    return 10 * np.log10(x / 2)      # S_phi -> L


def main():
    global RB_L, CBB_M, TAG, WP, RING
    ap = argparse.ArgumentParser()
    ap.add_argument("--m", type=int, default=30)
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--rbl", type=float, default=114.0, help="base filter rhigh length um (0.5 um wide)")
    ap.add_argument("--cbbm", type=int, default=0, help="extra NMOS cap 10/10 um x m on vbbf")
    ap.add_argument("--wp", type=float, default=5.0, help="ring PMOS width um")
    ap.add_argument("--tag", default="", help="suffix for result files and the stage C/D caches")
    o = ap.parse_args()
    RB_L, CBB_M, TAG, WP = o.rbl, o.cbbm, o.tag, o.wp
    RING = RING.replace("sg13_lv_pmos w=5u", f"sg13_lv_pmos w={WP:g}u")
    setup()
    tall = time.time()
    print("Stage A: reference and sensitivity transients", flush=True)
    print(f"  DC: vbf {dc_op()[0]:.4f} V, vbbf {HOLD[1]:.4f} V", flush=True)
    a = cached("stage_a" + TAG, o.fresh, stage_a)
    print(f"  f0 {a['f']/1e6:.2f} MHz, swing {a['amin']:.3f}-{a['amax']:.3f} V, vg {a['vg']:.3f} V, "
          f"I(VDD) {a['idd']*1e6:.1f} uA, K_I {a['K_I']/1e12:.3f} MHz/uA, K_vdd {a['K_vdd']/1e6:.1f} MHz/V, "
          f"K_vctrl {a['K_vctrl']/1e6:.1f} MHz/V ({a['time_s']:.0f} s)", flush=True)
    print(f"Stage B: ISF, M = {o.m}", flush=True)
    b = cached(f"stage_b_m{o.m}" + TAG, o.fresh, lambda: stage_b(a, o.m, "0"))
    bv = cached(f"stage_b_vg_m{o.m}" + TAG, o.fresh, lambda: stage_b(a, o.m, "vg"))
    st = isf_stats(b["rows"], bv["rows"])
    gv = np.array([r[2] for r in bv["rows"]])
    st["vg_ref"] = dict(rms2=float(np.mean(gv ** 2)), dc=float(np.mean(gv)))
    print("Stage C: inverter device noise", flush=True)
    c = cached("stage_c" + TAG, o.fresh, lambda: stage_c(a))
    print("Stage D: feed noise", flush=True)
    d = cached("stage_d" + TAG, o.fresh, lambda: stage_d(a))
    run_s = time.time() - tall

    f = np.logspace(3, 8, 201)
    terms, tot, k_ring = combine(a, st, c, d, f, "on")
    terms_sw, tot_sw, _ = combine(a, st, c, d, f, "sw")
    pts = [1e4, 1e5, 1e6, 1e7]
    idx = {p: int(np.argmin(abs(f - p))) for p in pts}
    p_ring = d["op"]["i_sink"] * VDD
    # hand estimate (Hajimiri, Limotyrakis & Lee, JSSC 1999, single-ended ring, thermal only):
    # L = 8/(3 eta) (kT / P) (V_DD / V_char) (f0 / df)^2, eta about 0.75-1, V_char = overdrive at mid-swing / gamma.
    # This ring runs between vg and VDD (0.91 V) with a small overdrive (NMOS VGS about 0.47 V at mid-swing, VT about
    # 0.4 V with body effect) and short-channel gamma about 1, so V_DD / V_char is large: take 2 (textbook) to 10.
    hand = {r: 10 * np.log10(8 * KT / (3 * 0.75 * p_ring) * r * (a["f"] / 1e6) ** 2) for r in (2, 10)}
    fom = {p: db(tot[idx[p]]) - 20 * np.log10(a["f"] / p) + 10 * np.log10(p_ring / 1e-3) for p in pts}
    thermal = terms["ring NMOS thermal"] + terms["ring PMOS thermal"]

    L = []
    L.append(f"Ring phase noise by the ISF method (sim/pn/isf.py), {CORNER}, {TEMP} C, {VDD} V, res_typ; "
             f"code {CODE}, Vctrl {VCTRL} V, M = {o.m}")
    L.append("Circuit: bias B (13 PTAT + 12 CTAT) -> MD / MDB -> R_f 100 kOhm + C_f 10 pF (vbf) / R " + f"{RB_L*1622/0.5/1e3:.0f} kOhm + {CBB_M} pF extra (vbbf) -> "
             "DAC bits + base + fine leg -> 5-stage ring. Schematic only.\n")
    L.append(f"f0 {a['f']/1e6:.2f} MHz; swing {a['amin']:.3f}-{a['amax']:.3f} V (mid {a['vmid']:.3f} V); vg {a['vg']:.3f} V; "
             f"vbf {d['op']['vbf']:.4f} V")
    L.append(f"Power: whole circuit {a['P']*1e3:.3f} mW (I(VDD) {a['idd']*1e6:.1f} uA); ring alone "
             f"{p_ring*1e3:.3f} mW (feed sink current {d['op']['i_sink']*1e6:.1f} uA)")
    L.append(f"Sensitivities: K_I {a['K_I']/1e12:.3f} MHz/uA; K_vctrl {a['K_vctrl']/1e6:.1f} MHz/V; K_vdd {a['K_vdd']/1e6:.0f} MHz/V "
             f"with the filtered gates held; through the filtered bias paths at 1 kHz {a['K_I']*(d['H_re'][0]-np.interp(1e8, d['f'], d['H_re']))/1e6:+.0f} MHz/V")
    L.append(f"ISF: dq {b['dq']*1e15:.2f} fC; g rms {math.sqrt(st['all']['rms2']):.3e} rad/C, max {st['all']['max']:.3e}, "
             f"mean {st['all']['dc']:.3e}; PMOS part rms2 {st['P']['rms2']:.3e} mean {st['P']['dc']:.3e}; "
             f"NMOS part (vg-referred) rms2 {st['N']['rms2']:.3e} mean {st['N']['dc']:.3e}")
    L.append(f"  Check: injection from ground on the flat-low phases ~ mean over j in 25..29,0,1 "
             f"{np.mean([r[2] for r in b['rows'] if r[0] in (25, 26, 27, 28, 29, 0, 1)]):.3e} rad/C vs -2 pi K_I "
             f"{-2*np.pi*a['K_I']:.3e} (charge into vg); vg-referred whole-period rms2 {st['vg_ref']['rms2']:.3e}")
    swn = {k: c[k][1][int(np.argmin(abs(np.array(c[k][0]) - 1e8)))] for k in c}
    L.append("Inverter drain-current noise at 100 MHz (A/rtHz): " +
             ", ".join(f"{k} {math.sqrt(v):.2e}" for k, v in swn.items()))
    L.append(f"Feed sink-current noise (A/rtHz): 1 MHz {math.sqrt(logi(np.array(d['f']), np.array(d['total']), 1e6)):.2e}, "
             f"10 MHz {math.sqrt(logi(np.array(d['f']), np.array(d['total']), 1e7)):.2e}; per-device sum / total at 1 MHz "
             f"{d['sum_check']:.3f}")
    L.append(f"Assumed: Vctrl noise 4kT x {R_VCTRL/1e3:.0f} kOhm (loop filter not designed); VDD "
             f"{math.sqrt(S_VDD)*1e9:.0f} nV/rtHz white.\n")
    L.append(f"{'offset':>8} {'L dBc/Hz':>9} {'L (sw bias)':>11} {'FOM dBc/Hz':>11}")
    for p in pts:
        L.append(f"{p:8.0e} {db(tot[idx[p]]):9.1f} {db(tot_sw[idx[p]]):11.1f} {fom[p]:11.1f}")
    L.append("\nContributors, L in dBc/Hz (each alone):")
    L.append(f"{'contributor':>45} " + " ".join(f"{p:>8.0e}" for p in pts))
    for k, v in sorted(terms.items(), key=lambda kv: -kv[1][idx[1e6]]):
        L.append(f"{k:>45} " + " ".join(f"{db(v[idx[p]]):8.1f}" for p in pts))
    L.append(f"{'total':>45} " + " ".join(f"{db(tot[idx[p]]):8.1f}" for p in pts))
    L.append(f"\nSanity: ring thermal floor alone at 1 MHz {db(thermal[idx[1e6]]):.1f} dBc/Hz, FOM "
             f"{db(thermal[idx[1e6]]) - 20*np.log10(a['f']/1e6) + 10*np.log10(p_ring/1e-3):.1f} dB; Hajimiri hand estimate "
             f"8kT/(3 eta P) (VDD/Vchar) (f0/df)^2 with eta 0.75, P = ring power, VDD/Vchar 2-10: {hand[2]:.1f} to {hand[10]:.1f} dBc/Hz "
             f"(the ISF form used here is 3 dB above Hajimiri's paper normalisation).")
    L.append("Top feed devices at 1 MHz (sink-current PSD, A/rtHz): " +
             ", ".join(f"{k} {math.sqrt(v):.2e}" for k, v in sorted(d["per"].items(), key=lambda kv: -kv[1])[:8]))
    L.append(f"\nSimulation time (2 ngspice at once, 1 thread each): stage A {a['time_s']:.0f} s (7 transients), "
             f"B {b['time_s'] + bv['time_s']:.0f} s (2 x {o.m} + 2 reference transients), C + D under 1 s; "
             f"this invocation {run_s:.0f} s (cached stages are not re-run)")
    txt = "\n".join(L)
    print(txt)
    os.makedirs(RESULTS, exist_ok=True)
    open(os.path.join(RESULTS, f"ring_pn{TAG}.txt"), "w").write(txt + "\n")
    json.dump(dict(f0=a["f"], A={k: v for k, v in a.items() if k != "runs"}, isf=st,
                   L={f"{p:g}": dict(total=float(db(tot[idx[p]])), **{k: float(db(v[idx[p]])) for k, v in terms.items()})
                      for p in pts},
                   assumptions=dict(R_vctrl=R_VCTRL, S_vdd=S_VDD, vctrl=VCTRL, code=CODE, m=o.m),
                   curve=dict(f=[float(x) for x in f], total=[float(x) for x in db(tot)],
                              **{k: [float(x) for x in db(v)] for k, v in terms.items()})),
              open(os.path.join(RESULTS, f"ring_pn{TAG}.json"), "w"), indent=1)
    plot(f, terms, tot, a)


def plot(f, terms, tot, a):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.semilogx(f, db(tot), color="black", lw=2.5, label="total")
    blue, orange = "#1f77b4", "#ff7f0e"
    z = np.zeros_like(f)
    pick = lambda *ks: sum((v for k, v in terms.items() if any(k.startswith(x) for x in ks)), z)
    lines = [("ring devices, thermal (N + P)", pick("ring NMOS thermal", "ring PMOS thermal"), blue, "-"),
             ("ring devices, flicker (N + P)", pick("ring NMOS flicker", "ring PMOS flicker"), blue, "--"),
             (f"feed: R vbb -> base gate ({RB_L*1622/0.5/1e6:.2g} MOhm, +{CBB_M} pF)", pick("feed: R vbb"), orange, "-"),
             ("feed: R_f vb -> vbf (100 kOhm)", pick("feed: R_f"), orange, "--"),
             ("feed: bias reference B", pick("feed: bias"), orange, ":"),
             ("feed: base leg, DAC bits, fine leg, C_f", pick("feed: base", "feed: DAC", "feed: fine", "feed: C_f"), orange, "-."),
             ("VDD, 100 nV/rtHz (assumed)", pick("VDD"), "black", ":"),
             ("Vctrl, 100 kOhm (assumed)", pick("Vctrl"), "black", "--")]
    for lab, v, col, ls in lines:
        ax.semilogx(f, db(np.maximum(v, 1e-30)), color=col, ls=ls, lw=1.5, label=lab)
    ax.set_xlim(1e3, 1e8)
    ax.set_ylim(-170, max(-40, np.ceil(db(tot).max() / 10) * 10))
    ax.set_xlabel("offset frequency (Hz)")
    ax.set_ylabel("L(f) (dBc/Hz)")
    ax.set_title(f"Ring phase noise (ISF), f0 {a['f']/1e6:.0f} MHz, tt 27 °C, 1.2 V, code {CODE}, Vctrl {VCTRL} V")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, f"ring_pn{TAG}.png"), dpi=150, facecolor="white")


if __name__ == "__main__":
    main()
