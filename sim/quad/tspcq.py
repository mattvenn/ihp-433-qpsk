"""÷4 quadrature divider with Matt's TSPC flip-flop (Matt's decision 2026-12-29, after the extracted sg13g2_dfrbp_1
version failed at ss at 1.74 GHz; layout/quad_div4_notes.md). Netlist builder by Claude; topology and sizing rules
Matt's.

quad_ff: the main TSPC flip-flop of his ÷2/3 cell (sim/div/tspclib.py: 2 PMOS-clocked + 2 NMOS-clocked stages,
NMOS 2 / PMOS 4 um, stacked devices doubled, stage 4 doubled again) as a plain D flip-flop (D straight in, no NOR /
hold), plus a side inverter qn = not q (NMOS 2 / PMOS 4 um) and the tap inverter t = not q at the sg13g2_inv_1's
sizes (NMOS 0.74 / PMOS 1.12 um). Every flip-flop is the same quad_ff, so every Q sees the same load.

quad_div4 (top): the twisted pair A.D = B.qn, B.D = A.q; copies C.D = B.q, D.D = C.q; a dummy quad_ff D1 (clock
tied low) as qd's "next D". The side inverters of A, C and D drive nothing: they are B's inverter's load copies.
A 2-bit twisted ring has no illegal state (qa qb: 00 -> 10 -> 11 -> 01), so there is no reset.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
sys.path.insert(0, os.path.join(HERE, "..", "div"))
from biaslib import nm, pm   # noqa: E402
from tspclib import pstage, nstage, WN, WP   # noqa: E402

PORTS_FF = "d ck q qn t vdd"
PORTS = "ck ta tb tc td vdd"      # + ground 0 (the sheet's vss)


def quad_ff():
    s = f".subckt quad_ff {PORTS_FF}\n* TSPC D flip-flop: d -> a -> bb (PMOS-clocked) -> x -> q (NMOS-clocked)\n"
    s += pstage("S1", "d", "a") + pstage("S2", "a", "bb") + nstage("S3", "bb", "x")
    s += nstage("S4", "x", "q", wp=2 * WP, wn=2 * WN)
    s += "* side inverter (B's drives A.D; the others are load copies)\n"
    s += pm("Ip", "qn", "q", "vdd", WP, 0.13) + nm("In", "qn", "q", "0", WN, 0.13)
    s += "* tap inverter (sg13g2_inv_1 sizes)\n"
    s += pm("Tp", "t", "q", "vdd", 1.12, 0.13) + nm("Tn", "t", "q", "0", 0.74, 0.13)
    return s + ".ends\n"


def quad_top():
    """The block's instances (top level of a deck), nodes ck, qa..qd, ta..td, vdd, 0."""
    return ("XA qbn ck qa qan ta vdd quad_ff\n"
            "XB qa ck qb qbn tb vdd quad_ff\n"
            "XC qb ck qc qcn tc vdd quad_ff\n"
            "XDD qc ck qd qdn td vdd quad_ff\n"
            "XD1 qd 0 dq1 dqn1 dt1 vdd quad_ff\n")
