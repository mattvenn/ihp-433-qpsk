# OQPSK modulator through the fractional-N divider: RTL, model and checks (2027-01-01)

Work by Claude (AI) on 2027-01-01, at RTL level only, for Matt's transmitter scheme (`CLAUDE.md`, "Modulation and
channel"). Second pass the same day, at Matt's request: the ramp length and the half-symbol length are runtime settings
instead of build parameters. Nothing here is integrated into `pll_digital.v` yet, and nothing is hardened.

## What it is
- The transmitter makes offset quadrature phase-shift keying (OQPSK) by stepping the phase of the phase-locked loop
  (PLL) through its fractional-N divider. No new analog blocks.
- One extra divider count is one extra ring cycle: 360° at the ring, 90° at the 433.92 MHz output after the ÷4. A ±90°
  step is exactly ±1 extra count, that is ±65536 units of `frac` (16 fractional bits).
- Each step is a raised-cosine pulse added to the sigma-delta modulator's input word, one value per reference cycle
  (25 MHz, 40 ns), so the output phase follows a smooth sigmoid from one quadrant to the next.
- Files:
  - `model/tx_oqpsk.py`: the bit-exact Python model, table generator, figures and mask check
  - `verilog/rtl/tx_mod.v`: the register-transfer level (RTL) design
  - `verilog/test_tx/`: the cocotb tests
  - `verilog/formal/tx_mod.sby`: the formal checks
  - `verilog/sta/syn_tx.tcl`: the area synthesis

## Bit mapping
- Bits alternate I, Q, I, Q, one per half symbol: 20 µs = 500 reference cycles, so 50 kbit/s and 25 k symbols/s.
  Bit 1 is level +1.
- Quadrants: (I +, Q +) 45°, (−, +) 135°, (−, −) 225°, (+, −) 315°. After reset the state is (+, +).
- A bit equal to the current level of its rail gives no step (0).
- An I flip gives +1 count (+90°) if I and Q had the same sign before, else −1: step = +I·Q.
- A Q flip gives the opposite: step = −I·Q. For example, (+, +) to (+, −) is −90°.
- Only one rail changes per half symbol, so a step is always −1, 0 or +1 count, never 180°.
- Checked on 4000 random bits: after every half symbol the summed steps (mod 4) equal the quadrant of the (I, Q) bits.
  The counts were 1006 / 1994 / 1000 for +1 / 0 / −1.

## Ramp table
- Entries: h[k] = round(C(k+1)) − round(C(k)), with C(k) = 65536 (k/L − sin(2πk/L) / 2π) and L = 100 (4 µs).
- Because the entries are differences of one rounded cumulative curve, they sum to exactly round(C(100)) − round(C(0))
  = **65536**. The table is also exactly symmetric, h[k] = h[99 − k].
- Stored: the first half only, **50 entries × 11 bits** (0 to 1310), as logic gates (no memory macro). The first half
  sums to 32768.
- The phase after each cycle is the ideal sigmoid to within 0.49 units (0.0007° at the output).
- The peak entry, 1310 per cycle, is a frequency offset of 125 kHz at the output during a step.
- Quarter symmetry would halve the table again, but only if 2 × 65536 / L is a whole number (L = 64 or 128). With
  L = 100 it is 1310.72, so it was not used.

![Fig. 1.](../../../docs/img/tx_oqpsk_phase.png)

Fig. 1. The ramp table and the phase command for the first 16 random bits. Each step lands exactly on the next 90°
level. The dashed line is the 8 µs ramp (`rsh` = 1, the reset value).

## Where it sits: after the clock-domain crossing
- `tx_mod` runs on `sd_clk` (mod6, once per division, about 25 MHz), between `sd_xfer` and `sd_mash111`:
  `{nint_tx, frac_tx} = {nint_m, frac_m} + off`.
- The sum is 23 bits wide, so a carry or a borrow moves into `nint`. The tests cover four words next to a whole
  number: 70 + 100/65536 going down, 69 + 65500/65536 going up, 69 + 0 and 68 + 65535/65536.
- Why after the crossing:
  - The offset changes every reference cycle. The `sd_xfer` handshake takes about 5 cycles per word, so it can't carry
    it.
  - The ramp and the symbol timing must count reference cycles.
  - `sd_xfer` keeps carrying the channel word, unchanged.
- With `off` = 0 (disabled, idle, or between ramps) the word passes through unchanged (formal `a_pass`).
- Inputs `en` and `din` pass through 2-flip-flop synchronisers into `sd_clk`. The reset is `sd_rst_n`, which
  `CTRL.div_rst` also holds.
