# SPI register map (draft, 2026-12-25)

Draft by Claude, from Matt's decisions of 2026-12-25; every "to confirm" item decided by Matt on 2026-12-30.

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
| 0x4 | `CTRL` | R/W | [0] `sd_o2`, [3] `div_rst`, [4] `cp_off`, [6:5] `icp_trim`; [2:1], [7] spare | 0x40 | `icp_trim` (Matt, 2026-12-30): I_cp × 0.86 / 0.95 / 1.05 / 1.16 for 0-3, reset 2; firmware sets it from one start-up counter reading of the ring at a fixed coarse code with Vctrl held, which shows the resistor corner (`sim/cp/results/icp_trim.txt`; not in the RTL yet, whose CTRL still resets to 0x00). `sd_o2` = 1: second-order MASH (stage 3's carry ignored, N 68-71 at the operating point) for bench comparison; 0: third order (66-73). **Matt (2026-12-30): kept as one bit; `sd_en` dropped** (frac = 0 already gives exact integer-N, proved in `verilog/formal/sd_mash111.sby`). Third order has the better ETSI margin in the model (5.5 against 2.5 dB at +5 dBm, 200 kHz channel); second order's smaller steps may fold less noise through the charge pump. Brought into the sigma-delta's clock by 2 flip-flops; a change mid-run keeps the average exact. `div_rst`: holds the accumulators (a new word can still be loaded). `cp_off`: charge pump off (open loop) |
| 0x5 | `COARSE` | R/W | [5:0] code, [6] `cal_man`, [7] `cal_go` | 32 for now. **Matt (2026-12-30): the middle of the final code range, chosen after the DAC's always-on base is sized at the floorplan** | coarse DAC code (6 bits, about 11 MHz each). `cal_man` = 1: use the written code; `cal_go`: start the automatic calibration |
| 0x6 | `DBG_SEL` | R/W | [3:0] analog debug mux, [7:4] spare (kept for a digital debug mux if uo pins run short) | 0x00 | see "Debug" below; one analog source at a time |
| 0x7 | `CNT_CTRL` | R/W | [2:0] `gate`, [3] `start`, [4] `src`, [7:5] spare | 0x00 | frequency counter (below): counts source 0 (mod1, the divider output) or source 1 (`cnt_in_b`, a ring-derived clock still to be decided) over 2^(gate + 8) project-clock cycles. `start` is a self-clearing strobe and always reads 0, so a read-modify-write of `gate` or `src` never starts or restarts a measurement; busy is `STATUS[6]`. **Matt (2026-12-30): a start while busy restarts** (the running measurement is abandoned and a new one begins with the `gate` and `src` just written; `result` keeps the last completed count) |
| 0x8 | `ID` | R | | 0xA1 | design ID and version, to prove the SPI link before anything else |
| 0x9 | `STATUS` | R | [0] lock, [1] lock lost (sticky), [2] cal busy, [3] cal done, [4] `pending`, [5] N out of range (sticky), [6] `cnt_busy`, [7] `cnt_done` (**Matt 2026-12-30: fine for now**; lock, lock lost, N out of range and the cal bits tied to 0 until built) | | the sticky bits clear by **writing 1** to them (Caio's `spi_reg` gives no read strobe, and a read lost on the wire would also lose the event). **Matt (2026-12-30): write 1 to clear** |
| 0xA | `CNT_L` | R | count[7:0] | 0x00 | frequency counter result, held from the end of one measurement to the end of the next |
| 0xB | `CNT_H` | R | count[15:8] | 0x00 | |
| 0xC | `CAL_CODE` | R | [5:0] | | the coarse code the calibration chose |
| 0xD | `N_MIN` | R | [6:0] | | smallest N the sigma-delta has sent since the last read (sticky) |
| 0xE | `N_MAX` | R | [6:0] | | largest N since the last read (sticky) |
| 0xF | `SCRATCH` | R/W | [7:0] | 0x00 | read-back test of the SPI link |

## Frequency counter (built 2026-12-26, Claude; `verilog/rtl/freq_cnt.v`, `cnt_clkmux.v`)
For debug and, later, the coarse calibration: with the loop open (`CTRL.cp_off`) and a manual coarse code it measures
the ring at each code. Example: a 25 MHz input over gate 0 (256 cycles, 10.24 µs) gives 256 counts; over gate 7 (32768
cycles, 1.31 ms) 32768. A ring at 1.6 GHz ÷ 64 = 25 MHz over gate 2 (41 µs) gives 1024 counts, 1 count = about 1.6 MHz of ring.

| `gate` | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| cycles (2^(gate + 8)) | 256 | 512 | 1024 | 2048 | 4096 | 8192 | 16384 | 32768 |
| at a 25 MHz project clock | 10.24 µs | 20.48 µs | 41 µs | 82 µs | 164 µs | 328 µs | 655 µs | 1.31 ms |

- **Use:** write `CNT_CTRL` with `start` = 1 and the gate and source in the same write; poll `STATUS` until `cnt_done`
  = 1; read `CNT_L` then `CNT_H`. `cnt_busy` is 1 from the start to the result; `cnt_done` is 1 from the result to the
  next start (STATUS[7:6], confirmed 2026-12-30).
- **How it works:** the counter runs on the counted clock itself. The gate is a flip-flop on the project clock, passed
  into the counter's clock through 2 flip-flops. When the gate ends, the project-clock side waits until the counter's
  own copy of the gate has come back low (again through 2 flip-flops): the counter has then stopped, and its 16 bits are
  copied into the result register in one go. The 16-bit value never crosses while it is changing, and is never
  synchronised bit by bit.
- **No tearing:** the result register is on the project clock and changes only when a measurement ends, so `CNT_L`
  and `CNT_H` read while a new measurement runs still give the previous result. A torn pair is possible only if a
  measurement *ends* between the two reads (start one after reading both).
- **Source switching:** the source (`src`) and the gate length are taken at `start`; writing `CNT_CTRL` while busy
  without `start` does not change a running measurement; with `start` it restarts it (2026-12-30). Between measurements the counter side is held in reset (asynchronous),
  and the clock mux (one kept `sg13g2_mux2_1`) switches one project-clock cycle before that reset is released through
  a 2-flip-flop reset synchroniser. A runt pulse from the switch therefore lands on flip-flops held in reset and can't
  upset the count.
- **Accuracy:** count = f_in × gate time within ±1 for inputs from about 4 MHz to over 27 MHz (the reset release takes
  2 input edges within 15 project-clock cycles before the gate). It saturates at 0xFFFF instead of wrapping (reached
  only above about 50 MHz at gate 7).
- **Stopped input** (ring not running): if the counter hasn't answered 64 cycles (2.6 µs) after the gate, the
  measurement ends with count 0 and `cnt_done` = 1, so busy can't stick (**Matt 2026-12-30: count 0, no separate
  error bit**). Inputs below about 4 MHz are outside the range above: they may read low, or 0.
- **For the calibration (still to write):** the same interface inside the chip: a one-cycle `start` with `gate_sel`
  and `src_sel`, then `busy`, `done` and the 16-bit `result` (`pll_digital.v`: `cal_cnt_start`, tied to 0 for now).
- **To decide (Matt):** what `cnt_in_b` is (a ring-derived clock of at most about 27 MHz); whether `CNT_CTRL[7:5]`
  should carry anything; the gate range (256-32768 cycles as drafted).

## Debug: make the chip debuggable if it doesn't work (Matt, 2026-12-25)
**Rule: there should be enough debug registers and outputs to find out what's wrong if the design doesn't work in
silicon.** Each item below lets one block be checked on its own:
- **The SPI link first:** `ID` and `SCRATCH` (write, read back).
- **The ring and divider without the loop:** `cp_off` = 1, a manual coarse code, and the frequency counter
  measures the divider output against the reference. That gives the ring frequency at every code (a coarse-DAC
  sweep), with no lock needed.
- **The sigma-delta on its own:** `sd_en` = 0 gives integer-N (no fractional part) to separate fractional problems
  from loop problems. `sd_o2` (CTRL[0]) to compare MASH orders. `N_MIN` / `N_MAX` show it stays inside 66-73.
- **The loop:** a lock bit plus a sticky "lock lost" bit; the calibration's result in `CAL_CODE`.
- **Signals out to pins (Matt, 2026-12-30): dedicated uo pins for now**: mod1 (the PFD's divider input), the reference
  as the PFD sees it, PFD up, PFD down, mod6 (the sigma-delta clock): 5 uo pins. All are 25 MHz or slower. For a chip
  that won't lock, up / dn are the most telling: the phase error is then many ns, so one of them is a wide pulse
  every cycle showing which way the PFD pushes; in lock they are about 0.4-2 ns (reset pulse plus the sigma-delta's
  dither) and the pad may smear them, but an average still shows a lasting UP / DN imbalance. **If uo pins run short
  (TX / RX), these five are good to group** behind one pin selected by `DBG_SEL[7:4]`. To ask the Tiny Tapeout team:
  the IHP output path's usable speed (not known here).
- **Analog debug mux** (`DBG_SEL[3:0]`, to an analog pin). **Matt (2026-12-30): Vctrl, the ring's vg, bias B's output;
  not the replica** (5 pF on pb or rep would pull down a replica-loop pole and could make it oscillate; rep's 37-41 fF
  wire is already its second pole). A UP / DN mismatch shows instead as unequal up / dn pulses on the digital debug pins,
  and in Vctrl against the simulation. `DBG_SEL[3:0]` leaves 12 more codes for the TX and RX debug nodes later. The load
  that matters is the off state (about 5 fF per transmission gate, switch next to its node); on, a node sees about 5 pF
  (15 pF with a scope probe) behind 1-5 kΩ, plus nA of pad leakage. The switch passes both ways, so a node can also be
  forced from the bench (with the loop open, `CTRL.cp_off`). Keep the mux on low-impedance nodes, or behind a debug-only switch
  (mixed-signal skill: nA of pad leakage on a MΩ node is mV).
- **Not yet decided:** a lock detector design, the calibration's algorithm, which uo pins the five debug signals use.
