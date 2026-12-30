"""cocotb tests of verilog/rtl/pll_digital.v: Caio Alonso's SPI, our register bank, the handshake into the mod6 domain
and the sigma-delta. Written by Claude (2026-12-26).

Clocks: project clock 25 MHz (40 ns); mod6 a separate free-running clock at 39.7 ns (N = 69 at 1.7357 GHz), so the two
domains drift through every phase. SCK = project clock / 20 (800 ns), mode 0.

A monitor checks, on every mod6 edge, that p equals the bit-exact model (model/sd_model.py) fed with the word the
sigma-delta sees, and records every word {nint_m, frac_m} it ever sees: a torn word shows up there.
"""
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, Timer, ClockCycles

from sd_model import Mash111

T_CLK = 40          # ns, project clock
T_MOD6 = 39.7       # ns, sigma-delta clock (mod6)
T_SCK = 20 * T_CLK  # ns
WORD0 = (69, 27997)


class Mon:
    """Watches the sigma-delta side on every mod6 edge."""

    def __init__(self, dut):
        self.dut, self.m, self.words, self.edges, self.errors = dut, Mash111(16), set(), 0, []
        self.run = True
        cocotb.start_soon(self.loop())

    async def loop(self):
        d = self.dut
        while self.run:
            await FallingEdge(d.u_clkgen.sd_clk)
            nint, frac = int(d.u_xfer.nint_m.value), int(d.u_xfer.frac_m.value)
            rst = int(d.u_xfer.sd_rst_n.value) == 0
            o2 = int(d.u_sd.o2.value)
            await RisingEdge(d.u_clkgen.sd_clk)
            self.words.add((nint, frac))
            want = self.m.reset(nint) if rst else self.m.step(nint, frac, o2)
            await Timer(1, unit="ns")
            got = int(d.p.value)
            self.edges += 1
            if got != want and len(self.errors) < 5:
                self.errors.append(f"edge {self.edges}: p {got}, model {want} (word {nint}, {frac}, rst {rst})")


async def setup(dut, mod6_running=True):
    cocotb.start_soon(Clock(dut.clk, T_CLK, unit="ns").start())
    dut.rst_n.value = 0
    dut.spi_cs_n.value, dut.spi_sck.value, dut.spi_mosi.value = 1, 0, 0
    dut.mod6.value = 0
    if mod6_running:
        cocotb.start_soon(Clock(dut.mod6, T_MOD6, unit="ns").start(start_high=False))
    mon = Mon(dut)                     # watches from reset, so the model starts in step with the sigma-delta
    await Timer(500, unit="ns")
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 5)
    return mon


async def frame(dut, write, addr, data=0):
    """One 16-bit mode-0 frame; returns the 8 bits read back in the data byte."""
    word = (write << 15) | (addr << 8) | data
    dut.spi_cs_n.value = 0
    await Timer(T_SCK, unit="ns")
    rx = 0
    for i in range(15, -1, -1):
        dut.spi_mosi.value = (word >> i) & 1
        await Timer(T_SCK / 2, unit="ns")
        dut.spi_sck.value = 1
        if i < 8:
            rx = (rx << 1) | int(dut.spi_miso.value)
        await Timer(T_SCK / 2, unit="ns")
        dut.spi_sck.value = 0
    await Timer(T_SCK, unit="ns")
    dut.spi_cs_n.value = 1
    await Timer(2 * T_SCK, unit="ns")
    return rx


async def wr(dut, addr, data):
    await frame(dut, 1, addr, data)


async def rd(dut, addr):
    return await frame(dut, 0, addr)


async def set_word(dut, nint, frac):
    await wr(dut, 0x0, frac & 0xFF)
    await wr(dut, 0x1, frac >> 8)
    await wr(dut, 0x2, nint)      # the copy


async def settle(dut):
    for _ in range(200):
        if (await rd(dut, 0x9)) & 0x10 == 0:
            return
    assert False, "STATUS.pending never cleared"


def word_now(dut):
    return int(dut.u_xfer.nint_m.value), int(dut.u_xfer.frac_m.value)


@cocotb.test()
async def link(dut):
    """ID reads 0xA1; SCRATCH writes and reads back two patterns."""
    await setup(dut)
    assert await rd(dut, 0x8) == 0xA1, "ID"
    for v in (0x5A, 0xA5, 0x00, 0xFF):
        await wr(dut, 0xF, v)
        got = await rd(dut, 0xF)
        assert got == v, f"SCRATCH {v:#04x} read {got:#04x}"


@cocotb.test()
async def reset_values(dut):
    """Every register's reset value, and the sigma-delta runs the reset word (69, 27997) and matches the model."""
    mon = await setup(dut)
    want = {0x0: 0x5D, 0x1: 0x6D, 0x2: 69, 0x3: 0x5D, 0x4: 0x00, 0x5: 32, 0x6: 0, 0x7: 0, 0x9: 0x00, 0xF: 0}
    for a, v in want.items():
        got = await rd(dut, a)
        assert got == v, f"addr {a:#x}: {got:#04x}, want {v:#04x}"
    mon.run = False
    assert not mon.errors, mon.errors
    assert mon.words == {WORD0}, f"words seen {mon.words}"
    dut._log.info(f"{mon.edges} mod6 edges match the model")


