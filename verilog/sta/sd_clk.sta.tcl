# Static timing analysis (OpenSTA) of the sigma-delta clock: mod6 (divider cell 6's mod_out) rising, through a buffer.
# Written by Claude (2026-12-25).
#   tools/osic-mac bash verilog/sta/run_sta.sh                (synthesis, then this at slow / typ / fast)
#   env: CORNER slow|typ|fast, MAXD (p[4:0] max delay in ns, default 7.0), NETLIST, TOP, OUT (report directory),
#        MUT (rise_edge: mutation, for run_sta.sh only; the netlist mutants are made by run_sta.sh)
# Netlist: the synthesised sd_top (build/sta/sd_top_syn.v) plus a structural copy of divider cell 6 (div_cell6.v)
# with its mod_out path (and2 + dllrq_1 latch, GATE_N = q5), so mod6 is timed from q5.
#
# Assumptions:
# - q5 is a clock of period 18.4 ns, 50 % duty: the fastest q5 can be (32 ring cycles, every cell /2, at 1.74 GHz).
#   Each q5 phase is then 9.2 ns, the shortest it can be (16 ring cycles); a /3 makes a phase longer, not shorter.
# - OpenSTA does not propagate a clock through a latch (without the generated clock the 57 sigma-delta flops are
#   unclocked), so mod6 is a generated clock on the latch's Q: rising at a q5 fall, period 2 x q5 = 36.8 ns, the
#   shortest division (N = 64). Its source latency is traced from q5 through the latch's GATE_N -> Q arc, and the
#   buffer adds to it (propagated clocks). The generated clock is valid only if the latch's D is already high when
#   the latch opens (q5 falls), so that mod6's edge is set by GATE_N, not by D: the latch check below allows no
#   time borrowing (set_max_time_borrow 0), so D must arrive before the opening edge.
# - mod6's fall is modelled one q5 period after its rise; only its rising edge clocks the sigma-delta.
# - nint, frac and rst_n are quasi-static (written by the controller, not timed here): false paths.
# - p[4:0] go to cells 1-5 (not in this netlist): they must settle within MAXD of mod6 rising. The model's worst gap
#   from mod6 rising to the next read is 8.29 ns (model/div_reload_model.py, tt only); MAXD = 8.0 - 1.0 ns, the 1 ns
#   for wire and the tt-only read times. The arrival includes the latch's GATE_N -> Q delay again, a little pessimism.
#   Min delay > 0 (p must not change in zero time after mod6).
set corner [expr {[info exists ::env(CORNER)] ? $::env(CORNER) : "typ"}]
set maxd   [expr {[info exists ::env(MAXD)] ? $::env(MAXD) : 7.0}]
set top    [expr {[info exists ::env(TOP)] ? $::env(TOP) : "sta_top"}]
set out    [expr {[info exists ::env(OUT)] ? $::env(OUT) : "build/sta/$corner"}]
set nets   [expr {[info exists ::env(NETLIST)] ? $::env(NETLIST) : "build/sta/sd_top_syn.v verilog/sta/div_cell6.v"}]
set mut    [expr {[info exists ::env(MUT)] ? $::env(MUT) : ""}]
array set libname {slow sg13g2_stdcell_slow_1p08V_125C typ sg13g2_stdcell_typ_1p20V_25C fast sg13g2_stdcell_fast_1p32V_m40C}
file mkdir $out

read_liberty $::env(PDK_ROOT)/ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/$libname($corner).lib
foreach f $nets { read_verilog $f }
link_design $top

