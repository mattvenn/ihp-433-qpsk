"""Cycle-for-cycle comparison of the clock-gated pll_digital (g, CG = 1) with the ungated reference (u, CG = 0), both
driven by the same inputs (cg_compare.v). Written by Claude (2026-12-30).

At every falling edge of the project clock the two copies' outputs and every register of both (SPI peripheral, the
register bank, the crossing on both sides, the counter on both sides, the sigma-delta) must be equal; p is also
compared at every falling edge of mod6. The shadow of spi_reg's state machine (gated copy only) is checked against
spi_reg's own state. A few sanity checks on the gated copy (ID, SCRATCH, a counter result, the sigma-delta running)
make sure the comparison is not between two copies that both do nothing.

Stimulus (seeded, SEED in the Makefile): legal mode-0 frames (writes to every register, FRAC / NINT copies, CTRL
div_rst and second-order, counter starts and restarts, reads of every address), frames cut after any number of bits
(0-16: a read cut after its address byte leaves spi_reg reloading MISO), SCK toggling while CS_n is high, fully random
CS_n / SCK / MOSI wiggling at up to the project-clock rate, asynchronous resets at random times, mod6 stopped and
restarted, cnt_in_b stopped. Clocks: project clock 40 ns, mod6 39.7 ns, mod1 40.0 ns (13 ns offset), cnt_in_b 36.78 ns.
"""
import os
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ClockCycles
from cocotb.triggers import Timer as _Timer


def Timer(t, unit="ns"):
    return _Timer(t, unit=unit, round_mode="round")


T_CLK = 40.0
T_MOD6 = 39.7
SEED = int(os.environ.get("CG_SEED", "1"))

REGS = {
    "u_spi": ["state", "rx_buffer", "rx_buffer_counter", "tx_buffer_counter", "tx_buffer", "addr", "reg_rw", "data",
              "dv", "falling_edge_detector_sof.data_dly", "rising_edge_detector_eof.data_dly",
              "rising_edge_detector_spi_clk.data_dly", "falling_edge_detector_spi_clk.data_dly"],
    "u_regs": ["r_frac_l", "r_frac_h", "r_nint", "r_ctrl", "r_coarse", "r_dbg", "r_cnt", "r_scratch", "lock_lost",
               "n_range", "go", "cnt_start"],
    "u_xfer": ["x", "req", "deferred", "ack_s1", "ack_s2", "req_s1", "req_s2", "ack_s3", "nint_m", "frac_m", "sdr"],
    "u_cnt": ["state", "timer", "gsel", "src_q", "gate", "run", "seen", "done", "result", "ack_s1", "ack_s2", "pend",
              "cnt", "gs", "sdr"],
    "u_sd": ["a1", "a2", "a3", "c2d", "c3d", "c3dd", "p"],
    "": ["o2_s"],
}
OUTS = [("miso_g", "miso_u"), ("p_g", "p_u"), ("ctrl_g", "ctrl_u"), ("coarse_g", "coarse_u"), ("dbg_g", "dbg_u"),
        ("cntc_g", "cntc_u")]
GATES = [("g_spi", "g.g_spi"), ("g_reg", "g.u_regs.u_cg"), ("g_xfer", "g.u_xfer.u_cg"), ("g_cnt", "g.u_cnt.u_cg"),
         ("g_sd", "g.u_xfer.u_cg_sd")]           # g_sd is on sd_clk; its open fraction is counted per project-clock edge


def sig(top, path):
    h = top
    for p in path.split("."):
        h = getattr(h, p)
    return h


def val(h):
    try:
        return int(h.value)
    except ValueError:
        return str(h.value)


