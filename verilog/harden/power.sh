#!/bin/bash
# Power of pll_digital, synthesis netlist against the hardened macro, with the same switching activity. Written by
# Claude (2026-12-30).
#   tools/osic-mac bash verilog/harden/power.sh        (after verilog/harden/run.sh; about 3 min)
# 1. Gate-level cocotb + Icarus of each netlist with the supply estimate's own "locked" test (sim/supply/tb/
#    test_power.py, imported unchanged: frac 27997, nint 69, third order, SPI idle, counter idle), one VCD each.
#    syn = LibreLane's yosys output (06-yosys-synthesis), pnr = the final routed netlist (CTS, resizer, hold buffers).
# 2. OpenSTA report_power at the typical corner (verilog/harden/power.tcl): with the VCD, and with the default
#    activity; the hardened netlist with its extracted SPEF. Each with the corrected liberty (nodef, see power.tcl)
#    and the PDK file as it is (pdk).
# Results: build/harden/power/<TAG>/{nodef,pdk}/summary.txt (summarised in verilog/harden/results.md).
cd "$(dirname "$0")/../.."
RUN=build/harden/runs/${TAG:-main}
P=build/harden/power/${TAG:-main}; mkdir -p $P
python3 verilog/harden/tb/prep_cells.py || exit 2
python3 verilog/harden/lib_nodefault.py || exit 2
declare -A NL=( [syn]=$RUN/06-yosys-synthesis/pll_digital.nl.v [pnr]=$RUN/final/nl/pll_digital.nl.v )
for n in syn pnr; do
  ( cd verilog/harden/tb && make TAG=${TAG:-main}_$n NETLIST=$PWD/../../../${NL[$n]} COCOTB_TEST_FILTER=locked \
      PLUSARGS="+vcd=$PWD/../../../$P/${n}_locked.vcd +t0=2000" > ../../../$P/tb_$n.log 2>&1 )
  grep -o "TESTS=[0-9]* PASS=[0-9]* FAIL=[0-9]*" $P/tb_$n.log | tail -1 | sed "s/^/$n: /"
done
SPEF=$RUN/final/spef/nom/pll_digital.nom.spef
run() { env "$@" sta -no_init -exit verilog/harden/power.tcl > ${OUT_}.log 2>&1; }
for lib in nodef pdk; do
  S=$P/$lib; mkdir -p $S
  OUT_=$S/syn_vcd        run LIB=$lib NETLIST=${NL[syn]} VCD=$P/syn_locked.vcd OUT=$S/syn_vcd
  OUT_=$S/syn_default    run LIB=$lib NETLIST=${NL[syn]} OUT=$S/syn_default
  OUT_=$S/pnr_vcd        run LIB=$lib NETLIST=${NL[pnr]} VCD=$P/pnr_locked.vcd SPEF=$SPEF OUT=$S/pnr_vcd
  OUT_=$S/pnr_default    run LIB=$lib NETLIST=${NL[pnr]} SPEF=$SPEF OUT=$S/pnr_default
  OUT_=$S/pnr_vcd_nowire run LIB=$lib NETLIST=${NL[pnr]} VCD=$P/pnr_locked.vcd OUT=$S/pnr_vcd_nowire
  # the supply estimate's RTL VCD (Verilator, sim/supply/locked_rtl.vcd: flip-flop outputs match by name, the rest
  # is propagated by OpenSTA; it covers 0-42 us, reset and start-up included)
  OUT_=$S/syn_rtlvcd     run LIB=$lib NETLIST=${NL[syn]} VCD=sim/supply/locked_rtl.vcd OUT=$S/syn_rtlvcd
  OUT_=$S/pnr_rtlvcd     run LIB=$lib NETLIST=${NL[pnr]} VCD=sim/supply/locked_rtl.vcd SPEF=$SPEF OUT=$S/pnr_rtlvcd
  # the supply estimate's own netlist and gate-level VCD (sim/supply/, read only), for a direct bridge to its numbers
  [ -f build/supply/pll_digital_gl.v ] && [ -f sim/supply/locked_gl.vcd ] && \
  OUT_=$S/supply_vcd     run LIB=$lib NETLIST=build/supply/pll_digital_gl.v VCD=sim/supply/locked_gl.vcd OUT=$S/supply_vcd
  python3 verilog/harden/power_summary.py $S
done
