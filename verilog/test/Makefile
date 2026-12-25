# cocotb functional tests of the MASH-1-1-1 against model/sd_model.py (bit-exact).
#   tools/osic-mac bash -c 'cd verilog/test && make'            (Icarus)
#   tools/osic-mac bash -c 'cd verilog/test && make SIM=verilator'
# make returns 0 even when a test fails: check that results.xml exists and has no '<failure'.
#   make MUTANT=NTF must FAIL (a deliberate bug in y).
SIM ?= icarus
TOPLEVEL_LANG = verilog
VERILOG_SOURCES = $(PWD)/../rtl/sd_mash111.v
COCOTB_TOPLEVEL = sd_mash111
COCOTB_TEST_MODULES = test_sd
export PYTHONPATH := $(PWD)/../../model:$(PYTHONPATH)
ifdef MUTANT
ifeq ($(SIM),icarus)
COMPILE_ARGS += -DMUTANT_$(MUTANT)
else
EXTRA_ARGS += -DMUTANT_$(MUTANT)
endif
endif
include $(shell cocotb-config --makefiles)/Makefile.sim
