// Simulation-only behavioural model of the IHP sg13g2_mux2_1 standard cell, for Verilator (cocotb,
// verilog/test_spi). Not for synthesis: the synthesis view instantiates the real cell (verilog/rtl/cnt_clkmux.v).
// Written by Claude (2026-12-26). No delay.
`default_nettype none
module sg13g2_mux2_1 (input wire A0, input wire A1, input wire S, output wire X);
    assign X = S ? A1 : A0;
endmodule
`default_nettype wire
