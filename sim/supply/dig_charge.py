#!/usr/bin/env python3
"""Supply current of pll_digital per operating mode, split by clock domain and clock edge, with the charge per edge,
its time profile and the current's harmonics at 25 MHz. Written by Claude (2026-12-30).

Inputs (made by sim/supply/run_power.sh, then LEAF=1 power.sta.tcl): OpenSTA power per leaf cell with the activity of
the gate-level VCD of each mode (build/supply/leafpow_<mode>_w1.txt, 5 fF of wire per net) and each flip-flop's clock
net (leaf_<mode>_w1.txt); the gate-level VCD itself for the cycle-to-cycle spread of the sigma-delta's switching.

Model of where the charge goes in time (stated assumptions, no placement yet):
- Every flip-flop's clock-only energy (an idle sg13g2_dfrbpq_1: 21.7 fJ a cycle in the typical library, D = Q = 0:
  10.45 fJ at the rising and 10.43 fJ at the falling clock edge) is split half and half between the two edges.
  Anything above that (data switching inside the flop, its Q net and the logic behind it) lands after the rising edge.
- Clock trees not in the synthesised netlist: the project clock (191 flip-flops) gets a tree of C_TREE_CLK
  (pins 0.55 pF + wire and buffers, assumed 0.75 pF more: about 3 mm of clock wire at 0.2 fF/um and 10 buffers);
  sd_clk (87 flops, driven by the kept buf_8) gets 0.1 pF of wire (as verilog/sta/sd_clk.sta.tcl); the counter's
  clock (21 flops, after the kept mux2) 0.03 pF. A tree's charge C x VDD is drawn at its rising edge.
- Pulse shapes: clock-edge charge (trees, clock pins) a triangle 0.3 ns wide; the sigma-delta's data burst a triangle
  from 0.15 to 3.0 ns after mod6 rises (its longest path is about 4.5 ns, verilog/sta/results.txt: most switching is
  in the first adder stages). Zero-delay simulation: glitches are not counted (adders glitch: maybe +20-50 % on the
  data part).
- Clock phases: in lock mod1 rises with the reference; the project clock (assumed from the same crystal) has an
  unknown phase to it, and mod6 rises at a fixed point of each division, also unknown until the layout. The harmonics
  are given for all three edges aligned (the worst case, Q's add) and as a median over random relative phases.

    tools/osic-mac python3 sim/supply/dig_charge.py > sim/supply/results/dig_charge.txt
Writes sim/supply/results/dig_charge.npz (the locked-mode waveform over one 40 ns period, aligned and median cases).
"""
import collections
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..")
B = os.path.join(REPO, "build", "supply")
V = 1.2
F = 25e6
T = 1 / F
E_IDLE = 0.5424828e-6 / F          # J per cycle, idle dfrbpq_1 (OpenSTA, typical, the fixed library)
C_TREE_CLK = 0.55e-12 + 0.75e-12
C_TREE_SD = 0.10e-12
C_TREE_CNT = 0.03e-12
MODES = ["locked", "spi_write", "counting"]


def domain(name, ck):
    if ck:
        if ck.startswith("u_sd/") or ck == "u_xfer/sd_clk" or ck == "n121_":
            return "mod6"
        if ck == "u_cnt/cnt_clk":
            return "mod1"
        return "clk"
    if name.startswith("u_sd/") or name.startswith("u_clkgen/"):
        return "mod6"
    if name.startswith("u_cntmux/"):
        return "mod1"
    return "clk"


def load(mode):
    P = {}
    for ln in open(os.path.join(B, f"leafpow_{mode}_w1.txt")):
        t = ln.split()
        if len(t) == 5 and re.match(r"^-?[0-9]", t[0]):
            P[t[4]] = float(t[3])
    top = {k: v for k, v in P.items() if "/" not in k}
    cells = []
    for ln in open(os.path.join(B, f"leaf_{mode}_w1.txt")):
        t = ln.split()
        cells.append((t[0], t[1], t[2] if len(t) > 2 else ""))
    return P, top, cells


