"""Clock-tap sizing sweep on the extracted ring_vco (Claude, 2026-12-29, for Matt's "sweep all of them and decide").
    MAXPAR=4 tools/osic-mac python3 sim/vco/tap_sweep.py <stage>      # stage: ss | corners | final
The netlist is layout/pex/ring_vco.spice (magic C only) edited per point:
  b1   B1 width scale (NMOS 0.5 / PMOS 1 um at 1; ad / as scale with it), L stays 0.13 um (the minimum)
  b2   B2 width scale (NMOS 2 / PMOS 4 um at 1)          r2   B2 P/N width ratio (2 as drawn)
  cc   Cc in fF (9 as drawn); the comb's bottom plate is scaled with it (about 1.5 fF on n1 and on g1 per 9 fF)
  rfb  RFB length scale (2 x 12 um at 1); its body caps scale with it
  b4b  B4b (the ck4 driver into the /4) width scale (NMOS 8 / PMOS 16 um at 1)
  par  scale on the extracted g1 and o1 parasitics (everything but Cc; 1.5 = +50 %, layout variation)
Load as the divider will see it: ck drives the first TSPC cell (the divider's extraction layout/pex/tspc23.spice, /2
mode, its own 1.2 V-class supply source so the tap current can be read) through an estimated 5 fF of wiring; ck4
drives the /4 (Matt's TSPC version, layout/pex/quad_div4.spice, ck pin 36.9 fF, same supply source as the /2) through
5 fF, 5 fF on each of its outputs. Ring fed by an ideal current: a first run at the corner's base current, then a second
at the current that gives 1.74 GHz (from the measured f and 6 MHz/uA). 100 fF on vg as ring_pex.py. Measured over
the last 10 ns of 30 ns: f(n1), ck peak to peak, /2 working (q full swing, one q period per two ck periods), ck rise /
fall (10-90 %), duty (VDD / 2), the same for ck4 and the /4, tap supply current (I(Vdd) - Itail). Results: sim/vco/results/tap_sweep_<stage>.txt.
TAP_PEX=<netlist> sweeps another extraction. The ss and corners stages of 2026-12-29 ran on the tap as first drawn
(B1 0.5 / 1 um, RFB 24 um; a copy is build/ring_dac/ring_vco_pex_before_b1.spice); the final stage on the fixed one
(B1 x3, RFB 12 um), whose knobs are then relative to the fix."""
import itertools
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(REPO, "build", "tap_sweep")
os.makedirs(B, exist_ok=True)
txt = open(os.path.join(REPO, ".spiceinit")).read()
open(os.path.join(B, ".spiceinit"), "w").write(re.sub(r"set num_threads=\d+", "set num_threads=1", txt))
PEX = os.environ.get("TAP_PEX", os.path.join(REPO, "layout", "pex", "ring_vco.spice"))
TSPC = os.path.join(REPO, "layout", "pex", "tspc23.spice")
QD4 = os.path.join(REPO, "layout", "pex", "quad_div4.spice")
MAXP = int(os.environ.get("MAXPAR", 4))
TARGET, SLOPE, TS = 1.74e9, 6e12, 30e-9
CORN = {"ss114": ("ss", 1.14, 40, 230e-6), "ss116": ("ss", 1.16, 40, 222e-6), "tt120": ("tt", 1.2, 27, 214e-6),
        "ff126": ("ff", 1.26, 27, 200e-6)}
BASE = dict(b1=1.0, b2=1.0, r2=2.0, cc=9.0, rfb=1.0, b4b=1.0, par=1.0)
U = {"f": 1e-15, "p": 1e-12, "a": 1e-18, "": 1.0}


def val(s):
    m = re.match(r"([\d.eE+-]+)([a-zA-Z]*)", s)
    return float(m.group(1)) * U[m.group(2)[:1].lower()]


