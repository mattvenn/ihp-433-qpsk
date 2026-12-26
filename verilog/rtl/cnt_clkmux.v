// Source select for the frequency counter's clock. Written by Claude (2026-12-26) for Matt's PLL.
//
// One instantiated sg13g2_mux2_1, kept, so synthesis can't rebuild the mux from other gates: with the select held
// still, a mux2 cell passes only the selected input, but an XOR-style rebuild could glitch when the unselected input
// toggles. The select (freq_cnt.src_q) changes only while the counter side is held in reset (asynchronous, released
// one project-clock cycle later through a 2-flip-flop reset synchroniser), so a runt pulse made by the switch can't
// upset a count (verilog/formal/freq_cnt.sby, a_src).
`default_nettype none

(* keep_hierarchy *)
module cnt_clkmux (
    input  wire a0,        // src 0: mod1, the divider output (the PFD's input)
    input  wire a1,        // src 1: cnt_in_b (a ring-derived clock, still to be decided by Matt)
    input  wire s,
    output wire x
);
    (* keep, dont_touch = "true" *)
    sg13g2_mux2_1 u_mux (.A0(a0), .A1(a1), .S(s), .X(x));
endmodule
`default_nettype wire
