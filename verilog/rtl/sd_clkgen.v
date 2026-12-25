// Clock for the sigma-delta modulator. Written by Claude (2026-12-25) for Matt's PLL.
//
// sd_clk = mod6 (divider cell 6's mod_out, the output of its dllrq_1 latch) through one buffer. mod6 rises exactly
// once per division for every N 64-127, when q5 falls with the latch's D already high: 9.35 ns after the last cell
// read and 8.29 ns before the next one (worst over N, model/div_reload_model.py). The buffer keeps mod6's load to one
// buffer input (8.6 fF) and drives the 57 sigma-delta flops (about 0.16 pF of clock pins plus wire).
// sg13g2_buf_8: max load 2.4 pF; picked over buf_4 for a sharper clock edge at the slow corner (verilog/sta/results.txt).
//
// One instantiated standard cell, kept so synthesis cannot remove or resize it.
`default_nettype none

(* keep_hierarchy *)
module sd_clkgen (
    input  wire mod6,      // divider cell 6 mod_out
    output wire sd_clk     // sigma-delta clock
);
    (* keep, dont_touch = "true" *)
    sg13g2_buf_8 u_buf (.A(mod6), .X(sd_clk));
endmodule
`default_nettype wire
