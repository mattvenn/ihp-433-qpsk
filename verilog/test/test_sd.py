"""cocotb tests of verilog/rtl/sd_mash111.v against the bit-exact model (model/sd_model.py). Written by Claude."""
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge

from sd_model import Mash111

W = 16


async def start(dut, nint, frac):
    cocotb.start_soon(Clock(dut.clk, 40, unit="ns").start())    # 25 MHz, as mod1
    dut.rst_n.value, dut.nint.value, dut.frac.value, dut.o2.value = 0, nint, frac, 0
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    m = Mash111(W)
    assert int(dut.p.value) == m.reset(nint), "p after reset"
    dut.rst_n.value = 1
    return m


async def compare(dut, m, n, inputs, o2=lambda k: 0):
    """n mod1 edges; inputs(k) gives (nint, frac) for edge k, o2(k) the order select (1 = second order). Inputs change
    on the falling edge, as the bench drives them."""
    ps = []
    for k in range(n):
        nint, frac = inputs(k)
        dut.nint.value, dut.frac.value, dut.o2.value = nint, frac, o2(k)
        await RisingEdge(dut.clk)
        want = m.step(nint, frac, o2(k))
        await FallingEdge(dut.clk)
        got = int(dut.p.value)
        assert got == want, f"edge {k}: p = {got}, model {want} (nint {nint}, frac {frac})"
        ps.append(got)
    return ps


@cocotb.test()
async def operating_point(dut):
    """N = 69.4272 (433.92 MHz carrier): bit-exact, N within 66-73, the average exact to the formal bound."""
    nint, frac, n = 69, 27997, 4000
    m = await start(dut, nint, frac)
    ps = await compare(dut, m, n, lambda k: (nint, frac))
    N = [p + 64 for p in ps]
    assert min(N) >= 66 and max(N) <= 73, f"N range {min(N)}-{max(N)}"
    err = sum(N) - n * (nint + frac / 2 ** W)
    assert abs(err) < 2, f"running error {err:.3f} cycles after {n} edges"
    dut._log.info(f"N {min(N)}-{max(N)}, mean {sum(N) / n:.5f}, running error {err:+.3f} cycles")


@cocotb.test()
async def integer_n(dut):
    """frac = 0: every output exactly nint."""
    m = await start(dut, 70, 0)
    ps = await compare(dut, m, 200, lambda k: (70, 0))
    assert set(ps) == {6}, f"p values {set(ps)}"


@cocotb.test()
async def random_inputs(dut):
    """nint and frac changed at random edges over the whole legal range (nint 67-123): bit-exact."""
    rng = random.Random(1)
    seq, cur = [], (69, 27997)
    for k in range(3000):
        if rng.random() < 0.02:
            cur = (rng.randint(67, 123), rng.choice([0, 1, 2 ** W - 1, rng.randrange(2 ** W)]))
        seq.append(cur)
    m = await start(dut, *seq[0])
    await compare(dut, m, len(seq), lambda k: seq[k])


@cocotb.test()
async def second_order(dut):
    """o2 = 1 (CTRL[0], second order): bit-exact, N within 68-71 (y in -1 .. +2), the average exact."""
    nint, frac, n = 69, 27997, 4000
    m = await start(dut, nint, frac)
    ps = await compare(dut, m, n, lambda k: (nint, frac), o2=lambda k: 1)
    N = [p + 64 for p in ps[2:]]
    assert min(N) >= 68 and max(N) <= 71, f"N range {min(N)}-{max(N)}"
    err = sum(p + 64 for p in ps) - n * (nint + frac / 2 ** W)
    assert abs(err) < 3, f"running error {err:.3f} cycles after {n} edges"
    dut._log.info(f"second order: N {min(N)}-{max(N)}, mean {sum(N) / len(N):.5f}, running error {err:+.3f} cycles")


@cocotb.test()
async def order_switching(dut):
    """o2 toggled at random edges while running: bit-exact, and the average still exact."""
    rng = random.Random(2)
    o2s, cur = [], 0
    for k in range(3000):
        if rng.random() < 0.01:
            cur ^= 1
        o2s.append(cur)
    nint, frac = 69, 27997
    m = await start(dut, nint, frac)
    ps = await compare(dut, m, len(o2s), lambda k: (nint, frac), o2=lambda k: o2s[k])
    err = sum(p + 64 for p in ps) - len(ps) * (nint + frac / 2 ** W)
    assert abs(err) < 3, f"running error {err:.3f} cycles"
