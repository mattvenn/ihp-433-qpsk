#!/usr/bin/env python3
"""Bit-exact model of verilog/rtl/tx_mod.v: offset QPSK (OQPSK) by phase steps through the fractional-N divider.
Written by Claude (2027-01-01) for Matt's transmitter scheme (CLAUDE.md, "Modulation and channel").

How the scheme works
- The divider runs at the ring (about 1.74 GHz), N about 69.43. One extra divider count is one extra ring cycle:
  360 degrees at the ring, 90 degrees at the 433.92 MHz output after the /4. So a +-90 degree OQPSK step is exactly
  +-1 extra count, that is +-2^16 units of frac (W = 16).
- Each step is spread over L = 100 sigma-delta (reference) cycles, 4 us, as a raised-cosine pulse added to the
  sigma-delta's input word: the output phase follows a smooth sigmoid (integrated raised cosine) from one quadrant to
  the next.
- The integer table entries h[k] come from rounding the ideal cumulative phase C(k) = 2^16 (k/L - sin(2 pi k/L)/2 pi)
  and taking differences: h[k] = round(C(k+1)) - round(C(k)). So the sum is exactly round(C(L)) - round(C(0)) = 65536,
  the table is symmetric (h[k] = h[L-1-k], only the first half is stored) and the phase after each cycle is the ideal
  sigmoid rounded to 1/65536 of a count.
- Runtime settings (inputs of tx_mod, captured when a burst starts): rsh, each entry spread over 2^rsh cycles, so the
  ramp lasts 4 / 8 / 16 us with the same table (3 = 2; reset 1, 8 us); cycle j of entry h adds ((j+1) h >> rsh) -
  (j h >> rsh), which sum to h exactly. half, the half symbol in reference cycles (12 bits, reset 500), clamped to at
  least the ramp length + 2.

OQPSK mapping (bits -> steps)
- The bit stream alternates I and Q: bit 0 is an I bit, bit 1 a Q bit, bit 2 I, ... One bit per half symbol (20 us =
  500 reference cycles): 50 kbit/s, 25 k symbols/s. Bit 1 means level +1, bit 0 level -1.
- Constellation: quadrant q = 0 (I +, Q +) at 45 degrees, q = 1 (-, +) 135, q = 2 (-, -) 225, q = 3 (+, -) 315.
- A new I bit equal to the current I: no step (0). Different: I flips, a 90 degree move to the neighbouring quadrant,
  +90 (+1 count) if I and Q had the same sign before (q 0 -> 1, 2 -> 3), else -90 (-1 count): step = +I*Q.
- A new Q bit different from the current Q: step = -I*Q (q 0 -> 3 is -90, 1 -> 2 is +90). Equal: no step.
- Only one of I and Q changes per half symbol, so a step is never 180 degrees: the phase moves by -90, 0 or +90.
- After reset the state is I = Q = +1 (q = 0). The absolute carrier phase is arbitrary: the receiver recovers it.

The model also includes the RTL's 2-flip-flop synchronisers on en and din and the bit clock it sends back (bclk):
each step() is one sd_clk edge, taking the pin levels before the edge and returning the registered outputs after it.

    tools/osic-mac python3 model/tx_oqpsk.py             table check, mapping check, figures, ETSI mask check
                                                         (-> sim/tx/results/tx_oqpsk.txt, docs/img/tx_oqpsk_*.png)
    tools/osic-mac python3 model/tx_oqpsk.py --table     print the Verilog case table for tx_mod.v
"""
import math
import os
import re
import sys

ONE = 1 << 16          # one divider count in frac units (W = 16)
L = 100                # ramp length, reference cycles (4 us at 25 MHz)
HALF = 500             # half symbol, reference cycles (20 us: 25 k symbols/s)
F_REF = 25e6

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ramp_table(n=L, one=ONE):
    """Integer raised-cosine frequency pulse of n entries, summing exactly to one."""
    c = [math.floor(one * (k / n - math.sin(2 * math.pi * k / n) / (2 * math.pi)) + 0.5) for k in range(n + 1)]
    return [c[k + 1] - c[k] for k in range(n)]


