// Source select for the frequency counter's clock. Written by Claude (2026-12-26) for Matt's PLL.
//
// One instantiated sg13g2_mux4_1, kept, so synthesis can't rebuild the mux from other gates: with the selects held
// still, a mux cell passes only the selected input, but an XOR-style rebuild could glitch when an unselected input
// toggles. The selects (freq_cnt.src_q, freq_cnt.cnt_off) change only while the counter side is held in reset
// (asynchronous, released one project-clock cycle later through a 2-flip-flop reset synchroniser), so a runt pulse
// made by the switch can't upset a count (verilog/formal/freq_cnt.sby, a_src).
//
// 2026-12-30 (Claude, clock gating at Matt's request): was an sg13g2_mux2_1. off = 1 selects a tied-off input, so
// while no measurement runs the counter side's 21 flip-flops and their clock tree see no edges (mod1 runs in lock).
// Chosen over an integrated clock gate on cnt_clk: its enable would be asynchronous to the counted clock, while
// the mux select already has a proven rule for changing safely.
`default_nettype none

(* keep_hierarchy *)
module cnt_clkmux (
    input  wire a0,        // src 0: mod1, the divider output (the PFD's input)
    input  wire a1,        // src 1: cnt_in_b (a ring-derived clock, still to be decided by Matt)
    input  wire s,
    input  wire off,       // 1: tied off (x = 0)
    output wire x
);
    (* keep, dont_touch = "true" *)
    sg13g2_mux4_1 u_mux (.A0(a0), .A1(a1), .A2(1'b0), .A3(1'b0), .S0(s), .S1(off), .X(x));
endmodule
`default_nettype wire