- **Legal word while transmitting: 67.02 to 123.98.** A ramp moves N by at most 0.02, and `sd_mash111` needs `nint`
  from 67 to 123. At the operating point (69.43) this is far away. Firmware must respect it: nothing clamps it.
- Enable and idle:
  - When `en` rises, the first bit clock edge comes about 3 cycles later.
  - When `en` falls, the current half symbol runs to its end, ramp included. The phase therefore always stops on the
    90° grid (formal `a_land`, cocotb `stop_mid_ramp`).
  - The I / Q state is kept, since it is the carrier's real quadrant. The next burst starts with an I bit.

## Data interface: options for Matt (not decided)
The RTL implements option 1, because it was the smallest to build and test. Changing to another option affects only
the input side of `tx_mod`.

| | Pins | How it works | For | Against |
|---|---|---|---|---|
| 1. Chip-timed: `din` in, `bclk` out (built) | 1 ui_in, 1 uo_out | the chip counts 500 reference cycles per bit; `bclk` is high for the first 10 µs; the chip takes `din` at the rising edge; the RP2350's programmable I/O (PIO) changes `din` after `bclk` falls | exact symbol timing in reference cycles; 10 µs of setup and hold; a 3-instruction PIO loop | one output pin |
| 2. RP2350-timed: `din` + bit clock in | 2 ui_in | a step starts on each synchronised bit clock edge | no output pin; the 9-bit counter goes | 40 ns of timing uncertainty from the synchroniser; the chip must reject edges closer than a ramp |
| 3. Over SPI (serial peripheral interface): a TX_DATA register and a small buffer | none | firmware writes a byte every 160 µs; the buffer crosses into `sd_clk` | no pins | all 16 addresses are in use (needs a fifth address bit, free in the frame, bits 14-12); more area (buffer, crossing, underrun flag); SPI traffic during transmission wakes the clock gates, so project-clock current flows while transmitting |
| 4. `din` only, free-running | 1 ui_in | both sides count 50 kHz from the same 25 MHz | one pin | the start must be aligned by hand; fragile |

- Enable: a spare `CTRL` bit (`CTRL[1]`, for example), or a ui_in pin if bursts must start at a precise moment.

## Runtime settings: ramp length and half symbol (second pass)
- `tx_mod` now has two settings inputs, instead of the build parameters `RSH` and `HALF`:
  - `rsh[1:0]`: the ramp length. 0 / 1 / 2 give 4 / 8 / 16 µs (100 / 200 / 400 cycles); 3 is treated as 2.
    **Reset value 1 (8 µs).**
  - `half[11:0]`: the half symbol, in reference cycles. **Reset value 500** (20 µs, 25 k symbols/s).
- Why 12 bits for `half`:
  - 250 is the 50 k symbols/s stretch.
  - 4095 is 164 µs, about 6.1 k symbols/s, slow enough for range tests.
  - 11 bits (up to 82 µs, about 12 k symbols/s) would save one flip-flop in the register and one in the counter.
- **The clamp.** The half symbol is raised to at least the ramp length + 2 (102 / 202 / 402 cycles) when it is
  captured, so a ramp always finishes inside its own half symbol. The phase therefore always lands exactly on the 90°
  grid, and `half` = 0 is legal.
  - This was chosen over holding off the next step, which would make the bit timing depend on the data.
  - For example, 50 k symbols/s (`half` = 250) runs with `rsh` 0 or 1. With `rsh` = 2 it is stretched to 402 cycles.
- **Capture.** Both settings are captured on the edge a burst starts (idle → run) and held until the burst ends. A
  change while transmitting is ignored until the next burst, so it cannot break a ramp.
  - They come from project-clock registers. They are sampled at least one `sd_clk` cycle after `en` has passed its two
    flip-flops, so they may be written on the same project-clock edge as `en` (the same register write), or earlier.
  - The only restriction: don't change them in the 2-3 `sd_clk` cycles after `en` rises.
- **Implementation.** Each entry h is spread over 2^s cycles with a 2-bit running residue instead of two multiplies.
  Cycle j adds (h + fr) >> s and keeps fr = (h + fr) mod 2^s.
  - This is exactly ((j+1)h >> s) − (jh >> s), and fr returns to 0 after each entry's last part.
  - The formal check `h_off` compares it with that formula every cycle.
  - This cut the synthesis area from 11.1k to 8.5k µm².

