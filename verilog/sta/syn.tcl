# Synthesis of sd_top (sigma-delta + clock buffer) to IHP SG13G2 standard cells (typ lib). Written by Claude (2026-12-25).
#   tools/osic-mac bash verilog/sta/run_sta.sh      (runs this with yosys -c, then the STA)
# The clock buffer (sd_clkgen.v) is an instantiated cell (a liberty blackbox) in a keep_hierarchy module: not touched.
yosys -import
set lib $::env(PDK_ROOT)/ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib
read_liberty -lib $lib
read_verilog -sv verilog/rtl/sd_mash111.v verilog/rtl/sd_clkgen.v verilog/rtl/sd_top.v
hierarchy -check -top sd_top
synth -top sd_top -flatten
dfflibmap -liberty $lib
abc -liberty $lib
hilomap -singleton -hicell sg13g2_tiehi L_HI -locell sg13g2_tielo L_LO
opt_clean -purge
check -assert
tee -o build/sta/syn_stat.txt stat -liberty $lib
write_verilog -noattr build/sta/sd_top_syn.v
