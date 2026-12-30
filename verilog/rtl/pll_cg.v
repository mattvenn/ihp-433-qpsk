// Integrated clock gate (ICG) for Matt's PLL: gclk = clk while en is high, low otherwise. Written by Claude
// (2026-12-30), in the style of Matt's FSK radio (tx_cg in gf-433-oscillator/src/tx_fine.v) and rd_cg
// (ook-asic-radio-lnalo).
//
// Latch-based: en is latched while clk is low, so en may change any time while clk is high without glitching gclk;
// like a flip-flop's D, en must be settled before clk rises (OpenSTA times it as a clock-gating setup / hold check on
// the cell's GATE pin). Every enable in this design is made from flip-flops on clk (or on a gated copy of clk).
//
// Why: each project-clock edge's supply current shows up as an FM spur on the ring oscillator (shared 1.2 V rail).
// In lock almost all of that current clocks registers that do not change (verilog/harden/results.md).
//
// ON = 0 gives gclk = clk (no gate at all): the ungated reference design for the equivalence checks
// (verilog/test_cg/, verilog/formal/cg_equiv.sby), instantiated next to the gated one.
// Synthesis (LibreLane, yosys): the library ICG sg13g2_lgcp_1 (CLK, GATE -> GCLK). Simulation and formal (FORMAL,
// or no SYNTHESIS): a behavioural model of the same cell. Yosys defines SYNTHESIS by default, also for sby, so
// FORMAL is tested first.
`default_nettype none

module pll_cg #(
    parameter ON = 1
) (
    input  wire clk,
    input  wire en,
    output wire gclk
);
generate if (ON) begin : g_on
`ifdef FORMAL
    reg en_l;
    always @(*) if (!clk) en_l = en;
    assign gclk = clk & en_l;
`elsif SYNTHESIS
    (* keep *)
    sg13g2_lgcp_1 u_icg (.CLK(clk), .GATE(en), .GCLK(gclk));
`else
    reg en_l;
    /* verilator lint_off LATCH */
    always @(clk or en)
        if (!clk) en_l = en;
    /* verilator lint_on LATCH */
    assign gclk = clk & en_l;
`endif
end else begin : g_off
    assign gclk = clk;
end endgenerate
endmodule
`default_nettype wire
