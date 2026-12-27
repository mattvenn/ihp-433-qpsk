#!/usr/bin/env python3
"""Shared netlists, runner and measurements for the bias-reference comparison (sim/bias/).

Two candidate references for the ring's coarse current DAC, each ending in the same output stage:
  A  constant-gm (beta multiplier, K = 4) whose resistor is rsil + rppd in series (cgm_rmix.py)
  B  constant-gm with rppd (PTAT, rises with temperature) plus a VGS/rppd loop (CTAT, falls), summed (ptat_ctat.py)
Output stage (common to both): the reference's PMOS copy (IREF, 20 uA at tt 27 C) into an NMOS diode MD (2 x 10/1 um),
an optional RC filter (rhigh + ideal C) to the gate of MO (22 x 10/1 um, ratio N = 11), MO's drain held at 0.4 V by
Vo (stands in for the ring's vg node; the vg headroom question is separate). i(Vo) is the DAC current, about 220 uA.
For ring frequency, an ideal current-controlled current source copies i(Vo) into the ideal-source ring of
sim/vco/ring_sensitivity.py (NMOS 2.5/0.13, PMOS 5/0.13 um, 2 fF per node, 100 fF on vg).

Run limits (2026-12-09): at most 2 ngspice processes at once, num_threads=1 in this folder's .spiceinit copy.
"""
import os
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RESULTS = os.path.join(REPO, "sim", "bias", "results")
IMG = os.path.join(REPO, "docs", "img")
MAXPAR = int(os.environ.get("MAXPAR", 2))
NGSPICE = "/foss/tools/bin/ngspice"
NG_LIVE = os.environ.get("NG_LIVE", "")   # e.g. NG_LIVE=10e-12: run through tools/ng_live.py with this live-file grid (s)
NG_LIVE_PY = os.path.join(REPO, "tools", "ng_live.py")


def build_dir(name):
    b = os.path.join(REPO, "build", "bias", name)
    os.makedirs(b, exist_ok=True)
    txt = open(os.path.join(REPO, ".spiceinit")).read()
    txt = re.sub(r"set num_threads=\d+", "set num_threads=1", txt)
    open(os.path.join(b, ".spiceinit"), "w").write(txt)
    return b


def run(bdir, decks):
    """decks: list of (name, text). Runs at most MAXPAR at once. Returns {name: log}."""
    for name, text in decks:
        open(os.path.join(bdir, name + ".spice"), "w").write(text)

    def one(name):
        if NG_LIVE:   # live progress (tools/ng_live.py): <name>.live.raw grows as the run goes; read it with tools/rawlive.py
            subprocess.run(["python3", NG_LIVE_PY, name + ".spice", "--live", name + ".live.raw", "--log", name + ".log",
                            "--dt", NG_LIVE], cwd=bdir, capture_output=True, text=True)
            return name, open(os.path.join(bdir, name + ".log")).read()
        p = subprocess.run([NGSPICE, "-b", name + ".spice"], cwd=bdir, capture_output=True, text=True)
        log = p.stdout + p.stderr
        open(os.path.join(bdir, name + ".log"), "w").write(log)
        return name, log

    with ThreadPoolExecutor(MAXPAR) as ex:
        logs = dict(ex.map(one, [n for n, _ in decks]))
    for n, log in logs.items():
        low = log.lower()
        if "singular" in low or "no convergence" in low or "timestep too small" in low:
            print(f"WARNING {n}: " + ("singular" if "singular" in low else "convergence problem"))
    return logs


def grab(log, key):
    """Lines 'key a b c' echoed by the deck -> list of float lists."""
    out = []
    for line in log.splitlines():
        p = line.split()
        if p and p[0] == key:
            out.append([float(x) for x in p[1:]])
    return out


# ---------------------------------------------------------------- devices
WF = 2.0   # finger width (um): every device wider than this is built from WF fingers (m = W / WF, may be fractional)
# Why: with ng=1 the lv models do not scale with width: a single NMOS finger of 32 um carries 1.87 x the current per um
# of 2 um fingers, and a single PMOS finger wider than about 16 um carries less current than an 8 um one
# (build/bias/wtest, 2026-12-09). Fingers of one width keep mirror ratios linear, as a layout would.


