"""Gate-level cocotb runs of pll_digital (synthesised netlist) in the operating modes, for the switching activity of
the supply-current estimate (sim/supply/). Written by Claude (2026-12-30).

Clocks, as in the lock: project clock 25 MHz (40 ns; assumed to come from the same RP2350 crystal as the reference, so
frequency-locked to it); mod6 rises once per division with the period set by the sigma-delta's own output,
(64 + p) ring cycles of 1/1735.68 MHz (N 66-73 around 69.43), so the sigma-delta runs as it would in lock. mod1 (the
divider output, the PFD's input, the counter's source 0) is a short pulse once per division at a fixed delay from
mod6 (MOD1_FRAC, unknown until the layout; 0.45 of a period). In lock mod1 rises with the reference, and the project
clock's phase to the reference is unknown: CLK_PHASE puts it at 0.

Tests (one per run, COCOTB_TEST_FILTER):
  locked     THE OPERATING MODE (TX or RX, locked): frac 27997, nint 69, third order; SPI idle (CS_n high, SCK low);
             counter idle (its counted clock, mod1, still runs into the counter side's flip-flops)
  spi_write  side case: back-to-back FRAC_L_GO writes (a channel change), SCK = project clock / 20
  counting   side case (calibration, not during TX / RX): the counter measures mod1 over gate 7 (1.31 ms)
"""
import os

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, ClockCycles

T_CLK = 40.0
T_RING = 1e3 / 1735.68          # ns
T_SCK = 20 * T_CLK
MOD1_FRAC = 0.45                # mod1 rises this fraction of a division after mod6 (unknown until the layout)
RUN_NS = float(os.environ.get("RUN_NS", 40000))
T0 = 2000                       # ns: the dump starts here (dumper.v +t0), after reset and settling


def T(ns):
    return Timer(round(ns, 3), unit="ns", round_mode="round")


async def divider(dut):
    """mod6 and mod1 from the sigma-delta's p: each division lasts (64 + p) ring cycles, p read 2 ns after mod6 rises;
    mod1 rises MOD1_FRAC of a period after mod6 and lasts 2 ring cycles; mod6 falls at half the period."""
    p = 5
    while True:
        per = (64 + p) * T_RING
        d1 = MOD1_FRAC * per
        dut.mod6.value = 1
        await T(2.0)
        try:
            p = int(dut.p.value)
        except ValueError:
            p = 5
        await T(d1 - 2.0)
        dut.mod1.value = 1
        await T(2 * T_RING)
        dut.mod1.value = 0
        await T(per / 2 - d1 - 2 * T_RING)
        dut.mod6.value = 0
        await T(per / 2)


async def setup(dut):
    cocotb.start_soon(Clock(dut.clk, T_CLK, unit="ns").start())
    dut.rst_n.value = 0
    dut.spi_cs_n.value, dut.spi_sck.value, dut.spi_mosi.value = 1, 0, 0
    dut.mod6.value, dut.mod1.value, dut.cnt_in_b.value = 0, 0, 0
    await Timer(300, unit="ns")
    cocotb.start_soon(divider(dut))
    await Timer(200, unit="ns")
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 5)


async def frame(dut, write, addr, data=0):
    word = (write << 15) | (addr << 8) | data
    dut.spi_cs_n.value = 0
    await Timer(T_SCK, unit="ns")
    for i in range(15, -1, -1):
        dut.spi_mosi.value = (word >> i) & 1
        await Timer(T_SCK / 2, unit="ns")
        dut.spi_sck.value = 1
        await Timer(T_SCK / 2, unit="ns")
        dut.spi_sck.value = 0
    await Timer(T_SCK, unit="ns")
    dut.spi_cs_n.value = 1
    await Timer(2 * T_SCK, unit="ns")


async def check_sd(dut, n=200):
    """The sigma-delta is running: p takes several values (N 66-73 in third order)."""
    seen = set()
    for _ in range(n):
        await T(39.7)
        seen.add(int(dut.p.value) + 64)
    assert len(seen) >= 4 and min(seen) >= 64 and max(seen) <= 75, f"N seen {sorted(seen)}"
    return seen


@cocotb.test()
async def locked(dut):
    await setup(dut)
    seen = await check_sd(dut)
    dut._log.info(f"locked: N seen {sorted(seen)}")
    await Timer(T0 + RUN_NS - 8500, unit="ns")


@cocotb.test()
async def spi_write(dut):
    await setup(dut)
    await check_sd(dut, 30)
    t = 0
    k = 0
    while t < T0 + RUN_NS:
        await frame(dut, 1, 0x3, (0x5D + 17 * k) & 0xFF)   # FRAC_L_GO: new frac[7:0] and a copy
        k += 1
        t = cocotb.utils.get_sim_time(unit="ns")
    dut._log.info(f"spi_write: {k} frames")


@cocotb.test()
async def counting(dut):
    await setup(dut)
    await frame(dut, 1, 0x7, 0x0F)    # CNT_CTRL: gate 7, start, source 0 (mod1)
    await Timer(500, unit="ns")
    assert int(dut.u_cnt.busy.value) == 1
    await Timer(T0 + RUN_NS, unit="ns")
