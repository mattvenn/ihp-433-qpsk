#!/usr/bin/env python3
"""÷4 quadrature with Matt's TSPC flip-flop (Matt, 2026-12-29; netlist sim/quad/tspcq.py): the twisted pair A, B
(A.D = not B.q through B's side inverter, B.D = A.q) plus the copies C (D = B.q) and D (D = C.q), all on the ring
clock; every flip-flop the same cell with the same Q load (next D, side inverter, tap inverter; a dummy flip-flop
D1 with its clock low is qd's next D). Ideal clock (40 ps edges) 1.2-4.2 GHz, ss 1.16 V 40 C / tt 1.2 V 27 C /
ff 1.23 V 20 C. Bench by Claude.

Phases of B, C, D against A three ways: rising edges, falling edges, and the fundamental at f/4 (the complex
amplitude over the last 32 clock cycles). The TSPC flip-flop's clock-to-Q differs for rising and falling Q, which
moves the duty cycle; as long as A..D are the same cell it should not move the rising-edge or fundamental phases.
Power-up: 1.74 GHz from each of the 4 states of (qa, qb) (.ic), ss / tt / ff: the first period with q A rising every
4 clocks, and the phases after that.

    MAXPAR=2 tools/osic-mac python3 sim/quad/tspc_quad.py > sim/quad/results/tspc_quad.txt
    MAXPAR=2 tools/osic-mac python3 sim/quad/tspc_quad.py --pex [layout/pex/quad_div4.spice] > sim/quad/results/tspc_quad_pex.txt
--pex: the layout's extraction instead (instance Xq of quad_div4, probes on its labelled Q nets); with an R + C
netlist (layout/pex/quad_div4_rc.spice) it also prints the delay from the ck pin to every clock gate, grouped by
flip-flop (the skew). --freqs / --corners / --no-powerup to run a subset.
"""
import argparse
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
sys.path.insert(0, HERE)
from biaslib import build_dir, run, grab  # noqa: E402
from tspcq import quad_ff, quad_top  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--pex", nargs="?", const="layout/pex/quad_div4.spice", default=None)
ap.add_argument("--freqs", default="1.2,1.74,2.2,2.7,3.2,3.7,4.2")
ap.add_argument("--corners", default="ss,tt,ff")
ap.add_argument("--no-powerup", action="store_true")
ap.add_argument("--rsrc", type=float, default=0.0, help="series resistance of the clock source (ohm)")
ap.add_argument("--tag", default="")
args = ap.parse_args()

COR = {"ss": (1.16, 40), "tt": (1.2, 27), "ff": (1.23, 20)}
FS = [float(f) for f in args.freqs.split(",")]
CN = args.corners.split(",")
PEX = os.path.join(REPO, args.pex) if args.pex else None
RC = PEX is not None and "ck.t0" in open(PEX).read()
b = build_dir("tspc_quad" + ("_pex" + ("_rc" if RC else "") if PEX else "") + args.tag)
NCYC = 48
STATES = [(0, 0), (1, 0), (1, 1), (0, 1)]

if PEX:
    BLOCK = f".include {PEX}\nXq ck ta tb tc td vdd 0 quad_div4\n"
    Q = ["xq.qa", "xq.qb", "xq.qc", "xq.qd"]
else:
    BLOCK = quad_ff() + quad_top()
    Q = ["qa", "qb", "qc", "qd"]

ckg = []
if RC:   # every clock-gate node of the R + C netlist, and the flip-flop it belongs to
    owner, devs = {}, []
    for ln in open(PEX):
        t = ln.split()
        if t and t[0][0] in "Xx" and len(t) > 5:
            cell = next((re.match(r"(quad_ff_\d+)\.", x).group(1) for x in t[1:4] if re.match(r"quad_ff_\d+\.", x)), None)
            devs.append((t, cell))
            for x in (t[1], t[3]):        # a cell's own q is a drain / source of its S4 devices
                if x in ("qa", "qb", "qc", "qd") and cell:
                    owner[cell] = "ABCD"[["qa", "qb", "qc", "qd"].index(x)]
    for t, cell in devs:
        if re.fullmatch(r"ck\.t\d+", t[2]):
            ckg.append((t[2], owner.get(cell, cell)))
    ckg = sorted(set(ckg))


def deck(c, f, state=None):
    v, temp = COR[c]
    T = 1 / (f * 1e9)
    src = f"Vck ckx 0 pulse(0 {v} 0 40p 40p {T / 2 - 40e-12:.4e} {T:.4e})\nRck ckx ck {max(args.rsrc, 1e-3)}\n"
    ic = ""
    if state is not None:
        ic = f".ic v({Q[0]})={v * state[0]} v({Q[1]})={v * state[1]}\n"
    meas = ""
    if RC and state is None:
        meas = "".join(f"meas tran s{k} trig v(ckx) val={v / 2} rise=20 targ v(xq.{n}) val={v / 2} rise=20\n"
                       for k, (n, _) in enumerate(ckg))
        meas += 'echo "SKEW ' + " ".join(f"$&s{k}" for k in range(len(ckg))) + '"\n'
    return f"""* TSPC quadrature divider, {c} {f} GHz
.lib cornerMOSlv.lib mos_{c}
.temp {temp}
Vdd vdd 0 {v}
{src}{BLOCK}{ic}.control
tran 1p {NCYC * T:.4e}
wrdata {{name}}.dat {' '.join(f'v({q})' for q in Q)}
{meas}.endc
.end
"""