def _fing(w, m):
    return (WF, m * w / WF) if w > WF else (w, m)


# MC_EXPAND=1: every finger its own instance (m = 1). The PDK draws its W / L mismatch (dw 4 nm, dl 2 nm) once per
# instance without dividing by m (Vth and mobility do scale with m), so one m = 160 instance makes the whole device's
# W / L error common: far too pessimistic for Monte Carlo. A fractional m adds one narrower finger.
MC_EXPAND = os.environ.get("MC_EXPAND") == "1"


def dev(name, d, g, s, b, model, w, l, m):
    if not (MC_EXPAND and m > 1):
        return f"X{name} {d} {g} {s} {b} {model} w={w}u l={l}u ng=1 m={m:g}\n"
    n, frac = int(m + 1e-9), m - int(m + 1e-9)
    out = "".join(f"X{name}_f{i} {d} {g} {s} {b} {model} w={w}u l={l}u ng=1 m=1\n" for i in range(n))
    if frac * w > 0.15:                      # min width 0.15 um; a smaller remainder is dropped
        out += f"X{name}_fr {d} {g} {s} {b} {model} w={frac * w:.4f}u l={l}u ng=1 m=1\n"
    return out


def nm(name, d, g, s, w, l, m=1, b="0"):
    w, m = _fing(w, m)
    return dev(name, d, g, s, b, "sg13_lv_nmos", w, l, m)


def pm(name, d, g, s, w, l, m=1, b="vdd"):
    w, m = _fing(w, m)
    return dev(name, d, g, s, b, "sg13_lv_pmos", w, l, m)


def res(name, a, b, typ, w, l):
    return f"X{name} {a} {b} 0 {typ} w={w}e-6 l={l}e-6\n"


# ---------------------------------------------------------------- reference A: constant-gm with rsil + rppd
A_DEF = dict(wn=4.0, ln=4.0, k=4, wp=16.0, lp=4.0, rw=0.5, lsil=0.0, lppd=0.0, mout=1.0)


def ref_A(p):
    """Beta multiplier: MN1 diode (n1), MN2 = K x MN1 with source resistor, PMOS mirror (MP2 diode at n2),
    start-up MS1-MS3, output copy MP3 into node vb. Resistor: rsil (lsil) then rppd (lppd), both width rw."""
    q = dict(A_DEF, **p)
    s = nm("MN1", "n1", "n1", "0", q["wn"], q["ln"])
    s += nm("MN2", "n2", "n1", "nr", q["wn"], q["ln"], q["k"])
    s += pm("MP1", "n1", "n2", "vdd", q["wp"], q["lp"])
    s += pm("MP2", "n2", "n2", "vdd", q["wp"], q["lp"])
    s += pm("MP3", "vb", "n2", "vdd", q["wp"] * q["mout"], q["lp"])
    mid = "nrm" if q["lppd"] > 0 and q["lsil"] > 0 else ("0" if q["lppd"] <= 0 else "nr")
    if q["lsil"] > 0:
        s += res("RS", "nr", mid, "rsil", q["rw"], q["lsil"])
    if q["lppd"] > 0:
        s += res("RP", mid, "0", "rppd", q["rw"], q["lppd"])
    # start-up: x high while n1 is low -> MS3 pulls current out of the PMOS diode n2 into n1
    s += pm("MS1", "x", "0", "vdd", 0.15, 40)
    s += nm("MS2", "x", "n1", "0", 4, 0.13)
    s += nm("MS3", "n2", "x", "n1", 0.5, 0.13)
    return s


# ---------------------------------------------------------------- reference A-p: PMOS-input constant-gm, rsil + rppd
AP_DEF = dict(wp=16.0, lp=4.0, k=4, wn=8.0, ln=8.0, rw=0.5, lsil=0.0, lppd=0.0)