def split(mode):
    """Power per domain: (clock-only flop part, data part), plus the leaf-name misses (the synchronisers)."""
    P, top, cells = load(mode)
    d = collections.defaultdict(lambda: [0.0, 0.0])
    seen = 0.0
    for n, r, ck in cells:
        p = P.get(n, 0.0)
        seen += p
        dm = domain(n, ck)
        if ck:
            d[dm][0] += min(p, E_IDLE * F)
            d[dm][1] += max(p - E_IDLE * F, 0.0)
        else:
            d[dm][1] += p
    # leaf cells OpenSTA reports under other names (u_sync_*: 6 flops, clock-only when idle)
    missing = sum(v for k, v in top.items() if k.startswith("u_sync_")) - sum(
        P.get(n, 0.0) for n, _, _ in cells if n.startswith("u_sync_"))
    d["clk"][0] += max(missing, 0.0)
    return d, sum(top.values())


def sd_cycle_spread(vcd):
    """Toggles of the sigma-delta's nets (module-level, not inside cells) per mod6 period: mean and relative spread."""
    ids, scope, code_mod6 = {}, [], None
    with open(vcd) as f:
        for ln in f:
            if ln.startswith("$scope"):
                scope.append(ln.split()[2])
            elif ln.startswith("$upscope"):
                scope.pop()
            elif ln.startswith("$var"):
                t = ln.split()
                if scope == ["pll_digital", "u_sd"]:
                    ids.setdefault(t[3], int(t[2]))
                if scope == ["pll_digital"] and t[4] == "mod6":
                    code_mod6 = t[3]
            elif ln.startswith("$enddefinitions"):
                break
        last, counts, cur, t_now = {}, [], 0, 0
        for ln in f:
            ln = ln.strip()
            if not ln or ln[0] == "$":
                continue
            if ln[0] == "#":
                t_now = int(ln[1:])
                continue
            if ln[0] in "bB":
                val, code = ln[1:].split()
            else:
                val, code = ln[0], ln[1:]
            if code == code_mod6 and val == "1":
                counts.append(cur)
                cur = 0
            if code in ids:
                prev = last.get(code)
                if prev is not None:
                    w = ids[code]
                    if w == 1:
                        cur += prev != val
                    else:
                        a, b = prev.zfill(w), val.zfill(w)
                        cur += sum(x != y for x, y in zip(a, b))
                last[code] = val
    c = np.array(counts[2:-1], float)
    return c.mean(), c.std() / c.mean(), len(c)


def tri(t, t0, w, q):
    """triangle pulse of charge q from t0, base w"""
    h = 2 * q / w
    x = (t - t0) / w
    return np.where((x >= 0) & (x <= 1), h * (1 - np.abs(2 * x - 1)), 0.0)


def waveform(ev, phases, t):
    """ev: list of (edge, charge, t_offset, width); phases: {'clk': s, 'mod6': s, 'mod1': s}; one period, wrapped."""
    i = np.zeros_like(t)
    for (clk, edge), q, off, w in ev:
        t0 = (phases[clk] + (0 if edge == "r" else T / 2) + off) % T
        for k in (-1, 0, 1):
            i += tri(t, t0 + k * T, w, q)
    return i


def harmonics(i, n=4):
    X = np.fft.rfft(i) / len(i)
    return [2 * abs(X[h]) for h in range(1, n + 1)]


print(__doc__.split("\n\n")[0] + "\n")
rows = {}
for m in MODES:
    d, tot = split(m)
    rows[m] = (d, tot)

