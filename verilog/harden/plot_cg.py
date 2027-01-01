#!/usr/bin/env python3
"""Figure 2 of verilog/harden/results.md: the hardened pll_digital before and after clock gating, locked state.
Written by Claude (2026-12-30).
    tools/osic-mac python3 verilog/harden/plot_cg.py      -> docs/img/harden_cg.png
(a) average power by clock domain (corrected liberty, SPEF) for the five runs; (b) supply current after the rising
edges (all three domains' edges aligned), before (main) and the current default (cgsd) (build/harden/power/<run>/nodef/).
"""
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
RUNS = [("main", "default tree"), ("cg", "default tree,\ngated"), ("leancts", "buf_2 / buf_4"),
        ("cg_leancts", "buf_2 / buf_4,\ngated"), ("cgsd", "buf_2 / buf_4,\ngated + sd word")]


def domains(run):
    txt = open(os.path.join(REPO, "build", "harden", "power", run, "nodef", "summary.txt")).read()
    blk = txt.split("== pnr_vcd:")[1].split("\n\n")[0]
    out = {}
    for d in ("clk", "mod6", "cnta"):
        m = re.search(rf"^\s+{d}\s.*?\)\s+([0-9.]+)\s+[0-9.]+\s+[0-9.]+\s*$", blk, re.M)
        out[d] = float(m.group(1))
    return out


fig, ax = plt.subplots(1, 2, figsize=(12, 4.4), facecolor="white")
x = np.arange(len(RUNS))
bottom = np.zeros(len(RUNS))
for d, col, hatch, lab in (("clk", "tab:blue", "", "project clock (clk)"), ("mod6", "tab:orange", "", "sigma-delta (mod6)"),
                           ("cnta", "black", "", "counter (mod1)")):
    v = np.array([domains(r)[d] for r, _ in RUNS])
    ax[0].bar(x, v, 0.6, bottom=bottom, color=col, label=lab, edgecolor="black")
    bottom += v
for xi, b in zip(x, bottom):
    ax[0].text(xi, b + 8, f"{b:.0f} uW", ha="center", fontsize=9)
ax[0].set_xticks(x, [n for _, n in RUNS], fontsize=8)
ax[0].set_ylabel("average power, locked (uW)")
ax[0].set_title("Fig. 2a: hardened macro by clock domain")
ax[0].legend(fontsize=8)
ax[0].grid(True, axis="y", alpha=0.3)
for run, st, col, lab in (("main", "-", "tab:blue", "before gating"), ("cgsd", "--", "tab:orange", "gated (now default)")):
    d = np.genfromtxt(os.path.join(REPO, "build", "harden", "power", run, "nodef", "pnr_vcd.edge.csv"), delimiter=",",
                      names=True)
    ax[1].plot(d["t_ns"], d["all_mA"], st, color=col, label=f"{lab}: peak {d['all_mA'].max():.1f} mA (50 ps bins)")
    ax[1].plot(d["t_ns"], d["clk_mA"], ":", color=col, lw=1, label=f"{lab}, project clock only")
ax[1].set_xlim(-0.2, 3)
ax[1].set_xlabel("time after the rising clock edges at the macro's pins (ns)")
ax[1].set_ylabel("supply current (mA)")
ax[1].set_title("Fig. 2b: current after the edges")
ax[1].legend(fontsize=8)
ax[1].grid(True, alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(REPO, "docs", "img", "harden_cg.png"), dpi=130, facecolor="white")
print("docs/img/harden_cg.png")
