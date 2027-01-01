"""cocotb tests of verilog/rtl/tx_mod.v feeding verilog/rtl/sd_mash111.v, against the bit-exact models
model/tx_oqpsk.py and model/sd_model.py, cycle for cycle. Written by Claude (2027-01-01; runtime settings rsh / half
the same day).

The bench plays the RP2350: it changes din just after each falling edge of bclk (the next bit) and drops en after
the last bit. Inputs change on the falling clock edge; outputs are compared after each rising edge."""
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge

from sd_model import Mash111
from tx_oqpsk import TxMod, word_out, bits_to_steps, quadrant, capture, ONE, L


class Bench:
    def __init__(self, dut, nint=69, frac=27997):
        self.dut, self.nint, self.frac = dut, nint, frac
        self.tx, self.sd = TxMod(), Mash111(16)
        self.en = self.din = 0
        self.rsh, self.half = 1, 500          # the settings inputs (the register defaults proposed)
        self.extra = 0            # sum over edges of (N - nint - frac / 2^16) * 2^16: the extra phase in frac units
        self.n = 0

    async def start(self):
        d = self.dut
        d.rst_n.value, d.en.value, d.din.value, d.nint.value, d.frac.value = 0, 0, 0, self.nint, self.frac
        d.rsh.value, d.half.value = self.rsh, self.half
        await RisingEdge(d.clk)
        await RisingEdge(d.clk)
        await FallingEdge(d.clk)
        self.tx.reset()
        self.sd.reset(self.nint)
        d.rst_n.value = 1

    async def edge(self, rst_n=1):
        d = self.dut
        d.en.value, d.din.value, d.nint.value, d.frac.value, d.rst_n.value = \
            self.en, self.din, self.nint, self.frac, rst_n
        d.rsh.value, d.half.value = self.rsh, self.half
        w_before = word_out(self.nint, self.frac, self.tx.off)     # what the sigma-delta reads at this edge
        await RisingEdge(d.clk)
        p = self.sd.step(*w_before) if rst_n else self.sd.reset(w_before[0])
        off, bclk = self.tx.step(self.en, self.din, self.rsh, self.half, rst_n)
        await FallingEdge(d.clk)
        want_w = word_out(self.nint, self.frac, off)
        got_w = (int(d.nint_tx.value), int(d.frac_tx.value))
        assert got_w == want_w, f"cycle {self.n}: word {got_w}, model {want_w} (off {off})"
        assert int(d.bclk.value) == bclk, f"cycle {self.n}: bclk {int(d.bclk.value)}, model {bclk}"
        assert int(d.p.value) == p, f"cycle {self.n}: p {int(d.p.value)}, model {p}"
        if rst_n:
            self.extra += (p + 64 - self.nint) * ONE - self.frac
        self.n += 1
        return off, bclk

    async def send(self, bits, during=None):
        """the RP2350: present a bit, change it after each falling bclk, drop en after the last; returns the offsets.
        during(k) is called at each falling bclk (k = bits taken so far), e.g. to change the settings mid-burst.
        The I / Q state carries over from the last burst: self.iq0 keeps it for the expected steps."""
        self.iq0 = (self.tx.bi, self.tx.bq)
        offs, prev, k = [], 0, 0
        self.din, self.en = bits[0], 1
        while True:
            off, bclk = await self.edge()
            offs.append(off)
            if prev and not bclk:
                k += 1
                if during:
                    during(k)
                if k < len(bits):
                    self.din = bits[k]
                else:
                    self.en = 0
            prev = bclk
            if self.en == 0 and not self.tx.run and k >= len(bits):
                break
        return offs


def check_burst(dut, b, bits, offs, rsh, half):
    """every step exactly one count; the half symbol as captured (clamped); the phase on the grid at the end"""
    steps = bits_to_steps(bits, *b.iq0)
    assert sum(offs) == ONE * sum(steps), f"offsets sum {sum(offs)}, steps {sum(steps)}"
    sr, hr = capture(rsh, half)
    nz = [i for i, o in enumerate(offs) if o]
    if nz:
        assert max(abs(o) for o in offs) <= -(-1310 >> sr)      # ceiling of 1310 / 2^sr
    assert b.tx.hr == hr and b.tx.sr == sr
    dut._log.info(f"rsh {rsh}, half {half} -> captured {sr}, {hr} (ramp {L << sr} cycles): {len(bits)} bits, "
                  f"{sum(abs(s) for s in steps)} steps, net {sum(steps):+d}, {len(offs)} cycles")


@cocotb.test()
async def random_bits(dut):
    """100 random bits at each ramp setting rsh 0 / 1 / 2 / 3 (3 = 2), half 500, at the operating point: word, bclk
    and the sigma-delta's p bit-exact, every step exactly one count, and the extra divider counts at the sigma-delta's
    output equal the summed steps to within its bounded error."""
    cocotb.start_soon(Clock(dut.clk, 40, unit="ns").start())
    b = Bench(dut)
    await b.start()
    rnd = random.Random(1)
    total = 0
    for rsh in (0, 1, 2, 3):
        b.rsh, b.half = rsh, 500
        bits = [rnd.randint(0, 1) for _ in range(100)]
        offs = await b.send(bits)
        check_burst(dut, b, bits, offs, rsh, 500)
        total += sum(bits_to_steps(bits, *b.iq0))
        for _ in range(5):
            await b.edge()
    for _ in range(50):
        await b.edge()
    err = b.extra - ONE * total
    assert abs(err) < 2 * ONE, f"sigma-delta output: extra {b.extra / ONE:.4f} counts, steps {total}"
    assert quadrant(b.tx.bi, b.tx.bq) == total % 4
    dut._log.info(f"net {total:+d} counts; sigma-delta extra counts {b.extra / ONE:+.4f}")