def ref_Ap(p):
    """Beta multiplier turned over: MP1 diode (p1), MP2 = K x MP1 in its own n-well (bulk = source pr) with the
    resistor from VDD to pr, NMOS mirror (MN2 diode at p2, MN1 drain p1). No body effect on the degenerated device.
    Start-up MS1-MS3: x high while p2 is low -> MS3 pulls the PMOS diode p1 down. Output copy MP3 (= MP1) into vb."""
    q = dict(AP_DEF, **p)
    s = pm("MP1", "p1", "p1", "vdd", q["wp"], q["lp"])
    s += pm("MP2", "p2", "p1", "pr", q["wp"], q["lp"], q["k"], b="pr")
    s += nm("MN1", "p1", "p2", "0", q["wn"], q["ln"])
    s += nm("MN2", "p2", "p2", "0", q["wn"], q["ln"])
    mid = "prm" if q["lppd"] > 0 and q["lsil"] > 0 else "vdd"
    if q["lsil"] > 0:
        s += res("RS", "pr", mid, "rsil", q["rw"], q["lsil"])
    if q["lppd"] > 0:
        s += res("RP", mid if q["lsil"] > 0 else "pr", "vdd", "rppd", q["rw"], q["lppd"])
    s += pm("MS1", "x", "0", "vdd", 0.15, 40)
    s += nm("MS2", "x", "p2", "0", 4, 0.13)
    s += nm("MS3", "p1", "x", "0", 0.5, 0.13)
    s += pm("MP3", "vb", "p1", "vdd", q["wp"], q["lp"])
    return s


def r_lengths(rtot, frac, rw=0.5):
    """Lengths (um) of rsil and rppd (width rw) for a total of rtot ohm with frac of it in rsil (sheet values
    7 / 260 ohm per square at res_typ; the contact heads are left out)."""
    return frac * rtot / (7.0 / rw), (1 - frac) * rtot / (260.0 / rw)


# ---------------------------------------------------------------- reference B: PTAT (cgm, rppd) + CTAT (VGS/rppd)
B_DEF = dict(wn=4.0, ln=4.0, k=4, wp=16.0, lp=4.0, rw=0.5, lppd=26.0,          # PTAT constant-gm
             wa=20.0, la=2.0, wb=20.0, lb=0.5, lc=60.0,                      # CTAT loop: MA, MB, R2 length
             ap=0.5, ac=0.5)                                                 # output copy weights (x wp)


def ref_B(p):
    q = dict(B_DEF, **p)
    s = nm("MN1", "n1", "n1", "0", q["wn"], q["ln"])
    s += nm("MN2", "n2", "n1", "nr", q["wn"], q["ln"], q["k"])
    s += pm("MP1", "n1", "n2", "vdd", q["wp"], q["lp"])
    s += pm("MP2", "n2", "n2", "vdd", q["wp"], q["lp"])
    s += res("RP", "nr", "0", "rppd", q["rw"], q["lppd"])
    s += pm("MS1", "x", "0", "vdd", 0.15, 40)
    s += nm("MS2", "x", "n1", "0", 4, 0.13)
    s += nm("MS3", "n2", "x", "n1", 0.5, 0.13)
    # CTAT loop: MA (gate xc across R2) drain yc; MB (gate yc) source xc, drain zc = PMOS diode; MPA copies into yc.
    # I = VGS(MA) / R2.
    s += nm("MA", "yc", "xc", "0", q["wa"], q["la"])
    s += nm("MB", "zc", "yc", "xc", q["wb"], q["lb"])
    s += res("RC", "xc", "0", "rppd", q["rw"], q["lc"])
    s += pm("MPB", "zc", "zc", "vdd", q["wp"], q["lp"])
    s += pm("MPA", "yc", "zc", "vdd", q["wp"], q["lp"])
    # start-up: sc high while yc is low -> MS6 pulls current out of the PMOS diode zc to ground (into xc it would
    # raise MA's gate and hold yc low: a latched wrong state)
    s += pm("MS4", "sc", "0", "vdd", 0.15, 40)
    s += nm("MS5", "sc", "yc", "0", 4, 0.13)
    s += nm("MS6", "zc", "sc", "0", 0.5, 0.13)
    # summing copies into vb (weights as fractions of the unit PMOS width)
    if q["ap"] > 0:
        s += pm("MP3", "vb", "n2", "vdd", q["wp"] * q["ap"], q["lp"])
    if q["ac"] > 0:
        s += pm("MP4", "vb", "zc", "vdd", q["wp"] * q["ac"], q["lp"])
    return s


