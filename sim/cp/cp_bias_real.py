#!/usr/bin/env python3
"""Charge pump with Matt's real bias (2026-12-30): operating point at the corners (Claude, 2026-12-30).

The schematic-level bench (sim/cp/cplib.py cpnet(replica="real") + bufnet(), bias "real": bias B's icp_ref / hv_ref
outputs, MNR 8, MNS 68 + 8 + 16 and MNSr 17 + 2 + 4 with the trim switches, MHR 8 and its hv sinks; every mirror
finger 2/4 um since 2026-12-30), which xschem/gen/check.py matches to
the sheet device by device. Vctrl held at --vctrl by an ideal source, VAPWR 3.3 V (its own rail, not scaled with VDD),
resistors typical. At each corner and trim code 0-3, two operating points: UP on (up high, upb low, DN off) and DN on.
Measured through 0 V sources put in series with the device's source: I_UP, I_DN (into Vctrl), the replica current (through MNUr into the MNSr groups),
the dummy buffer's output sink MS and tail MT, the replica amplifier's MS_r and MT_r, bias B's icp_ref (MNR) and
hv_ref (MHR) currents. Every MOS: the largest voltage between any two of its terminals (lv / hv rating check).
Also, for comparison: the old ideal sources (bias "ideal", 80 MNS fingers). MNS 68 + 8 + 16 and MNSr 17 + 2 + 4 on the
same trim bits (Matt's option B, 2026-12-30).

Also: the mirror ratios (I_DN against icp_ref x MNS fingers / 8; MS, MS_r, MT, MT_r against hv_ref x fingers / 8), and a
headroom table at Vctrl 0.34 and 0.93 V, code 3, DN on: MNS's and MNSr's drain nodes y / yr against the PSP model's
saturation voltage vdss (margin = V_DS - vdss), and bias B's hv_ref / icp_ref PMOS fingers' V_SD against their vdss.

    tools/osic-mac python3 sim/cp/cp_bias_real.py [--vctrl 0.6]
"""
import argparse
import itertools
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import build_dir, run, LIBS, cpnet, bufnet, RESULTS, P, meter   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--vctrl", type=float, default=0.6)
ap.add_argument("--vap", type=float, default=3.3)
ap.add_argument("--tag", default="")
A = ap.parse_args()
CORNERS = [("tt", 1.2, 27), ("ss", 1.2, 27), ("ss", 1.16, 40), ("ss", 1.16, 20), ("ff", 1.2, 27), ("ff", 1.23, 40)]
# 0 V meters: (device, terminal index in the X line: 1 d, 3 s), name
METERS = [("MNUr", 3, "rep"), ("MS", 3, "ms"), ("MS_r", 3, "ms_r"), ("MT", 3, "mt"), ("MT_r", 3, "mt_r"),
          ("MNR", 3, "icp"), ("MHR", 3, "hv"), ("MNR", 3, "icp")]


def dut(bias, code):
    p = dict(bias=bias, trim=code)
    net = bufnet(bias=bias) + cpnet(p, replica="real")
    for dev, k, name in dict.fromkeys(METERS):
        if bias == "ideal" and dev in ("MHR",):
            continue
        net = meter(net, dev, k, name)
    return net


def deck(c, v, t, net):
    meas = " ".join(f"$&i(Vm_{n})" for n in ("rep", "ms", "ms_r", "mt", "mt_r", "icp", "hv") if f"Vm_{n} " in net)
    return f"""* charge pump real bias op {c} {v} {t}
{LIBS.format(c=c)}.temp {t}
Vdd vdd 0 {v}
Vap vapwr 0 {A.vap}
Vc vctrl 0 {A.vctrl}
Vup up 0 {v}
Vupb upb 0 0
Vdn dn 0 0
Vdnb dnb 0 {v}
{net}.nodeset v(pb)={v - 0.5}
.control
op
echo "UP $&i(Vc) {meas}"
print all
alter Vup dc=0
alter Vupb dc={v}
alter Vdn dc={v}
alter Vdnb dc=0
op
echo "DN $&i(Vc) {meas} $&v(pb) $&v(x) $&v(y) $&v(xr) $&v(yr) $&v(rep) $&v(dummy)"
print all
.endc
.end
"""


