#!/bin/bash
# Synthesis + STA of the sigma-delta gated clock at slow / typ / fast, then the mutation tests; writes the slack table
# to verilog/sta/results.txt. Written by Claude (2026-12-25).
#   tools/osic-mac bash verilog/sta/run_sta.sh            (MAXD=<ns> sets the p[4:0] max delay, default 8)
# Reports per corner in build/sta/<corner>/ (gating.txt, sd_internal.txt, p5_cell6.txt, p_lo.txt, check_setup.txt).
set -e
cd "$(dirname "$0")/../.."
B=build/sta; mkdir -p $B/mut
MAXD=${MAXD:-8}
yosys -q -c verilog/sta/syn.tcl > $B/syn.log 2>&1 || { echo "synthesis failed: $B/syn.log"; exit 2; }
grep -q "sg13g2_nor2_1 u_nor" $B/sd_top_syn.v || { echo "the NOR clock gate was not kept"; exit 2; }

sta1() {   # sta1 <corner> <out> <netlist...>: one STA run, prints its SLACK lines
  local c=$1 o=$2; shift 2
  CORNER=$c OUT=$o MAXD=${M:-$MAXD} NETLIST="$*" sta -no_init -exit verilog/sta/sd_clk.sta.tcl > $o.log 2>&1 || true
  grep -q "^SLACK" $o.log || { echo "STA failed: $o.log" >&2; tail -5 $o.log >&2; }
  grep "^SLACK" $o.log
}

# mutants: the gate as AND2 / NAND2; q6 launched by q5 falling (cell 6's main flop on an inverted q5)
python3 - <<'PY'
import re
s = open("build/sta/sd_top_syn.v").read()
for name, cell, pin in (("and2", "sg13g2_and2_1", "X"), ("nand2", "sg13g2_nand2_1", "Y")):
    m = s.replace("sg13g2_nor2_1 u_nor", f"{cell} u_nor")
    m = re.sub(r"(u_nor \(\s*\.A\(q5\),\s*\.B\(q6\),\s*)\.Y\(", rf"\1.{pin}(", m)
    assert m != s and f".{pin}(sd_clk)" in m
    open(f"build/sta/mut/sd_top_{name}.v", "w").write(m)
c = open("verilog/sta/div_cell6.v").read()
m = c.replace("sg13g2_dfrbp_1  XQ (.Q(q), .Q_N(qn), .CLK(ck),",
              "sg13g2_inv_1    XI (.A(ck), .Y(ckn));\n    sg13g2_dfrbp_1  XQ (.Q(q), .Q_N(qn), .CLK(ckn),")
m = m.replace("wire qn, d,", "wire ckn, qn, d,")
assert m.count("ckn") == 3
open("build/sta/mut/div_cell6_q6fall.v", "w").write(m)
PY

R=verilog/sta/results.txt
N="$B/sd_top_syn.v verilog/sta/div_cell6.v"
for c in slow typ fast; do sta1 $c $B/$c $N; done > $B/slacks_all.txt
{
  sta1 typ $B/mut/and2 $B/mut/sd_top_and2.v verilog/sta/div_cell6.v | sed 's/^SLACK typ/MUT and2 typ/'
  sta1 typ $B/mut/nand2 $B/mut/sd_top_nand2.v verilog/sta/div_cell6.v | sed 's/^SLACK typ/MUT nand2 typ/'
  for c in fast slow; do sta1 $c $B/mut/q6fall_$c $B/sd_top_syn.v $B/mut/div_cell6_q6fall.v | sed "s/^SLACK $c/MUT q6fall $c/"; done
  M=1.0 sta1 slow $B/mut/maxd1 $N | sed 's/^SLACK slow/MUT maxd1.0 slow/'
} > $B/mut_all.txt

