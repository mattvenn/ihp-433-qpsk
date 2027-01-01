# Cycle-for-cycle comparison of the clock-gated pll_digital against the ungated one (CG = 0), both in one simulation
# (cg_compare.v), cocotb on Verilator (Icarus can't elaborate Caio's spi_reg.sv). Written by Claude (2026-12-30).
#   tools/osic-mac bash verilog/test_cg/check.sh            (SEED=<n> for another random sequence, default 1)
# Mutants that must FAIL: MUTANT=CG_GO (the register bank's gate shuts a cycle early, before go clears),
# CG_EOF (the SPI gate shuts as CS_n rises, a cycle early), CG_SHADOW (the SPI gate ignores spi_reg's state),
# CG_SD (the sigma-delta word registers' gate opens one mod6 edge early and is shut at the load).
SIM = verilator
TOPLEVEL_LANG = verilog
R = $(PWD)/../rtl
VERILOG_SOURCES = $(R)/spi/reclocking.sv $(R)/spi/synchronizer.sv $(R)/spi/rising_edge_detector.sv \
  $(R)/spi/falling_edge_detector.sv $(R)/spi/spi_reg.sv $(R)/pll_regs.v $(R)/sd_xfer.v $(R)/sd_mash111.v \
  $(R)/sd_clkgen.v $(PWD)/../sim/sg13g2_buf_8_beh.v $(R)/freq_cnt.v $(R)/cnt_clkmux.v \
  $(PWD)/../sim/sg13g2_mux4_1_beh.v $(R)/pll_cg.v $(R)/pll_digital.v $(PWD)/cg_compare.v
COCOTB_TOPLEVEL = cg_compare
COCOTB_TEST_MODULES = test_cg
EXTRA_ARGS += --timing -Wno-fatal
SEED ?= 1
export CG_SEED := $(SEED)
ifdef MUTANT
EXTRA_ARGS += -DMUTANT_$(MUTANT)
endif
include $(shell cocotb-config --makefiles)/Makefile.sim