## Ramp length and the ETSI mask
- The mask check uses `model/etsi_mask.py`'s check on the phase command alone, over 8000 random symbols.
- **Not included:** the PLL loop's shaping, the sigma-delta's quantisation noise and the phase noise.
- **The 4 µs ramp does not fit a 200 kHz channel:** its 99 % occupied bandwidth (OBW) is 223 kHz. The mask margin
  itself is fine, at 19.9 dB at +10 dBm.
- The "about 4 µs" in the earlier phase-interpolator scheme was an RC time constant, whose transition lasts several
  time constants. A 4 µs raised cosine is much faster.
- The reset value is therefore `rsh` = 1 (8 µs).

| Ramp | `rsh` | 99 % OBW | Fits 200 kHz | Mask margin at +5 / +10 dBm |
|---|---|---|---|---|
| 4 µs | 0 | 223 kHz | no | 24.9 / 19.9 dB (at 414 kHz) |
| 8 µs | 1 | 137 kHz | yes | 31.9 / 26.9 dB (at 111 kHz) |
| 16 µs | 2 (or 3) | 111 kHz | yes | 42.8 / 37.8 dB (at 111 kHz) |

Table I. Ramp length against occupied bandwidth (model, phase command only, 25 k symbols/s).

![Fig. 2.](../../../docs/img/tx_oqpsk_etsi.png)

Fig. 2. The phase-command spectrum at +10 dBm against the 200 kHz channel mask. The 99 % bandwidth is 223, 137 and
111 kHz for the 4, 8 and 16 µs ramps.

## Where the settings could go in the register bank (options for Matt, not integrated)
- Needed: `tx_en` (1 bit), `rsh` (2 bits) and `half` (12 bits), 15 bits in all.
- All 16 addresses are in use. The spare bits are `CTRL[2:1]` and `[7]`, `DBG_SEL[7:4]` and `CNT_CTRL[7:5]`: 9 bits.

| Option | Where | For | Against |
|---|---|---|---|
| A. Spare bits + `SCRATCH` | `CTRL[7]` = `tx_en`, `CTRL[2:1]` = `rsh`; `SCRATCH` (0xF) = `half[7:0]`, `DBG_SEL[7:4]` = `half[11:8]` | no new address, no change to the SPI peripheral; `rsh` and `tx_en` in one write, the start captures both | `SCRATCH` stops being a pure scratch register (read-back still works; its reset becomes 0xF4); `half` spread over two registers; `DBG_SEL`'s spare nibble, kept for a digital debug mux, is gone |
| B. A fifth address bit | Caio's `spi_reg` has `ADDR_W` as a parameter; frame bits 14-12 are free, so bit 12 becomes the address MSB. New TX_CTRL (`tx_en`, `rsh`), TX_HALF_L, TX_HALF_H at 0x10-0x12 | clean, readable, room for the receiver's settings later (gain step, filter trim) | touches the silicon-proven peripheral's configuration and the register tests; firmware must keep bit 12 at 0 for the old registers; a bigger read mux |
| C. A coarse `half` code | e.g. `half` = 250 × (code + 1) or a 4-bit table, in `CNT_CTRL[7:5]` + `CTRL` spare bits | fits the spare bits alone | loses fine rate control for range tests; another decode |
| D. Write-only aliases on read-only addresses | writes to 0xC / 0xD (`CAL_CODE`, `N_MIN`, read-only today) set `half` | no new address | settings can't be read back; confusing map |

- With A or B, `en` and `rsh` can sit in one register and be written together: the capture timing above allows it.

## Verification
- **Model self-checks** (`tools/osic-mac python3 model/tx_oqpsk.py`):
  - the table sums to 65536 and is symmetric; the table in `tx_mod.v` matches the model's
  - the mapping, over 4000 bits
  - the cycle model, with the synchronisers, `bclk` and the capture, at (`rsh`, `half`) = (2, 500), (1, 250), (2, 100:
    clamped to 402), (3, 4095: as 2), (1, 500) and (0, 500): every step lands exactly on a multiple of 65536
  - Output: `sim/tx/results/tx_oqpsk.txt`.
