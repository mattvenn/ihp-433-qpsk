// Sigma-delta modulator with its clock buffer. Written by Claude (2026-12-25) for Matt's PLL.
// sd_mash111 is clocked by mod6 rising (sd_clkgen.v): once per division, inside the divider's quiet window.
`default_nettype none

module sd_top #(
    parameter W = 16
) (
    input  wire         mod6,      // divider cell 6 mod_out
    input  wire         rst_n,     // synchronous, active low (sampled on the sigma-delta clock)
    input  wire [6:0]   nint,      // integer part of N, 67 .. 123
    input  wire [W-1:0] frac,      // fractional part of N, in units of 2^-W
    output wire [5:0]   p          // to the divider: N = 64 + p
);
    wire sd_clk;
    sd_clkgen u_clkgen (.mod6(mod6), .sd_clk(sd_clk));
    sd_mash111 #(.W(W)) u_sd (.clk(sd_clk), .rst_n(rst_n), .nint(nint), .frac(frac), .o2(1'b0), .p(p));  // third order (o2: CTRL[0] in pll_digital.v)
endmodule
`default_nettype wire
