#!/usr/bin/env python3
"""Gives the synthesised netlist (build/supply/pll_digital_syn.v) plain module and instance names, and makes a copy of
the IHP standard-cell Verilog models that Icarus can simulate without -gspecify (the flip-flops read delayed_CLK /
delayed_D, which only the $setuphold timing checks drive: here they are the pins themselves). Written by Claude
(2026-12-30).
    tools/osic-mac python3 sim/supply/prep_netlist.py
Writes build/supply/pll_digital_gl.v and build/supply/sg13g2_cells_gl.v.
"""
import os
import re

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
B = os.path.join(REPO, "build", "supply")
s = open(os.path.join(B, "pll_digital_syn.v")).read()
mods = sorted(set(re.findall(r"^module (\\\S+)", s, re.M)))
for m in mods:   # e.g. \$paramod\sd_mash111\W=s32'... -> sd_mash111_p
    base = [x for x in re.split(r"[\\$]", m) if re.fullmatch(r"[A-Za-z_]\w*", x) and x != "paramod"][-1]
    s = s.replace(m + " ", f"{base}_p ")
for i in sorted(set(re.findall(r"(\\\S+) \(", s))):   # \gen_reclocking[0].reclocking_i0 -> gen_reclocking_0_reclocking_i0
    s = s.replace(i + " (", re.sub(r"\W", "_", i[1:]) + " (")
assert "\\$" not in s, "an escaped name is left"
open(os.path.join(B, "pll_digital_gl.v"), "w").write(s)

v = open(os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.ref/sg13g2_stdcell/verilog/sg13g2_stdcell.v")).read()
v = re.sub(r"\s*wire delayed_[^;]*;", "", v)
v = v.replace("delayed_", "")
v = re.sub(r"specify.*?endspecify", "", v, flags=re.S)
u = open(os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.ref/sg13g2_stdcell/verilog/sg13g2_udp.v")).read()
open(os.path.join(B, "sg13g2_cells_gl.v"), "w").write(u + "\n" + v)
print("modules:", ", ".join(re.findall(r"^module (\S+)\(?", s, re.M)))
