# cocotb tests of the OQPSK modulator (verilog/rtl/tx_mod.v) feeding the sigma-delta, against model/tx_oqpsk.py and
# model/sd_model.py, sample for sample. Written by Claude (2027-01-01).
#   tools/osic-mac bash verilog/test_tx/check.sh                  (Icarus)
#   tools/osic-mac bash verilog/test_tx/check.sh SIM=verilator
# Mutants that must FAIL: MUTANT=TABLE, DIR, STOP, CLAMP, LIVE (as in verilog/formal/tx_mod.sby).
SIM ?= icarus
TOPLEVEL_LANG = verilog
R = $(PWD)/../rtl
VERILOG_SOURCES = $(R)/tx_mod.v $(R)/sd_mash111.v $(PWD)/tx_tb.v
COCOTB_TOPLEVEL = tx_tb
COCOTB_TEST_MODULES = test_tx
export PYTHONPATH := $(PWD)/../../model:$(PYTHONPATH)
ifdef MUTANT
ifeq ($(SIM),icarus)
COMPILE_ARGS += -DMUTANT_$(MUTANT)
else
EXTRA_ARGS += -DMUTANT_$(MUTANT)
endif
endif
include $(shell cocotb-config --makefiles)/Makefile.sim
