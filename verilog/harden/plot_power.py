#!/usr/bin/env python3
"""Figure for verilog/harden/results.md: (a) average power of pll_digital by clock domain and kind of cell, synthesis
netlist against the hardened macro (default and smaller clock-tree buffers), locked-state activity, corrected typical
liberty; (b) the rough current profile after a rising clock edge of the hardened macro. Written by Claude (2026-12-30).
    tools/osic-mac python3 verilog/harden/plot_power.py        (after verilog/harden/power.sh for TAG main and leancts)
Writes docs/img/harden_power.png.
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
P = os.path.join(REPO, "build", "harden", "power")
DOMS = ["clk", "mod6", "cnta"]
KINDS = [("clock", "clock network"), ("seq", "flip-flops"), ("comb", "logic incl. hold buffers")]


def by_dom_kind(path):
    tot = {(d, k): 0.0 for d in DOMS for k, _ in KINDS}
    for line in open(path):
        if line.startswith("#"):
            continue
        f = line.split()
        d, k = f[2], f[3]
        if (d, k) in tot:
            tot[(d, k)] += (float(f[4]) + float(f[5]) + float(f[6])) * 1e6
    return tot


cases = [("synthesis\n(no clock tree)", os.path.join(P, "main", "nodef", "syn_vcd.inst.txt")),
         ("hardened\n(default CTS)", os.path.join(P, "main", "nodef", "pnr_vcd.inst.txt")),
         ("hardened\n(buf_2/4 CTS)", os.path.join(P, "leancts", "nodef", "pnr_vcd.inst.txt"))]
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), facecolor="white")
colours = {"clock": "tab:blue", "seq": "tab:orange", "comb": "black"}
hatches = {"clk": "", "mod6": "//", "cnta": ".."}
width = 0.6
for i, (label, path) in enumerate(cases):
    t = by_dom_kind(path)
    bottom = 0.0
    for d in DOMS:
        for k, kl in KINDS:
            v = t[(d, k)]
            ax1.bar(i, v, width, bottom=bottom, color=colours[k], hatch=hatches[d], edgecolor="white",
                    alpha=0.85 if k != "comb" else 0.6)
            bottom += v
    ax1.text(i, bottom + 8, f"{bottom:.0f} uW\n{bottom / 1.2 / 1e3:.3f} mA", ha="center", va="bottom", fontsize=9)
ax1.set_xticks(range(len(cases)))
ax1.set_xticklabels([c[0] for c in cases])
ax1.set_ylabel("average power at 1.20 V, typical (uW)")
ax1.set_ylim(0, 700)
ax1.set_title("(a) locked state, all clocks 25 MHz")
from matplotlib.patches import Patch
handles = [Patch(facecolor=colours[k], label=kl) for k, kl in KINDS]
handles += [Patch(facecolor="white", edgecolor="black", hatch=hatches[d] * 2, label=n)
            for d, n in zip(DOMS, ["project clock clk", "sigma-delta sd_clk", "counter cnt_clk"])]
ax1.legend(handles=handles, fontsize=8, loc="upper left")

styles = {"clk": ("tab:blue", "-"), "mod6": ("tab:orange", "--"), "cnta": ("black", ":"), "all": ("black", "-")}
names = {"clk": "project clock", "mod6": "sigma-delta", "cnta": "counter", "all": "sum (edges aligned)"}
rows = list(csv.DictReader(open(os.path.join(P, "main", "nodef", "pnr_vcd.edge.csv"))))
t = [float(r["t_ns"]) for r in rows]
for d in DOMS + ["all"]:
    c, ls = styles[d]
    ax2.step(t, [float(r[d + "_mA"]) for r in rows], where="post", color=c, linestyle=ls,
             linewidth=1.0 if d == "all" else 1.5, label=names[d])
ax2.set_xlim(0, 2.0)
ax2.set_xlabel("time after the rising clock edge at the macro's pin (ns)")
ax2.set_ylabel("estimated supply current (mA, 50 ps bins)")
ax2.set_title("(b) hardened, default CTS: current after an edge")
ax2.legend(fontsize=8)
ax2.grid(alpha=0.3)
fig.tight_layout()
out = os.path.join(REPO, "docs", "img", "harden_power.png")
fig.savefig(out, dpi=130, facecolor="white")
print(out)
