#!/usr/bin/env python3
"""Clock buffer from the ring to the divider (Matt's sizing, 2026-12-22). Netlist and bench by Claude.

Tap: ring node n1 -> Cc 9 fF -> S1 (NMOS 1.5 / PMOS 2 x 1.5 um since 2026-12-29, the ring_vco.sch values; 0.5 / 1 um
with --oldtap), self-biased at its trip point by an rhigh feedback resistor (0.5 x 12 um; 0.5 x 24 um with --oldtap) -> S2 (2 / 4) -> S3 (8 / 16)
-> two branches, each its own S4 (8 / 16): S4a drives Matt's TSPC /2/3 cell (8 clock gates, about 100 fF), S4b a
placeholder 50 fF for the TX /4 (not designed yet). Four inversions: ck has the ring's polarity. All L = 0.13 um.

Ring as in sim/vco/ring_sensitivity.py: 5 stages NMOS 2.5 / PMOS 5 um, 2 fF wiring per node, ideal current into vg
(100 fF on vg). Supplies ideal (the buffer's current does not disturb the ring here).

For each corner (ss 1.14 V 40 C, tt 1.2 V 27 C, ff 1.26 V 27 C) and feed current: the ring alone, and the ring with
the tap + buffer + cell in /2 and /3. Reports the ring frequency and vg, then interpolates to 1.74 GHz: how much more
current the tap costs and how much vg it eats (the DAC's headroom). At the run nearest 1.74 GHz: swing at S1's gate,
ck duty cycle and 10-90 % edges, delay ring -> ck, and whether the cell divides correctly.

    tools/osic-mac python3 sim/div/clkbuf.py [--analyse-only] > sim/div/results/clkbuf.txt
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run, nm, pm, res, pvt, pvt_name   # noqa: E402
import argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tspclib import cell   # noqa: E402

OLD = {"ss": (1.14, 40), "tt": (1.2, 27), "ff": (1.26, 27)}       # a bare corner name keeps its old supply / temperature
OLDI = {"ss": (200e-6, 230e-6, 260e-6), "tt": (170e-6, 200e-6, 230e-6), "ff": (140e-6, 170e-6, 200e-6)}
ap = argparse.ArgumentParser()
ap.add_argument("--corners", default="ss,tt,ff", help="biaslib.pvt list: ss,tt,ff / full / ss@1.10@40")
ap.add_argument("--currents", default="", help="feed currents in uA for every corner (default: per old corner)")
ap.add_argument("--analyse-only", action="store_true")
ap.add_argument("--tag", default="")
ap.add_argument("--newcell", action="store_true", help="the 2026-12-24 cell: 3-input H1, mod_out AND + falling-edge latch (2 more clocked PMOS)")
ap.add_argument("--s4", type=float, default=1.0, help="width scale of S4a (the inverter into the divider), e.g. 1.15")
ap.add_argument("--oldtap", action="store_true", help="the 2026-12-22 tap (B1 0.5 / 1 um, RFB 24 um); default: the ring_vco.sch tap (B1 1.5 / 2 x 1.5 um, RFB 12 um)")
ap.add_argument("--pex", default="", help="extracted clock buffer and cell: comma pair, e.g. layout/pex/clkbuf.spice,layout/pex/tspc23.spice (needs --newcell)")
A = ap.parse_args()
COND = []
for tok in A.corners.split(","):
    COND += [(tok,) + OLD[tok]] if tok in OLD else pvt(tok)
CURR = {}
for c, v, t in COND:
    CURR[(c, v, t)] = (tuple(float(x) * 1e-6 for x in A.currents.split(",")) if A.currents else OLDI[c])
F_TGT, TS, L = 1.74e9, 40e-9, 0.13
b = build_dir("clkbuf" + A.tag + ("_pex" if A.pex else ""))

RING = """.subckt rinv in out vdd vg
XMN out in vg  0   sg13_lv_nmos w=2.5u l=0.13u ng=1
XMP out in vdd vdd sg13_lv_pmos w=5u l=0.13u ng=1
Cw  out 0 2f
.ends
X1 n1 n2 vdd vg rinv
X2 n2 n3 vdd vg rinv
X3 n3 n4 vdd vg rinv
X4 n4 n5 vdd vg rinv
X5 n5 n1 vdd vg rinv
"""


def inv(name, i, o, wn, wp):
    return nm(name + "n", o, i, "0", wn, L) + pm(name + "p", o, i, "vdd", wp, L)


if A.oldtap:   # the 2026-12-22 tap: B1 0.5 / 1 um, RFB 0.5 x 24 um
    B1 = res("RFB", "g1", "o1", "rhigh", 0.5, 24) + inv("B1", "g1", "o1", 0.5, 1)
else:          # the tap as on xschem/ring_vco.sch since 2026-12-29 (ring agent's sweep): B1 x3, RFB 12 um
    B1 = (res("RFB", "g1", "o1", "rhigh", 0.5, 12) + nm("B1n", "o1", "g1", "0", 1.5, L)
          + pm("B1p", "o1", "g1", "vdd", 1.5, L, m=2))
BUF = ("Cc n1 g1 9f\n" + B1
       + inv("B2", "o1", "o2", 2, 4) + inv("B3", "o2", "o3", 8, 16)
       + inv("B4a", "o3", "ck", 8 * A.s4, 16 * A.s4) + inv("B4b", "o3", "ck4", 8, 16) + "C4 ck4 0 50f\n")


def deck(k, i0, mode, name):
    c, v, t = k
    if A.newcell:   # p = modin = high: swallow every period (/3); p low: /2
        cl = cell(nand3=True, modout=True, modlatch=True) + f"Vp p 0 {v if mode == 'd3' else 0}\nVm modin 0 {v}\nCmo modout 0 5f\n"
    else:
        cl = cell() + f"Vctl ctl 0 {v if mode == 'd3' else 0}\n"
    load = "" if mode == "ring" else BUF + cl + "Cq q 0 20f\n"
    sv = "v(n1) v(vg)" + ("" if mode == "ring" else " v(g1) v(ck) v(q)")
    if A.pex and mode != "ring":   # extracted buffer (Cc and RFB inside) and extracted cell
        assert A.newcell, "the extracted cell is the 2026-12-24 one: use --newcell"
        pb, pc = (os.path.abspath(x) for x in A.pex.split(","))
        load = (f".include {pb}\n.include {pc}\nXcb n1 ck ck4 vdd 0 clkbuf\nC4 ck4 0 50f\n"
                f"Xc ck p modin q modout vdd 0 tspc23\nVp p 0 {v if mode == 'd3' else 0}\nVm modin 0 {v}\nCmo modout 0 5f\nCq q 0 20f\n")
        sv = "v(n1) v(vg) v(xcb.g1) v(ck) v(q)"
    return f"""* clock buffer bench {c} {i0*1e6:.0f} uA {mode}
