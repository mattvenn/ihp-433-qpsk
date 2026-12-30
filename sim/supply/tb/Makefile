# Gate-level cocotb runs of the synthesised pll_digital for the supply-current estimate (sim/supply/run_power.sh).
# Written by Claude (2026-12-30). Icarus on the gate netlist (Icarus can't elaborate spi_reg.sv as RTL; the netlist is
# plain Verilog). Pick the test with COCOTB_TEST_FILTER and the dump with PLUSARGS=+vcd=<file> +t0=<ns>.
SIM ?= icarus
TOPLEVEL_LANG = verilog
B = $(PWD)/../../../build/supply
VERILOG_SOURCES = $(B)/sg13g2_cells_gl.v $(B)/pll_digital_gl.v $(PWD)/dumper.v
COCOTB_TOPLEVEL = pll_digital
COCOTB_TEST_MODULES = test_power
COMPILE_ARGS += -g2012 -s dumper
COCOTB_HDL_TIMEPRECISION = 1ps
export PYTHONPATH := $(PWD)/../../../model:$(PYTHONPATH)
include $(shell cocotb-config --makefiles)/Makefile.sim
