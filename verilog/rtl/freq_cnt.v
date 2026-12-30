// Frequency counter for Matt's PLL: counts the rising edges of a counted clock (cnt_clk, up to about 27 MHz,
// asynchronous to the project clock) during a gate of 2^(gate_sel + GATE_BASE) project-clock cycles.
// Written by Claude (2026-12-26). Map: docs/spi_registers.md (CNT_CTRL, CNT_L, CNT_H, STATUS[7:6]).
//
// For debug and, later, the coarse calibration: with the loop open (CTRL.cp_off) it measures the ring at each coarse
// code. Interface (SPI or the calibration): pulse start for one cycle (while busy it restarts: Matt 2026-12-30); busy is 1 until the result
// is ready; done is 1 from then until the next start; result holds the last count until the next measurement ends.
//
// Restart (a start while busy): the running measurement is abandoned (gate and run drop at once, so the counter side is
// reset) and a new one begins in the next cycle as if started from IDLE (pend), so src_q still changes only while the
// counter side is held in reset. busy stays 1 throughout; result keeps the last completed count; done stays 0.
//
// Project clock side, one measurement:
//   IDLE  the counter side is held in reset (asynchronous). src_q and the gate length are taken at start.
//   ARM   ARM cycles: the reset is released one cycle after src_q changes (so a source switch happens only while the
//         counter side is held in reset, and a glitch from the clock mux can't upset it), then the counter side's
//         reset synchroniser lets go (2 cnt_clk edges).
//   GATE  gate (a flop, so glitch-free) is 1 for exactly 2^(gate_sel + GATE_BASE) cycles.
//   WAIT  gate is 0; wait for the counter side's ack (the gate as the counter saw it, one stage later) to fall. The
//         counter has then stopped, so its 16 bits are copied into result in one go: the multi-bit value never
//         crosses while changing. If the ack has not fallen after TIMEOUT cycles (counted clock stopped or slower than
//         about 2 MHz), result = 0.
// Counter side (cnt_clk): the gate through 2 flip-flops (gs[0], gs[1]); cnt counts every cnt_clk edge while gs[1] = 1
// and saturates at 0xFFFF instead of wrapping (reachable only above about 50 MHz at the longest gate); ack = gs[2].
// The count is f_cnt x gate time within +-1 (the synchroniser delays the gate's two edges alike), for inputs above
// about 4 MHz (ARM must cover the reset release, 2 cnt_clk edges, in ARM - 1 cycles).
//
// Clock gating (2026-12-30, Claude, at Matt's request):
// - Project side: every flip-flop but the ack synchroniser changes only on start, while busy, or in the one cycle
//   after a measurement when cnt_off rises (below), so they are clocked through an integrated clock gate
//   (pll_cg.v) only then. The ack synchroniser stays on clk.
// - Counter side: idle, it is held in reset but mod1 still clocks its 21 flip-flops and their clock tree. cnt_off
//   selects a tied-off input of the clock mux (cnt_clkmux.v), so cnt_clk stops. Like src_q, cnt_off changes only
//   while the counter side is held in reset: it falls with src_q (IDLE to ARM, run rises a cycle later) and rises one
//   cycle after run has fallen. So a runt pulse from the mux can't upset a count, and the counter side sees the
//   same clock edges as without it whenever it is out of reset (formal: a_src).
// CG = 0: no gate, cnt_off = 0 (the ungated reference for the equivalence checks).
`default_nettype none
// the formal checks below are this module's own; the clock-gating miter (CG_EQUIV) leaves them out
`ifdef FORMAL
`ifndef CG_EQUIV
`define FCNT_FORMAL
`endif
`endif

module freq_cnt #(
    parameter GATE_BASE = 8,           // gate = 2^(gate_sel + GATE_BASE) clk cycles: 256 .. 32768
    parameter ARM       = 16,          // cycles from start to the gate (>= 3)
    parameter TIMEOUT   = 64,          // cycles to wait for the counter side after the gate
    parameter CG        = 1            // 1: clock-gated, 0: always clocked (reference)
) (
    input  wire        clk,            // project clock
    input  wire        rst_n,          // chip reset, asynchronous, active low
    input  wire        start,          // one-cycle pulse
    input  wire [2:0]  gate_sel,
    input  wire        src_sel,
    output reg         src_q,          // to the clock mux (cnt_clkmux.v); changes only while the counter is in reset
    output wire        cnt_off,        // to the clock mux: 1 = tied-off input (no counted clock); same rule
    output wire        busy,
    output reg         done,
    output reg  [15:0] result,
    input  wire        cnt_clk         // the counted clock, after the mux
);
    localparam [1:0] IDLE = 2'd0, S_ARM = 2'd1, S_GATE = 2'd2, S_WAIT = 2'd3;

    // ---- project clock side
    reg  [1:0]  state;
    reg  [15:0] timer;
    reg  [2:0]  gsel;
    reg         gate, run, seen, ack_s1, ack_s2, pend;
    wire        ack;                   // counter side, gs[2]
    reg  [15:0] cnt;                   // counter side
    assign busy = (state != IDLE) || pend;

