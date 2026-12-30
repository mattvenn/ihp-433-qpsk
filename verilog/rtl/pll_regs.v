// SPI register bank for Matt's PLL (map: docs/spi_registers.md). Written by Claude (2026-12-26).
// Sits behind Caio Alonso's spi_reg (verilog/rtl/spi/, unchanged): a write is a one-cycle wr pulse with addr and
// wdata; a read takes rdata combinationally from addr. Everything here runs on the project clock.
//
// 0x0-0x7 read / write (0x3 write-only alias; CNT_CTRL bit 3 = start, a self-clearing strobe), 0x8-0xE read-only (writes ignored, except STATUS: write 1 to clear
// a sticky bit), 0xF SCRATCH read / write.
// A write to NINT (0x2) or FRAC_L_GO (0x3) raises go for one cycle: sd_xfer.v then copies {nint, frac} into the
// sigma-delta's clock domain in one go, so a change that crosses a whole number can't tear.
//
// Clock gate (2026-12-30, Claude, at Matt's request: verilog/rtl/pll_cg.v): every flip-flop here changes only on a
// write (wr), on the cycle after a strobe (go, cnt_start fall back to 0) or on a status event, so the bank is
// clocked only then: two project-clock cycles per write frame, none in lock. CG = 0: always clocked (the ungated
// reference for the equivalence checks).
`default_nettype none

module pll_regs #(
    parameter [7:0] ID = 8'hA1,         // design 0xA, version 1
    parameter       CG = 1              // 1: clock-gated (the design), 0: always clocked (reference)
) (
    input  wire        clk,
    input  wire        rst_n,           // asynchronous, active low
    // from spi_reg
    input  wire        wr,
    input  wire [3:0]  addr,
    input  wire [7:0]  wdata,
    output reg  [7:0]  rdata,
    // to the sigma-delta crossing
    output wire [15:0] frac,
    output wire [6:0]  nint,
    output reg         go,
    input  wire        pending,
    // control outputs
    output wire [7:0]  ctrl,            // [0] sd_o2 (1 = second-order MASH), [3] div_rst, [4] cp_off; [2:1], [7:5] spare (Matt 2026-12-30)
    output wire [7:0]  coarse,          // [5:0] code, [6] cal_man, [7] cal_go
    output wire [7:0]  dbg_sel,
    output wire [7:0]  cnt_ctrl,        // [2:0] gate, [4] source; [3] (start) always reads 0
    output reg         cnt_start,       // one-cycle pulse: a write to CNT_CTRL with bit 3 = 1
    // status inputs (from blocks still to be written: tie off until then)
    input  wire        lock,
    input  wire        lock_lost_evt,   // one-cycle pulse: lock dropped
    input  wire        cal_busy,
    input  wire        cal_done,
    input  wire        n_range_evt,     // one-cycle pulse: N left 64-127
    input  wire        cnt_busy,        // frequency counter (freq_cnt.v)
    input  wire        cnt_done,
    input  wire [15:0] cnt,
    input  wire [5:0]  cal_code,
    input  wire [6:0]  n_min,
    input  wire [6:0]  n_max
);
    reg [7:0] r_frac_l, r_frac_h, r_nint, r_ctrl, r_coarse, r_dbg, r_cnt, r_scratch;
    reg       lock_lost, n_range;      // sticky

    assign frac     = {r_frac_h, r_frac_l};
    assign nint     = r_nint[6:0];
    assign ctrl     = r_ctrl;
    assign coarse   = r_coarse;
    assign dbg_sel  = r_dbg;
    assign cnt_ctrl = r_cnt;

    wire [7:0] status = {cnt_done, cnt_busy, n_range, pending, cal_done, cal_busy, lock_lost, lock};

    // nothing below changes unless one of these is 1 (the events are tied off until the lock detector exists)
`ifdef MUTANT_CG_GO
    wire en = wr | cnt_start | lock_lost_evt | n_range_evt;        // deliberate bug: go is never cleared in time
`else
    wire en = wr | go | cnt_start | lock_lost_evt | n_range_evt;
`endif
    wire gclk;
    pll_cg #(.ON(CG)) u_cg (.clk(clk), .en(en), .gclk(gclk));

    always @(posedge gclk or negedge rst_n) begin
        if (!rst_n) begin
            r_frac_l  <= 8'h5D;          // 0x6D5D = 27997: N = 69.4272, 433.92 MHz from 25 MHz
            r_frac_h  <= 8'h6D;
            r_nint    <= 8'd69;
            r_ctrl    <= 8'h00;
            r_coarse  <= 8'd32;          // mid-range code, automatic calibration (to confirm)
            r_dbg     <= 8'h00;
            r_cnt     <= 8'h00;
            r_scratch <= 8'h00;
            lock_lost <= 1'b0;
            n_range   <= 1'b0;
            go        <= 1'b0;
            cnt_start <= 1'b0;
        end else begin
            go <= 1'b0;
            cnt_start <= 1'b0;
            if (wr) begin
`ifdef MUTANT_ALIAS
                case ({1'b0, addr[2:0]})          // deliberate bug: writes to 0x8-0xF land on 0x0-0x7 (spi_wrapper)
`else
                case (addr)
`endif
                    4'h0: r_frac_l <= wdata;
                    4'h1: r_frac_h <= wdata;
                    4'h2: begin r_nint <= {1'b0, wdata[6:0]}; go <= 1'b1; end
                    4'h3: begin r_frac_l <= wdata; go <= 1'b1; end
                    4'h4: r_ctrl   <= wdata;
                    4'h5: r_coarse <= wdata;
                    4'h6: r_dbg    <= wdata;
                    4'h7: begin r_cnt <= wdata & 8'hF7; cnt_start <= wdata[3]; end   // start self-clears
                    4'hF: r_scratch <= wdata;
                    default: ;                    // 0x8-0xE read-only (STATUS clears below)
                endcase
            end
            // sticky bits: set by the event, cleared by writing 1 to the bit; an event in the same cycle wins
            lock_lost <= lock_lost_evt | (lock_lost & ~(wr && addr == 4'h9 && wdata[1]));
            n_range   <= n_range_evt   | (n_range   & ~(wr && addr == 4'h9 && wdata[5]));
        end
    end

    always @(*) begin
        case (addr)
            4'h0, 4'h3: rdata = r_frac_l;
            4'h1: rdata = r_frac_h;
            4'h2: rdata = r_nint;
            4'h4: rdata = r_ctrl;
            4'h5: rdata = r_coarse;
            4'h6: rdata = r_dbg;
            4'h7: rdata = r_cnt;
            4'h8: rdata = ID;
            4'h9: rdata = status;
            4'hA: rdata = cnt[7:0];
            4'hB: rdata = cnt[15:8];
            4'hC: rdata = {2'b00, cal_code};
            4'hD: rdata = {1'b0, n_min};
            4'hE: rdata = {1'b0, n_max};
            default: rdata = r_scratch;   // 0xF
        endcase
    end
endmodule
`default_nettype wire