- **cocotb** (`tools/osic-mac bash verilog/test_tx/check.sh`, and `SIM=verilator`). The settings are bench inputs; the
  word, `bclk` and the sigma-delta's `p` are compared with the models every cycle. 7 tests:
  - `random_bits`: 100 bits at each `rsh` 0 / 1 / 2 / 3, one after the other. The extra counts at the sigma-delta's
    output equal the summed steps within its bounded error.
  - `half_values`: (1, 250), (0, 102), (0, 101 → 102), (1, 201 → 202), (2, 50 → 402), (1, 0 → 202), (0, 4095),
    (2, 402), (3, 7 → 2, 402).
  - `settings_change`: five bursts with different settings. The inputs are changed to random values at every bit in
    the middle of each burst; the captured values must not move.
  - `carry_borrow`, `stop_mid_ramp` (each `rsh`), `reset_mid_run` (the reset restores 1 / 500), `every_pair`.
  - Results: Icarus 7/7, Verilator 7/7.
  - Mutants fail as they should: TABLE 0/7, DIR 0/7, STOP 3/7, CLAMP 5/7 (`half_values` and `settings_change` fail),
    LIVE 6/7 (`settings_change` fails).
- **Formal** (`cd verilog/formal && sby -f tx_mod.sby`, yices, about 70 s in all):
  - `prove` passes (k-induction, about 1 s), with every input free at every cycle: `rsh` and `half` may change at any
    time, mid-burst included.
  - Properties: `a_step` (each step sums to exactly ±65536, or 0), `a_land` (the phase lands on the current (I, Q)
    quadrant whenever no ramp is in flight), `a_fit` (the previous ramp has finished at each boundary), `a_idle`,
    `a_pass`, `a_range` and `a_bclk`. The helpers `h_*` are for the induction only; `h_off` and `h_fr` pin the residue
    implementation to the formula.
  - Mutants, as bounded model checks (BMC) to depth 112 with the helpers left out; the solver chooses the settings:
    - `mut_table` (one entry + 1): `a_land` at step 106
    - `mut_dir`: `a_land` at step 106
    - `mut_stop`: `a_idle` / `a_land` at step 5
    - `mut_clamp` (no ramp-length clamp): `a_land` at step 6
    - `mut_live` (`rsh` used live, not held): `a_range` at step 54
- Existing RTL and tests were not changed, so they were not re-run.

## Area (quick synthesis, typical library; `tools/osic-mac yosys -c verilog/sta/syn_tx.tcl`)

| Version | Cells | Flip-flops | Area |
|---|---|---|---|
| Runtime `rsh` + `half` (this pass) | 621 | 51 (2.5k µm²) | **8467 µm²** |
| Fixed RSH = 0 / 1 / 2 (first pass) | 382 / 449 / 530 | 32 / 32 / 31 | 4993 / 5683 / 6453 µm² |
| `sd_mash111`, for comparison | 384 | 57 | 6033 µm² |

Table II. Synthesis area of `tx_mod`.

- The runtime version is 2.8k µm² more than fixed 8 µs. About 0.9k of that is 19 more flip-flops: 14 captured settings,
  3 more counter bits and the 2-bit residue. The rest is the variable shifts, the clamp and the 12-bit counter.
- The first runtime version, with two small multiplies, was 11.1k µm²; the residue brought it to 8.5k.
- The 50 × 11 table alone is about 1.2k µm².
- The pll_digital harden grew from 24.5k µm² after synthesis to 34.9k µm² placed. The same growth puts this version at
  about 12k µm² hardened. This is an estimate; no harden was run.
- The registers in the bank (option A or B above) come on top: about 15 more flip-flops, around 0.7-1k µm².

## Limits and open items (at the time of writing)
- Not integrated into `pll_digital.v`. It needs:
  - 2 new ports (`din`, `bclk`)
  - the settings and the enable in the register bank (Matt's choice above)
  - `tx_mod` placed between `u_xfer` and `u_sd`
- Static timing analysis (STA) was not re-run. The path into `p` becomes the `off` flip-flop → 23-bit adder → the
  sigma-delta's three 16-bit adders, still within one division (at least 36.8 ns). The longest path inside `tx_mod`
  (`cnt` → table → residue add → shift → negate → `off`) should also be checked.
- No clock gate on `tx_mod`: while idle its flip-flops are clocked at the reference rate, as the sigma-delta is.
- The spectrum ignores the loop.
- The 50 k symbols/s stretch (`half` = 250) does not fit a 200 kHz channel on this route, checked by the same method
  (`build/tx/obw50k.py`, untracked):
  - `rsh` = 1 gives a 99 % bandwidth of 222 kHz (mask margin 24.3 dB at +10 dBm); in a 300 kHz channel the margin is
    37.2 dB.
  - `rsh` = 0 gives 275 kHz.
  - This matches "50 k symbols/s is tight on this route" in `CLAUDE.md`.