print("1. Power from OpenSTA per clock domain (typical library, 1.20 V, 25 C, 5 fF wire per net; uW)")
print(f"{'mode':<10} {'domain':<6} {'flop clock':>10} {'data/logic':>10} {'sum':>8}")
for m in MODES:
    d, tot = rows[m]
    for dm in ("clk", "mod6", "mod1"):
        a, b = d[dm]
        print(f"{m:<10} {dm:<6} {a * 1e6:10.1f} {b * 1e6:10.1f} {(a + b) * 1e6:8.1f}")
    print(f"{m:<10} {'all':<6} {'':>10} {'':>10} {sum(sum(v) for v in d.values()) * 1e6:8.1f}   (OpenSTA total {tot * 1e6:.1f})")

ptree = {"clk": C_TREE_CLK * V * V * F, "mod6": C_TREE_SD * V * V * F, "mod1": C_TREE_CNT * V * V * F}
print("\n2. Clock trees added by hand (not in the netlist; charge C x VDD at each rising edge; uW)")
for k, v in ptree.items():
    print(f"   {k:<5} {v * 1e6:6.1f} uW  ({ {'clk': C_TREE_CLK, 'mod6': C_TREE_SD, 'mod1': C_TREE_CNT}[k] * 1e12:.2f} pF)")

print("\n3. Supply current and charge per 40 ns cycle, per mode (cells + trees)")
print(f"{'mode':<10} {'P uW':>7} {'I avg uA':>9} {'Q/cycle pC':>10}")
summary = {}
for m in MODES:
    d, _ = rows[m]
    p = sum(sum(v) for v in d.values()) + sum(ptree.values())
    summary[m] = p
    print(f"{m:<10} {p * 1e6:7.1f} {p / V * 1e6:9.1f} {p / V / F * 1e12:10.2f}")

# events for the locked mode
d, _ = rows["locked"]
ev = []
for clk in ("clk", "mod6", "mod1"):
    a, b = d[clk]
    qa = a / V / F
    qt = {"clk": C_TREE_CLK, "mod6": C_TREE_SD, "mod1": C_TREE_CNT}[clk] * V
    ev.append(((clk, "r"), qa / 2 + qt, 0.0, 0.3e-9))
    ev.append(((clk, "f"), qa / 2, 0.0, 0.3e-9))
    if b > 0:
        qb = b / V / F
        if clk == "mod6":
            ev.append(((clk, "r"), qb, 0.15e-9, 2.85e-9))
        else:
            ev.append(((clk, "r"), qb, 0.0, 0.5e-9))
print("\n4. Locked mode (the operating state): charge per edge and its pulse")
print(f"{'edge':<10} {'Q pC':>7} {'start ns':>8} {'width ns':>8} {'peak mA':>8}")
for (clk, e), q, off, w in ev:
    print(f"{clk + (' rise' if e == 'r' else ' fall'):<10} {q * 1e12:7.3f} {off * 1e9:8.2f} {w * 1e9:8.2f} {2 * q / w * 1e3:8.2f}")
qsum = sum(q for _, q, _, _ in ev)
print(f"{'sum':<10} {qsum * 1e12:7.3f}   (I avg {qsum * F * 1e6:.1f} uA)")

t = np.arange(0, T, 5e-12)
al = waveform(ev, {"clk": 0.0, "mod6": 0.0, "mod1": 0.0}, t)
rng = np.random.default_rng(1)
hs = []
for _ in range(2000):
    ph = {"clk": 0.0, "mod6": rng.uniform(0, T), "mod1": rng.uniform(0, T)}
    hs.append(harmonics(waveform(ev, ph, t)))
