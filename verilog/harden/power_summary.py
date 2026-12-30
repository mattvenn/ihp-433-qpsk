#!/usr/bin/env python3
"""Summary of the pll_digital power runs (verilog/harden/power.sh): totals by OpenSTA group, power by clock domain and
kind of cell, the charge per clock cycle (I_avg / f) per domain and a rough peak current per edge. Written by Claude
(2026-12-30).
    python3 verilog/harden/power_summary.py [build/harden/power/<TAG>]   -> <dir>/summary.txt (and the console)

Peak current per edge (a quick estimate, not a simulation): each cell's average charge per cycle, P / (V f), is
spread evenly over its current window after the clock edge (OpenSTA arrivals, typical corner, from the port; SPEF
wires on the hardened netlist): from its earliest input arrival (a flip-flop's CLK pin) to its latest output arrival
plus the output slew, then summed in 50 ps bins. Clock-network cells put half of their charge on
the rising edge and half on the falling edge (T / 2 later); flip-flops and logic all on the rising edge (the flops'
falling-clock internal energy is small). Every domain's rising edge is put at t = 0, the worst alignment; in lock the
three 25 MHz clocks keep a fixed but unknown phase to each other. "mixed" logic (reached from two domains: the
crossings) is left out of the per-domain peaks and kept in the total.
"""
import math
import os
import re
import sys

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
P = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "build", "harden", "power", "main")
VDD, F, T = 1.2, 25.0e6, 40.0
BIN = 0.05                       # ns
RUNS = [("supply_vcd", "supply estimate's own synthesis netlist and gate-level VCD (sim/supply/locked_gl.vcd), no wires"),
        ("syn_default", "synthesis netlist, default activity, no wires"),
        ("syn_vcd", "synthesis netlist, VCD activity (locked), no wires"),
        ("pnr_vcd_nowire", "hardened netlist, VCD activity, no wires (pins only)"),
        ("pnr_vcd", "hardened netlist, VCD activity, extracted wires (SPEF)"),
        ("syn_rtlvcd", "synthesis netlist, supply estimate's RTL VCD (sim/supply/locked_rtl.vcd), no wires"),
        ("pnr_rtlvcd", "hardened netlist, supply estimate's RTL VCD, extracted wires"),
        ("pnr_default", "hardened netlist, default activity, extracted wires")]
DOMS = ["clk", "mod6", "cnta"]
DNAME = {"clk": "project clock clk", "mod6": "sigma-delta sd_clk (mod6)", "cnta": "counter cnt_clk (mod1)"}


def groups(name):
    g = {}
    for line in open(os.path.join(P, name + ".power.txt")):
        m = re.match(r"(Sequential|Combinational|Clock|Total)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)", line)
        if m:
            g[m.group(1)] = [float(x) for x in m.groups()[1:]]
    return g


def insts(name):
    rows = []
    for line in open(os.path.join(P, name + ".inst.txt")):
        if line.startswith("#"):
            continue
        f = line.split()
        a = [float(x) for x in f[7:11]]
        rows.append(dict(n=f[0], ref=f[1], dom=f[2], kind=f[3], pi=float(f[4]), ps=float(f[5]), pl=float(f[6]),
                         rmin=a[0], rmax=a[1], fmin=a[2], fmax=a[3]))
    return rows


def deposit(hist, q, lo, hi):
    """Spread charge q evenly over [lo, hi] ns into BIN-wide bins."""
    i0, i1 = int(math.floor(lo / BIN)), int(math.floor(hi / BIN))
    n = i1 - i0 + 1
    for i in range(i0, i1 + 1):
        hist[i] = hist.get(i, 0.0) + q / n


