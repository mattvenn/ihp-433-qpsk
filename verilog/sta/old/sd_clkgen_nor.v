// Gated clock for the sigma-delta modulator. Written by Claude (2026-12-25) for Matt's PLL.
//
// sd_clk = NOR(q5, q6): it rises only when q5 falls while q6 is low (once per division, 31.6 ns after mod1 rises at
// N = 69) and falls at the next q5 rise. q6 is launched by q5 rising, so it changes only while q5 is high, when the
// NOR output is held low by q5: the glitch-free condition for an OR-type gate. The STA (verilog/sta/sd_clk.sta.tcl)
// checks it as a clock gating check on this instance.
//
// One instantiated standard cell, kept so synthesis cannot restructure the clock gate.
`default_nettype none

(* keep_hierarchy *)
module sd_clkgen (
    input  wire q5,        // clock of divider cell 6
    input  wire q6,        // divider cell 6 output (the gating signal)
    output wire sd_clk     // sigma-delta clock
);
    (* keep, dont_touch = "true" *)
    sg13g2_nor2_1 u_nor (.A(q5), .B(q6), .Y(sd_clk));
endmodule
`default_nettype wire