@cocotb.test()
async def half_values(dut):
    """Several half-symbol lengths, including the clamp: half below the ramp length + 2 is raised to it, so every
    ramp still finishes and lands on the grid; 4095 (the slowest); 0."""
    cocotb.start_soon(Clock(dut.clk, 40, unit="ns").start())
    b = Bench(dut)
    await b.start()
    rnd = random.Random(2)
    for rsh, half in ((1, 250), (0, 102), (0, 101), (1, 201), (2, 50), (1, 0), (0, 4095), (2, 402), (3, 7)):
        b.rsh, b.half = rsh, half
        bits = [rnd.randint(0, 1) for _ in range(12 if half > 1000 else 40)]
        offs = await b.send(bits)
        check_burst(dut, b, bits, offs, rsh, half)
        for _ in range(4):
            await b.edge()


@cocotb.test()
async def settings_change(dut):
    """Settings changed between bursts take effect at the next burst; settings changed in the middle of a burst
    (every bit, and right at en's rise) are ignored until the next one."""
    cocotb.start_soon(Clock(dut.clk, 40, unit="ns").start())
    b = Bench(dut)
    await b.start()
    rnd = random.Random(3)
    seq = [(0, 500), (2, 300), (1, 250), (0, 4000), (1, 500)]
    for i, (rsh, half) in enumerate(seq):
        b.rsh, b.half = rsh, half
        bits = [rnd.randint(0, 1) for _ in range(6 if half > 1000 else 24)]

        def wiggle(k):                      # change the inputs on every bit; the captured settings must not move
            b.rsh, b.half = rnd.randint(0, 3), rnd.randint(0, 4095)
        offs = await b.send(bits, during=wiggle)
        check_burst(dut, b, bits, offs, rsh, half)
        b.rsh, b.half = seq[(i + 1) % len(seq)]
        for _ in range(3):
            await b.edge()


@cocotb.test()
async def carry_borrow(dut):
    """Words next to a whole number: steps that carry into nint and borrow from it."""
    cocotb.start_soon(Clock(dut.clk, 40, unit="ns").start())
    for nint, frac, bits in [(70, 100, [0, 1, 1, 0]), (69, 65500, [0, 0, 1, 1]),
                             (69, 0, [1, 0, 0, 1, 0, 1]), (68, 65535, [0, 1, 0, 0, 1, 1])]:
        b = Bench(dut, nint, frac)
        b.rsh = 0                           # the biggest per-cycle values
        await b.start()
        offs = await b.send(bits)
        assert sum(offs) == ONE * sum(bits_to_steps(bits))
        ints = {word_out(nint, frac, o)[0] for o in offs}
        dut._log.info(f"word {nint} + {frac}/65536: nint_tx took {sorted(ints)}, steps {bits_to_steps(bits)}")
        assert len(ints) == 2, "expected a carry or a borrow"


@cocotb.test()
async def stop_mid_ramp(dut):
    """en dropped in the middle of a ramp: the ramp and its half symbol finish, the phase stops on the grid, and
    after that the word passes through unchanged."""
    cocotb.start_soon(Clock(dut.clk, 40, unit="ns").start())
    for rsh in (0, 1, 2):
        b = Bench(dut)
        b.rsh = rsh
        await b.start()
        b.en, b.din = 1, 0                  # first bit: I = 0, a step
        offs = []
        while len(offs) < 3 + (40 << rsh):  # into the first ramp
            offs.append((await b.edge())[0])
        assert any(o != 0 for o in offs), "no ramp"
        b.en = 0
        for _ in range(520):
            offs.append((await b.edge())[0])
        assert b.tx.run == 0
        assert sum(offs) == ONE, f"sum {sum(offs)}"
        for _ in range(20):
            off, bclk = await b.edge()
            assert off == 0 and bclk == 0
            assert (int(dut.nint_tx.value), int(dut.frac_tx.value)) == (69, 27997)


@cocotb.test()
async def reset_mid_run(dut):
    """A reset in the middle of a ramp clears everything (model and RTL the same; settings back to 8 us / 500), then a
    new burst works."""
    cocotb.start_soon(Clock(dut.clk, 40, unit="ns").start())
    b = Bench(dut)
    b.rsh, b.half = 2, 700
    await b.start()
    b.en, b.din = 1, 0
    for _ in range(60):
        await b.edge()
    for _ in range(3):
        await b.edge(rst_n=0)
    assert (b.tx.sr, b.tx.hr) == (1, 500)
    b.en = 0
    for _ in range(5):
        off, _ = await b.edge()
        assert off == 0
    bits = [0, 0, 1, 1, 0, 1]
    offs = await b.send(bits)
    assert sum(offs) == ONE * sum(bits_to_steps(bits))


@cocotb.test()
async def every_pair(dut):
    """All 16 (I, Q) -> (I, Q) moves over one symbol, from every start quadrant: the net step matches the mapping."""
    cocotb.start_soon(Clock(dut.clk, 40, unit="ns").start())
    b = Bench(dut)
    await b.start()
    bits = []
    for a in range(4):
        for c in range(4):
            bits += [a >> 1, a & 1, c >> 1, c & 1]
    offs = await b.send(bits)
    assert sum(offs) == ONE * sum(bits_to_steps(bits))
