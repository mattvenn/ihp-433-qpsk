#!/bin/bash
# Synthesis + STA of the sigma-delta clock (mod6 rising, through a buffer) at slow / typ / fast, then the mutation
# tests and a buffer-size comparison; writes the slack table to verilog/sta/results.txt. Written by Claude (2026-12-25).
#   tools/osic-mac bash verilog/sta/run_sta.sh            (MAXD=<ns> sets the p[4:0] max delay, default 7.0)
# Reports per corner in build/sta/<corner>/ (sd_internal.txt, p5_cell6.txt, p_lo.txt, latch_d.txt, clocks.txt, ...).
set -e
cd "$(dirname "$0")/../.."
B=build/sta; mkdir -p $B/mut
MAXD=${MAXD:-7.0}
yosys -q -c verilog/sta/syn.tcl > $B/syn.log 2>&1 || { echo "synthesis failed: $B/syn.log"; exit 2; }
grep -q "sg13g2_buf_8 u_buf" $B/sd_top_syn.v || { echo "the clock buffer was not kept"; exit 2; }

sta1() {   # sta1 <corner> <out> <netlist...>: one STA run (env M = MAXD override, U = mutation), prints SLACK lines
  local c=$1 o=$2; shift 2
  CORNER=$c OUT=$o MAXD=${M:-$MAXD} MUT=${U:-} NETLIST="$*" sta -no_init -exit verilog/sta/sd_clk.sta.tcl > $o.log 2>&1 || true
  grep -q "^SLACK" $o.log || { echo "STA failed: $o.log" >&2; tail -5 $o.log >&2; }
  grep "^SLACK" $o.log
}

N="$B/sd_top_syn.v verilog/sta/div_cell6.v"
# netlist mutants of cell 6: p[5] through 30 delay cells into the AND3 (slow_p5); main flop on an inverted q5, so the
# latch's D changes as the latch opens (latch_d_fall)
python3 - <<'PY'
c = open("verilog/sta/div_cell6.v").read()
chain = "".join(f"    sg13g2_dlygate4sd3_1 XD{k} (.A({'p' if k == 0 else f'pd{k-1}'}), .X(pd{k}));\n" for k in range(30))
m = c.replace("    sg13g2_and3_1   XA (.X(hd), .A(q), .B(p),",
              "    wire [29:0] pd;\n" + chain.replace("pd", "pd_").replace("pd_", "pd[").replace("(.X(pd[", "(.X(pd[") + "    sg13g2_and3_1   XA (.X(hd), .A(q), .B(pd[29]),")
import re
m = re.sub(r"pd\[(\d+)\)", r"pd[\1])", m)
assert "B(pd[29])" in m
open("build/sta/mut/div_cell6_slowp5.v", "w").write(m)
m = c.replace("sg13g2_dfrbp_1  XQ (.Q(q), .Q_N(qn), .CLK(ck),",
              "sg13g2_inv_1    XI (.A(ck), .Y(ckn));\n    sg13g2_dfrbp_1  XQ (.Q(q), .Q_N(qn), .CLK(ckn),")
m = m.replace("wire qn, d,", "wire ckn, qn, d,")
assert m.count("ckn") == 3
open("build/sta/mut/div_cell6_latchfall.v", "w").write(m)
PY
for c in slow typ fast; do sta1 $c $B/$c $N; done > $B/slacks_all.txt
{
  for c in slow fast; do U=rise_edge sta1 $c $B/mut/rise_edge_$c $N | sed "s/^SLACK $c/MUT rise_edge $c/"; done
  sta1 typ $B/mut/slow_p5 $B/sd_top_syn.v $B/mut/div_cell6_slowp5.v | sed 's/^SLACK typ/MUT slow_p5 typ/'
  sta1 typ $B/mut/latch_d_fall $B/sd_top_syn.v $B/mut/div_cell6_latchfall.v | sed 's/^SLACK typ/MUT latch_d_fall typ/'
  M=1.0 sta1 slow $B/mut/maxd1.0 $N | sed 's/^SLACK slow/MUT maxd1.0 slow/'
  M=0.4 sta1 fast $B/mut/maxd0.4 $N | sed 's/^SLACK fast/MUT maxd0.4 fast/'
} > $B/mut_all.txt
{
  for b in 4 8 16; do
    sed "s/sg13g2_buf_8 u_buf/sg13g2_buf_$b u_buf/" $B/sd_top_syn.v > $B/mut/sd_top_buf$b.v
    for c in slow fast; do sta1 $c $B/mut/buf${b}_$c $B/mut/sd_top_buf$b.v verilog/sta/div_cell6.v | sed "s/^SLACK $c/BUF buf_$b $c/"; done
  done
} > $B/buf_all.txt

cells=$(grep -E "^ +[0-9]+ .* cells$" $B/syn_stat.txt | tail -1 | awk '{print $1}')
python3 - "$cells" "$MAXD" > verilog/sta/results.txt <<'PY'
import sys
cells, maxd = sys.argv[1], sys.argv[2]
def load(f):
    rows = {}
    for l in open(f):
        t = l.split()
        rows.setdefault(t[-2], {})[" ".join(t[1:-2])] = t[-1]
    return rows