class Compare:
    def __init__(self, dut):
        self.dut = dut
        self.pairs = [(f"out {a}", getattr(dut, a), getattr(dut, b)) for a, b in OUTS]
        for blk, names in REGS.items():
            for n in names:
                path = f"{blk}.{n}" if blk else n
                self.pairs.append((path, sig(dut.g, path), sig(dut.u, path)))
        self.gates = [(n, sig(dut, p).en, sig(dut, p).gclk) for n, p in GATES]
        self.open = {n: 0 for n, _, _ in self.gates}
        self.cycles = 0
        self.errors = []
        self.shadow_err = []
        self.run = True
        self.mod6_checks = 0
        cocotb.start_soon(self.loop())
        cocotb.start_soon(self.loop_mod6())

    def check(self, where):
        for name, a, b in self.pairs:
            va, vb = val(a), val(b)
            if va != vb and len(self.errors) < 10:
                t = cocotb.utils.get_sim_time(unit="ns")
                self.errors.append(f"{t:.0f} ns ({where}): {name} gated {va} ungated {vb}")

    async def loop(self):
        d = self.dut
        st_map = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4}      # spi_reg: IDLE ADDR CMD RX_DATA TX_DATA; shadow: same codes
        while self.run:
            await FallingEdge(d.clk)
            self.cycles += 1
            self.check("clk fall")
            for n, en, _ in self.gates:
                self.open[n] += val(en) == 1
            if int(d.rst_n.value) == 1:
                sh = val(d.g.sh_st)
                real = val(d.g.u_spi.state)
                if sh != st_map.get(real, -1) and len(self.shadow_err) < 5:
                    t = cocotb.utils.get_sim_time(unit="ns")
                    self.shadow_err.append(f"{t:.0f} ns: shadow {sh}, spi_reg state {real}")

    async def loop_mod6(self):
        d = self.dut
        while self.run:
            await FallingEdge(d.mod6)
            self.mod6_checks += 1
            if val(d.p_g) != val(d.p_u) and len(self.errors) < 10:
                t = cocotb.utils.get_sim_time(unit="ns")
                self.errors.append(f"{t:.0f} ns (mod6 fall): p gated {val(d.p_g)} ungated {val(d.p_u)}")


class Mod6:
    """mod6 as a free-running clock that can be stopped (the ring not running) and restarted."""

    def __init__(self, dut):
        self.dut, self.on = dut, True
        cocotb.start_soon(self.loop())

    async def loop(self):
        while True:
            if self.on:
                self.dut.mod6.value = 1
                await Timer(T_MOD6 / 2, unit="ns")
                self.dut.mod6.value = 0
                await Timer(T_MOD6 / 2, unit="ns")
            else:
                await Timer(T_MOD6, unit="ns")


class CntB:
    def __init__(self, dut):
        self.dut, self.on = dut, True
        cocotb.start_soon(self.loop())

    async def loop(self):
        while True:
            if self.on:
                self.dut.cnt_in_b.value = 1
            await Timer(36.78 / 2, unit="ns")
            self.dut.cnt_in_b.value = 0
            await Timer(36.78 / 2, unit="ns")


async def frame(dut, write, addr, data=0, nbits=16, half=400.0, lead=800.0, trail=800.0, gap=1600.0):
    """Mode-0 frame, MSB first; nbits < 16 cuts it short. Returns the bits read on MISO (gated copy)."""
    word = (write << 15) | (addr << 8) | data
    dut.spi_cs_n.value = 0
    await Timer(lead, unit="ns")
    rx = 0
    for i in range(15, 15 - nbits, -1):
        dut.spi_mosi.value = (word >> i) & 1
        await Timer(half, unit="ns")
        dut.spi_sck.value = 1
        rx = (rx << 1) | int(dut.miso_g.value)
        await Timer(half, unit="ns")
        dut.spi_sck.value = 0
    if trail > 0:
        await Timer(trail, unit="ns")
    dut.spi_cs_n.value = 1
    await Timer(gap, unit="ns")
    return rx & 0xFF


async def wiggle(dut, rng, n):
    """Fully random CS_n / SCK / MOSI, changing at random times down to one project-clock period apart."""
    for _ in range(n):
        dut.spi_cs_n.value = rng.random() < 0.6
        dut.spi_sck.value = rng.random() < 0.5
        dut.spi_mosi.value = rng.random() < 0.5
        await Timer(round(rng.uniform(10, 200), 1), unit="ns")
    dut.spi_cs_n.value, dut.spi_sck.value = 1, 0
    await Timer(400, unit="ns")