def devices(net):
    """(name, [d, g, s, b], model) of every MOS, subckt cpbiasb's with the prefix xcpbias."""
    out, sub = [], None
    for ln in net.splitlines():
        t = ln.split()
        if not t:
            continue
        if t[0].lower() == ".subckt":
            sub = t[1]
            continue
        if t[0].lower().startswith(".ends"):
            sub = None
            continue
        if t[0][0] == "X" and len(t) > 5 and "mos" in t[5]:
            pre = "xcpbias." if sub else ""
            nodes = [n if n == "0" or (sub and n == "vdd") else pre + n for n in t[1:5]]
            out.append((pre + t[0], nodes, t[5]))
    return out


def node_v(log):
    """Two op dumps (print all) -> two dicts of node voltages."""
    dumps, cur = [], None
    for ln in log.splitlines():
        m = re.match(r"^(\S+)\s+=\s+([-+0-9.eE]+)$", ln.strip())
        if m:
            if cur is None:
                cur = {}
                dumps.append(cur)
            cur[m.group(1).lower()] = float(m.group(2))
        elif cur is not None and ln.strip() and not ln.startswith(" "):
            cur = None
    return dumps


b = build_dir("cp_bias_real" + (f"_{A.tag}" if A.tag else ""))
decks, keys = [], []
for (c, v, t) in CORNERS:
    for code in range(4):
        for kind, bias in (("real", "real"),):
            n = f"{kind}_{c}_{v:.2f}_{t}_c{code}"
            decks.append((n, deck(c, v, t, dut(bias, code))))
            keys.append((kind, c, v, t, code, n))
    n = f"ideal_{c}_{v:.2f}_{t}"
    decks.append((n, deck(c, v, t, dut("ideal", 2))))
    keys.append(("ideal", c, v, t, None, n))
HR = [(c, v, t, vc) for (c, v, t) in CORNERS for vc in (0.34, 0.93)]
OPP = ["v(y)", "v(yr)", "v(hv_ref)", "v(icp_ref)"] + [f"@n.{d}.nsg13_lv_{k}[{q}]" for d, k in
       (("xmns", "nmos"), ("xmnsr", "nmos"), ("xcpbias.xmcph", "pmos"), ("xcpbias.xmcch", "pmos"),
        ("xcpbias.xmcpi", "pmos"), ("xcpbias.xmcci", "pmos")) for q in ("vds", "vdss")]


def hr_deck(c, v, t, vc):
    net = dut("real", 3)
    return f"""* headroom {c} {v} {t} Vctrl {vc}
{LIBS.format(c=c)}.temp {t}
Vdd vdd 0 {v}
Vap vapwr 0 {A.vap}
Vc vctrl 0 {vc}
Vup up 0 0
Vupb upb 0 {v}
Vdn dn 0 {v}
Vdnb dnb 0 0
{net}.nodeset v(pb)={v - 0.5}
.control
op
echo "HR $&i(Vc) $&i(Vm_hv) $&i(Vm_icp) {' '.join('$&' + x for x in OPP)}"
.endc
.end
"""


for (c, v, t, vc) in HR:
    decks.append((f"hr_{c}_{v:.2f}_{t}_{vc}", hr_deck(c, v, t, vc)))
logs = run(b, decks)

