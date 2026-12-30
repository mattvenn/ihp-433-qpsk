// VCD of the gate-level pll_digital between +t0 and the end of the run (cocotb stops the simulation). Written by
// Claude (2026-12-30). Plusargs: +vcd=<file> +t0=<ns>.
`timescale 1ns/1ps
module dumper;
    reg [8*200-1:0] f;
    integer t0;
    initial begin
        if (!$value$plusargs("vcd=%s", f)) f = "dump.vcd";
        if (!$value$plusargs("t0=%d", t0)) t0 = 0;
        #(t0);
        $dumpfile(f);
        $dumpvars(0, pll_digital);
    end
endmodule