async def sck_while_cs_high(dut, rng):
    for _ in range(rng.randint(1, 12)):
        dut.spi_sck.value = 1
        await Timer(round(rng.uniform(40, 400), 1), unit="ns")
        dut.spi_sck.value = 0
        await Timer(round(rng.uniform(40, 400), 1), unit="ns")


@cocotb.test()
async def gated_equals_ungated(dut):
    rng = random.Random(SEED)
    # a real falling edge of rst_n (Verilator sees none at time 0, so only the copy whose clock runs would reset)
    dut.rst_n.value = 1
    await Timer(1, unit="ns")
    cocotb.start_soon(Clock(dut.clk, T_CLK, unit="ns").start())
    dut.rst_n.value = 0
    dut.spi_cs_n.value, dut.spi_sck.value, dut.spi_mosi.value = 1, 0, 0
    dut.mod6.value, dut.mod1.value, dut.cnt_in_b.value = 0, 0, 0
    m6 = Mod6(dut)
    cb = CntB(dut)
    await Timer(13, unit="ns")
    cocotb.start_soon(Clock(dut.mod1, 40.0, unit="ns").start(start_high=False))
    cmp = Compare(dut)
    await Timer(500, unit="ns")
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 5)

    # sanity on the gated copy: the link works and the counter counts
    assert await frame(dut, 0, 0x8) == 0xA1, "ID through the gated SPI"
    await frame(dut, 1, 0xF, 0x5A)
    assert await frame(dut, 0, 0xF) == 0x5A, "SCRATCH through the gated SPI"
    await frame(dut, 1, 0x7, 0x08)                  # counter: gate 0 (256 cycles) on mod1
    await Timer(15_000, unit="ns")
    lo, hi = await frame(dut, 0, 0xA), await frame(dut, 0, 0xB)
    got = (hi << 8) | lo
    assert abs(got - 256) <= 1, f"counter result {got}, want 256 +-1"

    counts = dict(write=0, read=0, cut=0, cut_read8=0, cut_write8=0, sck_cs_high=0, wiggle=0, reset=0, mod6_stop=0,
                  cntb_stop=0, cnt_start=0, fast=0)
    p_seen = set()
    n_steps = int(os.environ.get("CG_STEPS", "450"))
    for step in range(n_steps):
        r = rng.random()
        half = rng.choice([400.0, 400.0, 200.0, 80.0, 40.0]) if rng.random() < 0.3 else 400.0
        counts["fast"] += half < 400.0
        lead, trail, gap = (rng.choice([40.0, 120.0, 800.0]) for _ in range(3))
        if r < 0.30:
            a = rng.choice([0x0, 0x1, 0x2, 0x3, 0x4, 0x5, 0x6, 0x7, 0x9, 0xF, rng.randrange(16)])
            dval = rng.randrange(256)
            if a == 0x2:
                dval = rng.randint(67, 123)
            if a == 0x4:
                dval = rng.choice([0x00, 0x01, 0x08, 0x00, 0x01, rng.randrange(256)])
            if a == 0x7:
                dval = (dval & 0x10) | rng.choice([0x08, 0x08, 0x09, 0x00]) | (dval & 0xE0)
                counts["cnt_start"] += bool(dval & 0x08)
            await frame(dut, 1, a, dval, half=half, lead=lead, trail=trail, gap=gap)
            counts["write"] += 1
        elif r < 0.55:
            await frame(dut, 0, rng.randrange(16), half=half, lead=lead, trail=trail, gap=gap)
            counts["read"] += 1
        elif r < 0.72:
            nb = rng.choice([8, 8, 9, rng.randrange(17)])
            w = rng.random() < 0.5
            await frame(dut, w, rng.randrange(16), rng.randrange(256), nbits=nb, half=half, lead=lead,
                        trail=rng.choice([0.0, 40.0, 800.0]), gap=gap)
            counts["cut"] += 1
            counts["cut_read8"] += (nb == 8 and not w)
            counts["cut_write8"] += (nb == 8 and w)
            if rng.random() < 0.4:
                await Timer(rng.choice([2000, 20000]), unit="ns")      # MISO reloading while CS_n is high
        elif r < 0.80:
            await sck_while_cs_high(dut, rng)
            counts["sck_cs_high"] += 1
        elif r < 0.88:
            await wiggle(dut, rng, rng.randint(5, 60))
            counts["wiggle"] += 1
        elif r < 0.91:
            await Timer(round(rng.uniform(0, 400), 1), unit="ns")
            dut.rst_n.value = 0
            await Timer(round(rng.uniform(5, 300), 1), unit="ns")
            dut.rst_n.value = 1
            counts["reset"] += 1
        elif r < 0.95:
            m6.on = False
            counts["mod6_stop"] += 1
            await frame(dut, 1, 0x2, rng.randint(67, 123))
            await frame(dut, 1, 0x3, rng.randrange(256))
            await Timer(rng.choice([400, 3000]), unit="ns")
            m6.on = True
        else:
            cb.on = False
            counts["cntb_stop"] += 1
            await frame(dut, 1, 0x7, 0x18)                          # start on source 1 with it stopped: timeout
            await Timer(rng.choice([2000, 14000]), unit="ns")
            cb.on = True
        p_seen.add(int(dut.p_g.value))
        if cmp.errors:
            break
    await Timer(30_000, unit="ns")                                    # let any counter run end
    cmp.run = False
    dut._log.info(f"seed {SEED}: {cmp.cycles} project-clock cycles and {cmp.mod6_checks} mod6 edges compared; "
                  f"stimulus {counts}")
    dut._log.info("gate open (fraction of cycles): " +
                  ", ".join(f"{n} {cmp.open[n] / cmp.cycles:.3f}" for n in cmp.open))
    dut._log.info(f"p values seen (gated) {sorted(p_seen)}")
    assert not cmp.errors, "gated and ungated differ:\n" + "\n".join(cmp.errors)
    assert not cmp.shadow_err, "shadow of spi_reg's state differs:\n" + "\n".join(cmp.shadow_err)
    assert len(p_seen) >= 3, "the sigma-delta should be running"
    assert counts["cut_read8"] > 0 and counts["reset"] > 0 and counts["mod6_stop"] > 0