H = ramp_table()
H_HALF = H[:L // 2]


def ramp(i):
    """entry i (0 .. L-1) through the half table, as the RTL addresses it"""
    return H_HALF[i if i < L // 2 else L - 1 - i]


def pc(c, rsh=0):
    """the addition in cycle c (0 .. L 2^rsh - 1) of a ramp: entry c >> rsh spread over 2^rsh cycles, exact parts"""
    h, j = ramp(c >> rsh), c & ((1 << rsh) - 1)
    return ((h * (j + 1)) >> rsh) - ((h * j) >> rsh)


def ramp_cycles(rsh=0):
    return [pc(c, rsh) for c in range(L << rsh)]


def quadrant(bi, bq):
    return {(1, 1): 0, (0, 1): 1, (0, 0): 2, (1, 0): 3}[(bi, bq)]


def bits_to_steps(bits, bi=1, bq=1):
    """Reference OQPSK mapping: bits alternate I, Q, I, ... -> steps (+1, -1, 0 counts), one per half symbol."""
    steps = []
    for n, b in enumerate(bits):
        if n % 2 == 0:
            s = 0 if b == bi else (+1 if bi == bq else -1)
            bi = b
        else:
            s = 0 if b == bq else (-1 if bi == bq else +1)
            bq = b
        steps.append(s)
    return steps


def capture(rsh, half):
    """the settings as tx_mod captures them at the start of a burst: rsh 3 -> 2, half clamped to the ramp length + 2"""
    rsh = min(rsh & 3, 2)
    return rsh, max(half & 0xFFF, (L << rsh) + 2)


class TxMod:
    """Cycle model of tx_mod.v (sd_clk domain). Register names follow the RTL. The settings rsh (ramp 4 / 8 / 16 us)
    and half (half symbol, reference cycles) are inputs, captured when a burst starts (sr, hr; reset 1 and 500)."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.en_s = [0, 0]
        self.din_s = [0, 0]
        self.run = self.cnt = self.sel = self.mov = self.dir = self.off = self.bclk = 0
        self.bi = self.bq = 1
        self.sr, self.hr = 1, 500

    def step(self, en, din, rsh=1, half=HALF, rst_n=1):
        """one sd_clk edge: pin levels and settings before it; returns (off, bclk) after it"""
        if not rst_n:
            self.reset()
            return self.off, self.bclk
        en_s, din_s = self.en_s[1], self.din_s[1]
        run, cnt, sel, mov, dr, bi, bq = self.run, self.cnt, self.sel, self.mov, self.dir, self.bi, self.bq
        s, hr = self.sr, self.hr
        # offset for the next cycle: ramp cycle cnt-1 while the ramp runs (cnt 1 .. ramp length), else 0
        if run and mov and 1 <= cnt <= (L << s):
            h = pc(cnt - 1, s)
            off = -h if dr else h
        else:
            off = 0
        if not run:
            n_run, n_cnt = en_s, 0
        else:
            last = cnt == hr - 1
            n_cnt = 0 if last else cnt + 1
            n_run = 0 if (last and not en_s) else 1
        start = not run and n_run
        if start:
            self.sr, self.hr = capture(rsh, half)
        if run and cnt == 0:                     # half-symbol boundary: take the next bit
            b = din_s
            if sel == 0:
                self.mov, self.dir, self.bi = int(b != bi), int(bi != bq), b
            else:
                self.mov, self.dir, self.bq = int(b != bq), int(bi == bq), b
            self.sel = 1 - sel
        if run and not n_run:                    # stop (only at the end of a half symbol, the ramp is done)
            self.sel = self.mov = 0
        self.run, self.cnt, self.off = n_run, n_cnt, off
        self.bclk = int(n_run and n_cnt < self.hr // 2)
        self.en_s = [en, self.en_s[0]]
        self.din_s = [din, self.din_s[0]]
        return self.off, self.bclk


def word_out(nint, frac, off):
    """{nint_tx, frac_tx} = {nint, frac} + off, 23-bit wrap, as the RTL's adder"""
    w = ((nint << 16) + frac + off) & ((1 << 23) - 1)
    return w >> 16, w & 0xFFFF


def run_bits(bits, lead=3, tail=None, half=HALF, rsh=0):
    """Drive the model as an RP2350 would: en high, din changed on each falling bclk (the next bit), en low after the
    last bit. Returns the per-cycle offsets, bclk, and the din level used."""
    m = TxMod()
    offs, bclks, dins = [], [], []
    k, din, en, prev = 0, bits[0], 1, 0
    n_cycles = lead + (len(bits) + 2) * capture(rsh, half)[1] + (tail or 0)
    taken = 0
    for t in range(n_cycles):
        off, bclk = m.step(en, din, rsh, half)
        offs.append(off)
        bclks.append(bclk)
        dins.append(din)
        if bclk and not prev:
            taken += 1                           # the chip takes bit (taken - 1) on this rising edge
        if prev and not bclk:                    # falling edge: present the next bit
            k += 1
            if k < len(bits):
                din = bits[k]
            else:
                en = 0
        prev = bclk
    return offs, bclks, dins


def print_table():
    print(f"        // generated by model/tx_oqpsk.py --table: raised cosine, L = {L}, first half "
          f"(h[k] = h[{L - 1} - k]), sum of all {L} entries = {sum(H)}")
    print("        case (a)")
    for i, h in enumerate(H_HALF):
        print(f"            6'd{i}: ramp_half = 11'd{h};")
    print("            default: ramp_half = 11'd0;")
    print("        endcase")


def rtl_table():
    """the table as written in tx_mod.v"""
    src = open(os.path.join(REPO, "verilog", "rtl", "tx_mod.v")).read()
    return {int(a): int(v) for a, v in re.findall(r"6'd(\d+):\s*ramp_half\s*=\s*11'd(\d+);", src)}


def main():
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = os.path.join(REPO, "sim", "tx", "results")
    img = os.path.join(REPO, "docs", "img")
    os.makedirs(out, exist_ok=True)
    rep = []

    def say(s=""):
        print(s)
        rep.append(s)

    # ---- the table
    assert sum(H) == ONE, sum(H)
    assert all(H[k] == H[L - 1 - k] for k in range(L)), "not symmetric"
    assert 2 * sum(H_HALF) == ONE
    say(f"Ramp table: L = {L} entries, stored first half {len(H_HALF)} entries x {max(H).bit_length()} bits "
        f"(unsigned, 0 .. {max(H)})")
    say(f"  sum of all {L} entries = {sum(H)} (2^16 = {ONE}); first half {sum(H_HALF)}; symmetric h[k] = h[{L - 1}-k]: yes")
    say(f"  peak {max(H)} units/cycle = {max(H) / ONE * F_REF / 4 / 1e3:.1f} kHz peak frequency offset at the output "
        f"(ideal {2 * ONE / L:.2f})")
    ideal = [ONE * (k / L - math.sin(2 * math.pi * k / L) / (2 * math.pi)) for k in range(L + 1)]
    cum = np.concatenate([[0], np.cumsum(H)])
    say(f"  phase error against the ideal sigmoid, worst {np.max(np.abs(cum - ideal)):.3f} units = "
        f"{np.max(np.abs(cum - ideal)) / ONE * 90:.5f} degrees at the output")
    say(f"  entries: {H_HALF}")
    rt = rtl_table() if os.path.exists(os.path.join(REPO, "verilog", "rtl", "tx_mod.v")) else {}
    if rt:
        ok = [rt.get(i) for i in range(len(H_HALF))] == H_HALF
        say(f"  tx_mod.v table matches the model: {'yes' if ok else 'NO'}")
        assert ok

    # ---- the mapping: every step lands on the quadrant of the (I, Q) bits; steps only -1 / 0 / +1
    rng = np.random.default_rng(1)
    bits = [int(b) for b in rng.integers(0, 2, 4000)]
    steps = bits_to_steps(bits)
    bi = bq = 1
    q = 0
    for n, (b, s) in enumerate(zip(bits, steps)):
        if n % 2 == 0:
            bi = b
        else:
            bq = b
        q = (q + s) % 4
        assert q == quadrant(bi, bq), n
    say(f"\nMapping check over {len(bits)} random bits: after every half symbol the summed steps (mod 4) equal the "
        f"(I, Q) quadrant; steps +1 / 0 / -1: {steps.count(1)} / {steps.count(0)} / {steps.count(-1)}")

    # ---- the cycle model (as the RTL) against the reference mapping, for each ramp stretch RSH
    phs = {}
    for rsh, half in ((2, 500), (1, 250), (2, 100), (3, 4095), (1, 500), (0, 500)):
        rc = ramp_cycles(min(rsh, 2))
        assert sum(rc) == ONE
        sr, hr = capture(rsh, half)
        lr = L << sr
        nb = 400 if hr <= 500 else 60
        offs, bclks, _ = run_bits(bits[:nb], rsh=rsh, half=half)
        offs = np.array(offs)
        ph = np.cumsum(offs)                      # divider phase command, in frac units
        rise = [t for t in range(1, len(bclks)) if bclks[t] and not bclks[t - 1]]
        # the ramp of bit n starts 2 cycles after its bclk rising edge and lasts lr cycles: settled at + lr + 3
        se = lr + 3
        got = [int(round((ph[r + se] - (ph[rise[i - 1] + se] if i else 0)) / ONE)) for i, r in enumerate(rise[:nb])]
        assert got == steps[:nb], "cycle model steps differ from the mapping"
        land = all((ph[r + se] % ONE) == 0 for r in rise[:nb])
        assert land
        if half == 500:
            phs[rsh] = ph
        say(f"Cycle model, rsh = {rsh}, half = {half} (captured as {sr}, {hr}: ramp {lr} cycles, "
            f"{lr / F_REF * 1e6:.0f} us; half symbol {hr / F_REF * 1e6:.2f} us), {nb} bits through the synchronisers "
            f"and bclk: steps equal the mapping, every step lands exactly on a multiple of 2^16: "
            f"{'yes' if land else 'NO'}; |offset| <= {np.max(np.abs(offs))}")
    # ---- figure 1: table and phase trajectory at the output
    fig, ax = plt.subplots(2, 1, figsize=(8, 6.5))
    k = np.arange(L)
    ax[0].step(k, H, where="post", color="#1f77b4", lw=1.4, label="h[k], per-cycle addition (frac units)")
    ax2 = ax[0].twinx()
    ax2.plot(np.arange(L + 1), cum / ONE * 90, color="#ff7f0e", ls="--", lw=1.4, label="cumulative phase")
    ax[0].set_xlabel("cycle k in the ramp (40 ns each)")
    ax[0].set_ylabel("h[k] (1/65536 count)")
    ax2.set_ylabel("output phase step (degrees)")
    ax[0].set_title(f"Fig. 1a. Raised-cosine ramp table, L = {L}: the {L} entries sum to exactly {sum(H)}", fontsize=10)
    h1, l1 = ax[0].get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax[0].legend(h1 + h2, l1 + l2, fontsize=8, loc="center right")
    ax[0].grid(True, color="black", ls=":", lw=0.5)
    nb = 16
    t0 = rise[0]
    n_show = t0 + (nb + 1) * HALF
    t_us = (np.arange(n_show) - t0) / F_REF * 1e6
    deg = 45 + ph[:n_show] / ONE * 90
    ax[1].plot(t_us, deg, color="#1f77b4", lw=1.6, label="phase command at 433.92 MHz, 4 us ramp (rsh = 0)")
    ax[1].plot(t_us, 45 + phs[1][:n_show] / ONE * 90, color="black", ls="--", lw=1.0,
               label="the same with the 8 us ramp (rsh = 1, the reset value)")
    for i in range(nb):
        ax[1].axvline((rise[i] - t0) / F_REF * 1e6, color="black", ls=":", lw=0.5)
    lvl = 45 + 90 * np.cumsum(steps[:nb])
    ax[1].plot([(rise[i] - t0) / F_REF * 1e6 + 10 for i in range(nb)], lvl, "o", color="#ff7f0e", ms=4,
               label="target quadrant after each bit")
    for i in range(nb):
        ax[1].annotate(f"{'IQ'[i % 2]}{bits[i]}", ((rise[i] - t0) / F_REF * 1e6 + 10, lvl[i]),
                       textcoords="offset points", xytext=(0, 6), ha="center", fontsize=7, color="black")
    ax[1].set_yticks(range(int(45 + 90 * (min(np.cumsum(steps[:nb])) - 1)), int(45 + 90 * (max(np.cumsum(steps[:nb])) + 2)), 90))
    ax[1].set_xlabel("time (us); dotted lines: half-symbol boundaries (20 us), where the chip takes a bit")
    ax[1].set_ylabel("output phase (degrees)")
    ax[1].set_title(f"Fig. 1b. OQPSK phase trajectory for the first {nb} random bits: each step is exactly 90 degrees "
                    f"in 4 us", fontsize=10)
    ax[1].legend(fontsize=8, loc="best")
    ax[1].grid(True, color="black", ls=":", lw=0.5)
    fig.tight_layout()
    fig.savefig(os.path.join(img, "tx_oqpsk_phase.png"), dpi=150, facecolor="white")
    say(f"\nFigure: docs/img/tx_oqpsk_phase.png")

    # ---- ETSI mask, from the phase command alone (no loop, no sigma-delta noise, no phase noise)
    if "--no-etsi" not in sys.argv:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        saved = sys.argv
        import etsi_mask as em                   # imports tx_spectrum (sets sys.argv for its argparse)
        import tx_spectrum as ts
        sys.argv = saved
        bits_e = [int(b) for b in rng.integers(0, 2, 16000)]          # 8000 symbols, 320 ms
        st = np.array(bits_to_steps(bits_e))
        dec = 8                                                          # 3.125 MHz samples: the phase is smooth
        base = np.concatenate([[0], np.cumsum(st)])[:-1]
        fs = F_REF / dec
        say(f"\nETSI EN 300 220-1 masks (model/etsi_mask.py's check), the phase command alone: the PLL loop's shaping, "
            f"the sigma-delta's noise and the phase noise are NOT included")
        say(f"{'ramp':>10} {'OCW kHz':>8} {'99% OBW kHz':>12} {'OBW in OC':>9} {'P dBm':>6} {'worst margin dB':>16} "
            f"{'at kHz':>8} {'RBW':>6}")
        curves = {}
        for rsh in (0, 1, 2):
            rc = np.concatenate([[0], np.cumsum(ramp_cycles(rsh))])[1:] / ONE
            seg0 = np.concatenate([rc, np.ones(HALF - len(rc))])
            phc = (base[:, None] + st[:, None] * seg0[None, :]).ravel()
            f, s = ts.psd(np.exp(1j * phc[::dec] * np.pi / 2), fs)
            sn = s / ts.band_power(f, s, -fs / 2, fs / 2)
            for pdbm in (5, 10):
                (mg, fo, meas, rbw), obw, curve = em.check("tx", f, sn, 200e3, pdbm)
                say(f"{(L << rsh) / F_REF * 1e6:8.0f} us {200:8.0f} {obw / 1e3:12.1f} "
                    f"{'yes' if obw <= 200e3 else 'NO':>9} {pdbm:6.0f} {mg:16.1f} {fo / 1e3:8.0f} {rbw / 1e3:5.0f}k")
                if pdbm == 10:
                    curves[rsh] = curve
        fig, ax = plt.subplots(figsize=(8, 4.5))
        for (rsh, curve), (col, ls) in zip(curves.items(), [("#1f77b4", "-"), ("#ff7f0e", "--"), ("black", "-.")]):
            ax.plot(curve[:, 0] / 1e3, curve[:, 1], ls, color=col, lw=1.3,
                    label=f"spectrum, ramp {(L << rsh) / F_REF * 1e6:.0f} us (rsh = {rsh})")
        ax.plot(curves[0][:, 0] / 1e3, curves[0][:, 2], ":", color="black", lw=1.2, label="mask, OCW 200 kHz")
        ax.set_xlim(-1000, 1000)
        ax.set_ylim(-110, 10)
        ax.set_xlabel("offset from 433.92 MHz (kHz)")
        ax.set_ylabel("dBm per 1 kHz (in the limit's RBW)")
        ax.set_title("Fig. 2. OQPSK phase command at +10 dBm against the EN 300 220-1 mask, 200 kHz channel:\n"
                     "99 % bandwidth 223 / 137 / 110 kHz for 4 / 8 / 16 us ramps (no loop, no sigma-delta or phase noise)",
                     fontsize=9)
        ax.legend(fontsize=8, handlelength=3.5)
        ax.grid(True, color="black", ls=":", lw=0.5)
        fig.tight_layout()
        fig.savefig(os.path.join(img, "tx_oqpsk_etsi.png"), dpi=150, facecolor="white")
        say("Figure: docs/img/tx_oqpsk_etsi.png")

    open(os.path.join(out, "tx_oqpsk.txt"), "w").write("\n".join(rep) + "\n")


if __name__ == "__main__":
    if "--table" in sys.argv:
        print_table()
    else:
        main()
