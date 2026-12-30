# cocotb tests of the PLL's digital part (SPI + register bank + crossing + sigma-delta), verilog/rtl/pll_digital.v.
#   tools/osic-mac bash verilog/test_spi/check.sh                 (Icarus)
#   tools/osic-mac bash verilog/test_spi/check.sh SIM=verilator
# Mutants that must FAIL: MUTANT=DIRECT (no handshake), NOWAIT (x overwritten while pending), ALIAS (spi_wrapper-style
# write aliasing), NTF (sigma-delta bug); frequency counter (test_cnt.py): CNT_NOWAIT, CNT_GATE, CNT_WRAP, CNT_SRCLIVE,
# CNT_NOTIMEOUT (CNT_NOSYNC passes here: a missing synchroniser needs the formal check, verilog/formal/freq_cnt.sby).
SIM ?= icarus
TOPLEVEL_LANG = verilog
R = $(PWD)/../rtl
VERILOG_SOURCES = $(R)/spi/reclocking.sv $(R)/spi/synchronizer.sv $(R)/spi/rising_edge_detector.sv \
  $(R)/spi/falling_edge_detector.sv $(R)/spi/spi_reg.sv $(R)/pll_regs.v $(R)/sd_xfer.v $(R)/sd_mash111.v \
  $(R)/sd_clkgen.v $(PWD)/../sim/sg13g2_buf_8_beh.v $(R)/freq_cnt.v $(R)/cnt_clkmux.v \
  $(PWD)/../sim/sg13g2_mux4_1_beh.v $(R)/pll_cg.v $(R)/pll_digital.v
COCOTB_TOPLEVEL = pll_digital
COCOTB_TEST_MODULES = test_spi,test_cnt
export PYTHONPATH := $(PWD)/../../model:$(PYTHONPATH)
ifeq ($(SIM),icarus)
COMPILE_ARGS += -g2012
ifdef MUTANT
COMPILE_ARGS += -DMUTANT_$(MUTANT)
endif
else
EXTRA_ARGS += --timing -Wno-fatal
ifdef MUTANT
EXTRA_ARGS += -DMUTANT_$(MUTANT)
endif
endif
include $(shell cocotb-config --makefiles)/Makefile.sim
