#!/usr/bin/env python3
"""First area estimate for the PLL (Claude, 2026-12-26), from the xschem netlists (build/xschem/*.spice, written by
xschem/gen/check.py). Before any layout or matching decision: a range, not a number.

Per MOS finger: (W_finger + 1.0 um) x (L + 0.62 um) (diffusion ends, contacted source/drain), times a block factor for
wiring, wells, guard rings and spacing: LOW / HIGH below. Resistors: W x L x m, times the same factor. MOS capacitors (drain = source, L >= 1 um) at 1.2-1.5x. Ideal capacitors
as NMOS caps at 11.5 fF/um2 (the loop filter's figure). Standard cells: LEF size, at 70 % placement density.
Wiring estimates (Cw*, Cvg*) are left out. The digital block from yosys (cells 23,400 um2 incl. the counter) at 60-70 %.

    tools/osic-mac python3 model/area_estimate.py > model/results/area_estimate.txt
"""
import os, re, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "xschem", "gen"))
from check import parse, flatten, num  # noqa: E402

LEF = os.environ["PDK_ROOT"] + "/ihp-sg13g2/libs.ref/sg13g2_stdcell/lef/sg13g2_stdcell.lef"
sz = {}
cur = None
for ln in open(LEF):
    m = re.match(r"MACRO (\S+)", ln)
    if m: cur = m.group(1)
    m = re.match(r"\s*SIZE ([\d.]+) BY ([\d.]+)", ln)
    if m and cur: sz[cur] = float(m.group(1)) * float(m.group(2))
LOW, HIGH = 2.0, 3.0           # block factor on device area (analog layout, before matching)
CLO, CHI = 1.2, 1.5            # MOS capacitor arrays (drain = source, L >= 1 um, and ideal caps as MOS caps)
BLOCKS = ["ring_vco", "fine_leg", "bias_ref_b", "coarse_dac", "pfd", "charge_pump", "loop_filter", "divider",
          "ref_buf", "quad_div4"]
rows = []
for b in BLOCKS:
    top, subs = parse(open(f"build/xschem/{b}.spice").read())
    devs = flatten(top, subs)
    mos = res = cap = std = mcap = 0.0; nf = 0; capp = 0.0
    for (model, nets, p), n in devs.items():
        p = dict(p)
        if model.startswith("sg13_"):
            fingers = p["ng"] * p["m"] * n
            wf = p["w"] / p["ng"] * 1e6; L = p["l"] * 1e6
            a = fingers * (wf + 1.0) * (L + 0.62); nf += fingers
            if nets[0] == nets[2] and L >= 1.0:      # drain = source, long channel: a MOS capacitor (packs densely)
                mcap += a
            else:
                mos += a
        elif model in ("rppd", "rhigh", "rsil"):
            res += p["w"] * p["l"] * p["m"] * n * 1e12
        elif model == "C":
            capp += p["value"] * n
        elif model in sz:
            std += sz[model] * n / 0.7
    # capacitors: skip wiring estimates (tiny) - ideal caps above 50 fF become MOS caps
    names = re.findall(r"^\s*(C\S*)\s+\S+\s+\S+\s+(\S+)", open(f"build/xschem/{b}.spice").read(), re.M)
    capp = sum(num(v) for nm, v in names if not re.match(r"c(w|vg)", nm, re.I) and num(v) > 50e-15)
    cap = capp / 11.5e-15
    cap += mcap
    dev = mos + res
    rows.append((b, nf, mos, res, cap, std, dev * LOW + cap * CLO + std, dev * HIGH + cap * CHI + std))
print(__doc__.split("\n\n")[0] + "\n")
print(f"{'block':>12} {'fingers':>7} {'MOS um2':>8} {'R um2':>7} {'Ccap um2':>8} {'std um2':>8} {'est. low':>9} {'est. high':>9}")
for r in rows:
    print(f"{r[0]:>12} {r[1]:7.0f} {r[2]:8.0f} {r[3]:7.0f} {r[4]:8.0f} {r[5]:8.0f} {r[6]:9.0f} {r[7]:9.0f}")
lo = sum(r[6] for r in rows); hi = sum(r[7] for r in rows)
dlo, dhi = 23400 / 0.7, 23400 / 0.6
print(f"{'analog':>12} {'':>7} {'':>8} {'':>7} {'':>8} {'':>8} {lo:9.0f} {hi:9.0f}")
print(f"{'digital':>12} {'':>7} {'':>8} {'':>7} {'':>8} {'':>8} {dlo:9.0f} {dhi:9.0f}")
T4 = 404.16 * 313.74
for k, a, c in (("total", lo + dlo, hi + dhi),):
    print(f"{k:>12} {'':>7} {'':>8} {'':>7} {'':>8} {'':>8} {a:9.0f} {c:9.0f}")
print(f"\n2x2 tiles with VAPWR: 404.16 x 313.74 = {T4:.0f} um2: {100*(lo+dlo)/T4:.0f}-{100*(hi+dhi)/T4:.0f} %")
