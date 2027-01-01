// Digital part of Matt's PLL: SPI (Caio Alonso's spi_reg, unchanged), register bank, the crossing into the mod6
// domain and the sigma-delta. Written by Claude (2026-12-26). Map: docs/spi_registers.md.
//
// SPI: mode 0 fixed (CPOL 0, CPHA 0), Tiny Tapeout standard pins uio[0..3] = CS_n, MOSI, MISO, SCK (wired in the
// tile top, still to write). CS_n, SCK and MOSI pass through 2 flip-flops on the project clock, as in Caio's design;
// SCK must be at most about the project clock / 20, the rate the peripheral was tested at.
// Frequency counter (freq_cnt.v, added 2026-12-26 by Claude): counts mod1 or cnt_in_b over a gate of the project clock.
// Not yet here: calibration, lock detector, N min / max (their status inputs are tied off).
//
// Clock gating (2026-12-30, Claude, at Matt's request, as on his FSK radio; verilog/harden/results.md): each
// project-clock edge's supply current shows up as an FM spur on the ring (shared 1.2 V rail), and in lock almost all
// of it clocked registers that do not change. Four integrated clock gates (pll_cg.v, sg13g2_lgcp_1), each open only
// while its registers can change, and the counter's clock switched off while idle:
//   g_spi  (here)        Caio's spi_reg: while CS_n is low (synchronised), the cycle after it rises, while SCK
//                        (synchronised) has just changed, while spi_reg's frame state machine is not idle (shadow
//                        below), and while its write strobe is 1;
//   g_reg  (pll_regs.v)  the register bank: on a write, the cycle after a strobe, a status event;
//   g_xfer (sd_xfer.v)   the crossing's project side: while go or a deferred copy is waiting;
//   g_cnt  (freq_cnt.v)  the counter's project side: on start, while busy, and the cycle after;
//   cnt_off (freq_cnt.v, cnt_clkmux.v): the counted clock is tied off while no measurement runs;
//   g_sd   (sd_xfer.v)   on sd_clk: the sigma-delta's word registers nint_m / frac_m, only on the edge that loads
//                        a new word (added 2026-12-30, Matt's decision).
// Stay on clk: the input synchronisers (CS_n, SCK, MOSI), the two copies cs_q / sck_q below, and the two ack
// synchronisers. The outputs are cycle-for-cycle the same as with CG = 0 (no gates), for any input sequence:
// verilog/test_cg/ (cocotb, both instantiated) and verilog/formal/cg_equiv.sby (bounded formal).
// The rest of the sigma-delta domain (mod6) runs in lock and is not gated; its synchronisers (req / ack, the reset
// synchroniser, o2_s) stay on sd_clk.
`default_nettype none

module pll_digital #(
    parameter CG = 1                   // 1: clock-gated (the design), 0: no gates (the reference)
) (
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
`ifdef FORMAL
    // formal only (verilog/formal/cg_equiv.sby): internal buses, so the equivalence check sees a difference when it
    // happens rather than frames later on MISO
    , output wire [89:0] f_obs
`endif
);
    wire cs_s, sck_s, mosi_s;
    synchronizer #(.STAGES(2), .WIDTH(1)) u_sync_cs   (.rstb(rst_n), .clk(clk), .ena(1'b1), .data_in(spi_cs_n), .data_out(cs_s));
    synchronizer #(.STAGES(2), .WIDTH(1)) u_sync_sck  (.rstb(rst_n), .clk(clk), .ena(1'b1), .data_in(spi_sck),  .data_out(sck_s));
    synchronizer #(.STAGES(2), .WIDTH(1)) u_sync_mosi (.rstb(rst_n), .clk(clk), .ena(1'b1), .data_in(spi_mosi), .data_out(mosi_s));

    wire [3:0] addr;
    wire [7:0] wdata, rdata;
    wire       wr;

    // ---- the SPI clock gate. spi_reg's flip-flops change only: on a frame's edges (sof / eof: cs_s differs from its
    // copy cs_q, which equals spi_reg's own CS_n edge-detector flop), when SCK changes (sck_s differs from sck_q, the
    // copy of its SCK edge-detector flop), while CS_n is low (sampling, shifting), while its frame state machine is not
    // idle, and to clear its write strobe (wr). The state machine can be out of idle with CS_n high: a read frame cut
    // after its address byte leaves it in its transmit state, reloading the transmit buffer (MISO) from the register
    // mux every cycle until a later frame (Caio's design, kept as it is), and a frame cut right after the address
    // steps from the command state one cycle after eof. sh_* is an exact shadow of its state, bit counter, receive
    // shift register and read / write bit (the same logic, on the same gated clock), so sh_st is idle exactly when
    // spi_reg's state is. Cost: 16 gated flip-flops (clocked only in frames) and 2 on clk.
    reg cs_q, sck_q;                    // on clk, like the synchronisers
    always @(posedge clk or negedge rst_n)
        if (!rst_n) begin cs_q <= 1'b0; sck_q <= 1'b0; end
        else        begin cs_q <= cs_s; sck_q <= sck_s; end
    wire sof = ~cs_s & cs_q;
    wire eof = cs_s & ~cs_q;
    wire smp = sck_s & ~sck_q & ~cs_s;  // spi_reg's spi_data_sample (mode 0)
    localparam [2:0] SH_IDLE = 3'd0, SH_ADDR = 3'd1, SH_CMD = 3'd2, SH_RX = 3'd3, SH_TX = 3'd4;
    reg [2:0] sh_st;
    reg [3:0] sh_n;
    reg [7:0] sh_rx;
    reg       sh_rw;
    wire      clk_spi;
`ifdef MUTANT_CG_EOF
    wire      en_spi = ~cs_s | (sck_s ^ sck_q) | (sh_st != SH_IDLE) | wr;   // deliberate bug: shuts as CS_n rises