rows = load("build/sta/slacks_all.txt")
desc = {
 "sd_setup":    "sigma-delta flop -> flop, setup (period 36.8 ns)",
 "sd_hold":     "sigma-delta flop -> flop, hold",
 "p5_c6_setup": "p[5] -> cell 6 AND3 -> hold flop, setup (mod6 rise -> next q5 rise)",
 "p5_c6_hold":  "p[5] -> cell 6 AND3 -> hold flop, hold",
 "plo_max":     f"p[4:0] settled within {maxd} ns of mod6 rising (max delay)",
 "plo_min":     "p[4:0] min delay > 0 from mod6 rising",
 "latch_d":     "cell 6 latch D high before q5 falls (no borrowing: mod6 edge set by q5)",
 "c6_setup":    "cell 6 internal (q6 / hold flops), setup",
 "c6_hold":     "cell 6 internal, hold",
 "sdclk_slew":  "sigma-delta clock slew at the flops (ns, not a slack)",
 "worst_setup": "worst setup / max slack, whole netlist",
 "worst_hold":  "worst hold / min slack, whole netlist"}
print(f"""STA of the sigma-delta clock: mod6 (divider cell 6's mod_out) rising, through sg13g2_buf_8.
Written by Claude (2026-12-25), OpenSTA 3.1.0, yosys 0.65.
Made by: tools/osic-mac bash verilog/sta/run_sta.sh   (synthesis verilog/sta/syn.tcl, STA verilog/sta/sd_clk.sta.tcl)
Netlist: sd_top synthesised to sg13g2 cells ({cells} cells including the kept clock buffer) plus a structural copy of
divider cell 6 (verilog/sta/div_cell6.v, as subckt std23 in sim/div/div_chain6.py, with its mod_out and2 + dllrq_1).
Clocks: q5, period 18.4 ns, 50 % duty (32 ring cycles at 1.74 GHz, the fastest q5 can be). OpenSTA does not propagate
a clock through a latch (the 57 flops come out unclocked), so mod6 is a generated clock on the latch's Q: rising at a
q5 fall, period 36.8 ns (the shortest division, N = 64), latency traced from q5 through GATE_N -> Q and the buffer.
That is valid only while the latch's D is high before q5 falls: checked with no time borrowing (row "cell 6 latch D").
p[4:0] max delay {maxd} ns = 8.0 - 1.0 ns margin (model's worst gap mod6 rise -> next read 8.29 ns, tt only; the 1 ns
covers wire and read times at other corners). nint / frac / rst_n are false paths (quasi-static). Estimated clock wire
0.1 pF on sd_clk; no other wire.
Libs: slow = 1.08 V 125 C, typ = 1.20 V 25 C, fast = 1.32 V -40 C (wider than ours, 1.16-1.23 V, 20-40 C).

Slack in ns (positive = met):
""")
print(f"{'check':<74} {'slow':>8} {'typ':>8} {'fast':>8}")
for k, d in desc.items():
    r = rows.get(k, {})
    print(f"{d:<74} " + " ".join(f"{r.get(c, '-'):>8}" for c in ("slow", "typ", "fast")))
print("\nMutation tests (slack in ns, the rows that matter for each):")
show = {"rise_edge": ("p5_c6_setup", "p5_c6_hold", "plo_max"), "slow_p5": ("p5_c6_setup",),
        "latch_d_fall": ("latch_d",), "maxd1.0": ("plo_max",), "maxd0.4": ("plo_max",)}
note = {"rise_edge": "mod6 as rising at a q5 rise (cell 6's read edge): passes, see below",
        "slow_p5": "p[5] through 30 delay cells into cell 6's AND3: must FAIL setup",
        "latch_d_fall": "cell 6 main flop on q5 falling: latch D changes as it opens, must FAIL",
        "maxd1.0": "p[4:0] max delay 1.0 ns: must FAIL", "maxd0.4": "p[4:0] max delay 0.4 ns: must FAIL"}
for l in open("build/sta/mut_all.txt"):
    _, m, c, k, v = l.split()
    if k in show[m]:
        print(f"  {m:<13} {c:<5} {k:<12} {v:>9}  {'FAIL' if float(v) < 0 else 'met '}   {note[m]}")
print("""  rise_edge passes, and rightly for cell 6: its hold flop reads p[5] on q5 rising, and a p[5] launched by that same
  edge arrives later than the hold time (it captures the old value cleanly); any q5 edge leaves >= 9.2 ns before the
  next read. STA with periodic clocks cannot tell the right q5 edge from the wrong one: which edge falls inside the
  quiet window of cells 1-5 is the read-window model's job (model/div_reload_model.py), not the STA's.""")
print("\nBuffer size (slow / fast; slew at the flops in ns, worst setup and hold slack in ns):")
b = {}
for l in open("build/sta/buf_all.txt"):
    _, n, c, k, v = l.split(); b.setdefault(n, {})[(c, k)] = v
for n in ("buf_4", "buf_8", "buf_16"):
    x = b.get(n, {})
    print(f"  {n:<7} slew {x.get(('slow','sdclk_slew'),'-')} / {x.get(('fast','sdclk_slew'),'-')}   "
          f"sd hold {x.get(('slow','sd_hold'),'-')} / {x.get(('fast','sd_hold'),'-')}   "
          f"p[4:0] max {x.get(('slow','plo_max'),'-')} / {x.get(('fast','plo_max'),'-')}")
print("""
History:
- 2026-12-25 (first version): sd_clk = NOR(q5, q6), a gated clock. STA passed, including OpenSTA's inferred clock
  gating check on the NOR (setup 8.8-9.0 ns, hold 0.17-0.36 ns). OpenSTA 3.1.0's default hold for an OR-type gate
  was paired one q5 period too early (optimistic by 18.4 ns, and blind to a q6 launched by q5 falling); the script
  moved it with set_multicycle_path -hold -1. Replaced the same day (Matt): the read-window model showed NOR(q5, q6)
  fires twice per division at N 96-127, while mod6 rises exactly once for all N 64-127. The gating check and the
  hold correction are gone with it. Old files and results: verilog/sta/old/ (*_nor.*).""")
PY
cat verilog/sta/results.txt
