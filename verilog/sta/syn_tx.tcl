# Quick synthesis of the OQPSK modulator (verilog/rtl/tx_mod.v) to IHP SG13G2 standard cells (typ lib), for its area.
# Written by Claude (2027-01-01; runtime rsh / half the same day). Not a harden: no placement, no clock tree, no hold buffers (the harden added about
# 40 % to pll_digital's synthesis area, verilog/harden/results.md). sd_mash111 for comparison.
#   tools/osic-mac yosys -c verilog/sta/syn_tx.tcl        -> build/sta/syn_tx_*.txt
yosys -import
set lib $::env(PDK_ROOT)/ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib
file mkdir build/sta
foreach top {tx_mod sd_mash111} {
    design -reset
    read_liberty -lib $lib
    read_verilog -sv verilog/rtl/tx_mod.v verilog/rtl/sd_mash111.v
    set tag $top
    hierarchy -check -top $top
    synth -top $top -flatten
    dfflibmap -liberty $lib
    abc -liberty $lib
    hilomap -singleton -hicell sg13g2_tiehi L_HI -locell sg13g2_tielo L_LO
    opt_clean -purge
    check -assert
    tee -o build/sta/syn_tx_$tag.txt stat -liberty $lib
}
