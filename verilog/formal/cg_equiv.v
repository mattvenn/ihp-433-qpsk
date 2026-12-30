// Equivalence miter for the clock gating (Claude, 2026-12-30): the gated pll_digital (CG = 1) and the ungated
// reference (CG = 0) on the same free inputs, with four free-running clocks of any phase and ratio (sby multiclock).
// Chip reset in the first step, then rst_n is free (asynchronous resets at any time). Asserted at every step: every
// output and the internal buses of f_obs (SPI address, data, write strobe, register read mux, frequency word, go,
// pending, counter start / busy / done / result / source, the sigma-delta's word and reset) are equal.
`default_nettype none
module cg_equiv (
    input wire clk, rst_n, spi_cs_n, spi_sck, spi_mosi, mod6, mod1, cnt_in_b
);
    wire        miso_g, miso_u;
    wire [5:0]  p_g, p_u;
    wire [7:0]  ctrl_g, ctrl_u, coarse_g, coarse_u, dbg_g, dbg_u, cntc_g, cntc_u;
    wire [89:0] obs_g, obs_u;
    pll_digital #(.CG(1)) g (.clk(clk), .rst_n(rst_n), .spi_cs_n(spi_cs_n), .spi_sck(spi_sck), .spi_mosi(spi_mosi),
        .spi_miso(miso_g), .mod6(mod6), .mod1(mod1), .cnt_in_b(cnt_in_b), .p(p_g), .ctrl(ctrl_g), .coarse(coarse_g),
        .dbg_sel(dbg_g), .cnt_ctrl(cntc_g), .f_obs(obs_g));
    pll_digital #(.CG(0)) u (.clk(clk), .rst_n(rst_n), .spi_cs_n(spi_cs_n), .spi_sck(spi_sck), .spi_mosi(spi_mosi),
        .spi_miso(miso_u), .mod6(mod6), .mod1(mod1), .cnt_in_b(cnt_in_b), .p(p_u), .ctrl(ctrl_u), .coarse(coarse_u),
        .dbg_sel(dbg_u), .cnt_ctrl(cntc_u), .f_obs(obs_u));

    reg init = 1'b1;
    always @($global_clock) init <= 1'b0;
    always @(*) if (init) assume (!rst_n);
    always @($global_clock) if (!init) begin
        a_out: assert ({miso_g, p_g, ctrl_g, coarse_g, dbg_g, cntc_g} == {miso_u, p_u, ctrl_u, coarse_u, dbg_u, cntc_u});
        a_obs: assert (obs_g == obs_u);
    end
endmodule
`default_nettype wire