R, bad = {}, []
for kind, c, v, t, code, n in keys:
    lg = logs[n]
    if re.search(r"singular|Transient op started|no convergence", lg, re.I):
        bad.append(n)
    up = [float(x) for x in re.search(r"^UP (.*)$", lg, re.M).group(1).split()]
    dn = [float(x) for x in re.search(r"^DN (.*)$", lg, re.M).group(1).split()]
    vv = node_v(lg)
    r = dict(iup=abs(up[0]), idn=abs(dn[0]), up=up, dn=dn, ts=[vv[-1].get(f"ts{k}") for k in (0, 1)] if vv else None)
    if kind != "ideal" or True:
        net = [d for d in decks if d[0] == n][0][1]
        worst = {"lv": (0, ""), "hv": (0, "")}
        for name, nodes, model in devices(net):
            cls = "hv" if "_hv_" in model else "lv"
            for dump in vv:
                g = lambda x: 0.0 if x == "0" else dump.get(x, dump.get(f"v({x})"))
                vs = [g(x) for x in nodes]
                if any(x is None for x in vs):
                    continue
                m = max(abs(a - b_) for a, b_ in itertools.combinations(vs, 2))
                if m > worst[cls][0]:
                    worst[cls] = (m, name)
        r["worst"] = worst
    R[n] = r

out = [__doc__.split("\n\n")[0],
       f"Vctrl {A.vctrl} V, VAPWR {A.vap} V, resistors typical (sim/cp/cp_bias_real.py). Currents in uA. I_UP / I_DN into Vctrl; "
       "rep = replica current through MNUr into MNSr (DN state); ms / ms_r = output sinks, mt / mt_r = tails (DN state); icp_ref / hv_ref = bias B's outputs.",
       "MNS 68 + 8 + 16, MNSr 17 + 2 + 4 on the same trim bits (Matt's option B); ideal = the old sources, 80 fingers.", ""]
hdr = "| bias | corner | trim code (MNS fingers) | I_UP | I_DN | DN/UP - 1 | replica | 4 x replica / I_DN | MS | MT | MS_r | MT_r | icp_ref | hv_ref | max lv / hv V across 2 terminals |"
out += [hdr, "|" + "---|" * hdr.count("|")[:-1] if False else "|" + "---|" * (hdr.count("|") - 1)]
NF = lambda code: 68 + 8 * (code & 1) + 16 * (code >> 1)
for (c, v, t) in CORNERS:
    for kind in ("ideal", "real"):
        for code in ([None] if kind == "ideal" else range(4)):
            n = f"ideal_{c}_{v:.2f}_{t}" if kind == "ideal" else f"{kind}_{c}_{v:.2f}_{t}_c{code}"
            r = R[n]
            d = r["dn"]
            k = 1
            rep, ms, ms_r, mt, mt_r, icp = d[1:7]
            hv = d[7] if kind != "ideal" else float("nan")
            w = r["worst"]
            cd = "- (80)" if code is None else f"{code} ({NF(code)})"
            out.append(f"| {kind} | {c} {v:.2f} V {t} C | {cd} | {r['iup']*1e6:.1f} | {r['idn']*1e6:.1f} | "
                       f"{(r['idn'] / r['iup'] - 1) * 100:+.1f} % | {rep*1e6:.1f} | {4 * rep / r['idn']:.3f} | "
                       f"{ms*1e6:.1f} | {mt*1e6:.1f} | {ms_r*1e6:.1f} | {mt_r*1e6:.2f} | {icp*1e6:.2f} | "
                       + ("-" if kind == "ideal" else f"{hv*1e6:.2f}")
                       + f" | {w['lv'][0]:.3f} ({w['lv'][1]}) / {w['hv'][0]:.3f} ({w['hv'][1]}) |")
out.append("")
out.append("Trim ratios against code 2 (I_DN, real bias): " + "; ".join(
    f"{c} {v:.2f} V {t} C: " + " / ".join(f"{R[f'real_{c}_{v:.2f}_{t}_c{k}']['idn'] / R[f'real_{c}_{v:.2f}_{t}_c2']['idn']:.4f}"
                                           for k in range(4)) for (c, v, t) in CORNERS)
           + f"  (finger ratios {' / '.join(f'{NF(k) / 84:.4f}' for k in range(4))})")
