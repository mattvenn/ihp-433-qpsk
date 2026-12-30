# OpenSTA power of the synthesised pll_digital with the switching activity of a gate-level VCD. Written by Claude
# (2026-12-30). Run by sim/supply/run_power.sh:  MODE=<locked|spi_write|counting> WIRE=<0|1> sta -no_init -exit ...
# Typical library (1.20 V, 25 C). WIRE=1 adds WIRE_FF (default 5 fF) of wire to every net (no placement yet: an estimate).
# LIB=nodef (default): build/supply/sg13g2_typ_nodef.lib (lib_nodefault.py: OpenSTA 3.1.0 otherwise adds each pin's
# unconditional internal_power group to the matching state's, 2.5 x on an idle flip-flop's clock); LIB=pdk: the PDK file.
set mode $::env(MODE)
set wire $::env(WIRE)
set wff [expr {[info exists ::env(WIRE_FF)] ? $::env(WIRE_FF) : 5.0}]
set lib build/supply/sg13g2_typ_nodef.lib
if {[info exists ::env(LIB)] && $::env(LIB) eq "pdk"} {
    set lib $::env(PDK_ROOT)/ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib
}
read_liberty $lib
read_verilog build/supply/pll_digital_gl.v
link_design pll_digital
create_clock -name clk -period 40 [get_ports clk]
create_clock -name mod6 -period 40 [get_ports mod6]
create_clock -name mod1 -period 40 [get_ports mod1]
set_clock_groups -asynchronous -group clk -group mod6 -group mod1
set_input_transition 0.1 [all_inputs]
if {$wire} {
    foreach n [get_nets -hierarchical *] { set_load [expr {$wff * 1e-3}] $n }
}
read_vcd -scope pll_digital build/supply/$mode.vcd
puts "MODE $mode WIRE $wire WIRE_FF $wff LIB $lib"
report_power -digits 6
report_power -instances [get_cells *] -digits 6
# clock nets: load pins and capacitance (the project clock is an ideal port here: no clock tree in the netlist)
foreach n {clk u_clkgen/sd_clk u_cntmux/x} {
    report_net -digits 5 $n
}
# every leaf cell's power (for the clock-domain and edge split in dig_charge.py)
if {[info exists ::env(LEAF)]} {
    set f [open build/supply/leaf_${mode}_w${wire}.txt w]
    foreach c [get_cells -hierarchical *] {
        set r [get_property $c ref_name]
        if {![string match sg13g2_* $r]} continue
        set ck ""
        set p [get_pins -quiet [get_full_name $c]/CLK]
        if {$p eq ""} { set p [get_pins -quiet [get_full_name $c]/GATE_N] }
        if {$p ne ""} { set ck [get_full_name [get_nets -of_objects $p]] }
        puts $f "[get_full_name $c] $r $ck"
    }
    close $f
    report_power -instances [get_cells -hierarchical *] -digits 8 > build/supply/leafpow_${mode}_w${wire}.txt
}
