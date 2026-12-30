# Synthesis of the frequency counter to IHP sg13g2 standard cells (typical library), for its area and flip-flop
# count, then of the whole digital part with it. Written by Claude (2026-12-26); the same flow as build/sta/syn_dig.tcl.
#   tools/osic-mac yosys -c verilog/sta/syn_cnt.tcl > build/sta/syn_cnt.log
# Writes build/sta/syn_cnt_stat.txt (freq_cnt + cnt_clkmux) and build/sta/syn_dig_cnt_stat.txt (pll_digital, flat).
yosys -import
file mkdir build/sta
set lib $::env(PDK_ROOT)/ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib
proc to_cells {lib} {
    dfflibmap -liberty $lib
    abc -liberty $lib
    hilomap -singleton -hicell sg13g2_tiehi L_HI -locell sg13g2_tielo L_LO
    opt_clean -purge
    check -assert
}

# 1. the counter alone (its clock mux cell included)
read_liberty -lib $lib
read_verilog -sv verilog/rtl/freq_cnt.v verilog/rtl/cnt_clkmux.v verilog/rtl/pll_cg.v
set f [open build/sta/cnt_top.v w]
puts $f {module cnt_top (input clk, rst_n, start, input [2:0] gate_sel, input src_sel, mod1, cnt_in_b,
                output busy, done, output [15:0] result);
    wire src_q, cnt_off, cnt_clk;
    freq_cnt u_cnt (.clk(clk), .rst_n(rst_n), .start(start), .gate_sel(gate_sel), .src_sel(src_sel), .src_q(src_q),
                    .cnt_off(cnt_off), .busy(busy), .done(done), .result(result), .cnt_clk(cnt_clk));
    cnt_clkmux u_mux (.a0(mod1), .a1(cnt_in_b), .s(src_q), .off(cnt_off), .x(cnt_clk));
endmodule}
close $f
read_verilog -sv build/sta/cnt_top.v
hierarchy -check -top cnt_top
synth -top cnt_top -flatten
to_cells $lib
tee -o build/sta/syn_cnt_stat.txt stat -liberty $lib

# 2. the whole digital part, flat
design -reset
read_liberty -lib $lib
read_verilog -sv verilog/rtl/spi/reclocking.sv verilog/rtl/spi/synchronizer.sv verilog/rtl/spi/rising_edge_detector.sv verilog/rtl/spi/falling_edge_detector.sv verilog/rtl/spi/spi_reg.sv verilog/rtl/pll_regs.v verilog/rtl/sd_xfer.v verilog/rtl/sd_mash111.v verilog/rtl/sd_clkgen.v verilog/rtl/freq_cnt.v verilog/rtl/cnt_clkmux.v verilog/rtl/pll_cg.v verilog/rtl/pll_digital.v
hierarchy -check -top pll_digital
synth -top pll_digital -flatten
to_cells $lib
tee -o build/sta/syn_dig_cnt_stat.txt stat -liberty $lib
