// Test bench top for verilog/test_tx: tx_mod feeding sd_mash111, as they would sit in pll_digital.v. Claude, 2027-01-01.
`default_nettype none
module tx_tb (
    input  wire        clk, rst_n, en, din,
    input  wire [1:0]  rsh,
    input  wire [11:0] half,
    input  wire [6:0]  nint,
    input  wire [15:0] frac,
    output wire [6:0]  nint_tx,
    output wire [15:0] frac_tx,
    output wire        bclk,
    output wire [5:0]  p
);
    tx_mod u_tx (.clk(clk), .rst_n(rst_n), .en(en), .din(din), .rsh(rsh), .half(half), .nint(nint), .frac(frac),
                 .nint_tx(nint_tx), .frac_tx(frac_tx), .bclk(bclk));
    sd_mash111 #(.W(16)) u_sd (.clk(clk), .rst_n(rst_n), .nint(nint_tx), .frac(frac_tx), .o2(1'b0), .p(p));
endmodule
`default_nettype wire
