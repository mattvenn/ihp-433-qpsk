"""cocotb tests of the frequency counter (verilog/rtl/freq_cnt.v, cnt_clkmux.v) through SPI, in pll_digital.
Written by Claude (2026-12-26).

Project clock 25 MHz (40 ns). Counted clocks, free-running and independent of it: mod1 (source 0) at 25.0 MHz with a
13 ns phase offset, cnt_in_b (source 1) at 27.19 MHz (36.78 ns). A gate of L project-clock cycles lasts L x 40 ns, so
the expected count is L x 40 / T_in; every check allows +-1.
CNT_CTRL (0x7): [2:0] gate (L = 2^(gate + 8)), [3] start, [4] source. STATUS (0x9): [6] busy, [7] done.
CNT_L / CNT_H (0xA / 0xB): the result.
"""
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

from test_spi import setup, wr, rd, T_CLK

T_MOD1 = 40.0       # ns, 25.0 MHz
T_B = 36.78         # ns, 27.19 MHz
START, SRC_B = 0x08, 0x10


async def clocks(dut, t_mod1=T_MOD1, t_b=T_B):
    """Start the two counted clocks (None leaves that input stopped at 0)."""
    dut.mod1.value, dut.cnt_in_b.value = 0, 0
    if t_b is not None:
        cocotb.start_soon(Clock(dut.cnt_in_b, t_b, unit="ns").start(start_high=False))
    if t_mod1 is not None:
        await Timer(13, unit="ns")
        cocotb.start_soon(Clock(dut.mod1, t_mod1, unit="ns").start(start_high=False))


async def status(dut):
    s = await rd(dut, 0x9)
    return bool(s & 0x40), bool(s & 0x80)          # busy, done


async def result(dut):
    lo = await rd(dut, 0xA)
    hi = await rd(dut, 0xB)
    return (hi << 8) | lo


async def wait_done(dut, gate):
    """Poll STATUS until done; fails if busy lasts much longer than the gate."""
    limit = (2 ** (gate + 8) * T_CLK + 20_000) / 15_000 + 3       # one status read takes about 15 us
    for _ in range(int(limit)):
        busy, done = await status(dut)
        if done:
            assert not busy, "done and busy together"
            return
    assert False, f"no done within {limit:.0f} status reads (gate {gate})"


async def measure(dut, gate, src):
    await wr(dut, 0x7, START | (SRC_B if src else 0) | gate)
    await wait_done(dut, gate)
    return await result(dut)


def expect(gate, t_in):
    return 2 ** (gate + 8) * T_CLK / t_in


def check(got, gate, t_in, what=""):
    want = expect(gate, t_in)
    assert abs(got - want) <= 1.0, f"{what} gate {gate}: count {got}, want {want:.2f} +-1"


@cocotb.test()
async def counts_two_sources_two_gates(dut):
    """25.0 MHz (mod1) and 27.19 MHz (cnt_in_b), gates 0 and 2 (256 and 1024 cycles): count within +-1."""
    mon = await setup(dut)
    await clocks(dut)
    busy, done = await status(dut)
    assert (busy, done) == (False, False), f"after reset busy {busy} done {done}"
    for gate in (0, 2):
        for src, t in ((0, T_MOD1), (1, T_B)):
            got = await measure(dut, gate, src)
            check(got, gate, t, f"src {src}")
            dut._log.info(f"gate {gate} src {src}: {got} (expected {expect(gate, t):.2f})")
    assert await rd(dut, 0x7) == SRC_B | 2, "CNT_CTRL reads back without the start bit"
    mon.run = False
    assert not mon.errors, mon.errors


@cocotb.test()
async def longest_gate(dut):
    """Gate 7 (32768 cycles, 1.31 ms) on 27.19 MHz: about 35,637, so CNT_H's high bits are used."""
    await setup(dut)
    await clocks(dut)
    got = await measure(dut, 7, 1)
    check(got, 7, T_B)
    dut._log.info(f"gate 7: {got} (expected {expect(7, T_B):.2f})")


@cocotb.test()
async def busy_done_and_read_while_counting(dut):
    """A first result stays readable (CNT_L, CNT_H unchanged) while a second measurement runs; STATUS shows busy, not
    done; a start written while busy restarts (Matt 2026-12-30): the gate-5 measurement on source 0 is abandoned and a
    gate-2 one on source 1 runs instead, finishing within the gate-2 time with source 1's count."""
    await setup(dut)
    await clocks(dut)
    r1 = await measure(dut, 0, 0)
    check(r1, 0, T_MOD1, "first")
    await wr(dut, 0x7, START | 5)                                 # gate 5 on source 0: 8192 cycles, 328 us
    assert await status(dut) == (True, False), "busy, not done, while counting"
    for _ in range(3):
        assert await result(dut) == r1, "result changed while counting"
    await wr(dut, 0x7, START | SRC_B | 2)                         # restart: gate 2 on source 1 (41 us)
    assert await status(dut) == (True, False), "busy, not done, after the restart"
    await wait_done(dut, 2)                                       # within the gate-2 time, not gate 5's
    r2 = await result(dut)
    check(r2, 2, T_B, "restarted")
    assert await result(dut) == r2, "result held after done"
    assert await status(dut) == (False, True)


@cocotb.test()
async def source_switching(dut):
    """Sources in turn (0, 1, 0) give their own counts; changing the source bit while busy (no start) does not move
    the running measurement to the other source."""
    await setup(dut)
    await clocks(dut, t_mod1=T_MOD1, t_b=T_B)
    for src, t in ((0, T_MOD1), (1, T_B), (0, T_MOD1)):
        check(await measure(dut, 1, src), 1, t, f"src {src}")
    await wr(dut, 0x7, START | SRC_B | 2)                         # start on source 1
    await wr(dut, 0x7, 2)                                         # source 0 while busy, no start
    await wait_done(dut, 2)
    check(await result(dut), 2, T_B, "switched while busy")
    check(await measure(dut, 2, 0), 2, T_MOD1, "next on source 0")


@cocotb.test()
async def no_clock_gives_zero(dut):
    """cnt_in_b stopped (ring not running): the measurement still ends (timeout) with count 0 and done set; the next
    one on a running source is correct."""
    await setup(dut)
    await clocks(dut, t_b=None)
    await wr(dut, 0x7, START | SRC_B | 0)
    await wait_done(dut, 0)
    assert await result(dut) == 0, "stopped source must read 0"
    check(await measure(dut, 0, 0), 0, T_MOD1, "after the timeout")
    await wr(dut, 0x7, START | SRC_B | 0)
    await wait_done(dut, 0)
    assert await result(dut) == 0, "stopped source must read 0, not the previous count"


@cocotb.test()
async def saturates(dut):
    """62.5 MHz on cnt_in_b over gate 7 would be 81,920 counts: the result saturates at 0xFFFF instead of wrapping."""
    await setup(dut)
    await clocks(dut, t_b=16.0)
    got = await measure(dut, 7, 1)
    assert got == 0xFFFF, f"count {got:#06x}, want 0xffff"
