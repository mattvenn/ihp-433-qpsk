// The clock-gated pll_digital (g, CG = 1) next to the ungated reference (u, CG = 0), on the same inputs, for the
// cycle-for-cycle comparison in test_cg.py. Written by Claude (2026-12-30).
`default_nettype none
module cg_compare (
    input  wire clk, rst_n, spi_cs_n, spi_sck, spi_mosi, mod6, mod1, cnt_in_b,
    output wire miso_g, miso_u,
    output wire [5:0] p_g, p_u,
    output wire [7:0] ctrl_g, ctrl_u, coarse_g, coarse_u, dbg_g, dbg_u, cntc_g, cntc_u
);
    pll_digital #(.CG(1)) g (.clk(clk), .rst_n(rst_n), .spi_cs_n(spi_cs_n), .spi_sck(spi_sck), .spi_mosi(spi_mosi),
        .spi_miso(miso_g), .mod6(mod6), .mod1(mod1), .cnt_in_b(cnt_in_b), .p(p_g), .ctrl(ctrl_g), .coarse(coarse_g),
        .dbg_sel(dbg_g), .cnt_ctrl(cntc_g));
    pll_digital #(.CG(0)) u (.clk(clk), .rst_n(rst_n), .spi_cs_n(spi_cs_n), .spi_sck(spi_sck), .spi_mosi(spi_mosi),
        .spi_miso(miso_u), .mod6(mod6), .mod1(mod1), .cnt_in_b(cnt_in_b), .p(p_u), .ctrl(ctrl_u), .coarse(coarse_u),
        .dbg_sel(dbg_u), .cnt_ctrl(cntc_u));
endmodule
`default_nettype wire