# ---------------------------------------------------------------- output stage, ring
def out_stage(filt=False, rf_l=60.0, cf=10e-12, ideal_ref=None):
    """MD diode at vb, optional rhigh (w 0.5 um, length rf_l) + C to vbf, MO (N = 11) into Vo at 0.4 V.
    ideal_ref: replace the reference by an ideal (noiseless) current source of that value into vb."""
    s = ""
    if ideal_ref is not None:
        s += f"Iideal vdd vb {ideal_ref}\n"
    s += nm("MD", "vb", "vb", "0", 10, 1, 2)
    g = "vb"
    if filt:
        s += res("RF", "vb", "vbf", "rhigh", 0.5, rf_l) + f"CF vbf 0 {cf}\n"
        g = "vbf"
    s += nm("MO", "vo", g, "0", 10, 1, 22)
    s += "Vo vo 0 0.4\n"
    return s


RING = """Fring vg 0 Vo -1
Cvg vg 0 100f
.subckt inv in out vdd vg
XMN out in vg  0   sg13_lv_nmos w=2.5u l=0.13u ng=1
XMP out in vdd vdd sg13_lv_pmos w=5u l=0.13u ng=1
Cw  out 0 2f
.ends
X1 n1r n2r vdd vg inv
X2 n2r n3r vdd vg inv
X3 n3r n4r vdd vg inv
X4 n4r n5r vdd vg inv
X5 n5r n1r vdd vg inv
"""


def header(corner, res_corner="res_typ"):
    return f".lib cornerMOSlv.lib mos_{corner}\n.lib cornerRES.lib {res_corner}\n"


TS = 40e-9


def ring_deck(body, corner, temp, vdd=1.2, res_corner="res_typ", title="ring"):
    """Reference + output stage + ring: DC op of the bias, then the ring transient from a fixed start."""
    return f"""* {title} {corner} {temp} C
{header(corner, res_corner)}.temp {temp}
Vdd vdd 0 {vdd}
{body}{RING}.nodeset v(vg)=0.2
.ic v(n1r)=0 v(n2r)={vdd} v(n3r)=0 v(n4r)={vdd} v(n5r)=0
.control
op
let iop = i(Vo)
echo "OPI $&iop"
save v(n1r) v(vg)
tran 2p {TS}
wrdata {title}.dat v(n1r) v(vg)
.endc
.end
"""


def ring_freq(bdir, name):
    a = np.loadtxt(os.path.join(bdir, name + ".dat"))
    t, n1, vg = a[:, 0], a[:, 1], a[:, 3]
    late = t > TS / 2
    mid = (n1[late].min() + n1[late].max()) / 2
    k = np.where((n1[:-1] < mid) & (n1[1:] >= mid))[0]
    tc = t[k] + (mid - n1[k]) / (n1[k + 1] - n1[k]) * (t[k + 1] - t[k])
    tc = tc[tc > 10e-9]
    t0, t1 = tc[-11], tc[-1]
    w = (t >= t0) & (t <= t1)
    return 10 / (t1 - t0), np.trapezoid(vg[w], t[w]) / (t1 - t0)


def ideal_ring_deck(i0, corner, temp, name, vdd=1.2):
    """The ring alone, fed by an ideal current (for the tt f(I, T) map)."""
    body = f"Iset vo 0 {i0}\nVo vo 0 0\n"   # i(Vo) = -i0, as with MO
    return ring_deck(body, corner, temp, vdd, title=name)


def dc_deck(body, corner, temps, vdds=(1.2,), res_corner="res_typ", extra=""):
    """op at each temperature and supply; echoes 'DC T VDD i(Vo) v(vb) <extra probes>'."""
    probes = extra.split()
    ctl = ""
    for t in temps:
        for v in vdds:
            ctl += f"set temp={t}\nalter Vdd dc={v}\nop\n"
            ctl += f'echo "DC {t} {v} $&i(Vo) $&v(vb)' + "".join(f" $&{p}" for p in probes) + '"\n'
    return f"""* dc {corner}
{header(corner, res_corner)}Vdd vdd 0 1.2
{body}.control
{ctl}.endc
.end
"""