decks = []
for c in CN:
    for f in FS:
        decks.append((f"{c}_{f}", deck(c, f).replace("{name}", f"{c}_{f}")))
    if not args.no_powerup:
        for st in STATES:
            n = f"pu_{c}_{st[0]}{st[1]}"
            decks.append((n, deck(c, 1.74, st).replace("{name}", n)))
logs = run(b, decks)


def cross(t, y, th, up=True):
    i = np.where((y[:-1] < th) & (y[1:] >= th))[0] if up else np.where((y[:-1] >= th) & (y[1:] < th))[0]
    return t[i] + (th - y[i]) / (y[i + 1] - y[i]) * (t[i + 1] - t[i])


def analyse(name, f, v):
    d = np.loadtxt(os.path.join(b, name + ".dat"))
    t, T = d[:, 0], 1 / (f * 1e9)
    q = [d[:, 2 * i + 1] for i in range(4)]
    out = {}
    ra = cross(t, q[0], v / 2)
    late = ra[ra > 16 * T]
    out["ok"] = len(late) > 4 and bool(np.all(np.abs(np.diff(late) / T - 4) < 0.05))
    first = None                     # first A rise from which every later A period is 4 clocks
    per = np.diff(ra) / T
    for i in range(len(per)):
        if np.all(np.abs(per[i:] - 4) < 0.05):
            first = ra[i] / T
            break
    out["settled"] = first
    for key, up in (("rise", True), ("fall", False)):
        r = [cross(t, y, v / 2, up) for y in q]
        r1 = r[0][r[0] > 16 * T]
        ph = []
        for k in (1, 2, 3):
            rk = r[k][r[k] > 16 * T]
            dts = [((x - r1[r1 <= x].max()) / (4 * T)) * 360 for x in rk if (r1 <= x).any()]
            ph.append(np.median(dts) if dts else float("nan"))
        out[key] = ph
    # fundamental: uniform grid over the last 32 clock cycles (8 output periods)
    tg = np.linspace(t[-1] - 32 * T, t[-1], 32 * 400, endpoint=False)
    w = np.exp(-2j * np.pi * (f * 1e9 / 4) * tg)
    a = [np.sum(np.interp(tg, t, y) * w) for y in q]
    out["fund"] = [(np.angle(a[0]) - np.angle(a[k])) * 180 / np.pi % 360 for k in (1, 2, 3)]
    duty = []
    for y in q:
        r, fl = cross(t, y, v / 2, True), cross(t, y, v / 2, False)
        r = r[r > 16 * T]
        duty.append(np.median([(fl[fl > x].min() - x) / (4 * T) * 100 for x in r if (fl > x).any()]) if len(r) else float("nan"))
    out["duty"] = duty
    return out


print(__doc__.split("\n\n")[0] + "\n")
if PEX:
    print(f"On the extraction: {os.path.relpath(PEX, REPO)}" + (f", clock source {args.rsrc:g} ohm" if args.rsrc else "") + "\n")
elif args.rsrc:
    print(f"clock source {args.rsrc:g} ohm\n")
print(f"{'corner':>6} {'f GHz':>6} {'divides':>8} | {'rising edges B / C / D':>23} | {'falling edges':>23} | "
      f"{'fundamental f/4':>23} | duty A / B / C / D (%)")
for c in CN:
    v = COR[c][0]
    for f in FS:
        o = analyse(f"{c}_{f}", f, v)
        fm = lambda p: " ".join(f"{x:7.2f}" for x in p)
        print(f"{c:>6} {f:6.2f} {'÷4 ok' if o['ok'] else 'FAIL':>8} | {fm(o['rise'])} | {fm(o['fall'])} | "
              f"{fm(o['fund'])} | " + " ".join(f"{x:5.1f}" for x in o["duty"]))
if not args.no_powerup:
    print("\nPower-up at 1.74 GHz from each (qa, qb) state: clock cycle of the first A rise after which every A period is"
          " 4 clocks; rising-edge phases B / C / D after that")
    for c in CN:
        v = COR[c][0]
        for st in STATES:
            o = analyse(f"pu_{c}_{st[0]}{st[1]}", 1.74, v)
            s = f"{o['settled']:.1f}" if o["settled"] is not None else "never"
            print(f"{c:>6} qa qb = {st[0]}{st[1]}: {'÷4 ok' if o['ok'] else 'FAIL':>6}, settled from cycle {s:>6}, "
                  + " / ".join(f"{x:.2f}" for x in o["rise"]))
if RC:
    print("\nClock delay ck source -> every clock gate (ps): per flip-flop min / max; skew = spread of the per-flip-flop means")
    for c in CN:
        for f in FS:
            g = grab(logs[f"{c}_{f}"], "SKEW")
            if not g:
                continue
            by = {}
            for (n, ff), x in zip(ckg, g[0]):
                by.setdefault(ff, []).append(x * 1e12)
            means = {k: np.mean(x) for k, x in by.items()}
            print(f"{c:>6} {f:6.2f}  " + "  ".join(f"{k} {min(x):.2f}-{max(x):.2f}" for k, x in sorted(by.items()))
                  + f"   skew {max(means.values()) - min(means.values()):.3f} ps")
