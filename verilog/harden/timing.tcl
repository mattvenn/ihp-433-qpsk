# Worst setup and hold slack of the hardened pll_digital per path group (clock) at the three PDK corners, with the
# extracted SPEF, against verilog/sta/results.txt. Written by Claude (2026-12-30).
#   tools/osic-mac bash -c 'for c in slow typ fast; do CORNER=$c sta -no_init -exit verilog/harden/timing.tcl; done' > verilog/harden/timing.txt
#   (RUN=build/harden/runs/<tag> for another run: timing_cg.txt, timing_cg_leancts.txt)
array set libname {slow sg13g2_stdcell_slow_1p08V_125C typ sg13g2_stdcell_typ_1p20V_25C fast sg13g2_stdcell_fast_1p32V_m40C}
set corner $::env(CORNER)
set run [expr {[info exists ::env(RUN)] ? $::env(RUN) : "build/harden/runs/main"}]
read_liberty $::env(PDK_ROOT)/ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/$libname($corner).lib
read_verilog $run/final/nl/pll_digital.nl.v
link_design pll_digital
read_sdc verilog/harden/pll_digital.sdc
read_spef $run/final/spef/nom/pll_digital.nom.spef
set_propagated_clock [all_clocks]
proc worst {args} {
    set pe [find_timing_paths {*}$args -group_path_count 1]
    if {[llength $pe] == 0} { return "  none" }
    return [format %7.3f [get_property [lindex $pe 0] slack]]
}
set sdD [get_pins -of_objects [all_registers -clock mod6 -cells] -filter "name == D"]
set ckD [get_pins -of_objects [all_registers -clock clk -cells] -filter "name == D"]
set cnD [get_pins -of_objects [all_registers -clock cnta -cells] -filter "name == D"]
# the integrated clock gates' enables (clock-gating setup / hold on GATE, 2026-12-30): none before the gating
set cgG [get_pins -of_objects [get_cells -hierarchical -filter "ref_name == sg13g2_lgcp_1"] -filter "name == GATE"]
set clkpin [get_pins -of_objects [lindex [all_registers -clock mod6 -cells] 0] -filter "name == CLK"]
foreach {name a} [list \
    "sd flop->flop setup"   [list -from [all_registers -clock mod6 -clock_pins] -to $sdD -path_delay max] \
    "sd flop->flop hold"    [list -from [all_registers -clock mod6 -clock_pins] -to $sdD -path_delay min] \
    "p\[5:0\] max delay 7.0" [list -to [get_ports p*] -path_delay max] \
    "p\[5:0\] min delay 0"   [list -to [get_ports p*] -path_delay min] \
    "clk flop->flop setup"  [list -to $ckD -path_delay max] \
    "clk flop->flop hold"   [list -to $ckD -path_delay min] \
    "cnt flop->flop setup"  [list -to $cnD -path_delay max] \
    "cnt flop->flop hold"   [list -to $cnD -path_delay min] \
    "clock-gate enable setup" [list -to $cgG -path_delay max] \
    "clock-gate enable hold"  [list -to $cgG -path_delay min] ] {
    if {[llength [lindex $a 1]] == 0} { puts [format "SLACK %-5s %-24s %s" $corner $name "  none"]; continue }
    puts [format "SLACK %-5s %-24s %s" $corner $name [worst {*}$a]]
}
puts [format "SLACK %-5s %-24s %7.3f (ns, not a slack)" $corner "sd_clk slew at a flop" [get_property $clkpin slew_max]]
