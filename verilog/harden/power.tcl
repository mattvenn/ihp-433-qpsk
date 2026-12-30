# OpenSTA report_power of a pll_digital netlist at the typical corner (1.20 V, 25 C), split by group and by clock
# domain, with the charge per clock edge and a rough peak current per edge. Written by Claude (2026-12-30).
# Run by verilog/harden/power.sh. env: NETLIST, OUT (file prefix), VCD (optional; else the default activity),
#   SPEF (optional; else pin capacitance only, no wire).
# Clocks for power: all four at 40 ns. In lock the project clock (25 MHz, the RP2350 crystal), mod6 (once per
# division, N 66-73 around 69.43 of 1735.68 MHz: 40.0 ns on average) and mod1 (the PFD input) all run at 25 MHz;
# the timing SDC's 36.8 / 37 ns are worst cases for timing, not the operating point.
# LIB=pdk: the PDK's typical liberty as it is; LIB=nodef (default): build/harden/sg13g2_typ_nodef.lib
# (verilog/harden/lib_nodefault.py: without each pin's unconditional internal_power group where "when" groups exist,
# which OpenSTA 3.1.0 adds on top of the matching state's: found by the supply-estimate agent, sim/supply/)
set lib build/harden/sg13g2_typ_nodef.lib
if {[info exists ::env(LIB)] && $::env(LIB) eq "pdk"} {
    set lib $::env(PDK_ROOT)/ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib
}
set out $::env(OUT)
read_liberty $lib
read_verilog $::env(NETLIST)
link_design pll_digital
create_clock -name clk  -period 40.0 [get_ports clk]
create_clock -name mod6 -period 40.0 [get_ports mod6]
create_clock -name cnta -period 40.0 [get_ports mod1]
set_clock_groups -asynchronous -group {clk} -group {mod6} -group {cnta}
set_input_transition 0.15 [all_inputs]
set_load 0.010 [all_outputs]
set_false_path -from [get_ports {rst_n spi_cs_n spi_sck spi_mosi}]
if {[info exists ::env(SPEF)]} { read_spef $::env(SPEF) }
set_propagated_clock [all_clocks]   ;# the clock through the netlist's own buffers (none but the kept two before CTS)
if {[info exists ::env(VCD)]} {
    read_vcd -scope pll_digital $::env(VCD)
    report_activity_annotation > $out.annot.txt
}
report_wns > /dev/null
report_power > $out.power.txt

# ---- per instance, by clock domain
# registers by their clock; the clock network (buffers, CTS dummies and the two kept cells) by the net it drives;
# combinational cells by the registers whose outputs reach them (a cell reached from several domains is "mixed")
array set dom {}
array set isreg {}
foreach c {clk mod6 cnta} { foreach r [all_registers -clock $c -cells] { set dom([get_full_name $r]) $c; set isreg([get_full_name $r]) 1 } }
foreach c {clk mod6 cnta} {
    set q [get_pins -of_objects [all_registers -clock $c -cells] -filter "direction == output"]
    foreach i [get_fanout -from $q -flat -only_cells] {
        set n [get_full_name $i]
        if {[info exists isreg($n)]} { continue }
        if {![info exists dom($n)]} { set dom($n) $c } elseif {$dom($n) ne $c} { set dom($n) mixed }
    }
}
set fh [open $out.inst.txt w]
puts $fh "# instance cell domain kind internal_W switching_W leakage_W window_ns: lo hi, then lo hi of the falling clock edge (clock network only) (after the clock edge at the port)"
foreach i [get_cells -hierarchical *] {
    set n [get_full_name $i]
    set ref [get_property $i ref_name]
    if {![string match "sg13g2_*" $ref]} { continue }   ;# hierarchical instance (the two kept cells' modules)
    set pw [sta::instance_power $i [sta::cmd_scene]]
    set opins [get_pins -of_objects $i -filter "direction == output"]
    set onet ""
    if {[llength $opins]} { catch { set onet [get_full_name [get_nets -of_objects [lindex $opins 0]]] } }
    # kind
    # integrated clock gates (sg13g2_lgcp_1, 2026-12-30) are part of the clock network, whatever all_registers says
    if {[string match "sg13g2_lgcp*" $ref]} { set kind clock } \
    elseif {[info exists isreg($n)]} { set kind seq } \
    elseif {[regexp {^(clkbuf|clkload|delaybuf)} $n] || [string match "*u_clkgen*" $n] || [string match "*u_cntmux*" $n]} { set kind clock } \
    elseif {[llength $opins] == 0} { set kind phys } \
    else { set kind comb }
    # domain of a clock-network cell from the net it sits on
    if {$kind eq "clock"} {
        set key "$n $onet"
        if {[string match "*sd_clk*" $key] || [string match "*u_clkgen*" $n]} { set d mod6 } \
        elseif {[string match "*cnt_clk*" $key] || [string match "*u_cntmux*" $n]} { set d cnta } \
        else { set d clk }
    } elseif {[info exists dom($n)]} { set d $dom($n) } else { set d none }
    # current window after the clock edge at the port (typ): from the earliest input arrival (the CLK pin for a
    # flip-flop) to the latest output arrival plus the output slew; a clock-network cell has one window per edge
    set ipins [get_pins -of_objects $i -filter "direction == input"]
    if {$kind eq "seq"} { set ipins [get_pins -of_objects $i -filter "name == CLK"] }
    set slew 0
    if {[llength $opins]} { catch { set slew [get_property [lindex $opins 0] slew_max] } }
    if {$kind eq "clock"} { set edges {rise fall} } else { set edges {any} }
    set arr {}
    foreach e $edges {
        set ein [expr {$e eq "any" ? {rise fall} : $e}]
        if {$kind eq "seq"} { set ein rise }
        set lo 1e9; set hi -1e9
        foreach p $ipins { foreach x $ein {
            set v ""; catch { set v [get_property $p arrival_min_$x] }
            if {$v ne "" && [string is double $v] && abs($v) < 1e6 && $v < $lo} { set lo $v } } }
        foreach p $opins { foreach x [expr {$e eq "any" ? {rise fall} : $e}] {
            set v ""; catch { set v [get_property $p arrival_max_$x] }
            if {$v ne "" && [string is double $v] && abs($v) < 1e6 && $v > $hi} { set hi $v } } }
        if {$hi < -1e8} { set lo nan; set hi nan } else { if {$lo > $hi} { set lo $hi }; set hi [expr {$hi + $slew}] }
        lappend arr $lo $hi
    }
    if {[llength $arr] == 2} { lappend arr nan nan }
    puts $fh [format "%s %s %s %s %.6e %.6e %.6e %s" $n $ref $d $kind [lindex $pw 0] [lindex $pw 1] [lindex $pw 2] $arr]
}
close $fh
puts "done: $out"