def peaks(rows):
    hist = {d: {} for d in DOMS + ["all"]}
    for r in rows:
        if r["dom"] not in DOMS or r["kind"] == "phys":
            continue
        q = (r["pi"] + r["ps"]) / (VDD * F)              # C per cycle
        if q <= 0:
            continue
        for lo, hi, frac in (((r["rmin"], r["rmax"], 0.5), (r["fmin"], r["fmax"], 0.5)) if r["kind"] == "clock"
                             else ((r["rmin"], r["rmax"], 1.0),)):
            if math.isnan(lo):
                lo = hi = 0.0
            hi = min(hi, lo + T / 2)                     # a path longer than half a period would be a timing case
            for h in (hist[r["dom"]], hist["all"]):
                deposit(h, q * frac, lo, hi)
    out = {}
    for d, h in hist.items():
        if not h:
            out[d] = (0.0, 0.0, 0.0)
            continue
        i = max(h, key=h.get)
        k = int(round(0.2 / BIN))                        # 200 ps running window
        w4 = max(sum(h.get(j, 0.0) for j in range(s, s + k)) for s in range(min(h) - k, max(h) + 1))
        out[d] = (h[i] / (BIN * 1e-9), i * BIN, w4 / 0.2e-9)   # A in the worst bin, its time ns, A over 200 ps
    return out, hist


def main():
    lines = []
    w = lines.append
    w("Power of pll_digital at the typical corner (1.20 V, 25 C), all clocks 25 MHz (40 ns). Made by")
    w("verilog/harden/power.sh (OpenSTA 3.1.0 report_power). Units: uW, pC per cycle, mA.")
    w("")
    for name, desc in RUNS:
        if not os.path.exists(os.path.join(P, name + ".inst.txt")):
            continue
        g = groups(name)
        rows = insts(name)
        w(f"== {name}: {desc}")
        w("  group           internal  switching   leakage     total")
        for k in ("Sequential", "Combinational", "Clock", "Total"):
            v = g[k]
            w(f"  {k:14s} {v[0]*1e6:9.1f} {v[1]*1e6:10.1f} {v[2]*1e6:9.3f} {v[3]*1e6:9.1f}")
        tot = g["Total"][3]
        w(f"  average current {tot / VDD * 1e3:.3f} mA; charge per 40 ns cycle {tot / (VDD * F) * 1e12:.2f} pC")
        w("  by domain and kind (internal + switching + leakage, uW; cells):")
        w("  domain     clock-net        flops       logic(hold)        logic(other)      total    Q/cycle  I_avg")
        pk, hist = peaks(rows)
        with open(os.path.join(P, name + ".edge.csv"), "w") as fc:
            fc.write("t_ns," + ",".join(f"{d}_mA" for d in DOMS + ["all"]) + "\n")
            for j in range(min(hist["all"]), max(hist["all"]) + 1):
                fc.write(f"{j*BIN:.3f}," + ",".join(f"{hist[d].get(j, 0.0)/(BIN*1e-9)*1e3:.3f}" for d in DOMS + ["all"]) + "\n")
        for d in DOMS + ["mixed", "none"]:
            sel = [r for r in rows if r["dom"] == d]
            if not sel:
                continue
            def s(pred):
                rr = [r for r in sel if pred(r)]
                return sum(r["pi"] + r["ps"] + r["pl"] for r in rr) * 1e6, len(rr)
            c = s(lambda r: r["kind"] == "clock")
            q = s(lambda r: r["kind"] == "seq")
            h = s(lambda r: r["kind"] == "comb" and r["ref"].startswith("sg13g2_dlygate"))
            o = s(lambda r: r["kind"] == "comb" and not r["ref"].startswith("sg13g2_dlygate"))
            t = c[0] + q[0] + h[0] + o[0]
            w(f"  {d:6s} {c[0]:7.1f} ({c[1]:3d}) {q[0]:7.1f} ({q[1]:3d}) {h[0]:7.1f} ({h[1]:3d}) "
              f"{o[0]:9.1f} ({o[1]:4d}) {t:9.1f} {t*1e-6/(VDD*F)*1e12:7.2f} {t*1e-6/VDD*1e3:7.3f}")
        phys = sum(r["pl"] for r in rows if r["kind"] == "phys") * 1e6
        w(f"  fill / decap / tie leakage {phys:.3f} uW")
        w(f"  rough peak current per edge (rising edges aligned): worst {BIN*1e3:.0f} ps bin, worst 200 ps average")
        for d in DOMS + ["all"]:
            i, t0, i4 = pk[d]
            w(f"    {d:5s} {i*1e3:7.2f} mA at {t0:5.2f} ns   {i4*1e3:7.2f} mA")
        w("")
    open(os.path.join(P, "summary.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