def netlist(p):
    out = []
    for ln in open(PEX).read().splitlines():
        t = ln.split()
        if ln.startswith("X") and "sg13_lv_" in ln:
            d, g = t[1], t[2]
            k = None
            if g == "g1" and "o1" in (d, t[3]):
                k = p["b1"]
            elif g == "o1" and "o2" in (d, t[3]):
                k = p["b2"] * (p["r2"] / 2 if "pmos" in ln else 1.0)
            elif g == "o3" and "ck4" in (d, t[3]):
                k = p["b4b"]
            if k is not None and abs(k - 1) > 1e-9:
                def sc(m):
                    key, v, unit = m.group(1), float(m.group(2)), m.group(3)
                    return f"{key}={v * k:.4g}{unit}"
                ln = re.sub(r"\b(w|ad|as)=([\d.]+)(u|p)", sc, ln)
        elif ln.startswith("X") and "rhigh" in ln:
            ln = re.sub(r"l=([\d.]+)u", lambda m: f"l={float(m.group(1)) * p['rfb']:.4g}u", ln)
        elif ln[:1] == "C":
            a, b, v = t[1], t[2], val(t[3])
            if {a, b} == {"n1", "g1"} and v > 5e-15:     # Cc (the comb's coupling, whatever magic names it)
                v = p["cc"] * 1e-15
            else:
                if "body cap" in ln and ("rfb_m" in (a, b) or "a_2016" in ln or "a_2276" in ln):
                    v *= p["rfb"]
                if "g1" in (a, b) or "o1" in (a, b):
                    v *= p["par"]
            t[3] = f"{v * 1e15:.6g}f"
            ln = " ".join(t)
        elif ln.lower().startswith(".ends"):
            extra = (p["cc"] / 9 - 1) * 1.5
            if abs(extra) > 1e-9:
                out += [f"Ccb_n1 n1 vss {extra:.4g}f", f"Ccb_g1 g1 vss {extra * p['par']:.4g}f"]
        out.append(ln)
    return "\n".join(out) + "\n"


def name(p, c):
    return c + "_" + "_".join(f"{k}{p[k]:g}" for k in BASE)


def deck(p, c, i):
    mc, vdd, temp, _ = CORN[c]
    return f"""* tap sweep {p} {c}
.lib cornerMOSlv.lib mos_{mc}
.lib cornerRES.lib res_typ
.temp {temp}
.include {name(p, c)}_net.spice
.include {TSPC}
Vdd vdd 0 {vdd}
Vdl vdl 0 {vdd}
Itail vg 0 {i:.5e}
Cvg vg 0 100f
Xring vg ck ck4 vdd 0 ring_vco
Cwck ck 0 5f
.include {QD4}
Cwck4 ck4 0 5f
Xq4 ck4 ta tb tc td vdl 0 quad_div4
Cta ta 0 5f
Ctb tb 0 5f
Ctc tc 0 5f
Ctd td 0 5f
Xcell ck p modin q modout vdl 0 tspc23
Vp p 0 0
Vm modin vdl 0
Cmo modout 0 5f
Cq q 0 20f
.ic v(xring.n1)=0 v(xring.n2)={vdd} v(xring.n3)=0 v(xring.n4)={vdd} v(xring.n5)=0 v(vg)=0.2
.control
save v(xring.n1) v(ck) v(q) i(Vdd) v(ck4) v(ta)
tran 2p {TS} uic
wrdata {name(p, c)}.dat v(xring.n1) v(ck) v(q) i(Vdd) v(ck4) v(ta)
.endc
.end
"""


def cross(t, y, lv, up=True):
    k = np.where((y[:-1] < lv) & (y[1:] >= lv))[0] if up else np.where((y[:-1] > lv) & (y[1:] <= lv))[0]
    return t[k] + (lv - y[k]) / (y[k + 1] - y[k]) * (t[k + 1] - t[k])