# ---- constraints
set T 18.4
set latch u_c6/XL
create_clock -name q5 -period $T -waveform [list 0 [expr {$T / 2}]] [get_ports q5]
if {$mut eq "rise_edge"} {
    # mutant: mod6 taken as rising at a q5 RISE (the edge cell 6 reads p[5] on)
    create_generated_clock -name mod6 -source [get_ports q5] -edges {1 3 5} [get_pins $latch/Q]
} else {
    create_generated_clock -name mod6 -source [get_ports q5] -edges {2 4 6} [get_pins $latch/Q]
}
set_propagated_clock [all_clocks]
set_max_time_borrow 0 [get_pins $latch/GATE_N]
set_input_transition 0.15 [get_ports q5]        ;# q5 comes from cell 5's dfrbp_1 output
set_load 0.010 [all_outputs]                     ;# about 10 fF of wire and cell 1-5 inputs (mo6: cell 5's modin)
set_load 0.100 [get_nets u_sdtop/sd_clk]         ;# estimated clock wire to the 57 flops (pins add 0.16 pF)
set_false_path -from [get_ports {rst_n nint* frac*}]
set_max_delay $maxd -from [get_clocks mod6] -to [get_ports p_lo*]
set_min_delay 0     -from [get_clocks mod6] -to [get_ports p_lo*]
set_false_path -to [get_ports mo6]               ;# mod6 -> cell 5 belongs to the divider, not timed here
# ---- checks
set sdregs {}
foreach c [all_registers -cells] { if {[string match u_sdtop/* [get_full_name $c]]} { lappend sdregs $c } }
set sdD    [get_pins -of_objects $sdregs -filter "direction == input && name == D"]
puts "sigma-delta flops: [llength $sdregs]"

check_setup -verbose > $out/check_setup.txt
report_clock_properties > $out/clocks.txt
report_checks -to $sdD -path_delay min_max -format full_clock_expanded -fields {slew cap} > $out/sd_internal.txt
report_checks -through [get_pins u_c6/XA/B] -to [get_pins u_c6/XH/D] -path_delay min_max -format full_clock_expanded -fields {slew cap} > $out/p5_cell6.txt
report_checks -to [get_ports p_lo*] -path_delay min_max -format full_clock_expanded -fields {slew cap} > $out/p_lo.txt
report_checks -to [get_pins $latch/D] -path_delay min_max -format full_clock_expanded > $out/latch_d.txt
report_checks -to [get_pins {u_c6/XQ/D u_c6/XH/D}] -path_delay min_max -format full_clock_expanded > $out/cell6_internal.txt
report_check_types -max_slew -max_capacitance -violators > $out/slew_cap.txt
report_tns > $out/tns.txt

proc worst {args} {
    set pe [find_timing_paths {*}$args -group_path_count 1]
    if {[llength $pe] == 0} { return "none" }
    return [format %.3f [get_property [lindex $pe 0] slack]]
}
set clkpin [get_pins -of_objects [lindex $sdregs 0] -filter "name == CLK"]
set rows [list \
    "sd_setup      [worst -to $sdD -path_delay max]" \
    "sd_hold       [worst -to $sdD -path_delay min]" \
    "p5_c6_setup   [worst -through [get_pins u_c6/XA/B] -to [get_pins u_c6/XH/D] -path_delay max]" \
    "p5_c6_hold    [worst -through [get_pins u_c6/XA/B] -to [get_pins u_c6/XH/D] -path_delay min]" \
    "plo_max       [worst -to [get_ports p_lo*] -path_delay max]" \
    "plo_min       [worst -to [get_ports p_lo*] -path_delay min]" \
    "latch_d       [worst -to [get_pins $latch/D] -path_delay max]" \
    "c6_setup      [worst -to [get_pins {u_c6/XQ/D u_c6/XH/D}] -path_delay max]" \
    "c6_hold       [worst -to [get_pins {u_c6/XQ/D u_c6/XH/D}] -path_delay min]" \
    "sdclk_slew    [format %.3f [get_property $clkpin slew_max]]" \
    "worst_setup   [format %.3f [worst_slack -max]]" \
    "worst_hold    [format %.3f [worst_slack -min]]" ]
set fh [open $out/slacks.txt w]
foreach r $rows { puts "SLACK $corner $r"; puts $fh $r }
close $fh
