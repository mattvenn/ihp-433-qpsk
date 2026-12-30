// Moves the frequency word {nint, frac} from the project clock into the sigma-delta's clock (mod6, once per
// division) by a handshake (Matt, 2026-12-25: a handshake, not a FIFO). Written by Claude (2026-12-26).
//
// Project clock side: on go, the holding registers are copied into x and req toggles. x then stays still until the
// sigma-delta side has taken it (req == ack seen back through 2 flip-flops), so it is never read while changing.
// A go that arrives while a copy is still pending is remembered (deferred) and sent with the newest holding values
// as soon as the first copy is acknowledged: no write is lost, and the last one always wins.
// Sigma-delta side: req through 2 flip-flops; when it changes, nint_m / frac_m load from x (stable for at least one
// mod6 cycle by then) and ack (= the third flip-flop) follows.
//
// Resets: rst_n (chip reset, asynchronous) resets both sides to the reset word (69, 27997). div_rst holds only the
// sigma-delta's accumulators in reset (sd_rst_n, through a 2-flip-flop reset synchroniser on the mod6 side), so
// words can still be loaded while it is held.
//
// Clock gate (2026-12-30, Claude, at Matt's request: verilog/rtl/pll_cg.v): x, req and deferred change only when go
// or deferred is 1, so they are clocked only then (none in lock). The ack synchroniser stays on clk. CG = 0: always
// clocked (the ungated reference for the equivalence checks). The sigma-delta side is not gated (see
// verilog/harden/results.md: nint_m / frac_m are idle in lock too, a possible later saving).
`default_nettype none
// the formal checks below are this module's own; the clock-gating miter (CG_EQUIV) leaves them out
`ifdef FORMAL
`ifndef CG_EQUIV
`define SDX_FORMAL
`endif
`endif

module sd_xfer #(
    parameter CG = 1                   // 1: clock-gated project side, 0: always clocked (reference)
) (
    input  wire        clk,            // project clock
    input  wire        rst_n,          // chip reset, asynchronous, active low
    input  wire [15:0] frac,           // holding registers
    input  wire [6:0]  nint,
    input  wire        go,
    output wire        pending,        // 1 until the newest word has reached the sigma-delta
    input  wire        div_rst,        // CTRL[3], project clock domain
    input  wire        sd_clk,         // mod6, buffered
    output reg  [15:0] frac_m,         // sigma-delta side
    output reg  [6:0]  nint_m,
    output wire        sd_rst_n
);
    localparam [15:0] FRAC0 = 16'd27997;
    localparam [6:0]  NINT0 = 7'd69;

    // ---- project clock side
    reg [22:0] x;
    reg        req, deferred, ack_s1, ack_s2;
    reg        req_s1, req_s2, ack_s3;     // sigma-delta side, declared here for the ack synchroniser
    wire       busy = req ^ ack_s2;
    assign pending = busy | deferred;

    // ack synchroniser: on clk
    always @(posedge clk or negedge rst_n)
        if (!rst_n) {ack_s2, ack_s1} <= 2'b00;
        else        {ack_s2, ack_s1} <= {ack_s1, ack_s3};

    wire clk_x;
    pll_cg #(.ON(CG)) u_cg (.clk(clk), .en(go | deferred), .gclk(clk_x));

    always @(posedge clk_x or negedge rst_n) begin
        if (!rst_n) begin
            x <= {NINT0, FRAC0};
            req <= 1'b0; deferred <= 1'b0;
        end else begin
`ifdef MUTANT_NOWAIT
            if (go || deferred) begin       // deliberate bug: overwrites x while the other side may be reading it
`else
            if ((go || deferred) && !busy) begin
`endif
                x <= {nint, frac};
                req <= ~req;
                deferred <= 1'b0;
            end else if (go) begin
                deferred <= 1'b1;
            end
        end
    end

    // ---- sigma-delta side
    always @(posedge sd_clk or negedge rst_n) begin
        if (!rst_n) begin
            req_s1 <= 1'b0; req_s2 <= 1'b0; ack_s3 <= 1'b0;
            nint_m <= NINT0; frac_m <= FRAC0;
        end else begin
            {ack_s3, req_s2, req_s1} <= {req_s2, req_s1, req};
`ifdef MUTANT_DIRECT
            {nint_m, frac_m} <= {nint, frac};   // deliberate bug: no handshake, reads the holding registers directly
`else
            if (req_s2 ^ ack_s3) {nint_m, frac_m} <= x;
`endif
        end
    end

    // reset synchroniser for the sigma-delta's accumulators (asserts at once, releases on the second mod6 edge)
    wire       sdr_n = rst_n & ~div_rst;
    reg  [1:0] sdr;
    always @(posedge sd_clk or negedge sdr_n)
        if (!sdr_n) sdr <= 2'b00;
        else        sdr <= {sdr[0], 1'b1};
    assign sd_rst_n = sdr[1];
`ifdef SDX_FORMAL
    // Two free-running clocks with any phase and ratio (sby multiclock), chip reset in the first step.
    // div_rst, go, nint and frac are free inputs.
    reg init = 1'b1;
    always @($global_clock) init <= 1'b0;
    always @(*) if (init) assume (!rst_n);
    always @(*) if (!init) assume (rst_n);
    always @($global_clock) if (!init) begin
        // 1. x never changes while a copy is in flight
        a_x_still:  assert (!$past(busy) || $stable(x));
        // 2. the sigma-delta's word only ever changes to x
        a_from_x:   assert ($stable({nint_m, frac_m}) || {nint_m, frac_m} == x);
        // 3. nothing in flight: the sigma-delta holds exactly the last copied word
        a_settled:  assert (busy || {nint_m, frac_m} == x);
        // helpers for induction. The toggle travels req -> req_s1 -> req_s2 -> ack_s3 -> ack_s1 -> ack_s2, and a new
        // one starts only when the chain is all equal, so at most one neighbouring pair differs.
        h_chain:    assert ((req != req_s1) + (req_s1 != req_s2) + (req_s2 != ack_s3)
                            + (ack_s3 != ack_s1) + (ack_s1 != ack_s2) <= 1);
        // once the toggle has passed ack_s3 (the load), the sigma-delta holds x
        h_load:     assert (!(req == req_s1 && req_s1 == req_s2 && req_s2 == ack_s3) || {nint_m, frac_m} == x);
    end
`endif
endmodule
`default_nettype wire