def measure(path, vdd, itail):
    a = np.loadtxt(path)
    t, n1, ck, q, idd = a[:, 0], a[:, 1], a[:, 3], a[:, 5], -a[:, 7]
    w = t > TS - 10e-9
    tw = t[w]
    mid = (n1[w].min() + n1[w].max()) / 2
    rc = cross(tw, n1[w], mid)
    f = (len(rc) - 1) / (rc[-1] - rc[0])
    itap = np.trapezoid(idd[w], tw) / (tw[-1] - tw[0]) - itail
    r = dict(f=f, itap=itap)
    r.update(clk(tw, ck[w], q[w], vdd, 2, ""))
    r.update(clk(tw, a[w, 9], a[w, 11], vdd, 4, "4"))
    return r


def clk(tw, ck, q, vdd, n, s):
    """One clock and the divider after it: swing, /n working, rise / fall, duty."""
    r = {"ckpp" + s: ck.max() - ck.min(), "div" + s: False, "rise" + s: np.nan, "fall" + s: np.nan, "duty" + s: np.nan}
    if r["ckpp" + s] < 0.8 * vdd:
        return r
    w = slice(None)
    u = cross(tw, ck[w], vdd / 2)
    d = cross(tw, ck[w], vdd / 2, False)
    if len(u) < 6:
        return r
    t0, t1 = u[0], u[-1]
    r["duty" + s] = 100 * sum(d[d > x].min() - x for x in u[:-1] if (d > x).any()) / (t1 - t0)
    nxt = lambda a0, b0: np.array([b0[b0 > x].min() - x for x in a0 if (b0 > x).any()])
    r["rise" + s] = 1e12 * np.mean(nxt(cross(tw, ck[w], 0.1 * vdd), cross(tw, ck[w], 0.9 * vdd)))
    r["fall" + s] = 1e12 * np.mean(nxt(cross(tw, ck[w], 0.9 * vdd, False), cross(tw, ck[w], 0.1 * vdd, False)))
    qu = cross(tw, q[w], vdd / 2)
    fck = (len(u) - 1) / (t1 - t0)
    r["div" + s] = bool(q[w].max() - q[w].min() > 0.8 * vdd and len(qu) >= 3
                        and abs(np.median(np.diff(qu)) * fck - n) < 0.05)
    return r


def run_one(p, c, i):
    n = name(p, c)
    open(os.path.join(B, n + "_net.spice"), "w").write(netlist(p))
    open(os.path.join(B, n + ".spice"), "w").write(deck(p, c, i))
    pr = subprocess.run(["/foss/tools/bin/ngspice", "-b", n + ".spice"], cwd=B, capture_output=True, text=True)
    log = pr.stdout + pr.stderr
    bad = [w for w in ("singular", "too small", "Transient op started", "rror") if w in log]
    if bad:
        return dict(bad=bad)
    return measure(os.path.join(B, n + ".dat"), CORN[c][1], i)


def point(pc):
    p, c = pc
    i0 = CORN[c][3]
    r0 = run_one(p, c, i0)
    if "bad" in r0:
        return dict(bad=r0["bad"])
    i1 = i0 + (TARGET - r0["f"]) / SLOPE
    r1 = run_one(p, c, i1)
    if "bad" in r1:
        return dict(bad=r1["bad"])
    # current for 1.74 GHz from the two runs (linear), frequency shift at the corner's base current
    i_t = i0 + (TARGET - r0["f"]) * (i1 - i0) / (r1["f"] - r0["f"]) if abs(r1["f"] - r0["f"]) > 1e6 else i1
    r1.update(i0=i0, f0=r0["f"], i=i1, i_t=i_t)
    return r1


def sweep(points, tag):
    with ThreadPoolExecutor(MAXP) as ex:
        res = list(ex.map(point, points))
    rows = []
    for (p, c), r in zip(points, res):
        rows.append(dict(corner=c, **p, **{k: (float(v) if isinstance(v, (int, float, np.floating)) else v)
                                           for k, v in r.items()}))
    json.dump(rows, open(os.path.join(B, f"{tag}.json"), "w"), indent=0)
    return rows