cells=$(grep -E "^ +[0-9]+ .* cells$" $B/syn_stat.txt | tail -1 | awk '{print $1}')
python3 - "$cells" "$MAXD" > $R <<'PY'
import sys
cells, maxd = sys.argv[1], sys.argv[2]
rows = {}
for l in open("build/sta/slacks_all.txt"):
    _, c, k, v = l.split(None, 3); rows.setdefault(k, {})[c] = v.strip()
desc = {
 "gating_setup": "NOR clock gating, setup (q6 settled before q5 falls)",
 "gating_hold":  "NOR clock gating, hold (q6 changes after q5 rises)",
 "sd_setup":     "sigma-delta flop -> flop, setup (period 18.4 ns)",
 "sd_hold":      "sigma-delta flop -> flop, hold",
 "p5_c6_setup":  "p[5] -> cell 6 AND3 -> hold flop, setup (q5 fall -> next q5 rise)",
 "p5_c6_hold":   "p[5] -> cell 6 AND3 -> hold flop, hold",
 "plo_max":      f"p[4:0] settled within {maxd} ns of q5 falling (max delay)",
 "plo_min":      "p[4:0] min delay > 0 from q5 falling",
 "c6_setup":     "cell 6 internal (q6 / hold flops), setup",
 "c6_hold":      "cell 6 internal, hold",
 "worst_setup":  "worst setup / max slack, whole netlist",
 "worst_hold":   "worst hold / min slack, whole netlist"}
print(f"""STA of the sigma-delta gated clock sd_clk = NOR(q5, q6). Written by Claude (2026-12-25), OpenSTA 3.1.0, yosys 0.65.
Made by: tools/osic-mac bash verilog/sta/run_sta.sh   (synthesis verilog/sta/syn.tcl, STA verilog/sta/sd_clk.sta.tcl)
Netlist: sd_top synthesised to sg13g2 cells ({cells} cells including the kept sg13g2_nor2_1 clock gate) plus a
structural copy of divider cell 6 (verilog/sta/div_cell6.v, as subckt std23 in sim/div/div_chain6.py).
Clock: q5, period 18.4 ns, 50 % duty (32 ring cycles at 1.74 GHz, the fastest q5 can be), propagated through the NOR.
The sigma-delta flops are timed as if clocked on every q5 fall (18.4 ns); the real gated clock ticks once per division
(>= 36.8 ns). nint / frac / rst_n are false paths (quasi-static). Gating check margins: setup 0, hold 0.
Libs: slow = 1.08 V 125 C, typ = 1.20 V 25 C, fast = 1.32 V -40 C (wider than ours, 1.16-1.23 V, 20-40 C).
OpenSTA infers the clock gating check on the NOR (path group "gated clock", endpoint "falling clock gating-check").
Its default hold for an OR-type gate is paired with the q5 rise one period too early (typ slack 18.64 ns, and a q6
launched by q5 falling passes with 9.45 ns); sd_clk.sta.tcl moves the hold edge one period later for OR-type gates
only (set_multicycle_path -hold -1), giving clk-to-q of cell 6's flop. AND-type gates keep the default, which is right.
No wires, no clock tree: the NOR (sg13g2_nor2_1) drives all 57 sigma-delta flops itself (typ 1.13 ns, slew 1.5 ns).

Slack in ns (positive = met):
""")
print(f"{'check':<70} {'slow':>8} {'typ':>8} {'fast':>8}")
for k, d in desc.items():
    r = rows.get(k, {})
    print(f"{d:<70} " + " ".join(f"{r.get(c, '-').replace(' (gating)', ''):>8}" for c in ("slow", "typ", "fast")))
print("\nMutation tests (each must FAIL somewhere; slack in ns):")
for l in open("build/sta/mut_all.txt"):
    _, m, c, k, v = l.split(None, 4)
    v = v.replace(" (gating)", "").strip()
    if k.startswith(("gating", "plo", "worst")):
        print(f"  {m:<10} {c:<5} {k:<14} {v:>9}  {'FAIL' if v != 'none' and float(v) < 0 else 'met'}")
PY
cat $R
