// Simulation-only behavioural model of the IHP sg13g2_mux4_1 standard cell, for Icarus / Verilator (cocotb,
// verilog/test_spi, verilog/test_cg) and formal (verilog/formal/cg_equiv.sby). Not for synthesis: the synthesis view
// instantiates the real cell (verilog/rtl/cnt_clkmux.v). Written by Claude (2026-12-30). No delay.
`default_nettype none
module sg13g2_mux4_1 (input wire A0, input wire A1, input wire A2, input wire A3, input wire S0, input wire S1,
                      output wire X);
    assign X = S1 ? (S0 ? A3 : A2) : (S0 ? A1 : A0);
endmodule
`default_nettype wire