def table(rows, ref):
    h = (f"{'corner':>6} {'b1':>4} {'b2':>4} {'r2':>4} {'cc':>4} {'rfb':>4} {'b4b':>4} {'par':>4} | {'ck pp':>6} {'/2':>3} "
         f"{'rise':>5} {'fall':>5} {'duty':>6} | {'ck4 pp':>6} {'/4':>3} {'rise':>5} {'fall':>5} {'duty':>6} | {'df MHz':>7} {'I uA':>7} {'dI uA':>6} {'Itap uA':>7}")
    L = [h]
    for r in rows:
        if "bad" in r:
            L.append(f"{r['corner']:>6} {r['b1']:4g} {r['b2']:4g} {r['r2']:4g} {r['cc']:4g} {r['rfb']:4g} "
                     f"{r['b4b']:4g} {r['par']:4g} | ngspice: {r['bad']}")
            continue
        b = ref.get(r["corner"])
        df = (r["f0"] - b["f0"]) / 1e6 if b else np.nan
        di = (r["i_t"] - b["i_t"]) * 1e6 if b else np.nan
        L.append(f"{r['corner']:>6} {r['b1']:4g} {r['b2']:4g} {r['r2']:4g} {r['cc']:4g} {r['rfb']:4g} {r['b4b']:4g} {r['par']:4g} | "
                 f"{r['ckpp']:6.3f} {'yes' if r['div'] else 'NO':>3} {r['rise']:5.1f} {r['fall']:5.1f} "
                 f"{r['duty']:6.2f} | {r['ckpp4']:6.3f} {'yes' if r['div4'] else 'NO':>3} {r['rise4']:5.1f} "
                 f"{r['fall4']:5.1f} {r['duty4']:6.2f} | {df:+7.1f} {r['i_t'] * 1e6:7.1f} {di:+6.1f} {r['itap'] * 1e6:7.1f}")
    return L


if __name__ == "__main__":
    stage = sys.argv[1]
    spec = json.loads(sys.argv[2]) if len(sys.argv) > 2 else None
    if stage == "ss":
        # one knob at a time from the drawn tap, then the combinations, at ss 1.14 V 40 C, par 1 and 1.5
        pts = []
        for k, vals in (("b1", [1.5, 2, 3]), ("cc", [12, 15, 20]), ("rfb", [0.5, 2]), ("b2", [0.5, 2]),
                        ("r2", [1.5, 2.5, 3]), ("b4b", [1.5, 2])):
            pts += [dict(BASE, **{k: v}) for v in vals]
        pts += [dict(BASE, b1=b1, cc=cc, rfb=rfb) for b1, cc, rfb in itertools.product([2, 3], [12, 15], [0.5, 1, 2])]
        pts = [BASE] + pts
        pts = [dict(p, par=par) for par in (1.0, 1.5) for p in pts]
        points = [(p, "ss114") for p in pts]
    else:
        points = [(dict(BASE, **{k: v for k, v in p.items() if k != "corner"}), c)
                  for p in spec for c in ([p["corner"]] if "corner" in p else CORN)]
        # CORNERS=ss114,tt120 (env, optional; 2026-12-30): only those corners get the automatic base point
        keep = os.environ.get("CORNERS", "").split(",") if os.environ.get("CORNERS") else list(CORN)
        points += [(dict(BASE, par=1.0), c) for c in CORN if (BASE, c) not in points and c in keep]
    rows = sweep(points, stage)
    ref = {r["corner"]: r for r in rows if "bad" not in r and all(r[k] == v for k, v in BASE.items())}
    L = [__doc__.split("\n")[0], f"stage {stage}; netlist {os.path.relpath(PEX, REPO)}; base = drawn tap {BASE}; "
         "df = ring frequency change at the corner's base current against the drawn tap; I = current for 1.74 GHz; "
         "dI = its change; Itap = the tap's supply current", ""] + table(rows, ref)
    out = "\n".join(L) + "\n"
    print(out)
    open(os.path.join(REPO, "sim", "vco", "results", f"tap_sweep_{stage}.txt"), "w").write(out)
