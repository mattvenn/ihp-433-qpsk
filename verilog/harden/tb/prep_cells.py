#!/usr/bin/env python3
"""Icarus-ready copy of the IHP sg13g2 standard-cell Verilog models (no specify blocks; the flip-flops' delayed_*
nets, driven only by $setuphold, replaced by the pins themselves), the same transform as sim/supply/prep_netlist.py.
Written by Claude (2026-12-30).
    tools/osic-mac python3 verilog/harden/tb/prep_cells.py       -> build/harden/sg13g2_cells_gl.v
"""
import os
import re

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
lib = os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.ref/sg13g2_stdcell/verilog")
v = open(os.path.join(lib, "sg13g2_stdcell.v")).read()
v = re.sub(r"\s*wire delayed_[^;]*;", "", v)
v = v.replace("delayed_", "")
v = re.sub(r"specify.*?endspecify", "", v, flags=re.S)
u = open(os.path.join(lib, "sg13g2_udp.v")).read()
os.makedirs(os.path.join(REPO, "build", "harden"), exist_ok=True)
open(os.path.join(REPO, "build", "harden", "sg13g2_cells_gl.v"), "w").write(u + "\n" + v)
