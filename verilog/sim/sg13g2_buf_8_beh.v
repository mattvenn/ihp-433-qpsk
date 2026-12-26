// Simulation-only behavioural model of the IHP sg13g2_buf_8 standard cell, for Verilator (ngspice d_cosim through
// vlnggen, sim/div/div_chain6_cosim.py). Not for synthesis: the synthesis view instantiates the real cell
// (verilog/rtl/sd_clkgen.v). No delay here; the bench models the buffer + flop clock-to-p delay in its bridges.
`default_nettype none
module sg13g2_buf_8 (input wire A, output wire X);
    assign X = A;
endmodule
`default_nettype wire