def startup_deck(body, corner, temp, tramp=10e-6, tstop=60e-6):
    return f"""* start-up {corner} {temp} C, VDD ramp 0 -> 1.2 V in {tramp*1e6:.0f} us
{header(corner)}.temp {temp}
Vdd vdd 0 PWL(0 0 {tramp} 1.2)
{body}.control
tran 20n {tstop} uic
wrdata startup.dat i(Vo)
meas tran iend FIND i(Vo) AT={tstop}
meas tran i30 FIND i(Vo) AT={tstop/2}
echo "SU $&iend $&i30"
.endc
.end
"""


def startup_op_deck(body, corner, temp):
    return f"""* op {corner} {temp}
{header(corner)}.temp {temp}
Vdd vdd 0 1.2
{body}.control
op
echo "SOP $&i(Vo)"
.endc
.end
"""


def noise_deck(body, corner, temp=27):
    """Output current noise of i(Vo): Hn turns i(Vo) into v(nout) 1 V/A (noiseless), noise referred to a dummy
    1 V source Vin."""
    return f"""* noise {corner} {temp}
{header(corner)}.temp {temp}
Vdd vdd 0 1.2 ac 0
Vin vin 0 0 ac 1
Rin vin 0 1
{body}Hn nout 0 Vo 1
.control
noise v(nout) Vin dec 20 1k 100meg
setplot noise1
wrdata noise.dat onoise_spectrum
.endc
.end
"""


def read_noise(bdir, name):
    a = np.loadtxt(os.path.join(bdir, name))
    return a[:, 0], a[:, 1]


def at(f, y, f0):
    return float(np.exp(np.interp(np.log(f0), np.log(f), np.log(y))))


class Timer:
    def __init__(self):
        self.t0 = time.time()

    def __str__(self):
        return f"{time.time() - self.t0:.0f} s"


# ---------------------------------------------------------------- ring model and the common characterisation
def ring_model():
    """Least-squares fit of the tt ring map: f = a + b I + c I^2 + d T + e I T (I in uA, T in C, f in Hz)."""
    import json
    rows = np.array(json.load(open(os.path.join(RESULTS, "ring_map.json"))))
    i, t, f = rows[:, 0] * 1e6, rows[:, 1], rows[:, 2]
    A = np.c_[np.ones_like(i), i, i**2, t, i * t]
    c = np.linalg.lstsq(A, f, rcond=None)[0]

    def model(I, T):
        I = np.asarray(I) * 1e6
        return c[0] + c[1] * I + c[2] * I**2 + c[3] * T + c[4] * I * T

    def kI(I, T):   # Hz per A
        return (c[1] + 2 * c[2] * I * 1e6 + c[4] * T) * 1e6
    return model, kI


VER_CASES = [("tt", 20), ("tt", 30), ("tt", 40), ("ss", 20), ("ss", 40), ("ff", 20), ("ff", 40)]
FILT_DEFAULT = dict(rf_l=60.0, cf=10e-12)   # rhigh 0.5 x 60 um (about 163 kOhm) + 10 pF: corner about 100 kHz


