"""Matt's TSPC /2/3 cell as a netlist builder (topology and sizing rules Matt's, netlist Claude's).
Shared by div23_tspc.py and clkbuf.py. Nodes: ck, d, q, hold, ctl, vdd, 0 (plus internal a, bb, x, nm, h1m, ...)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import nm, pm   # noqa: E402

L = 0.13
WN, WP = 2.0, 4.0


def pstage(pre, inp, out, wp=WP, wn=WN):
    """PMOS-clocked stage: VDD - P(in) - P(clk) - out - N(in) - GND (stacked PMOS doubled)."""
    return (pm(f"{pre}pi", f"{pre}m", inp, "vdd", 2 * wp, L) + pm(f"{pre}pc", out, "ck", f"{pre}m", 2 * wp, L)
            + nm(f"{pre}ni", out, inp, "0", wn, L))


def nstage(pre, inp, out, wp=WP, wn=WN):
    """NMOS-clocked stage: VDD - P(in) - out - N(clk) - N(in) - GND (stacked NMOS doubled)."""
    return (pm(f"{pre}pi", out, inp, "vdd", wp, L) + nm(f"{pre}nc", out, "ck", f"{pre}m", 2 * wn, L)
            + nm(f"{pre}ni", f"{pre}m", inp, "0", 2 * wn, L))


def cell():
    s = "* main flip-flop\n"
    s += pstage("S1", "d", "a") + pstage("S2", "a", "bb") + nstage("S3", "bb", "x")
    s += nstage("S4", "x", "q", wp=2 * WP, wn=2 * WN)                      # drives NOR, hold flop, next cell: x2
    s += "* NOR(q, hold) -> d: PMOS in series (doubled), NMOS in parallel\n"
    s += pm("Npq", "nm", "q", "vdd", 2 * WP, L) + pm("Nph", "d", "hold", "nm", 2 * WP, L)
    s += nm("Nnq", "d", "q", "0", WN, L) + nm("Nnh", "d", "hold", "0", WN, L)
    s += "* hold flip-flop: first stage a PMOS-clocked NAND(q, ctl)\n"
    s += pm("H1pq", "h1m", "q", "vdd", 2 * WP, L) + pm("H1pc", "h1m", "ctl", "vdd", 2 * WP, L)
    s += pm("H1pk", "ha", "ck", "h1m", 2 * WP, L)
    s += nm("H1nq", "ha", "q", "h1n", 2 * WN, L) + nm("H1nc", "h1n", "ctl", "0", 2 * WN, L)
    s += pstage("H2", "ha", "hb") + nstage("H3", "hb", "hx") + nstage("H4", "hx", "hold")
    return s
