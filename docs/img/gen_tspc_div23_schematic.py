#!/usr/bin/env python3
"""Matt's TSPC /2/3 cell, transistor level, drawn from the netlist in sim/div/div23_tspc.py (no xschem yet):
docs/img/tspc_div23_schematic.png. Data and feedback nets are wired; the clock (ck) and the static ctl input are
shown as net labels.

    tools/osic-mac python3 docs/img/gen_tspc_div23_schematic.py
"""
import os

import schemdraw
import schemdraw.elements as e

HERE = os.path.dirname(os.path.abspath(__file__))
BLUE, ORANGE, GREY = "#1f77b4", "#ff7f0e", "0.4"
schemdraw.config(fontsize=11, lw=1.3)
WN, WP = 2, 4
d = schemdraw.Drawing(show=False)
P = 2.0     # device pitch in a stack


def wire(*pts, color="black"):
    for a, b in zip(pts, pts[1:]):
        d.add(e.Line().at(a).to(b).color(color))


def dot(p, color="black"):
    d.add(e.Dot(radius=0.09).at(p).color(color))


def lab(p, s, loc="right", color="black", fs=10):
    d.add(e.Label().right().at(p).label(s, loc=loc, fontsize=fs, color=color))


def fet(kind, x, ytop, side, name, w, net=None):
    """Top terminal at (x, ytop). side: 'L' or 'R' gate. net: draw a net label on the gate instead of a wire.
    Returns (bottom point, gate lead end)."""
    el = (e.NFet if kind == "n" else e.PFet)().right()
    if side == "L":
        el = el.reverse()
    d.add(el.at((x, ytop)).anchor("drain" if kind == "n" else "source"))
    gx, gy = x + (-1.37 if side == "L" else 1.37), ytop - 0.75
    end = (gx + (-0.45 if side == "L" else 0.45), gy)
    c = ORANGE if net == "ck" else "black"
    wire((gx, gy), end, color=c)
    if net:
        lab((end[0] + (-0.05 if side == "L" else 0.05), gy), net, loc="left" if side == "L" else "right", color=c)
    # size label on the side away from the gate
    sx = x + (0.2 if side == "L" else -0.2)
    lab((sx, ytop - 0.75), f"{name}\n{w:g}", loc="right" if side == "L" else "left", color=GREY, fs=7.5)
    return (x, ytop - 1.5), end


def top(x, y):
    d.add(e.Vdd().at((x, y)).label("", fontsize=1))


def bottom(x, y):
    d.add(e.Ground().at((x, y)))


def pstage(x, y, name, w_in_p, w_ck, w_in_n):
    """PMOS-clocked stage: VDD - P(in) - P(ck) - out - N(in) - GND. Returns (input gate ends, out point)."""
    top(x, y)
    wire((x, y), (x, y - 0.4))
    b, g1 = fet("p", x, y - 0.4, "L", f"{name}pi", w_in_p)
    wire(b, (x, y - 0.4 - P))
    b, _ = fet("p", x, y - 0.4 - P, "R", f"{name}pc", w_ck, "ck")
    out = (x, y - 0.4 - 2 * P + 0.25)
    wire(b, (x, y - 0.4 - 2 * P))
    b, g2 = fet("n", x, y - 0.4 - 2 * P, "L", f"{name}ni", w_in_n)
    wire(b, (x, b[1] - 0.4))
    bottom(x, b[1] - 0.4)
    dot(out)
    return (g1, g2), out


def nstage(x, y, name, w_in_p, w_ck, w_in_n):
    """NMOS-clocked stage: VDD - P(in) - out - N(ck) - N(in) - GND."""
    top(x, y)
    wire((x, y), (x, y - 0.4))
    b, g1 = fet("p", x, y - 0.4, "L", f"{name}pi", w_in_p)
    out = (x, y - 0.4 - P + 0.25)
    wire(b, (x, y - 0.4 - P))
    b, _ = fet("n", x, y - 0.4 - P, "R", f"{name}nc", w_ck, "ck")
    wire(b, (x, y - 0.4 - 2 * P))
    b, g2 = fet("n", x, y - 0.4 - 2 * P, "L", f"{name}ni", w_in_n)
    wire(b, (x, b[1] - 0.4))
    bottom(x, b[1] - 0.4)
    dot(out)
    return (g1, g2), out


