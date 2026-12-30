// Digital part of Matt's PLL: SPI (Caio Alonso's spi_reg, unchanged), register bank, the crossing into the mod6
// domain and the sigma-delta. Written by Claude (2026-12-26). Map: docs/spi_registers.md.
//
// SPI: mode 0 fixed (CPOL 0, CPHA 0), Tiny Tapeout standard pins uio[0..3] = CS_n, MOSI, MISO, SCK (wired in the
// tile top, still to write). CS_n, SCK and MOSI pass through 2 flip-flops on the project clock, as in Caio's design;
// SCK must be at most about the project clock / 20, the rate the peripheral was tested at.
// Frequency counter (freq_cnt.v, added 2026-12-26 by Claude): counts mod1 or cnt_in_b over a gate of the project clock.
// Not yet here: calibration, lock detector, N min / max (their status inputs are tied off).
`default_nettype none

module pll_digital (
    input  wire        clk,            // project clock
    input  wire        rst_n,          // asynchronous, active low
    input  wire        spi_cs_n,
    input  wire        spi_sck,
    input  wire        spi_mosi,
    output wire        spi_miso,
    input  wire        mod6,           // divider cell 6 mod_out
    input  wire        mod1,           // divider output (cell 1 mod_out, the PFD's input): counter source 0
    input  wire        cnt_in_b,       // counter source 1: a ring-derived clock, to be decided (Matt); up to about 27 MHz
    output wire [5:0]  p,              // to the divider: N = 64 + p
    output wire [7:0]  ctrl,
    output wire [7:0]  coarse,
    output wire [7:0]  dbg_sel,
    output wire [7:0]  cnt_ctrl
);
    wire cs_s, sck_s, mosi_s;
    synchronizer #(.STAGES(2), .WIDTH(1)) u_sync_cs   (.rstb(rst_n), .clk(clk), .ena(1'b1), .data_in(spi_cs_n), .data_out(cs_s));
    synchronizer #(.STAGES(2), .WIDTH(1)) u_sync_sck  (.rstb(rst_n), .clk(clk), .ena(1'b1), .data_in(spi_sck),  .data_out(sck_s));
    synchronizer #(.STAGES(2), .WIDTH(1)) u_sync_mosi (.rstb(rst_n), .clk(clk), .ena(1'b1), .data_in(spi_mosi), .data_out(mosi_s));

    wire [3:0] addr;
    wire [7:0] wdata, rdata;
    wire       wr;
    spi_reg #(.ADDR_W(4), .REG_W(8)) u_spi (
        .clk(clk), .rstb(rst_n), .ena(1'b1), .mode(2'b00),
        .spi_mosi(mosi_s), .spi_miso(spi_miso), .spi_clk(sck_s), .spi_cs_n(cs_s),
        .reg_addr(addr), .reg_data_i(rdata), .reg_data_o(wdata), .reg_data_o_dv(wr), .status(8'h00));

    wire [15:0] frac;
    wire [6:0]  nint;
    wire        go, pending;
    wire        cnt_start_spi, cnt_busy, cnt_done;
    wire [15:0] cnt_result;
    pll_regs u_regs (
        .clk(clk), .rst_n(rst_n), .wr(wr), .addr(addr), .wdata(wdata), .rdata(rdata),
        .frac(frac), .nint(nint), .go(go), .pending(pending),
        .ctrl(ctrl), .coarse(coarse), .dbg_sel(dbg_sel), .cnt_ctrl(cnt_ctrl), .cnt_start(cnt_start_spi),
        .lock(1'b0), .lock_lost_evt(1'b0), .cal_busy(1'b0), .cal_done(1'b0), .n_range_evt(1'b0),
        .cnt_busy(cnt_busy), .cnt_done(cnt_done), .cnt(cnt_result), .cal_code(6'd0), .n_min(7'd0), .n_max(7'd0));

    wire        sd_clk;
    sd_clkgen u_clkgen (.mod6(mod6), .sd_clk(sd_clk));

    wire [15:0] frac_m;
    wire [6:0]  nint_m;
    wire        sd_rst_n;
    sd_xfer u_xfer (
        .clk(clk), .rst_n(rst_n), .frac(frac), .nint(nint), .go(go), .pending(pending), .div_rst(ctrl[3]),
        .sd_clk(sd_clk), .frac_m(frac_m), .nint_m(nint_m), .sd_rst_n(sd_rst_n));

    // Frequency counter. The calibration (still to write) will drive it through cal_cnt_start / cal_cnt_gate /
    // cal_cnt_src and read cnt_busy, cnt_done, cnt_result; until then they are tied to the SPI settings.
    wire        cal_cnt_start = 1'b0;
    wire        cnt_src_q, cnt_clk;
    freq_cnt u_cnt (
        .clk(clk), .rst_n(rst_n), .start(cnt_start_spi | cal_cnt_start), .gate_sel(cnt_ctrl[2:0]),
        .src_sel(cnt_ctrl[4]), .src_q(cnt_src_q), .busy(cnt_busy), .done(cnt_done), .result(cnt_result),
        .cnt_clk(cnt_clk));
    cnt_clkmux u_cntmux (.a0(mod1), .a1(cnt_in_b), .s(cnt_src_q), .x(cnt_clk));

    // CTRL[0] sd_o2 (second order, Matt 2026-12-30): a static setting, brought into the sigma-delta's clock domain by
    // two flip-flops; any change mid-run keeps the average exact (sd_mash111.v), it takes effect two divisions later.
    reg [1:0] o2_s;
    always @(posedge sd_clk) o2_s <= {o2_s[0], ctrl[0]};

    sd_mash111 #(.W(16)) u_sd (.clk(sd_clk), .rst_n(sd_rst_n), .nint(nint_m), .frac(frac_m), .o2(o2_s[1]), .p(p));
endmodule
`default_nettype wire
