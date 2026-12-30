# Timing constraints for the hardened pll_digital macro (LibreLane, verilog/harden/config.json). Written by Claude
# (2026-12-30), from verilog/sta/sd_clk.sta.tcl, which times the sigma-delta from divider cell 6's q5 through its
# latch; here mod6 is a port of the macro, so it is a plain clock with no source latency.
#
# Clocks (asynchronous to each other; every crossing goes through a synchroniser or a quasi-static handshake):
#   clk       project clock, 25 MHz (40 ns)
#   mod6      sigma-delta clock (through the kept sg13g2_buf_8, sd_clkgen.v): once per division, shortest 36.8 ns (N 64)
#   mod1 / cnt_in_b  the frequency counter's two sources (through the kept sg13g2_mux2_1, cnt_clkmux.v), up to
#             about 27 MHz (37 ns); never both at once (physically exclusive)
create_clock -name clk  -period 40.0 [get_ports clk]
create_clock -name mod6 -period 36.8 [get_ports mod6]
create_clock -name cnta -period 37.0 [get_ports mod1]
create_clock -name cntb -period 37.0 [get_ports cnt_in_b]
set_clock_groups -asynchronous -group {clk} -group {mod6} -group {cnta cntb}
set_clock_groups -physically_exclusive -group {cnta} -group {cntb}
set_clock_uncertainty 0.25 [all_clocks]
set_clock_transition 0.15 [all_clocks]
set_input_transition 0.15 [all_inputs]

# rst_n is asynchronous (TT's reset); the SPI pins pass through 2-flop synchronisers: not timed
set_false_path -from [get_ports {rst_n spi_cs_n spi_sck spi_mosi}]
# p[5:0] to divider cells 1-6: settled within 7.0 ns of mod6 rising (verilog/sta/results.txt: model gap 8.29 ns
# minus 1 ns), and not in zero time
set_max_delay 7.0 -from [get_clocks mod6] -to [get_ports {p[*]}]
set_min_delay 0.0 -from [get_clocks mod6] -to [get_ports {p[*]}]
# quasi-static outputs (register bank to the analog) and MISO (read at SCK <= clk / 20): one project-clock period
set_output_delay 0.0 -clock clk [get_ports {spi_miso ctrl[*] coarse[*] dbg_sel[*] cnt_ctrl[*]}]
set_load 0.010 [all_outputs]
