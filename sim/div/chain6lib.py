"""Shared netlist pieces for the 6-cell multi-modulus divider benches (div_chain6.py, div_chain6_cosim.py).
Moved out of div_chain6.py unchanged (Claude, 2026-12-25) so the sigma-delta co-simulation bench uses the same chain.

Cells 1-3: Matt's TSPC /2/3 cell (tspclib cell(nand3, modout, modlatch)); cells 4-6: the same logic in IHP standard
cells (cell 3 became TSPC on 2026-12-29, Matt; NTSPC). Cell k is clocked by the previous cell's q; cell k's modin is cell k+1's mod_out; cell 6's modin is tied high.
Nets: ck (ring), q1..q6, p0..p5, mo1..mo6, vdd.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tspclib import cell   # noqa: E402

STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"

TSPC = ".subckt tspc23 ck q p modin modout vdd\n" + cell(nand3=True, modout=True, modlatch=True) + ".ends tspc23\n"
STDC = """.subckt std23 ck q p modin modout vdd
XQ q qn ck d vdd vdd 0 sg13g2_dfrbp_1
XN d q hold vdd 0 sg13g2_nor2_1
XA hd q p modin vdd 0 sg13g2_and3_1
XH hold holdn ck hd vdd vdd 0 sg13g2_dfrbp_1
XM moa d modin vdd 0 sg13g2_and2_1
XL modout moa ck vdd vdd 0 sg13g2_dllrq_1
.ends std23
"""


NTSPC = 3     # cells 1..NTSPC are TSPC (Matt, 2026-12-29: cell 3 too; it was 2 until then)


def chain():
    """The six cell instances."""
    clk = ["ck", "q1", "q2", "q3", "q4", "q5"]
    mi = ["mo2", "mo3", "mo4", "mo5", "mo6", "vdd"]
    return "".join(f"X{k + 1} {clk[k]} q{k + 1} p{k} {mi[k]} mo{k + 1} vdd {'tspc23' if k < NTSPC else 'std23'}\n"
                   for k in range(6))


def ic(v, seed):
    """Starting state. Default: cells 1-2 cleared, as before. With a seed: q and hold of every cell random."""
    if seed is None:
        return ".ic " + " ".join(f"v(q{k})=0 v(X{k}.hold)=0" for k in range(1, NTSPC + 1))
    rng = np.random.default_rng(seed)
    b = rng.integers(0, 2, 12)
    return ".ic " + " ".join(f"v(q{k + 1})={v * b[k]} v(X{k + 1}.hold)={v * b[6 + k]}" for k in range(6))


def cross(t, y, v):
    """Rising mid-supply crossings (sample times)."""
    s = y > v / 2
    return t[1:][s[1:] & ~s[:-1]]
