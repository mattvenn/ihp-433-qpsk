# Static timing analysis (OpenSTA) of the sigma-delta gated clock sd_clk = NOR(q5, q6). Written by Claude (2026-12-25).
#   tools/osic-mac bash verilog/sta/run_sta.sh                (synthesis, then this at slow / typ / fast)
#   env: CORNER slow|typ|fast, MAXD (p[4:0] max delay in ns, default 8), NETLIST, TOP, OUT (report directory)
# Netlist: the synthesised sd_top (build/sta/sd_top_syn.v) plus a structural copy of divider cell 6 (div_cell6.v),
# so q6 (the gating signal) and p[5] -> cell 6 are real timed paths.
#
# Assumptions:
# - q5 is a clock of period 18.4 ns, 50 % duty: the fastest q5 can be (32 ring cycles, every cell /2, at 1.74 GHz).
#   Each q5 phase is then 9.2 ns, the shortest it can be (16 ring cycles); a /3 makes a phase longer, not shorter.
# - sd_clk is NOR(q5, .): STA propagates q5 through it as an inverted clock, so the sigma-delta flops are timed as if
#   they were clocked on EVERY q5 fall (period 18.4 ns). The real gated clock ticks once per division (>= 36.8 ns at
#   N = 64): conservative for setup, the same for hold.
# - nint, frac and rst_n are quasi-static (written by the controller, not timed here): false paths.
# - p[4:0] go to cells 1-5 (not in this netlist): they must settle within MAXD of the q5 fall that makes sd_clk rise
#   (the gap to cell 1's next read, 8 ns at N = 69) and must not change in zero time (min delay > 0).
set corner [expr {[info exists ::env(CORNER)] ? $::env(CORNER) : "typ"}]
set maxd   [expr {[info exists ::env(MAXD)] ? $::env(MAXD) : 8.0}]
set top    [expr {[info exists ::env(TOP)] ? $::env(TOP) : "sta_top"}]
set out    [expr {[info exists ::env(OUT)] ? $::env(OUT) : "build/sta/$corner"}]
set nets   [expr {[info exists ::env(NETLIST)] ? $::env(NETLIST) : "build/sta/sd_top_syn.v verilog/sta/div_cell6.v"}]
array set libname {slow sg13g2_stdcell_slow_1p08V_125C typ sg13g2_stdcell_typ_1p20V_25C fast sg13g2_stdcell_fast_1p32V_m40C}
file mkdir $out

sta::set_gated_clk_checks_enabled 1
read_liberty $::env(PDK_ROOT)/ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/$libname($corner).lib
foreach f $nets { read_verilog $f }
link_design $top

# ---- constraints
set T 18.4
create_clock -name q5 -period $T -waveform [list 0 [expr {$T / 2}]] [get_ports q5]
set_propagated_clock [all_clocks]
set_input_transition 0.15 [get_ports q5]        ;# q5 comes from cell 5's dfrbp_1 output
set_load 0.010 [all_outputs]                     ;# about 10 fF of wire and cell 1-5 inputs
set_clock_gating_check -setup 0 -hold 0          ;# the slack is the margin
set_false_path -from [get_ports {rst_n nint* frac*}]
set_max_delay $maxd -from [get_clocks q5] -to [get_ports p_lo*]
set_min_delay 0     -from [get_clocks q5] -to [get_ports p_lo*]
set_false_path -to [get_ports mo6]               ;# cell 6 -> cell 5 belongs to the divider, not timed here

# The NOR gate is an OR-type (active-low) clock gate: q6 must change only while q5 is high, so its setup is checked
# against q5 falling and its hold against the q5 rise that opens that high phase. OpenSTA 3.1.0 pairs the hold with the
# rise one period earlier (q6 launched at 18.4 ns checked against the rise at 0, slack = T + clk-to-q): optimistic by
# a whole period, and blind to a q6 launched by q5 falling. Moving the hold edge one period later puts it on the
# right rise (slack = clk-to-q of cell 6 minus the q5 skew to the NOR); the mutation tests in run_sta.sh show it
# then fails for a q6 launched by q5 falling (without it, it passes with 9.5 ns). OpenSTA warns "not a valid endpoint" here but applies it (the slack moves).
set nor u_sdtop/u_clkgen/u_nor
# Only for an OR-type gate: for an AND-type gate (the mutants) OpenSTA's default hold pairing is already right.
set gate [get_full_name [get_lib_cells -of_objects [get_cells $nor]]]
if {[regexp {_(nor|or)[0-9]} $gate]} { set_multicycle_path -hold -1 -to [get_pins $nor/B] }
puts "clock gate cell: $gate"

# ---- checks
set sdregs {}
foreach c [all_registers -cells] { if {[string match u_sdtop/* [get_full_name $c]]} { lappend sdregs $c } }
set sdD    [get_pins -of_objects $sdregs -filter "direction == input && name == D"]
puts "sigma-delta flops: [llength $sdregs]"

check_setup -verbose > $out/check_setup.txt
report_checks -to [get_pins $nor/B] -path_delay min_max -format full_clock_expanded > $out/gating.txt
report_checks -to $sdD -path_delay min_max -format full_clock_expanded -fields {slew cap} > $out/sd_internal.txt
report_checks -through [get_pins u_c6/XA/B] -to [get_pins u_c6/XH/D] -path_delay min_max -format full_clock_expanded > $out/p5_cell6.txt
report_checks -to [get_ports p_lo*] -path_delay min_max -format full_clock_expanded > $out/p_lo.txt
report_checks -to [get_pins {u_c6/XQ/D u_c6/XH/D u_c6/XL/D}] -path_delay min_max -format full_clock_expanded > $out/cell6_internal.txt
report_check_types -violators -verbose > $out/violators.txt
report_tns > $out/tns.txt

proc worst {args} {
    set pe [find_timing_paths {*}$args -group_path_count 1]
    if {[llength $pe] == 0} { return "none" }
    set pe [lindex $pe 0]
    set tag [expr {[$pe is_gated_clock] ? " (gating)" : ""}]
    return "[format %.3f [get_property $pe slack]]$tag"
}
set rows [list \
    "gating_setup  [worst -to [get_pins $nor/B] -path_delay max]" \
    "gating_hold   [worst -to [get_pins $nor/B] -path_delay min]" \
    "sd_setup      [worst -to $sdD -path_delay max]" \
    "sd_hold       [worst -to $sdD -path_delay min]" \
    "p5_c6_setup   [worst -through [get_pins u_c6/XA/B] -to [get_pins u_c6/XH/D] -path_delay max]" \
    "p5_c6_hold    [worst -through [get_pins u_c6/XA/B] -to [get_pins u_c6/XH/D] -path_delay min]" \
    "plo_max       [worst -to [get_ports p_lo*] -path_delay max]" \
    "plo_min       [worst -to [get_ports p_lo*] -path_delay min]" \
    "c6_setup      [worst -to [get_pins {u_c6/XQ/D u_c6/XH/D}] -path_delay max]" \
    "c6_hold       [worst -to [get_pins {u_c6/XQ/D u_c6/XH/D}] -path_delay min]" \
    "worst_setup   [format %.3f [worst_slack -max]]" \
    "worst_hold    [format %.3f [worst_slack -min]]" ]
set fh [open $out/slacks.txt w]
foreach r $rows { puts "SLACK $corner $r"; puts $fh $r }
close $fh