`elsif MUTANT_CG_SHADOW
    wire      en_spi = ~cs_s | ~cs_q | (sck_s ^ sck_q) | wr;                // deliberate bug: ignores spi_reg's state
`else
    wire      en_spi = ~cs_s | ~cs_q | (sck_s ^ sck_q) | (sh_st != SH_IDLE) | wr;
`endif
    pll_cg #(.ON(CG)) g_spi (.clk(clk), .en(en_spi), .gclk(clk_spi));
    always @(posedge clk_spi or negedge rst_n)
        if (!rst_n) begin
            sh_st <= SH_IDLE; sh_n <= 4'd0; sh_rx <= 8'd0; sh_rw <= 1'b0;
        end else begin
            if (sh_n == 4'd8) sh_n <= 4'd0;
            else if (smp)     sh_n <= sh_n + 4'd1;
            if (smp) sh_rx <= {sh_rx[6:0], mosi_s};
            if (sh_st == SH_ADDR && sh_n == 4'd8) sh_rw <= sh_rx[7];
            case (sh_st)
                SH_IDLE: if (sof) sh_st <= SH_ADDR;
                SH_ADDR: if (sh_n == 4'd8) sh_st <= SH_CMD; else if (eof) sh_st <= SH_IDLE;
                SH_CMD:  sh_st <= sh_rw ? SH_RX : SH_TX;
                SH_RX:   if (sh_n == 4'd8 || eof) sh_st <= SH_IDLE;
                SH_TX:   if (sh_n != 4'd0 && (sh_n == 4'd8 || eof)) sh_st <= SH_IDLE;   // stays while the count is 0
                default: sh_st <= SH_IDLE;
            endcase
        end

    spi_reg #(.ADDR_W(4), .REG_W(8)) u_spi (
        .clk(clk_spi), .rstb(rst_n), .ena(1'b1), .mode(2'b00),
        .spi_mosi(mosi_s), .spi_miso(spi_miso), .spi_clk(sck_s), .spi_cs_n(cs_s),
        .reg_addr(addr), .reg_data_i(rdata), .reg_data_o(wdata), .reg_data_o_dv(wr), .status(8'h00));

    wire [15:0] frac;
    wire [6:0]  nint;
    wire        go, pending;
    wire        cnt_start_spi, cnt_busy, cnt_done;
    wire [15:0] cnt_result;
    pll_regs #(.CG(CG)) u_regs (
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
    sd_xfer #(.CG(CG)) u_xfer (
        .clk(clk), .rst_n(rst_n), .frac(frac), .nint(nint), .go(go), .pending(pending), .div_rst(ctrl[3]),
        .sd_clk(sd_clk), .frac_m(frac_m), .nint_m(nint_m), .sd_rst_n(sd_rst_n));

    // Frequency counter. The calibration (still to write) will drive it through cal_cnt_start / cal_cnt_gate /
    // cal_cnt_src and read cnt_busy, cnt_done, cnt_result; until then they are tied to the SPI settings.
    wire        cal_cnt_start = 1'b0;
    wire        cnt_src_q, cnt_off, cnt_clk;
    freq_cnt #(.CG(CG)) u_cnt (
        .clk(clk), .rst_n(rst_n), .start(cnt_start_spi | cal_cnt_start), .gate_sel(cnt_ctrl[2:0]),
        .src_sel(cnt_ctrl[4]), .src_q(cnt_src_q), .cnt_off(cnt_off), .busy(cnt_busy), .done(cnt_done),
        .result(cnt_result), .cnt_clk(cnt_clk));
    cnt_clkmux u_cntmux (.a0(mod1), .a1(cnt_in_b), .s(cnt_src_q), .off(cnt_off), .x(cnt_clk));

    // CTRL[0] sd_o2 (second order, Matt 2026-12-30): a static setting, brought into the sigma-delta's clock domain by
    // two flip-flops; any change mid-run keeps the average exact (sd_mash111.v), it takes effect two divisions later.
    reg [1:0] o2_s;
    always @(posedge sd_clk) o2_s <= {o2_s[0], ctrl[0]};

`ifdef FORMAL
    assign f_obs = {addr, wdata, rdata, wr, frac, nint, go, pending, cnt_start_spi, cnt_busy, cnt_done, cnt_result,
                    cnt_src_q, frac_m, nint_m, sd_rst_n};
`endif

    sd_mash111 #(.W(16)) u_sd (.clk(sd_clk), .rst_n(sd_rst_n), .nint(nint_m), .frac(frac_m), .o2(o2_s[1]), .p(p));
endmodule
`default_nettype wire
