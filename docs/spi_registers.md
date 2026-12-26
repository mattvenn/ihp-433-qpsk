# SPI register map (draft, 2026-12-25)

Draft by Claude, from Matt's decisions of 2026-12-25. Everything marked **to confirm** still needs his decision.

## Interface
- Caio Alonso's silicon-proven SPI peripheral (from `calonso88/tt07_alu_74181`; on the Tiny Tapeout silicon-proven
  list through TT07 and TTGF0P2), running on the project clock with SCK, CS_n and MOSI synchronised.
  **Built (2026-12-26, Claude):** his `spi_reg.sv` and helpers copied unchanged into `verilog/rtl/spi/`, mode 0 fixed;
  our own register bank `verilog/rtl/pll_regs.v` in place of his `spi_wrapper.sv`, which resets every register to 0
  and lands writes to 0x8-0xF on 0x0-0x7 (a write to `STATUS` would overwrite `FRAC_H`). Top: `verilog/rtl/pll_digital.v`.
- Pins: the Tiny Tapeout standard, uio[0..3] = CS_n, MOSI, MISO, SCK. The RP2350 drives them from PIO or software SPI.
- Frames: 16 bits, MSB first. Bit 15 = 1 for a write, 0 for a read; bits 11-8 the address; bits 7-0 the data.
  8-bit registers, 16 addresses.
- SCK at most the project clock / 20 (the rate the peripheral was tested at).

## Getting a new frequency word to the sigma-delta
- frac (16 bits) and nint (7 bits) are written into holding registers on the project clock.
- A write to `NINT` or `FRAC_L_GO` copies the whole word {nint, frac} into the sigma-delta in one go: a channel change
  across a whole number can't tear.
- The copy crosses into the sigma-delta's clock (mod6, once per division, about 25 MHz) through a handshake: a toggle
  bit through 2 flip-flops in the mod6 domain, then the copy. The holding registers must not change for about 3 mod6
  cycles (120 ns) after the copy write. One SPI frame lasts at least 16 × 20 project-clock cycles (12.8 µs at 25 MHz),
  so back-to-back frames can't break this.
- `STATUS.pending` reads 1 until the copy has been made.

## Map

| Addr | Name | R/W | Bits | Reset | What it does |
|---|---|---|---|---|---|
| 0x0 | `FRAC_L` | R/W | frac[7:0] | 0x5D | holding register |
| 0x1 | `FRAC_H` | R/W | frac[15:8] | 0x6D | holding register (0x6D5D = 27997: N = 69.4272, 433.92 MHz from 25 MHz) |
| 0x2 | `NINT` | R/W | [6:0] nint | 69 | holding register; **a write copies {nint, frac} into the sigma-delta** |
| 0x3 | `FRAC_L_GO` | W | frac[7:0] | - | writes `FRAC_L` and copies, for fast fine steps (one frame) |
| 0x4 | `CTRL` | R/W | [0] `sd_en`, [2:1] `sd_order`, [3] `div_rst`, [4] `cp_off`, [7:5] spare | 0x07 | `sd_en` = 0: integer-N (p = nint − 64, no dither). `sd_order` 1-3: MASH order (**to confirm**: 2 was 5.5 dB quieter at 10 MHz). `div_rst`: holds the sigma-delta in reset. `cp_off`: charge pump off (open loop). **Built so far:** `div_rst` (holds only the accumulators; a new word can still be loaded) and the stored bits; `sd_en` / `sd_order` are not wired: frac = 0 already gives integer-N exactly (proved, `verilog/formal/sd_mash111.sby`), and other orders need another modulator (**to confirm**: drop them?) |
| 0x5 | `COARSE` | R/W | [5:0] code, [6] `cal_man`, [7] `cal_go` | 32 (mid-range; **to confirm**) | coarse DAC code (6 bits, about 11 MHz each). `cal_man` = 1: use the written code; `cal_go`: start the automatic calibration |
| 0x6 | `DBG_SEL` | R/W | [3:0] analog debug mux, [7:4] digital debug out | 0x00 | see "Debug" below; one analog source at a time |
| 0x7 | `CNT_CTRL` | R/W | [2:0] gate length, [3] start, [4] source | 0x00 | frequency counter: counts the divider output (mod1) or the ring ÷ 64 over 2^(gate + 8) reference cycles |
| 0x8 | `ID` | R | | 0xA1 | design ID and version, to prove the SPI link before anything else |
| 0x9 | `STATUS` | R | [0] lock, [1] lock lost (sticky), [2] cal busy, [3] cal done, [4] `pending`, [5] N out of range (sticky), [7:6] spare | | the sticky bits clear by **writing 1** to them (Caio's `spi_reg` gives no read strobe, and a read lost on the wire would also lose the event); **to confirm** |
| 0xA | `CNT_L` | R | count[7:0] | | frequency counter result |
| 0xB | `CNT_H` | R | count[15:8] | | |
| 0xC | `CAL_CODE` | R | [5:0] | | the coarse code the calibration chose |
| 0xD | `N_MIN` | R | [6:0] | | smallest N the sigma-delta has sent since the last read (sticky) |
| 0xE | `N_MAX` | R | [6:0] | | largest N since the last read (sticky) |
| 0xF | `SCRATCH` | R/W | [7:0] | 0x00 | read-back test of the SPI link |

## Debug: make the chip debuggable if it doesn't work (Matt, 2026-12-25)
**Rule: there should be enough debug registers and outputs to find out what's wrong if the design doesn't work in
silicon.** Each item below lets one block be checked on its own:
- **The SPI link first:** `ID` and `SCRATCH` (write, read back).
- **The ring and divider without the loop:** `cp_off` = 1, a manual coarse code, and the frequency counter
  measures the divider output against the reference. That gives the ring frequency at every code (a coarse-DAC
  sweep), with no lock needed.
- **The sigma-delta on its own:** `sd_en` = 0 gives integer-N (no fractional part) to separate fractional problems
  from loop problems. `sd_order` to compare MASH orders. `N_MIN` / `N_MAX` show it stays inside 66-73.
- **The loop:** a lock bit plus a sticky "lock lost" bit; the calibration's result in `CAL_CODE`.
- **Signals out to pins** (`DBG_SEL[7:4]`, on uo pins, **to confirm** which): mod1 (the PFD's divider input), the reference
  as the PFD sees it, PFD up / down, mod6 (the sigma-delta clock). All are 25 MHz pulses or slower, fine for the TT
  output pads and a scope.
- **Analog debug mux** (`DBG_SEL[3:0]`, to an analog pin, **to confirm** the list): Vctrl, the ring's vg, the bias
  reference output, the charge pump replica. Keep the mux on low-impedance nodes, or behind a debug-only switch
  (mixed-signal skill: nA of pad leakage on a MΩ node is mV).
- **Not yet decided:** a lock detector design, the calibration's algorithm, which uo pins are free.
