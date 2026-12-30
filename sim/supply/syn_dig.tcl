# Synthesis of pll_digital to IHP sg13g2 standard cells (typical library) for the supply-current estimate, kept
# hierarchical so the power can be split per block, with every internal net renamed to a plain identifier so the
# gate-level VCD (Icarus) and OpenSTA's read_vcd agree on names. Written by Claude (2026-12-30); the same flow as
# verilog/sta/syn_cnt.tcl part 2, without -flatten.
#   tools/osic-mac yosys -c sim/supply/syn_dig.tcl > build/supply/syn.log
# Writes build/supply/pll_digital_syn.v and build/supply/syn_stat.txt.
yosys -import
file mkdir build/supply
set lib $::env(PDK_ROOT)/ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib
read_liberty -lib $lib
read_verilog -sv verilog/rtl/spi/reclocking.sv verilog/rtl/spi/synchronizer.sv verilog/rtl/spi/rising_edge_detector.sv verilog/rtl/spi/falling_edge_detector.sv verilog/rtl/spi/spi_reg.sv verilog/rtl/pll_regs.v verilog/rtl/sd_xfer.v verilog/rtl/sd_mash111.v verilog/rtl/sd_clkgen.v verilog/rtl/freq_cnt.v verilog/rtl/cnt_clkmux.v verilog/rtl/pll_cg.v verilog/rtl/pll_digital.v
hierarchy -check -top pll_digital
synth -top pll_digital
dfflibmap -liberty $lib
abc -liberty $lib
hilomap -hicell sg13g2_tiehi L_HI -locell sg13g2_tielo L_LO
opt_clean -purge
splitnets -format __
yosys rename -hide w:* t:sg13g2_*
yosys rename -enumerate -pattern n%_ w:*
yosys rename -enumerate -pattern c%_ t:sg13g2_*
check -assert
tee -o build/supply/syn_stat.txt stat -liberty $lib
write_verilog -noattr -noexpr build/supply/pll_digital_syn.v
