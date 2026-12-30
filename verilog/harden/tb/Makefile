# Gate-level cocotb run of a pll_digital netlist (the hardened macro's, or LibreLane's synthesis output) with the
# supply estimate's own stimulus (sim/supply/tb/test_power.py, imported unchanged), for the switching activity of
# verilog/harden/power.tcl. Written by Claude (2026-12-30). Run by verilog/harden/power.sh:
#   NETLIST=<file> PLUSARGS="+vcd=<file> +t0=2000" COCOTB_TEST_FILTER=locked make
SIM ?= icarus
TOPLEVEL_LANG = verilog
R = $(PWD)/../../..
VERILOG_SOURCES = $(R)/build/harden/sg13g2_cells_gl.v $(NETLIST) $(R)/sim/supply/tb/dumper.v
COCOTB_TOPLEVEL = pll_digital
COCOTB_TEST_MODULES = test_power
COMPILE_ARGS += -g2012 -s dumper
COCOTB_HDL_TIMEPRECISION = 1ps
TAG ?= gl
SIM_BUILD = $(R)/build/harden/sim_build_$(TAG)
export COCOTB_RESULTS_FILE = $(R)/build/harden/results_$(TAG).xml
export PYTHONPATH := $(R)/sim/supply/tb:$(R)/model:$(PYTHONPATH)
include $(shell cocotb-config --makefiles)/Makefile.sim