def connect_in(gates, src, xv, color="black"):
    """Input vertical at xv joining both input gates, fed from src (an output point) by a horizontal."""
    g1, g2 = gates
    wire(g1, (xv, g1[1]), (xv, g2[1]), g2, color=color)
    wire(src, (xv, src[1]), color=color)
    dot((xv, src[1]), color)


Y1, Y2 = 0.0, -13.0
X = [0, 8, 14, 20, 26]
lab((-4, 4.6), "Matt's TSPC ÷2/3 cell (sim/div/div23_tspc.py): 30 transistors, W in µm, all L = 0.13 µm (lv devices)",
    fs=14)
lab((-4, 3.7), "ctl = 0: ÷2 (hold stays 0, so d = NOT q).   ctl = 1: ÷3 (hold = q AND ctl, one clock later; "
    "q, hold: 00 → 10 → 01 → 00).", fs=10)
lab((-4, 3.0), "Stages 1-2 (PMOS-clocked) are transparent while ck is low, stages 3-4 (NMOS-clocked) while ck is high. "
    "ck (orange) and ctl are net labels; q and hold (blue) are the feedback.", fs=10)
lab((-1.8, 1.6), "Main flip-flop", color=BLUE, fs=12)

# ---- NOR(q, hold) -> d: PMOS Npq (q) over Nph (hold) in series, NMOS Nnq (q) and Nnh (hold) in parallel
x0 = X[0]
top(x0, Y1)
wire((x0, Y1), (x0, Y1 - 0.4))
b, g_npq = fet("p", x0, Y1 - 0.4, "L", "Npq", 2 * WP)
wire(b, (x0, Y1 - 0.4 - P))
b, g_nph = fet("p", x0, Y1 - 0.4 - P, "R", "Nph", 2 * WP)
yj = Y1 - 0.4 - 2 * P + 0.25
wire(b, (x0, yj), (x0 + 3, yj), (x0 + 3, Y1 - 0.4 - 2 * P))
wire((x0, yj), (x0, Y1 - 0.4 - 2 * P))
d_out = (x0, yj)
dot(d_out)
b1, g_nnq = fet("n", x0, Y1 - 0.4 - 2 * P, "L", "Nnq", WN)
b2, g_nnh = fet("n", x0 + 3, Y1 - 0.4 - 2 * P, "R", "Nnh", WN)
yb = b1[1] - 0.3
wire(b1, (x0, yb), (x0 + 3, yb), b2)
bottom(x0, yb)
lab((x0 - 0.3, Y1 + 0.9), "NOR(q, hold)", fs=9)

# ---- main flip-flop stages
g, o1 = pstage(X[1], Y1, "S1", 2 * WP, 2 * WP, WN)
connect_in(g, (x0 + 3, yj), X[1] - 2.3)
lab((X[1] - 2.25, yj + 0.15), "d", fs=11)
g, o2 = pstage(X[2], Y1, "S2", 2 * WP, 2 * WP, WN)
connect_in(g, o1, X[2] - 2.3)
lab((X[2] - 2.25, o1[1] + 0.15), "a", fs=11)
g, o3 = nstage(X[3], Y1, "S3", WP, 2 * WN, 2 * WN)
connect_in(g, o2, X[3] - 2.3)
lab((X[3] - 2.25, o2[1] + 0.15), "b", fs=11)
g, o4 = nstage(X[4], Y1, "S4", 2 * WP, 4 * WN, 4 * WN)
connect_in(g, o3, X[4] - 2.3)
lab((X[4] - 2.25, o3[1] + 0.15), "x", fs=11)
for xs, t in zip(X[1:], ("stage 1", "stage 2", "stage 3", "stage 4 (×2)")):
    lab((xs - 0.6, Y1 + 0.9), t, fs=9)