@cocotb.test()
async def locked_gates_closed(dut):
    """In the locked state (SPI and counter idle, sigma-delta running) every gate is shut and the counted clock is off:
    no edge on any gated clock over 400 project-clock cycles, while the copies still agree."""
    # a real falling edge of rst_n (Verilator sees none at time 0, so only the copy whose clock runs would reset)
    dut.rst_n.value = 1
    await Timer(1, unit="ns")
    cocotb.start_soon(Clock(dut.clk, T_CLK, unit="ns").start())
    dut.rst_n.value = 0
    dut.spi_cs_n.value, dut.spi_sck.value, dut.spi_mosi.value = 1, 0, 0
    dut.mod6.value, dut.mod1.value, dut.cnt_in_b.value = 0, 0, 0
    Mod6(dut)
    CntB(dut)
    await Timer(13, unit="ns")
    cocotb.start_soon(Clock(dut.mod1, 40.0, unit="ns").start(start_high=False))
    cmp = Compare(dut)
    await Timer(500, unit="ns")
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 5)
    await frame(dut, 1, 0x3, 0x5D)              # a channel write, then a short count, then idle
    await frame(dut, 1, 0x7, 0x08)
    await Timer(15_000, unit="ns")
    await ClockCycles(dut.clk, 20)
    # count rising edges on each gated clock and on cnt_clk over 400 cycles
    async def count(h, key, box):
        while True:
            await cocotb.triggers.RisingEdge(h)
            box[key] += 1
    box = {n: 0 for n, _, _ in cmp.gates}
    box["cnt_clk"] = 0
    tasks = [cocotb.start_soon(count(g, n, box)) for n, _, g in cmp.gates]
    tasks.append(cocotb.start_soon(count(dut.g.cnt_clk, "cnt_clk", box)))
    await ClockCycles(dut.clk, 400)
    for t in tasks:
        t.cancel()
    cmp.run = False
    dut._log.info(f"gated-clock edges in 400 locked cycles: {box}; ungated cnt_clk runs (mod1)")
    assert not cmp.errors, "\n".join(cmp.errors)
    assert all(v == 0 for v in box.values()), f"a gated clock ran in lock: {box}"