def characterise(tag, body_fn, res_note=""):
    """body_fn(filt: bool) -> reference + output stage netlist. Runs the trimmed verification set and prints it.
    Returns a dict for the summary and figures."""
    tm = Timer()
    b = build_dir(tag)
    out = {}
    # 1. ring frequency with the real reference feeding it (no filter: DC is the same)
    decks = [(f"ring_{c}_{t}", ring_deck(body_fn(False), c, t, title=f"ring_{c}_{t}")) for c, t in VER_CASES]
    logs = run(b, decks)
    ring = {}
    for c, t in VER_CASES:
        n = f"ring_{c}_{t}"
        f, vg = ring_freq(b, n)
        i = -grab(logs[n], "OPI")[0][0]
        ring[(c, t)] = (f, vg, i)
    out["ring"] = ring
    out["t_ring"] = str(tm)
    # 2. supply, tt 30 C
    d = dc_deck(body_fn(False), "tt", [30], vdds=(1.14, 1.2, 1.26))
    r = grab(run(b, [("supply", d)])["supply"], "DC")
    out["supply"] = [(x[1], -x[2]) for x in r]
    # 3. start-up, tt 30 C, with the filter in place
    lg = run(b, [("startup", startup_deck(body_fn(True), "tt", 30)), ("startup_op", startup_op_deck(body_fn(True), "tt", 30))])
    su = grab(lg["startup"], "SU")
    sop = grab(lg["startup_op"], "SOP")
    out["startup"] = (-su[0][0], -su[0][1], -sop[0][0]) if su and sop else None
    a = np.loadtxt(os.path.join(b, "startup.dat"))
    out["startup_wave"] = (a[:, 0], -a[:, 1])
    # 4. noise, tt 30 C, without and with the filter
    nz = {}
    for k, filt in (("nofilt", False), ("filt", True)):
        nb = build_dir(f"{tag}_noise_{k}")
        run(nb, [("noise", noise_deck(body_fn(filt), "tt", 30))])
        nz[k] = read_noise(nb, "noise.dat")
    out["noise"] = nz
    out["t_total"] = str(tm)
    return out


_BASE = {}


def baseline_noise():
    """Output stage alone with an ideal, noiseless 20 uA reference (what the DAC mirror adds by itself)."""
    if not _BASE:
        for k, filt in (("nofilt", False), ("filt", True)):
            nb = build_dir(f"base_noise_{k}")
            body = out_stage(filt, ideal_ref=20e-6, **(FILT_DEFAULT if filt else {}))
            run(nb, [("noise", noise_deck(body, "tt", 30))])
            _BASE[k] = read_noise(nb, "noise.dat")
    return _BASE


def report(name, o, kI_hz_per_a):
    """Print the characterisation in plain tables."""
    ring = o["ring"]
    print(f"\n== {name}: ring frequency with the reference feeding it (ideal x1 copy of the 220 uA-scale DAC current) ==")
    print(f"{'corner':>6} {'T C':>4} {'I_DAC uA':>9} {'f MHz':>9} {'vg V':>7}")
    for (c, t), (f, vg, i) in ring.items():
        print(f"{c:>6} {t:4d} {i*1e6:9.2f} {f/1e6:9.2f} {vg:7.3f}")
    print(f"\n{'corner':>6} {'f(40)-f(20) MHz':>16} {'ppm/C':>7} {'bow MHz (f30 - mean of ends)':>30} {'I tc ppm/C':>11}")
    drift = {}
    for c in ("tt", "ss", "ff"):
        f20, f40 = ring[(c, 20)][0], ring[(c, 40)][0]
        i20, i40 = ring[(c, 20)][2], ring[(c, 40)][2]
        fm = ring[(c, 30)][0] if (c, 30) in ring else (f20 + f40) / 2
        bow = ring[(c, 30)][0] - (f20 + f40) / 2 if (c, 30) in ring else float("nan")
        drift[c] = (f40 - f20, (f40 - f20) / fm / 20 * 1e6, bow)
        print(f"{c:>6} {(f40-f20)/1e6:16.2f} {(f40-f20)/fm/20*1e6:7.0f} {bow/1e6:30.2f} {(i40-i20)/((i20+i40)/2)/20*1e6:11.0f}")
    o["drift"] = drift
    s = o["supply"]
    i0 = [x[1] for x in s if abs(x[0] - 1.2) < 1e-6][0]
    print("\nSupply, tt 30 C: " + ", ".join(f"{v:.2f} V {i*1e6:.2f} uA" for v, i in s))
    lo, hi = s[0][1], s[-1][1]
    print(f"  I_DAC change 1.14-1.26 V: {(hi-lo)/i0*100:+.2f} % ({(hi-lo)/0.12/i0*100:+.1f} %/V); "
          f"as ring frequency: {(hi-lo)*kI_hz_per_a/1e6:+.1f} MHz over the 0.12 V")
    o["supply_pct"] = (hi - lo) / i0 * 100
    o["supply_mhz"] = (hi - lo) * kI_hz_per_a / 1e6
    su = o["startup"]
    if su:
        ok = abs(su[0] - su[2]) / su[2] < 0.01
        print(f"\nStart-up, tt 30 C, VDD 0 -> 1.2 V in 10 us, filter in: I_DAC at 60 us {su[0]*1e6:.2f} uA, at 30 us "
              f"{su[1]*1e6:.2f} uA, DC op {su[2]*1e6:.2f} uA -> {'OK' if ok else 'FAIL'}")
        o["startup_ok"] = ok
    base = baseline_noise()
    print(f"\nOutput current noise, tt 30 C (A/rtHz), and as ring FM noise at {kI_hz_per_a/1e12:.2f} MHz/uA:")
    print(f"{'case':>28} {'1 MHz':>10} {'10 MHz':>10} {'FM 1 MHz Hz/rtHz':>17} {'FM 10 MHz':>10} {'L(1M) dBc/Hz':>13} {'L(10M)':>8}")
    o["noise_pts"] = {}
    for lab, (fr, v) in (("reference, no filter", o["noise"]["nofilt"]), ("reference, RC filter", o["noise"]["filt"]),
                         ("ideal reference, no filter", base["nofilt"]), ("ideal reference, RC filter", base["filt"])):
        n1, n10 = at(fr, v, 1e6), at(fr, v, 1e7)
        fm1, fm10 = n1 * kI_hz_per_a, n10 * kI_hz_per_a
        L1 = 10 * np.log10(fm1**2 / (2 * 1e6**2))
        L10 = 10 * np.log10(fm10**2 / (2 * 1e7**2))
        o["noise_pts"][lab] = (n1, n10, fm1, fm10, L1, L10)
        print(f"{lab:>28} {n1:10.3e} {n10:10.3e} {fm1:17.1f} {fm10:10.1f} {L1:13.1f} {L10:8.1f}")
    print(f"\nrun time: ring transients {o['t_ring']}, all {o['t_total']}")