# ---- hold flip-flop
lab((-1.8, Y2 + 1.6), "Hold flip-flop: hold = AND(q, ctl), one clock later", color=BLUE, fs=12)
XH = [0, 8, 14, 20]
x0h = XH[0]
top(x0h, Y2)
wire((x0h, Y2), (x0h, Y2 - 0.4), (x0h + 3, Y2 - 0.4))
b1, g_h1pq = fet("p", x0h, Y2 - 0.4, "L", "H1pq", 2 * WP)
b2, _ = fet("p", x0h + 3, Y2 - 0.4, "R", "H1pc", 2 * WP, "ctl")
wire(b1, (x0h, Y2 - 0.4 - P + 0.25), (x0h + 3, Y2 - 0.4 - P + 0.25), b2)
wire((x0h, Y2 - 0.4 - P + 0.25), (x0h, Y2 - 0.4 - P))
b, _ = fet("p", x0h, Y2 - 0.4 - P, "R", "H1pk", 2 * WP, "ck")
ha = (x0h, Y2 - 0.4 - 2 * P + 0.25)
wire(b, (x0h, Y2 - 0.4 - 2 * P))
dot(ha)
b, g_h1nq = fet("n", x0h, Y2 - 0.4 - 2 * P, "L", "H1nq", 2 * WN)
wire(b, (x0h, Y2 - 0.4 - 3 * P))
b, _ = fet("n", x0h, Y2 - 0.4 - 3 * P, "L", "H1nc", 2 * WN, "ctl")
wire(b, (x0h, b[1] - 0.4))
bottom(x0h, b[1] - 0.4)
lab((x0h - 0.3, Y2 + 0.9), "stage 1: NAND(q, ctl)", fs=9)
g, h2 = pstage(XH[1], Y2, "H2", 2 * WP, 2 * WP, WN)
connect_in(g, ha, XH[1] - 2.3)
lab((XH[1] - 2.25, ha[1] + 0.15), "ha", fs=11)
g, h3 = nstage(XH[2], Y2, "H3", WP, 2 * WN, 2 * WN)
connect_in(g, h2, XH[2] - 2.3)
lab((XH[2] - 2.25, h2[1] + 0.15), "hb", fs=11)
g, h4 = nstage(XH[3], Y2, "H4", WP, 2 * WN, 2 * WN)
connect_in(g, h3, XH[3] - 2.3)
lab((XH[3] - 2.25, h3[1] + 0.15), "hx", fs=11)
for xs, t in zip(XH[1:], ("stage 2", "stage 3", "stage 4")):
    lab((xs - 0.6, Y2 + 0.9), t, fs=9)

# ---- feedback: q (blue) from stage 4 to the NOR and the hold flip-flop's NAND; q also out to the next cell
yq, yh = Y1 - 8.0, Y1 - 9.0
xq = X[4] + 2.3
wire(o4, (xq, o4[1]), color=BLUE)
dot((xq, o4[1]), BLUE)
wire((xq, o4[1]), (xq + 1.5, o4[1]), color=BLUE)
lab((xq + 1.55, o4[1]), "q → next cell", color=BLUE, fs=11)
xl = x0 - 2.3
wire((xq, o4[1]), (xq, yq), (xl, yq), color=BLUE)
wire(g_npq, (xl, g_npq[1]), (xl, g_h1nq[1]), g_h1nq, color=BLUE)
wire(g_nnq, (xl, g_nnq[1]), color=BLUE)
wire(g_h1pq, (xl, g_h1pq[1]), color=BLUE)
for p in ((xl, g_nnq[1]), (xl, yq), (xl, g_h1pq[1])):
    dot(p, BLUE)
lab((xl - 0.1, yq + 0.25), "q", loc="left", color=BLUE, fs=11)

# ---- feedback: hold (blue) from the hold flip-flop to the NOR (crosses q once, and d once: no dots there)
xh = XH[3] + 2.3
wire(h4, (xh, h4[1]), (xh, yh), (x0 + 4.9, yh), color=BLUE)
xr = x0 + 4.9
wire((xr, yh), (xr, g_nph[1]), g_nph, color=BLUE)
wire(g_nnh, (xr, g_nnh[1]), color=BLUE)
dot((xr, g_nnh[1]), BLUE)
lab((xh + 0.1, h4[1] + 0.25), "hold", color=BLUE, fs=11)
d.save(os.path.join(HERE, "tspc_div23_schematic.png"), dpi=150, transparent=False)
print("wrote tspc_div23_schematic.png")