`ifdef MUTANT_CNT_GATE
    wire [15:0] gate_len = 16'd1 << (gsel + GATE_BASE - 1);   // deliberate bug: half the gate
`else
    wire [15:0] gate_len = 16'd1 << (gsel + GATE_BASE);
`endif
`ifdef MUTANT_CNT_NOWAIT
    wire        cap = (state == S_WAIT);                      // deliberate bug: copies without waiting for the ack
`else
    wire        cap = (state == S_WAIT) && seen && !ack_s2;
`endif
`ifdef MUTANT_CNT_NOTIMEOUT
    wire        tmo = 1'b0;                                   // deliberate bug: waits forever for a stopped clock
`else
    wire        tmo = (state == S_WAIT) && (timer == 16'd0);
`endif

    // ack synchroniser: on clk
    always @(posedge clk or negedge rst_n)
        if (!rst_n) {ack_s2, ack_s1} <= 2'b00;
        else        {ack_s2, ack_s1} <= {ack_s1, ack};

    // everything else changes only on start, while busy, or while cnt_off is still to rise (off_q low in IDLE)
    reg  off_q;
    wire gclk;
    pll_cg #(.ON(CG)) u_cg (.clk(clk), .en(start | busy | !off_q), .gclk(gclk));
    assign cnt_off = CG ? off_q : 1'b0;

    always @(posedge gclk or negedge rst_n) begin
        if (!rst_n) begin
            state <= IDLE; timer <= 16'd0; gsel <= 3'd0; src_q <= 1'b0; off_q <= 1'b1;
            gate <= 1'b0; run <= 1'b0; seen <= 1'b0; done <= 1'b0; result <= 16'd0;
            pend <= 1'b0;
        end else begin
            // counted clock off one cycle after run has fallen (no new measurement starting)
            if (state == IDLE && !run && !start && !pend) off_q <= 1'b1;
`ifdef MUTANT_CNT_SRCLIVE
            src_q <= src_sel;                                 // deliberate bug: the source follows the register live
`endif
`ifdef MUTANT_CNT_IGNORE
            if (1'b0) begin                                   // deliberate bug: a start while busy is ignored
`else
            if (start && state != IDLE) begin                 // restart: abandon this measurement
`endif
                state <= IDLE; gate <= 1'b0; run <= 1'b0; pend <= 1'b1; done <= 1'b0;
            end else
            case (state)
                IDLE: if (start || pend) begin
                    state <= S_ARM; timer <= ARM - 1; gsel <= gate_sel; pend <= 1'b0;
`ifndef MUTANT_CNT_OFFLATE
                    off_q <= 1'b0;                            // counted clock on, with src_q
`endif
`ifndef MUTANT_CNT_SRCLIVE
                    src_q <= src_sel;
`endif
                    done <= 1'b0; seen <= 1'b0;
                end
                S_ARM: begin
`ifdef MUTANT_CNT_OFFLATE
                    off_q <= 1'b0;                            // deliberate bug: clock on as the reset releases
`endif
                    run <= 1'b1;                              // one cycle after src_q changed
                    if (timer == 16'd0) begin state <= S_GATE; gate <= 1'b1; timer <= gate_len - 16'd1; end
                    else timer <= timer - 16'd1;
                end
                S_GATE: begin
                    if (ack_s2) seen <= 1'b1;
                    if (timer == 16'd0) begin state <= S_WAIT; gate <= 1'b0; timer <= TIMEOUT - 1; end
                    else timer <= timer - 16'd1;
                end
                default: begin                                // S_WAIT
                    if (ack_s2) seen <= 1'b1;
                    if (cap || tmo) begin
                        result <= cap ? cnt : 16'd0;
                        done <= 1'b1; run <= 1'b0; state <= IDLE;
                    end else timer <= timer - 16'd1;
                end
            endcase
        end
    end

    // ---- counter side (cnt_clk). Reset: asserted at once whenever run = 0, released on the second cnt_clk edge.
    wire       carst_n = rst_n & run;
    reg  [1:0] sdr;
    always @(posedge cnt_clk or negedge carst_n)
        if (!carst_n) sdr <= 2'b00;
        else          sdr <= {sdr[0], 1'b1};
    wire crst_n = sdr[1];

    // Next state of the counter side as a function of the sampled gate g, so the formal check (below) can model a
    // metastable sample of gate. Only gs[0] samples the gate; everything else reads the synchronised copy.
    reg  [2:0] gs;
    function [18:0] nxt(input [18:0] s, input g);
        reg [2:0]  q;
        reg [15:0] c;
        begin
            q = s[18:16]; c = s[15:0];
`ifdef MUTANT_CNT_NOSYNC
            nxt = {g, g, g, (g && c != 16'hFFFF) ? c + 16'd1 : c};   // deliberate bug: gate used directly
`elsif MUTANT_CNT_WRAP
            nxt = {q[1], q[0], g, q[1] ? c + 16'd1 : c};             // deliberate bug: wraps at 0xFFFF
`else
            nxt = {q[1], q[0], g, (q[1] && c != 16'hFFFF) ? c + 16'd1 : c};
`endif
        end
    endfunction

`ifdef FCNT_FORMAL
    // A sample of gate taken while gate has changed since the previous cnt_clk edge may resolve either way, and each
    // flip-flop that samples it independently (meta is a free value each step).
    (* anyseq *) reg [18:0] meta;
    reg         g_last;
    wire [18:0] m    = (gate != g_last) ? meta : {19{gate}};
    wire [18:0] st_n = (nxt({gs, cnt}, 1'b1) & m) | (nxt({gs, cnt}, 1'b0) & ~m);
`else
    wire [18:0] st_n = nxt({gs, cnt}, gate);
`endif
    always @(posedge cnt_clk or negedge crst_n)
        if (!crst_n) {gs, cnt} <= 19'd0;
        else         {gs, cnt} <= st_n;
    assign ack = gs[2];

`ifdef FCNT_FORMAL
    always @(posedge cnt_clk or negedge crst_n)
        if (!crst_n) g_last <= 1'b0;
        else         g_last <= gate;

    // Two free-running clocks with any phase and ratio (sby multiclock), chip reset in the first step; start,
    // gate_sel and src_sel are free inputs.
    reg init = 1'b1;
    always @($global_clock) init <= 1'b0;
    wire [6:0] chain = {gate, g_last, gs[0], gs[1], gs[2], ack_s1, ack_s2};
    function ones_then_zeros(input [6:0] v);    // 1*0* read from bit 6 down
        integer i;
        begin
            ones_then_zeros = 1'b1;
            for (i = 0; i < 6; i = i + 1) if (v[i] && !v[i + 1]) ones_then_zeros = 1'b0;
        end
    endfunction
    function one_block(input [6:0] v);          // 0*1*0*
        integer i, t;
        begin
            t = 0;
            for (i = 0; i < 6; i = i + 1) if (v[i] != v[i + 1]) t = t + 1;
            one_block = (t <= 1) || (t == 2 && !v[6]);
        end
    endfunction
    always @(*) if (init) assume (!rst_n);
    always @(*) if (!init) assume (rst_n);
    always @($global_clock) if (!init && !$past(init)) begin
        // 1. the count is copied only when the counter has stopped (gate seen low through both stages)
        a_cap_stopped: assert (!cap || (gs[1:0] == 2'b00));
        // 2. the counter only ever counts up by one (or holds, or is reset): no torn update from a metastable gate
        a_step:   assert (!crst_n || $stable(cnt) || cnt == $past(cnt) + 16'd1);
        // 3. result changes only as a measurement ends (busy falls); while done shows, it is still
        a_res:    assert ($stable(result) || ($past(busy) && !busy));
        // 4. the clock mux's select changes only while the counter side is held in reset
        a_src:    assert ($stable({src_q, cnt_off}) || (!run && !crst_n && sdr == 2'b00));
        // 4b. the counted clock is on whenever the counter side is out of reset
        a_on:     assert (!run || !cnt_off);
        // 5. no count when idle: the counter side is in reset
        a_idle:   assert (busy || $past(busy) || (cnt == 16'd0 && !gs[2]));
`ifndef NO_HELPERS
        // helpers for induction (left out of the mutant runs, so each fails on a property above)
        h_idle:   assert (state != IDLE || !run);
        h_pend:   assert (!pend || (state == IDLE && !gate && !done));
        h_off:    assert (!((state != IDLE) || pend) || !off_q);      // counted clock on through a measurement
        h_run:    assert (!(state == S_GATE || state == S_WAIT) || run);
        h_gate:   assert (gate == (state == S_GATE));
        h_rst:    assert (crst_n || (gs == 3'd0 && cnt == 16'd0 && !g_last));
        h_sdr:    assert (carst_n || sdr == 2'b00);
        h_sdr2:   assert (sdr != 2'b10);
        h_timer:  assert ((state != S_GATE || timer < gate_len) && (state != S_WAIT || timer <= TIMEOUT - 1));
        // ARM: the counter side holds zeros and the ack synchroniser is flushed before the gate
        h_arm:    assert (state != S_ARM || (gs == 3'd0 && !g_last && !ack_s1 && !seen && timer <= ARM - 1
                                             && (timer == ARM - 1 || !ack_s2)));
        // The gate's path gate -> (g_last) -> gs[0..2] -> ack_s1 -> ack_s2 holds one block of ones at most:
        // 1*0* during the gate, 0*1*0* after it, and 0*1* once seen (the ones have reached ack_s2).
        h_gate1:  assert (state != S_GATE || (seen ? (chain == 7'h7F) : ones_then_zeros(chain)));
        h_wait:   assert (state != S_WAIT || (seen ? ones_then_zeros(~chain) : one_block(chain)));
`endif
    end
    always @($global_clock) if (!init) c_cap: cover (cap && cnt >= 16'd3);
`endif
endmodule
`default_nettype wire