@cocotb.test()
async def word_change_is_atomic(dut):
    """Alternate between words either side of a whole number (69 + 0xFFF0/2^16 and 70 + 0x0010/2^16), written as 3
    separate frames each. The sigma-delta must only ever see complete words, and p must match the model throughout."""
    mon = await setup(dut)
    A, B = (69, 0xFFF0), (70, 0x0010)
    for k in range(4):
        w = A if k % 2 == 0 else B
        await set_word(dut, *w)
        await settle(dut)
        assert word_now(dut) == w, f"after write {k}: {word_now(dut)}, want {w}"
    mon.run = False
    assert not mon.errors, mon.errors
    assert mon.words <= {WORD0, A, B}, f"torn words seen: {mon.words - {WORD0, A, B}}"
    dut._log.info(f"{mon.edges} mod6 edges, words seen {sorted(mon.words)}")


@cocotb.test()
async def frac_l_go(dut):
    """One write to FRAC_L_GO (0x3) changes frac[7:0] and copies; FRAC_L reads it back."""
    mon = await setup(dut)
    await wr(dut, 0x3, 0x12)
    await settle(dut)
    assert word_now(dut) == (69, 0x6D12), f"{word_now(dut)}"
    assert await rd(dut, 0x0) == 0x12
    mon.run = False
    assert not mon.errors, mon.errors


@cocotb.test()
async def writes_while_divider_stopped(dut):
    """With mod6 stopped (ring not running), two copies are written: pending stays 1, and once mod6 starts the newest
    word arrives (the deferred copy), not the first."""
    mon = await setup(dut, mod6_running=False)
    await set_word(dut, 70, 0x1111)
    await set_word(dut, 71, 0x2222)
    assert (await rd(dut, 0x9)) & 0x10, "pending should be 1 while mod6 is stopped"
    assert word_now(dut) == WORD0
    cocotb.start_soon(Clock(dut.mod6, T_MOD6, unit="ns").start(start_high=False))
    await settle(dut)
    assert word_now(dut) == (71, 0x2222), f"{word_now(dut)}"
    mon.run = False
    assert not mon.errors, mon.errors


@cocotb.test()
async def read_only_writes_ignored(dut):
    """Writes of 0xFF to 0x8-0xE change nothing: the read-only values stay, and no config register is hit
    (Caio's spi_wrapper would alias them onto 0x0-0x6)."""
    await setup(dut)
    before = [await rd(dut, a) for a in range(16)]
    for a in range(0x8, 0xF):
        await wr(dut, a, 0xFF)
    after = [await rd(dut, a) for a in range(16)]
    assert after == before, f"changed: {[(hex(a), hex(b), hex(c)) for a, (b, c) in enumerate(zip(before, after)) if b != c]}"
    assert word_now(dut) == WORD0


@cocotb.test()
async def div_rst_holds_sigma_delta(dut):
    """CTRL.div_rst = 1 holds the accumulators: p = nint - 64 at every edge; released, p follows the model again."""
    mon = await setup(dut)
    await wr(dut, 0x4, 0x08)
    await ClockCycles(dut.u_clkgen.sd_clk, 5)
    ps = set()
    for _ in range(100):
        await RisingEdge(dut.u_clkgen.sd_clk)
        await Timer(1, unit="ns")
        ps.add(int(dut.p.value))
    assert ps == {69 - 64}, f"p while held {ps}"
    await wr(dut, 0x4, 0x00)
    await ClockCycles(dut.u_clkgen.sd_clk, 300)
    mon.run = False
    assert not mon.errors, mon.errors
    assert int(dut.ctrl.value) == 0x00


@cocotb.test()
async def second_order_switch(dut):
    """CTRL[0] = 1 selects second order: p stays equal to the model, N within 68-71; back to 0, third order again
    (N reaches outside 68-71)."""
    mon = await setup(dut)
    await wr(dut, 0x4, 0x01)
    await ClockCycles(dut.u_clkgen.sd_clk, 5)
    Ns = set()
    for _ in range(1500):
        await RisingEdge(dut.u_clkgen.sd_clk)
        await Timer(1, unit="ns")
        Ns.add(int(dut.p.value) + 64)
    assert min(Ns) >= 68 and max(Ns) <= 71, f"second order N {sorted(Ns)}"
    await wr(dut, 0x4, 0x00)
    await ClockCycles(dut.u_clkgen.sd_clk, 5)
    N3 = set()
    for _ in range(1500):
        await RisingEdge(dut.u_clkgen.sd_clk)
        await Timer(1, unit="ns")
        N3.add(int(dut.p.value) + 64)
    mon.run = False
    assert not mon.errors, mon.errors
    assert min(N3) < 68 or max(N3) > 71, f"third order N {sorted(N3)}"
    dut._log.info(f"second order N {sorted(Ns)}, third order N {sorted(N3)}")
