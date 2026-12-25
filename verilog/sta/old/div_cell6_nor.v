// Structural copy of divider cell 6 for STA only: the standard-cell /2/3 cell, subckt std23 in sim/div/div_chain6.py
// (written by Claude, 2026-12-25). Pins as the subckt: XQ main flop, XN nor2, XA and3, XH hold flop, XM and2, XL latch.
`default_nettype none
module div_cell6 (
    input  wire ck,       // q5
    input  wire p,        // p[5] from the sigma-delta
    input  wire modin,    // tied high for cell 6
    output wire q,        // q6
    output wire modout    // mo6, to cell 5 (not in this netlist)
);
    wire qn, d, hold, holdn, hd, moa, vdd;
    sg13g2_tiehi    u_hi (.L_HI(vdd));
    sg13g2_dfrbp_1  XQ (.Q(q), .Q_N(qn), .CLK(ck), .D(d), .RESET_B(vdd));
    sg13g2_nor2_1   XN (.Y(d), .A(q), .B(hold));
    sg13g2_and3_1   XA (.X(hd), .A(q), .B(p), .C(modin));
    sg13g2_dfrbp_1  XH (.Q(hold), .Q_N(holdn), .CLK(ck), .D(hd), .RESET_B(vdd));
    sg13g2_and2_1   XM (.X(moa), .A(d), .B(modin));
    sg13g2_dllrq_1  XL (.Q(modout), .D(moa), .GATE_N(ck), .RESET_B(vdd));
endmodule

// STA top: the synthesised sd_top plus cell 6, so q6 (the gating signal) and p[5] -> cell 6 are real paths.
module sta_top (
    input  wire        q5,
    input  wire        rst_n,
    input  wire [6:0]  nint,
    input  wire [15:0] frac,
    output wire [4:0]  p_lo,    // p[4:0], to cells 1-5 (not in this netlist)
    output wire        mo6
);
    wire q6, one;
    wire [5:0] p;
    sg13g2_tiehi u_one (.L_HI(one));
    sd_top u_sdtop (.q5(q5), .q6(q6), .rst_n(rst_n), .nint(nint), .frac(frac), .p(p));
    div_cell6 u_c6 (.ck(q5), .p(p[5]), .modin(one), .q(q6), .modout(mo6));
    assign p_lo = p[4:0];
endmodule
`default_nettype wire