dn = R["real_tt_1.20_27_c2"]["dn"]
out.append(f"tt DN state: pb {dn[8]:.3f} V, x {dn[9]:.3f} V, y {dn[10]:.3f} V, xr {dn[11]:.3f} V, yr {dn[12]:.3f} V, "
           f"rep {dn[13]:.3f} V, dummy {dn[14]:.3f} V")
for (c, v, t) in CORNERS:
    r = R[f"real_{c}_{v:.2f}_{t}_c3"]
    i7, i14 = (r["idn"] * 8 / 92, r["idn"] * 16 / 92)
    out.append(f"trim switch drop, code 3, DN on, {c} {v:.2f} V {t} C: MSW0 (4 fingers, about {i7*1e6:.0f} uA) "
               f"{r['ts'][0]*1e3:.2f} mV, MSW1 (8 fingers, about {i14*1e6:.0f} uA) {r['ts'][1]*1e3:.2f} mV")
out.append("")
out.append("Mirror ratios, real bias, DN state: I_DN / (icp_ref x MNS fingers / 8) at codes 0-3; MS / MS_r / MT / MT_r "
           "against hv_ref x 25 / 100 / 20 / 1 fingers / 8 (1 = ideal mirror)")
for (c, v, t) in CORNERS:
    a = []
    for k in range(4):
        rr = R[f"real_{c}_{v:.2f}_{t}_c{k}"]
        a.append(rr["idn"] / (rr["dn"][6] * NF(k) / 8))
    d = R[f"real_{c}_{v:.2f}_{t}_c2"]["dn"]
    hv = d[7]
    out.append(f"  {c} {v:.2f} V {t} C: I_cp {' / '.join(f'{x:.3f}' for x in a)}; MS {d[2] / (hv * 25 / 8):.3f}, "
               f"MS_r {d[3] / (hv * 100 / 8):.3f}, MT {d[4] / (hv * 20 / 8):.3f}, MT_r {d[5] / (hv / 8):.3f}")
out.append("")
out.append("Headroom, code 3, DN on (margin = V_DS - vdss of the PSP model; PMOS: V_SD). Volts, currents in uA.")
out.append("| corner | Vctrl | I_DN | y / MNS margin | yr / MNSr margin | hv_ref; MCPH / MCCH V_SD, margin | I(MHR) | icp_ref; MCPI V_SD, margin | I(MNR) |")
out.append("|---|---|---|---|---|---|---|---|---|")
hbad = []
for (c, v, t, vc) in HR:
    n = f"hr_{c}_{v:.2f}_{t}_{vc}"
    lg = logs[n]
    if re.search(r"singular|Transient op started|no convergence", lg, re.I):
        hbad.append(n)
    h = [float(x) for x in re.search(r"^HR (.*)$", lg, re.M).group(1).split()]
    idn, ihv, iicp, y, yr, vhv, vicp = h[:7]
    (dns, sns), (dnr, snr), (dph, sph), (dch, sch), (dpi, spi), (dci, sci) = [h[7 + 2 * i: 9 + 2 * i] for i in range(6)]
    out.append(f"| {c} {v:.2f} V {t} C | {vc} | {abs(idn)*1e6:.1f} | {y:.3f} / {dns - sns:+.3f} | {yr:.3f} / {dnr - snr:+.3f} | "
               f"{vhv:.3f}; {abs(dph):.3f} / {abs(dch):.3f}, {abs(dph) - abs(sph):+.3f} / {abs(dch) - abs(sch):+.3f} | "
               f"{abs(ihv)*1e6:.2f} | {vicp:.3f}; {abs(dpi):.3f}, {abs(dpi) - abs(spi):+.3f} | {abs(iicp)*1e6:.2f} |")
bad += hbad
out.append("log problems: " + (", ".join(bad) if bad else "none (no singular / transient-op / convergence messages)"))
txt = "\n".join(out)
print(txt)
open(os.path.join(RESULTS, f"cp_bias_real_op{('_' + A.tag) if A.tag else ''}.txt"), "w").write(txt + "\n")
