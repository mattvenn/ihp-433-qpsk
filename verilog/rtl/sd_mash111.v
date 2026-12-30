// MASH-1-1-1 sigma-delta modulator for the fractional-N divider (third order, as model/pll_model.py assumes; o2 = 1
// gives second order).
// Written by Claude (2026-12-25) for Matt's PLL. W = 16 (Matt, 2026-12-25): 95 Hz steps at the carrier, against the
// demo board's 12 MHz ±10 ppm crystal (about ±4.3 kHz at 433.92 MHz).
//
// Clocked by mod6 rising (divider cell 6's mod_out, through a buffer: sd_clkgen.v, sd_top.v): one rising edge per
// division, when q5 falls (31.8 ns after mod1 rises at N = 69). On each edge it computes the next divide ratio
//   N = nint + y,  y = c1 + (1 - z^-1) c2 + (1 - z^-1)^2 c3,  y in -3 .. +4
// and registers p = N - 64 for the 6-cell /2/3 chain (N = 64 + p). Over time the average of y is frac / 2^W exactly
// (formal: the running-sum identity below). The p bits change in the divider's quiet window: at least 9.35 ns after
// the last cell read and 8.29 ns before the next (model/div_reload_model.py); the paths are checked by STA
// (verilog/sta/). nint must be 67 .. 123 to keep N in 64 .. 127.
//
// Stage k accumulates stage k-1's new residue in the same cycle (the classic, unpipelined MASH): the longest path is
// three W-bit adders in series, which has a whole division (at least 36.8 ns, N = 64) between clock edges.
//
// o2 = 1 (CTRL[0], Matt 2026-12-30): second order (MASH-1-1) for bench comparison. Stage 3's carry is forced to 0, so
// y = c1 + (1 - z^-1) c2, in -1 .. +2. The c3 terms are a second difference of whatever sequence enters them, so they
// telescope whatever o2 does (even if it changes mid-run): the average stays frac / 2^W exactly (a_sum covers it).
`default_nettype none
// the formal checks below are this module's own; the clock-gating miter (CG_EQUIV) leaves them out
`ifdef FORMAL
`ifndef CG_EQUIV
`define SDM_FORMAL
`endif
`endif

module sd_mash111 #(
    parameter W = 16
) (
    input  wire         clk,       // mod6 rising (buffered), once per division
    input  wire         rst_n,     // synchronous, active low
    input  wire [6:0]   nint,      // integer part of N, 67 .. 123
    input  wire [W-1:0] frac,      // fractional part of N, in units of 2^-W
    input  wire         o2,        // 1: second order (stage 3's carry ignored); 0: third order
    output reg  [5:0]   p          // to the divider: N = 64 + p
);
    reg [W-1:0] a1, a2, a3;        // accumulator residues
    reg         c2d, c3d, c3dd;    // previous carries: c2[n-1], c3[n-1], c3[n-2]

    wire [W:0] s1 = {1'b0, a1} + {1'b0, frac};
    wire [W:0] s2 = {1'b0, a2} + {1'b0, s1[W-1:0]};
    wire [W:0] s3 = {1'b0, a3} + {1'b0, s2[W-1:0]};
`ifdef MUTANT_O2
    wire c1 = s1[W], c2 = s2[W], c3 = s3[W];               // deliberate: o2 ignored
`else
    wire c1 = s1[W], c2 = s2[W], c3 = s3[W] & ~o2;
`endif

`ifdef MUTANT_NTF
    wire signed [3:0] y = $signed({3'b0, c1}) + $signed({3'b0, c2}) - $signed({3'b0, c2d})   // deliberate bug:
                        + $signed({3'b0, c3}) - $signed({3'b0, c3d}) + $signed({3'b0, c3dd});      // c3d not doubled
`else
    wire signed [3:0] y = $signed({3'b0, c1}) + $signed({3'b0, c2}) - $signed({3'b0, c2d})
                        + $signed({3'b0, c3}) - $signed({2'b0, c3d, 1'b0}) + $signed({3'b0, c3dd});
`endif
    wire signed [8:0] n_next = $signed({2'b0, nint}) + $signed({{5{y[3]}}, y});
    wire signed [8:0] p_next = n_next - 9'sd64;

    always @(posedge clk) begin
        if (!rst_n) begin
`ifdef MUTANT_RESET
            a1 <= 1; a2 <= 0; a3 <= 0;   // deliberate: a1 not cleared
`else
            a1 <= 0; a2 <= 0; a3 <= 0;
`endif
            c2d <= 0; c3d <= 0; c3dd <= 0;
            p <= nint[5:0];             // nint - 64 for nint in 64 .. 127
        end else begin
            a1 <= s1[W-1:0]; a2 <= s2[W-1:0]; a3 <= s3[W-1:0];
            c2d <= c2; c3d <= c3; c3dd <= c3d;
            p <= p_next[5:0];
        end
    end

`ifdef SDM_FORMAL
    // Reset in the first cycle only; nint and frac free every cycle (nint within its legal range).
    reg init = 1'b1;
    always @(posedge clk) init <= 1'b0;
    always @(*) if (init) assume (!rst_n);
`ifdef MUTANT_RANGE
    always @(*) assume (nint >= 7'd67 && nint <= 7'd124);   // deliberate: one past the legal range
`else
    always @(*) assume (nint >= 7'd67 && nint <= 7'd123);
`endif

    // E = sum over cycles of (y * 2^W - frac): the running error of the average, in units of 2^-W.
    // Exact identity (telescoping the MASH equations): E = 2^W (c2[n] + c3[n] - c3[n-1]) - a1, so |E| < 2^(W+1):
    // the average N never drifts from nint + frac / 2^W.
    reg signed [W+3:0] E;
    always @(posedge clk) begin
        if (!rst_n) E <= 0;
        else        E <= E + ($signed({{(W){y[3]}}, y}) <<< W) - $signed({4'b0, frac});
    end
    wire signed [W+3:0] E_id = ($signed({{(W+3){1'b0}}, c2d}) <<< W) + ($signed({{(W+3){1'b0}}, c3d}) <<< W)
                             - ($signed({{(W+3){1'b0}}, c3dd}) <<< W) - $signed({4'b0, a1});

    // o2 held at 1 for three edges: the output is second order, y in -1 .. +2
    reg [2:0] o2_run;
    always @(posedge clk) o2_run <= !rst_n ? 3'b0 : {o2_run[1:0], o2};

    // frac held at 0 at every edge since reset: every output is exactly nint
    reg zero_run;
    always @(posedge clk) zero_run <= !rst_n ? 1'b1 : (zero_run && frac == 0);

    always @(posedge clk) if (!init && $past(rst_n)) begin
        a_sum:   assert (E == E_id);                                      // no drift
        a_range: assert ($past(y) >= -3 && $past(y) <= 4);               // MASH-1-1-1 output range
        a_o2:    assert (!(o2_run == 3'b111) || ($past(y) >= -1 && $past(y) <= 2));   // MASH-1-1 range
        a_n:     assert ($past(p_next) >= 0 && $past(p_next) <= 63       // N in 64 .. 127 before truncation
                         && p == $past(p_next[5:0]));
        a_zero:  assert (!$past(zero_run && frac == 0) || p == $past(nint) - 7'd64);
        a_zinv:  assert (!zero_run || (a1 == 0 && a2 == 0 && a3 == 0 && !c2d && !c3d && !c3dd));  // helper for a_zero
    end
`endif
endmodule
`default_nettype wire
