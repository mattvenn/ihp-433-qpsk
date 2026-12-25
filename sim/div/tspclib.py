"""Matt's TSPC /2/3 cell as a netlist builder (topology and sizing rules Matt's, netlist Claude's).
Shared by div23_tspc.py and clkbuf.py. Nodes: ck, d, q, hold, ctl, vdd, 0 (plus internal a, bb, x, nm, h1m, ...)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import nm, pm   # noqa: E402

L = 0.13
WN, WP = 2.0, 4.0
WMO = 0.64                      # mod_out gate NMOS width (PMOS 2x)


def pstage(pre, inp, out, wp=WP, wn=WN):
    """PMOS-clocked stage: VDD - P(in) - P(clk) - out - N(in) - GND (stacked PMOS doubled)."""
    return (pm(f"{pre}pi", f"{pre}m", inp, "vdd", 2 * wp, L) + pm(f"{pre}pc", out, "ck", f"{pre}m", 2 * wp, L)
            + nm(f"{pre}ni", out, inp, "0", wn, L))


def nstage(pre, inp, out, wp=WP, wn=WN):
    """NMOS-clocked stage: VDD - P(in) - out - N(clk) - N(in) - GND (stacked NMOS doubled)."""
    return (pm(f"{pre}pi", out, inp, "vdd", wp, L) + nm(f"{pre}nc", out, "ck", f"{pre}m", 2 * wn, L)
            + nm(f"{pre}ni", f"{pre}m", inp, "0", 2 * wn, L))


def cell(nand3=False, modout=False, modlatch=False):
    """nand3: H1 becomes NAND(q, p, modin) for the multi-modulus chain (Matt, 2026-12-24): a third parallel PMOS the
    same size, and a 3-high NMOS stack ha - modin - q - p - ground (latest input on top, static p at the bottom), each
    3 x WN so the stack matches one WN device. Nodes p and modin replace ctl.
    modout: mod_out = AND(d, modin), a NAND (d on top of the stack) + inverter, NMOS 0.64 um (the standard cell's), PMOS
    1.28 um; d = NOR(q, hold) is high only in the period's last input cycle; the NOR's series pull-ups 8 -> 10 um to carry
    it (Matt, 2026-12-24). Node modout.
    modlatch: the AND then two PMOS-clocked stages (a latch transparent while ck is low, Matt's sizing rule), so mod_out
    changes on the clock's falling edge, about one input-clock high time after the rising edge, at every corner (Matt,
    2026-12-24: the bare AND's edges sat before the faster cell's window close at tt / ff and after it at ss)."""
    wnor = 10.0 if modout else 2 * WP
    s = "* main flip-flop\n"
    s += pstage("S1", "d", "a") + pstage("S2", "a", "bb") + nstage("S3", "bb", "x")
    s += nstage("S4", "x", "q", wp=2 * WP, wn=2 * WN)                      # drives NOR, hold flop, next cell: x2
    s += "* NOR(q, hold) -> d: PMOS in series (doubled), NMOS in parallel\n"
    s += pm("Npq", "nm", "q", "vdd", wnor, L) + pm("Nph", "d", "hold", "nm", wnor, L)
    s += nm("Nnq", "d", "q", "0", WN, L) + nm("Nnh", "d", "hold", "0", WN, L)
    s += "* hold flip-flop: first stage a PMOS-clocked NAND(q, ctl)\n"
    if nand3:
        s += pm("H1pq", "h1m", "q", "vdd", 2 * WP, L) + pm("H1pp", "h1m", "p", "vdd", 2 * WP, L)
        s += pm("H1pm", "h1m", "modin", "vdd", 2 * WP, L) + pm("H1pk", "ha", "ck", "h1m", 2 * WP, L)
        s += (nm("H1nm", "ha", "modin", "h1n", 3 * WN, L) + nm("H1nq", "h1n", "q", "h1o", 3 * WN, L)
              + nm("H1np", "h1o", "p", "0", 3 * WN, L))
    else:
        s += pm("H1pq", "h1m", "q", "vdd", 2 * WP, L) + pm("H1pc", "h1m", "ctl", "vdd", 2 * WP, L)
        s += pm("H1pk", "ha", "ck", "h1m", 2 * WP, L)
        s += nm("H1nq", "ha", "q", "h1n", 2 * WN, L) + nm("H1nc", "h1n", "ctl", "0", 2 * WN, L)
    s += pstage("H2", "ha", "hb") + nstage("H3", "hb", "hx") + nstage("H4", "hx", "hold")
    if modout:
        # NAND(d, modin) + inverter, Matt's own: NMOS at the standard cell's 0.64 um, PMOS double (Matt, 2026-12-24)
        s += "* mod_out = AND(d, modin): NAND (d on top of the stack) + inverter\n"
        s += pm("MOpd", "mon", "d", "vdd", 2 * WMO, L) + pm("MOpm", "mon", "modin", "vdd", 2 * WMO, L)
        s += nm("MOnd", "mon", "d", "mox", WMO, L) + nm("MOnm", "mox", "modin", "0", WMO, L)
        moa = "moa" if modlatch else "modout"
        s += pm("MOpi", moa, "mon", "vdd", 2 * WMO, L) + nm("MOni", moa, "mon", "0", WMO, L)
        if modlatch:
            s += "* mod_out latch: two PMOS-clocked stages, transparent while ck is low\n"
            s += pstage("ML1", "moa", "mol") + pstage("ML2", "mol", "modout")
    return s