hs = np.array(hs)
med_idx = int(np.argsort(hs[:, 0])[len(hs) // 2])
rng = np.random.default_rng(1)
phs = [{"clk": 0.0, "mod6": rng.uniform(0, T), "mod1": rng.uniform(0, T)} for _ in range(2000)]
med = waveform(ev, phs[med_idx], t)
ha = harmonics(al)
print("\n5. Locked mode: harmonics of the digital's supply current (A peak of each sine, uA)")
print(f"{'case':<34} {'25 MHz':>8} {'50 MHz':>8} {'75 MHz':>8} {'100 MHz':>8} {'peak mA':>8}")
print(f"{'all edges aligned (worst)':<34} " + " ".join(f"{x * 1e6:8.1f}" for x in ha) + f" {al.max() * 1e3:8.2f}")
print(f"{'random phases, median':<34} " + " ".join(f"{np.median(hs[:, k]) * 1e6:8.1f}" for k in range(4)))
print(f"{'random phases, 90th percentile':<34} " + " ".join(f"{np.percentile(hs[:, k], 90) * 1e6:8.1f}" for k in range(4)))
print(f"{'bound 2 x I avg':<34} {2 * qsum * F * 1e6:8.1f}")

mean, spread, n = sd_cycle_spread(os.path.join(B, "locked.vcd"))
print(f"\n6. Sigma-delta switching per division (locked, {n} divisions of the VCD): {mean:.0f} net toggles on average, "
      f"cycle-to-cycle spread {spread * 100:.0f} % rms.")
qsd = d["mod6"][1] / V / F
print(f"   On its data charge ({qsd * 1e12:.2f} pC) that is {spread * qsd * 1e12:.2f} pC rms per division: noise spread "
      "over all frequencies, not a line (the 25 MHz lines come from the mean charge).")

# 7. phase of mod6 against the project clock (mod1 kept 0.45 of a division after mod6, as in the testbench)
phis = np.linspace(0, T, 81)[:-1]
hp = np.array([harmonics(waveform(ev, {"clk": 0.0, "mod6": ph, "mod1": (ph + 0.45 * T) % T}, t)) for ph in phis])
print("\n7. Locked mode against the phase of mod6 to the project clock's rising edge (uA, amplitude):")
for k, nm in enumerate(("25 MHz", "50 MHz")):
    print(f"   {nm}: {hp[:, k].min() * 1e6:6.1f} (at {phis[hp[:, k].argmin()] * 1e9:4.1f} ns) to {hp[:, k].max() * 1e6:6.1f} "
          f"(at {phis[hp[:, k].argmax()] * 1e9:4.1f} ns)")

# 8. what-if: the project clock gated off the idle registers (an integrated clock gate on everything but the six
#    SPI synchroniser flops, opened only while CS_n is low or a counter / copy is pending): keep 6 flops and 0.05 pF
ev_g = []
for (clk, e), q, off, w in ev:
    if clk == "clk" and w == 0.3e-9:
        qa6 = 6 * E_IDLE / V
        q = qa6 / 2 + (0.05e-12 * V if e == "r" else 0.0)
    ev_g.append(((clk, e), q, off, w))
alg = waveform(ev_g, {"clk": 0.0, "mod6": 0.0, "mod1": 0.0}, t)
medg = waveform(ev_g, phs[med_idx], t)
hsg = np.array([harmonics(waveform(ev_g, ph, t)) for ph in phs[:500]])
qg = sum(q for _, q, _, _ in ev_g)
print(f"\n8. What-if, project clock gated off the idle registers (6 synchroniser flops left, 0.05 pF of tree): "
      f"I avg {qg * F * 1e6:.1f} uA ({qg * 1e12:.2f} pC a cycle);")
print(f"   harmonics aligned: " + ", ".join(f"{x * 1e6:.1f}" for x in harmonics(alg)) + " uA (25 / 50 / 75 / 100 MHz)")

np.savez(os.path.join(HERE, "results", "dig_charge.npz"), t=t, i_aligned=al, i_median=med, T=T,
         i_aligned_gated=alg, i_median_gated=medg, h_med=np.median(hs, axis=0), h_med_gated=np.median(hsg, axis=0), phis=phis, h_phase=hp,
         i_avg=qsum * F, P=np.array([summary[m] for m in MODES]))
print("""
Notes: OpenSTA 3.1.0 with the PDK's liberty as shipped gives about 2 x these numbers (locked 0.49 mW from the cells
alone, against 0.25 mW): it adds each pin's unconditional internal_power group to the matching state's (see
lib_nodefault.py); the numbers here use the library with that group removed. Leakage is under 0.3 uW in every mode.""")
