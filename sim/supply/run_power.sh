#!/bin/bash
# Switching activity and power of pll_digital, per operating mode. Written by Claude (2026-12-30).
#   tools/osic-mac bash sim/supply/run_power.sh            (about 5 min on the laptop)
# 1. yosys synthesis (sim/supply/syn_dig.tcl), name clean-up (prep_netlist.py)
# 2. gate-level cocotb + Icarus, one VCD per mode (sim/supply/tb/test_power.py)
# 3. OpenSTA report_power with read_vcd per mode, pin loads only and with an estimated wire load (power.sta.tcl)
# 4. split per clock domain and edge, harmonics (dig_charge.py -> sim/supply/results/dig_charge.txt)
cd "$(dirname "$0")/../.."
B=build/supply; mkdir -p $B
yosys -q -c sim/supply/syn_dig.tcl > $B/syn.log 2>&1 || { echo "synthesis failed: $B/syn.log"; exit 2; }
python3 sim/supply/prep_netlist.py || exit 2
python3 sim/supply/lib_nodefault.py || exit 2
for m in locked spi_write counting; do
  ( cd sim/supply/tb && rm -rf sim_build results.xml && make COCOTB_TEST_FILTER=$m COCOTB_PLUSARGS="+vcd=$PWD/../../../$B/$m.vcd +t0=2000" > ../../../$B/tb_$m.log 2>&1 )
  grep -o "TESTS=[0-9]* PASS=[0-9]* FAIL=[0-9]*" $B/tb_$m.log | tail -1 | sed "s/^/$m: /"
  for w in 0 1; do
    MODE=$m WIRE=$w LEAF=1 sta -no_init -exit sim/supply/power.sta.tcl > $B/power_${m}_w$w.log 2>&1
  done
  MODE=$m WIRE=0 LIB=pdk sta -no_init -exit sim/supply/power.sta.tcl > $B/power_${m}_w0_pdklib.log 2>&1
done
python3 sim/supply/dig_charge.py > sim/supply/results/dig_charge.txt