def area(netlist):
    """Sum W*L*m of transistors and w*l of resistors in a netlist (um^2), and counts."""
    at_, ar, nt, nr = 0.0, 0.0, 0, 0
    for line in netlist.splitlines():
        p = line.split()
        if not p or not p[0].startswith("X"):
            continue
        kv = dict(x.split("=") for x in p if "=" in x)
        if "sg13_lv" in line:
            w = float(kv["w"].rstrip("u")); l = float(kv["l"].rstrip("u")); m = float(kv.get("m", 1))
            at_ += w * l * m; nt += 1
        elif any(r in p for r in ("rsil", "rppd", "rhigh")):
            ar += float(kv["w"]) * float(kv["l"]) * 1e12; nr += 1
    return nt, nr, at_, ar


# ---------------------------------------------------------------- corner sets (shared by every bench)
PVT_CORNERS = ("ss", "tt", "ff", "sf", "fs")
PVT_VDDS = (1.16, 1.2, 1.23)          # regulator 1.2 V +-2 % minus about 15 mV of TT power-network drop, rounded out
                                      # (Matt, 2026-12-23; was 1.14 / 1.26 = +-5 % until night 1)
PVT_TEMPS = (20, 40)                  # bench use, room temperature (CLAUDE.md)


def pvt(spec, vdd=1.2, temp=27):
    """Corner list from a spec: 'full' (5 MOS corners x 1.14 / 1.2 / 1.26 V x 20 / 40 C), a bare corner name
    ('tt': at vdd, temp), or explicit 'ss@1.10@40'; comma separated, in order, duplicates dropped.
    Returns [(corner, vdd, temp)]. VAPWR, where a bench uses it, scales with VDD (3.3 * v / 1.2): both rails low or high
    together; the rails swept separately is not covered here."""
    out = []
    for tok in spec.split(","):
        tok = tok.strip()
        if not tok:
            continue
        if tok == "full":
            out += [(c, v, t) for c in PVT_CORNERS for v in PVT_VDDS for t in PVT_TEMPS]
        elif "@" in tok:
            c, v, t = tok.split("@")
            out.append((c, float(v), float(t)))
        else:
            out.append((tok, vdd, temp))
    seen, res_ = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            res_.append(x)
    return res_


def pvt_name(c, v, t):
    return f"{c}_{v:.2f}_{t:g}"