.lib cornerMOSlv.lib mos_{c}
.lib cornerRES.lib res_typ
.temp {t}
Vdd vdd 0 {v}
Itail vg 0 {i0}
Cvg vg 0 100f
{RING}{load}.ic v(n1)=0 v(n2)={v} v(n3)=0 v(n4)={v} v(n5)=0
.control
tran 2p {TS}
wrdata {name}.dat {sv}
.endc
.end
"""


def xs(t, y, lv, rising=True):
    s = y > lv
    m = (s[1:] & ~s[:-1]) if rising else (~s[1:] & s[:-1])
    k = np.where(m)[0]
    return t[k] + (lv - y[k]) * (t[k + 1] - t[k]) / (y[k + 1] - y[k])


def measure(k, name, mode):
    v = k[1]
    a = np.loadtxt(os.path.join(b, name + ".dat"))
    t, n1, vg = a[:, 0], a[:, 1], a[:, 3]
    late = t > TS / 2
    mid = (n1[late].min() + n1[late].max()) / 2
    rc = xs(t, n1, mid)
    rc = rc[rc > TS / 2]
    f = (len(rc) - 1) / (rc[-1] - rc[0])
    r = dict(f=f, vg=vg[late].mean())
    if mode == "ring":
        return r
    g1, ck, q = a[late, 5], a[late, 7], a[late, 9]
    tl = t[late]
    cr, cf = xs(tl, ck, v / 2), xs(tl, ck, v / 2, False)
    r["swing"] = (g1.max() - g1.min()) / (n1[late].max() - n1[late].min())
    r["g1dc"] = g1.mean()
    r["duty"] = np.mean([(cf[cf > x][0] - x) * f for x in cr[:-1] if np.any(cf > x)])
    lo, hi = xs(tl, ck, 0.1 * v), xs(tl, ck, 0.9 * v)
    r["tr"] = np.median([hi[hi > x][0] - x for x in lo[:-1] if np.any(hi > x)])
    lo2, hi2 = xs(tl, ck, 0.1 * v, False), xs(tl, ck, 0.9 * v, False)
    r["tf"] = np.median([lo2[lo2 > x][0] - x for x in hi2[:-1] if np.any(lo2 > x)])
    r["dly"] = np.median([cr[cr > x][0] - x for x in rc if np.any(cr > x)])
    qr = xs(tl, q, v / 2)
    k = 3 if mode == "d3" else 2
    qp = np.diff(qr)                                   # every Q period must be k clock periods (+-5 %)
    r["ok"] = len(qp) > 3 and bool(np.all(np.abs(qp * f - k) < 0.05 * k))
    return r


ANALYSE_ONLY = A.analyse_only
jobs, decks = [], []
for k in COND:
    for i0 in CURR[k]:
        for mode in ("ring", "d2", "d3"):
            n = f"{pvt_name(*k)}_{i0*1e6:.0f}_{mode}"
            jobs.append((k, i0, mode, n))
            decks.append((n, deck(k, i0, mode, n)))
if not ANALYSE_ONLY:
    run(b, decks)
R = {(k, i0, mode): measure(k, n, mode) for k, i0, mode, n in jobs}

print("Clock buffer (Matt's sizing): ring n1 -> 9 fF -> self-biased S1 0.5/1 (rhigh 0.5 x 24 um) -> S2 2/4 -> S3 8/16")
print(f"cell: {'2026-12-24 (3-input H1, mod_out latch)' if A.newcell else '2026-12-22'}; S4a scale {A.s4:.2f}")
print("-> S4a 8/16 (x scale) into the TSPC /2/3 cell, S4b 8/16 into 50 fF (TX /4 placeholder). Ideal feed current, ideal supply.\n")
print(f"{'corner_V_T':>14} {'I uA':>5} {'f ring':>7} {'f /2':>7} {'f /3':>7} {'vg ring':>8} {'vg /2':>7} {'vg /3':>7}   (GHz, V)")
for k, i0, mode, n in jobs:
    if mode != "ring":
        continue
    rr, r2, r3 = R[(k, i0, "ring")], R[(k, i0, "d2")], R[(k, i0, "d3")]
    print(f"{pvt_name(*k):>14} {i0*1e6:5.0f} {rr['f']/1e9:7.3f} {r2['f']/1e9:7.3f} {r3['f']/1e9:7.3f} "
          f"{rr['vg']:8.3f} {r2['vg']:7.3f} {r3['vg']:7.3f}")

print("\nAt 1.74 GHz (interpolated in current): extra current and vg lost to the tap; slowdown at equal current")
print(f"{'corner_V_T':>14} {'I ring uA':>9} {'I tap uA':>8} {'vg ring':>8} {'vg tap':>7} {'dvg mV':>7} {'slowdown %':>10}")
for k in COND:
    out = {}
    for mode in ("ring", "d2"):
        fs = np.array([R[(k, i, mode)]["f"] for i in CURR[k]])
        vgs = np.array([R[(k, i, mode)]["vg"] for i in CURR[k]])
        if not fs.min() <= F_TGT <= fs.max():
            print(f"{pvt_name(*k):>14}  1.74 GHz outside {fs.min()/1e9:.3f}-{fs.max()/1e9:.3f} GHz: widen --currents")
            out = None
            break
        I = np.interp(F_TGT, fs, CURR[k])
        out[mode] = (I, np.interp(I, CURR[k], vgs))
    if out is None:
        continue
    sd = np.mean([1 - R[(k, i, "d2")]["f"] / R[(k, i, "ring")]["f"] for i in CURR[k]]) * 100
    print(f"{pvt_name(*k):>14} {out['ring'][0]*1e6:9.1f} {out['d2'][0]*1e6:8.1f} {out['ring'][1]:8.3f} {out['d2'][1]:7.3f} "
          f"{(out['ring'][1]-out['d2'][1])*1e3:7.1f} {sd:10.2f}")

print("\nBuffer at the current nearest 1.74 GHz")
print(f"{'corner_V_T':>14} {'mode':>4} {'f GHz':>6} {'S1 swing':>8} {'S1 dc V':>7} {'duty %':>6} {'tr ps':>5} {'tf ps':>5} "
      f"{'n1->ck ps':>9} {'divides':>7}")
for k in COND:
    i = min(CURR[k], key=lambda x: abs(R[(k, x, 'd2')]['f'] - F_TGT))
    for mode in ("d2", "d3"):
        r = R[(k, i, mode)]
        print(f"{pvt_name(*k):>14} {'/2' if mode == 'd2' else '/3':>4} {r['f']/1e9:6.3f} {r['swing']:8.2f} {r['g1dc']:7.3f} "
              f"{r['duty']*100:6.1f} {r['tr']*1e12:5.0f} {r['tf']*1e12:5.0f} {r['dly']*1e12:9.0f} "
              f"{'OK' if r['ok'] else 'FAIL':>7}")
