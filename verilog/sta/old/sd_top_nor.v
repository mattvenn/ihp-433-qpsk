// Sigma-delta modulator with its gated clock. Written by Claude (2026-12-25) for Matt's PLL.
// sd_mash111 is clocked by NOR(q5, q6) (sd_clkgen.v): its p bits change at "q5 falling while q6 is low", inside the
// divider's quiet window (no cell reads p from about 22.4 ns after mod1 rises until just after the next mod1).
`default_nettype none

module sd_top #(
    parameter W = 16
) (
    input  wire         q5,        // divider cell 5 output (cell 6's clock)
    input  wire         q6,        // divider cell 6 output
    input  wire         rst_n,     // synchronous, active low (sampled on the gated clock)
    input  wire [6:0]   nint,      // integer part of N, 67 .. 123
    input  wire [W-1:0] frac,      // fractional part of N, in units of 2^-W
    output wire [5:0]   p          // to the divider: N = 64 + p
);
    wire sd_clk;
    sd_clkgen u_clkgen (.q5(q5), .q6(q6), .sd_clk(sd_clk));
    sd_mash111 #(.W(W)) u_sd (.clk(sd_clk), .rst_n(rst_n), .nint(nint), .frac(frac), .p(p));
endmodule
`default_nettype wire
