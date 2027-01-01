# Status (2026-12-22)

Pick up from here. The decisions are in `CLAUDE.md`, the simulation write-up in `docs/vco_results.md`, every check
with its run command in `docs/verification.md`.

## Latest (2027-01-01): whole-radio plan and area
- **Aim: the whole radio in 10 tiles (5×2, about 330k µm²)**, 10 tiles reserved on IHP 27a (Matt). Track area per block:
  PLL 84k (laid out), digital 54k at 80 % use, regulator 7k, TX 18-33k (level shifter, driver, VAPWR decap, TX digital),
  RX about 55-66k (the active-RC complex filter with MOM caps alone about 42-48k), decap 13-34k, +15-25 % wiring:
  **about 250-358k µm², 76-108 %** (rough estimates except the PLL; updated 2027-01-01 after the filter choice).
- **TX (Matt):** offset QPSK by ±1-count phase steps through the fractional-N divider, raised-cosine ramps from an
  on-chip table; the ÷4 + phase interpolator only if the full layout leaves room. Details in `CLAUDE.md`.
- **RX (Matt):** LNA → mixer → IF amplifier with one SPI gain step (about 50 dB before the filter) → 3-pole complex
  filter (±35 kHz, about 24 dB image rejection, resistors trimmed 2 bits against an RP2350 tone) → limiters with
  hysteresis → RP2350 PIO edge timing; blocking accepted. The ADC receiver is the fallback. Details in `CLAUDE.md`.
- **TX digital at RTL (a Claude subagent):** `verilog/rtl/tx_mod.v` + `model/tx_oqpsk.py` + cocotb (`verilog/test_tx`) +
  formal (`verilog/formal/tx_mod.sby`), not integrated. Runtime ramp 4 / 8 / 16 µs (reset 8) and 12-bit half symbol
  (reset 500): synth 8.5k µm² (about 12k hardened) against 5.7k for a fixed 8 µs. **Left open (Matt): runtime or fixed;**
  register placement (options in `sim/tx/results/tx_mod_summary.md`), data interface and pins, clock gate, phase across
  bursts, differential encoding, a closed-loop ramp check at the corners. 50 k symbols/s needs a 300 kHz channel.
- **Level shifter first cut (Matt's sizes, `sim/tx/ls_first.py`):** full swing at ss / tt / ff, output duty 48.6-52.9 %,
  delay 1.6-2.0 ns; the latch node undershoots to −0.25 V (to explain). VAPWR assumed exactly 3.3 V.
- **TX chain first cut (`sim/tx/tx_chain.py`):** level shifter → Claude's taper → Matt's 39/162 µm output inverter →
  TT analog switch (transistor level) → pin 2.0 pF (estimate) → board L-match (the pin C is its shunt C, 51 nH series,
  1 nF DC block, ideal parts) → 50 Ω: **4.7-6.0 dBm** over corners and crossed rails, VAPWR 7.8-12.3 mW (32-38 %
  efficient); **H2 −17 to −24 dBc** (duty 43-49 % into the last stage), H3 −24 to −31 dBc at the antenna, before any board
  filter. **Skew re-tuned (S1 N 1.4 / P 4 µm, lowest H2 at tt): H2 −29 to −46 dBc (worst ss with high VAPWR), 5.2-6.1 dBm.**
  The taper (S2 4/16, S3 12/48 µm) is Claude's, not yet reviewed by Matt. Next: the board filter against the ETSI limits.
- **Analog pin path: no data yet (first CMOS5L run).** Matt (2027-01-01) asked the team for VNA S11, 100 MHz-1 GHz, 50 Ω
  at the board, on TTIHP 0p3 `tt_um_htfab_r2r_dac` ua[0] (about 20 kΩ, near open): switch on, switch off, and board only
  (.s1p files). Then fit R-L-C and replace the 2.0 pF guess in `sim/tx/tx_chain.py`. Until then the TX numbers are ±2 dB,
  and H2 should be taken as about −25 to −30 dBc (the skew's null is sharp).

## 2026-12-31
- **Receiver (planning):** low IF of 50 kHz and about 25 dB of image rejection (Matt; `CLAUDE.md`). The RP2350 ADC
  research (a Claude agent, from the RP2350 datasheet and the tt-demo-pcb schematic; Pico 2 datasheet §5.3):
  - **The demo board's ua[] analog pins don't reach an RP2350 ADC input.** They go to header J13 (each through a
    0.25 pF TVS diode); ADC1-5 (GPIO41-45) are on header J12. So we need jumper wires or a small adapter board, which
    could also carry the anti-alias filter. ADC0 is uo_out[7] (digital, with a 7-segment LED on it).
  - **I and Q are sampled 2.000 µs apart:** one 12-bit successive-approximation ADC in round-robin, 96 clocks at
    48 MHz. That is 36° at 50 kHz and 80° at 111 kHz, so we need a half-sample delay in software.
  - **250 kS/s per channel is the ceiling** (the ADC clock must be 48 MHz). With a 50 kHz IF, the neighbouring channel
    200 kHz above folds to 0 Hz and the one 200 kHz below to +100 kHz. So the on-chip filter must reject adjacent
    channels before the ADC, with little room between 111 and 139 kHz. Revisit the IF and the LO side for this.
  - **The ADC reference is the board's unfiltered 3.3 V rail**; a 1.2 V swing loses about 1.5 bits. About 9.2
    effective bits; the RP2040's missing-code faults are fixed. The about 1 pF sampling capacitor alternates between I
    and Q, so keep the source impedance low (a few kΩ).
- **Extracted lock with the real bias, the 4 µm relayout and the extracted Cc_r** (`sim/pll/results/pexlock2_*.txt`,
  `pexlock2_summary.txt/.png`):
  - tt: lock 37 ns, 3.84° rms, Vctrl 0.76 V. ff: lock 854 ns, 4.26° rms, Vctrl 0.66 V. Both as with the ideal bias.
  - UP / DN on-time difference unchanged: tt 0.143 ns (0.141 before), ff −0.013 ns (0.026 before).
  - **ss did not lock in 3 µs.** The cause was the testbench: divider cells 4-6 had no initial condition, so ngspice's
    operating point picked their bistable state, and the netlist change flipped the pick (q4 1, q6 0, mo6 1).
    The first divider edge came 23 ns early (5.2 ns), the PFD saw the divider 26 ns early and Vctrl went to the floor
    (ring 1729.2 MHz). It was still pulling in, at only 0.15 ns per cycle (`build/startdiag/`, 60 ns old / new start
    runs).
  - On a chip the start state is random, so pull-in from a bad start at ss could take about 10 µs (fine for a radio).
  - **Fix:** `sim/pll/lock.py` now pins q4 / q5 / q6, mo4-mo6 and the cells 4-6 hold nodes (the hold nodes in the
    schematic only: the extraction doesn't name them). The ss rerun is not done yet; watch its start live (`NG_LIVE`,
    `lock_peek.py`).

## 2026-12-30
- **Full PLL locks on the extracted layout at tt / ff / ss** (every block C-only extracted, ideal wires between
  blocks, ideal charge-pump bias sources and Cc_r; 3 µs each, PR #1's timestep fix `TSD = 0.801e-9`): Vctrl
  0.79 / 0.68 / 0.64 V, divider phase rms 0.43-0.46 ns as the schematic (`sim/pll/results/pexlock_*.txt`,
  `docs/img/pexlock_summary.png`). The "lock" column's 1.5 ns test is coarse: tt and ff only settle to a few degrees at
  the carrier by about 1.9 µs.
- **Ring phase from those runs** (`sim/pll/diag/ring_pn.py`, `docs/img/pexlock_ring_pn.png`): 1.7 / 1.9 / 2.5° rms at
  the carrier over 2-3 µs (ss / tt / ff); spectrum at or a few dB under the model's sigma-delta term at 2-10 MHz.
  No device noise in the transient; 1 MHz bins.
- **Cc_r (Matt):** NMOS, gate on pb, W 5 / L 2 µm × 480 (20 pF at ss); phase margin 58.5° at ss, 90-99° elsewhere
  (`sim/cp/results/osc_check_ccr_nmos.txt`). To lay out.
- **Relayout after Matt's review (2026-12-30, layout agents):** PFD 881 → 870 µm² (from 3 180), charge pump
  19 963 → 14 276 µm², pfd_cp 24 728 → 16 815 µm², bias B 7 014 → 5 224, fine leg 501 → 94, ring + DAC 25 726 →
  23 292 µm²; new cell **cc_r** (NMOS, 240 × 10/2 µm, Matt: 10 µm fingers) 193.7 × 41.5 µm, replica phase margin 60.4°
  at ss extracted. All DRC / LVS / mutation / extraction clean; block results unchanged (`layout/*_notes.md`).
- **PFD reset (Matt): no reset-delay inverters (`--rinv 0`)**; extracted tt reset pulse 504 → 409 ps (schematic 311,
  the cells' own parasitics 361); static charge −0.85 fC, turn-off skew −5.6 ps (left: about 0.5 fC).
- **Order (Matt, 2026-12-30): the floorplan comes after the TX and RX are designed** (Cc_r placement, the vctrl pin, the
  debug pins and the DAC base all wait for it).
- **Digital supply ripple (2026-12-30, agents; `sim/supply/results/summary.txt`, `verilog/harden/results.md`):** locked
  state, the hardened macro draws 469 µA, 18.8 pC per 40 ns cycle (synthesis alone 8.2 pC: the clock trees are 286 of
  563 µW; the PDK liberty double-counts flop internal power in OpenSTA and OpenROAD, fixed copy `lib_nodefault.py`).
  ±25 MHz spurs pass (−36 dBm); the +50 MHz spur (484 MHz) fails by 3-7 dB if ETSI's −54 dBm broadcast-band limit
  applies (to confirm). **Matt: clock-gate the idle registers, as the FSK radio** (`tx_cg`, its four integrated clock
  gates: SPI / registers while CS is low + 2 cycles; IHP cell `sg13g2_lgcp_1`).
  **Clock gating done (agent, `verilog/harden/results.md` Results 6-8):** locked 563 → 275 µW, 18.8 → 9.2 pC per cycle
  (7.1 pC of it the sigma-delta); outputs identical cycle for cycle (`verilog/test_cg`, 132 k cycles), all tests /
  formal / STA pass. **Matt: yes to the exact SPI rule, the counter mux, buf_2 / buf_4 and gating the sigma-delta
  word** (Result 9): **207 µW, 6.9 pC per cycle**. +50 MHz: case b +0.1 dB, +100 MHz −0.5 dB; c (1 nF at the ring)
  passes all; 5.9 pC left is the sigma-delta's own switching. **But the ring's supply sensitivity rises with frequency** (agent, `sim/reg/`): 501 MHz/V at DC, 862 / 1451 /
  2526 at 25 / 50 / 100 MHz (vg's 0.7 pF charges through the ring), so `pdn_ripple.py` (563 MHz/V) underestimates by
  4-14 dB: case b really fails by up to 15.7 dB. **Example regulator from VAPWR** (hv NMOS follower, OTA, ring PMOS rail
  only, about 7 300 µm², +0.44 mW): worst spur margin −17.5 → +26.2 dB; adds 0.26° rms; ground carries 32-45 % of the
  ripple, rejected 35-45 dB if the regulator's ground is the ring's. Matt to decide (9 items in the study).
  **ETSI EN 300 220-1 V3: −54 dBm (100 kHz) in 470-694 MHz** in operation (−36 dBm elsewhere below 1 GHz; TI SWRA670 and
  a V2-V3 summary; V3 table itself still to read): carrier +50 / 75 / 100 MHz falls in it. **Board filter (Matt,
  2026-12-30): a passive LC only, no SAW**, so the chip itself must meet −54 dBm at +50 / 75 / 100 MHz (a low-pass gives
  a few dB there at most). To do: add the band and those offsets to `model/pn_mask.py` (reference spurs too).
- **SPI map decided** (`docs/spi_registers.md`): `CTRL[0]` second-order switch (built, tested, proved), counter start
  restarts, write-1-to-clear, debug: 5 dedicated uo pins, analog Vctrl / vg / bias B.
- **Charge-pump bias (Matt, 2026-12-30), started:** I_cp (= I_nref, the only source of the five that sets the loop:
  bandwidth in proportion, phase margin flat, `build/coach/icp`) from **a third output on bias B, 8 PTAT + 8 CTAT
  fingers (2/4 µm), sending about 16 µA down a wire into a local NMOS diode MNR of 8 fingers (2/1 µm) beside the
  charge pump; MNS (80) mirrors it ×10**. The mix keeps bias B's corner cancelling; its deliberate ring-matching drift
  is 1.5 % over 20-40 °C. Mismatch of the chain (`sim/cp/cp_bias_mc.py`, 200 chips, tt): σ 1.7 % (8 fingers) against
  2.5 % (4) and 3.4 % (2); with rppd's ±10 % the bandwidth stays within about ±15 % of 1 MHz. Fingers give 1.0 µA
  (I_cp 160 µA): **9 + 9 fingers (about 180 µA)**. **3.3 V side (Matt, option A):** a second bias B output, 8 + 8
  fingers (16 µA), into a new hv NMOS diode (8 × 2/1 µm, 2 µA a finger): MS 25 (50 µA), MS_r 100 (200 µA), and hv
  NMOS sinks of 20 (40 µA) and 1 (2 µA) out of MTR / MTR_r; MSR, MSR_r and the five ideal sources removed; reference
  current 470 → about 64 µA. Replica phase margin with bias B's corner tilt: 58.1° worst (ss 1.16 V 20 °C), 92° tt / ff
  (`sim/cp/results/osc_check_isink_r.txt`; 80 µA in MS_r would give 5°). **Loop-gain spread found (2026-12-30):** I_cp
  (bias B, about R^−1.3) and the fine leg's gm (R^−0.6) fall with rppd, the loop filter's R (rppd) rises: bandwidth
  0.84-1.17 MHz over 9 MOS × resistor corners, phase margin 60° (`sim/cp/results/loop_gain_corners.txt`,
  `icp_trim.txt`). **Matt: a 2-bit I_cp trim** (MNS finger groups, ×0.86 / 0.95 / 1.05 / 1.16), set by firmware from
  one start-up counter reading of the ring at a fixed code with Vctrl held (bandwidth ≈ f^1.08, residual −4 / +6 %):
  0.93-1.11 MHz before mismatch; `CTRL[6:5]`, reset 2 (×1.05). Chip + RP2350 only, no bench gear (Matt). **Trim on both
  sinks (Matt, option B):** MNS 68 + 8 + 16, MNSr 17 + 2 + 4 on the same bits (exactly ¼): UP / DN match < 0.05 % at
  every code (×0.85 / 0.95 / 1.05 / 1.15). **Mirror lengths (Matt, option 2): MNR / MNS / MNSr and MHR / MS / MS_r / MTS
  / MTS_r to L = 4 µm** (2 µm fingers): channel-length modulation made the sinks run high (tails +17 / +21 %, I_cp +14 %);
  about 2 200 µm² of gate in all. Result (`sim/cp/results/cp_bias_real.txt`): I_cp ×1.14 → ×1.04 of its ratio at tt
  (196.7 µA at code 2), tails ×1.19-1.24 → ×1.03-1.05; hv_ref −3 % at ss 1.16 V (CTAT finger 17-24 mV out of
  saturation). Cost: replica phase margin 57.7 → 50.5° worst (ss): MNSr's r_o (38 → 94 kΩ) pulls the replica stack's pole
  22 → 16 MHz. **Fix (Matt): Cc_r 20 → 30 pF** (63.6° ss / 77.3° tt). **Relaid out (agent, first cut, choices for
  Matt in the notes):** charge_pump 28 437 µm² (was 14 276), pfd_cp 32 851, bias_b 7 867, cc_r 12 011; DRC / antenna /
  LVS clean with mutants; extracted I_cp matches to 0.06 %, UP / DN < 0.02 %; replica PM 60.1° worst but its f_u falls
  to 2.8 MHz at ff with the extracted cc_r (5.6 schematic): watch in the lock run. pex_check PASS 15 / 15. Lock run
  proposed (about 11 h at tt), not started. Next: schematic, then the charge
  pump and bias B relayout.
- **DAC base finger count** (codes moved up about 6 on the full extraction, now tt 30 / ff 29 / ss 35): **Matt: revisit at
  the final floorplan**, when the wiring is final (it would move again before then).

## Resume here (2026-12-22)
**Divider (started 2026-12-22, Matt).** Input from the ring, N ≈ 69.43 (from the ÷4 output: steps 4 × longer, sigma-delta
noise +12 dB, 11.1° against 4.0° rms; `CLAUDE.md`). Multi-modulus chain of 6 ÷2/3 cells (64-127; third-order
sigma-delta swings about 66-73; second order nearly ties on rms and is 5.5 dB quieter at 10 MHz: check against the
ETSI mask, `model/pn_mask.py`, later; the order is a Verilog choice). **First cell at 1.74 GHz must be custom:** a
standard-cell flip-flop ÷2 works at ss to 2.0 GHz (`sim/div/ff_maxfreq.py`), but a standard-cell ÷2/3 fails at
1.80 GHz at ss in ÷3 (`sim/div/div23_std.py`): no margin for layout. **Matt's TSPC ÷2/3 cell** (sketch 2026-12-22): main
TSPC flip-flop (2 PMOS-clocked + 2 NMOS-clocked stages) with D = NOR(Q, hold); hold flip-flop with a clocked
NAND(Q, ctl) first stage; 30 transistors; sizes NMOS 2 / PMOS 4 µm, stacked devices doubled, main stage 4 doubled
again. **First test (`sim/div/div23_tspc.py`, tt, 1.74 GHz, ideal clock straight onto the 8 clock gates): ÷2 and ÷3
both work, clock-to-Q 73-100 ps** (standard cell about 200). **Corners (`sim/div/results/div23_tspc_corners.txt`, `div23_tspc_ss_fine.txt`; same bench):** works at tt and ff from 1.2 to 3.2 GHz in both modes; at ss (1.14 V, 40 °C) ÷2 works to 2.7 GHz (2.8: an occasional missed cycle) and ÷3 to 2.9 GHz (3.0: divides by 4). So about 1.55 × margin over 1.74 GHz at ss, before the clock buffer and layout. Clock to Q rising / falling, ss / tt / ff, the same in ÷2 and ÷3: 128 / 100 / 80 ps and 56 / 46 / 39 ps (at ss the fall stretches to 110 ps by 2.7 GHz: the data path, not the clock, sets it there; an earlier "÷3 93 ps" was a median over mixed edges). **How it fails at ss (`--save d,a,bb,x` on the 2.8 GHz ÷2 run):** q starts falling late, ck turns S4nc off before q reaches ground and q floats at 0.22 V, so Npq is weaker, d rises 14 ps later and a 28 ps later, bb misses its ck-low window, x stays high and q fails to rise; the lateness carries from cycle to cycle. d's two edges are balanced (75 / 77 ps). **Matt (2026-12-22): leave the cell as it is, the margin is enough.** Low-frequency (leakage) end: **low risk, not simulated (Matt, 2026-12-22)**. A 5 fF node leaking 1 nA loses 0.3 V in 1.5 µs, so the clock can fall to about 330 kHz; the slowest cell of the chain sees about 27 MHz (80× margin, 8× even with 10 nA). Check once in the full-chain sim. **Modulus control (2026-12-24, Matt):** H1 becomes NAND(q, p, modin), stack ha-modin-q-p (latest input on top), NMOS 3 × 2 µm each, a third PMOS 2 × 4 µm (`cell(nand3=True)`, `div23_tspc.py --nand3`): at ss 1.16 V 40 °C ÷2 / ÷3 to 2.8 / 2.9 GHz against 2.9 / 3.0 for the old cell (−3 %, one 0.1 GHz step; Matt predicted 5 %), p = 0 blocks the swallow. **How late may mod_in be** (`sim/div/div23_modin.py`, toggle stand-in for cell 2 clocked by q, 1.74 GHz, ss): works to 300 ps after q rises, fails at 325-350 (the window closes about 450 ps after q, minus H1 + H2, both open while ck is low, about 140 ps; Matt predicted 440); 400 ps and later alternate again but probably one period late (not checked in a real chain). **Correction (same day):** the faster cell should read the slower cell's mod_out as it was before the slower cell's edge (as the explainer's model), so mod_out's edges must land after the faster cell's window, not before; the danger is an edge inside the window, or the two edges on opposite sides. **Matt (2026-12-24): cell 2 TSPC as well; mod_out = AND(d, modin) built in the cell** (d = NOR(q, hold) is high only in the last input cycle, in ÷2 and ÷3), NAND (d on top) + inverter, NMOS 0.64 µm (the standard cell's), PMOS 1.28 µm; NOR series pull-ups 8 → 10 µm (`cell(nand3=True, modout=True)`). **2-cell chain** (`sim/div/div23_chain2.py`, cell 2's modin tied high): N = 4, 5, 6, 7 exact at ss 1.16 V 40 °C (1.74, 2.0 and 2.3 GHz), tt and ff 1.23 V 20 °C; mod_out2 rises 297-337 / falls 393-417 ps after q1 at ss (why the rise near the toggle test's 325-350 ps failure band works isn't explained yet; the chain's own limit not found). **Margin** (`--delays`, an ideal delay from mod_out2 to cell 1, `sim/div/results/div23_chain2_delay.txt`): fails only when the extra delay puts mod's two edges either side of cell 1's window close (a double swallow, N + 1): tt at +50 ps, ff at +150 ps, ss none to +500. At nominal the edges sat before the close at tt / ff and after it at ss, so a band between the corners would divide by N + 1. **Fix (Matt, 2026-12-24): mod_out through a latch on the clock's falling edge** (AND, then two PMOS-clocked stages at his sizing rule, `cell(..., modlatch=True)`): mod edges then follow q1's fall, 602-606 / 646-682 ps after q1 rises at ss / tt / ff; N = 4-7 exact at all three, and with up to +600 ps of extra delay (the most swept; `div23_chain2_latch.txt`, `div23_chain2_latch_delay.txt`). Early-side margin about 230 ps at ff (estimated from the no-latch failures at 304-374 ps). With the latch: the cell alone ÷2 / ÷3 to 2.8 / 2.8 GHz at ss (`div23_tspc_latch_ss.txt`); the 2-cell chain to 2.3 GHz at ss (fails at 2.5: mod timing follows the ring period, the window close the gate delays, so they meet; 1.32 × over 1.74 GHz; `div23_chain2_latch_ss_*.txt`); sf / fs at 1.16 V 40 °C and 1.23 V 20 °C exact (`div23_chain2_latch_sffs.txt`). **6-cell chain** (`sim/div/div_chain6.py`: cells 3-6 the same logic in standard cells, dfrbp_1 / nor2 / and3 / and2 + dllrq_1 latch): **13 values of N (64, 65, 66, 68, 69, 70, 72, 73, 80, 85, 96, 106, 127: each p bit alone, the operating point, alternating, all ones) exact at ss 1.16 V 40 °C, tt and ff 1.23 V 20 °C**, 1.74 GHz, p bits static (`div_chain6_ss.txt`, `div_chain6_ttff.txt`; four ff runs started in a state with no early q6 rise, so the 4th edge fell one cycle past a 4-period run: rerun with 6 periods, all exact; whether every power-up state settles is not checked, `div_chain6_ff_rerun.txt`). About 5 min per run. sf / fs (1.16 V 40 °C and 1.23 V 20 °C; N 64, 69, 70, 85, 106, 127) all exact after the first period (fs: first period N + 1, a start-up effect), `div_chain6_sffs.txt`. Power-up from 8 random states of every cell's q and hold (N 69, tt and ff): all settle within one period (first period 64-69), `div_chain6_powerup.txt` (bench option `--states`). Still to do: the p-bit reload timing (below). **Clock buffer with the new cell 1 (`sim/div/clkbuf.py --newcell`, 1.74 GHz ÷2, rise / fall ps at ss / tt / ff): old cell 62/56, 50/45, 41/38; new cell, buffer unchanged 69/64, 57/53, 46/45; new cell, last inverter 15 % wider (`--s4 1.15`) 65/60, 53/50, 43/42; all divide in ÷2 and ÷3, duty 45-49 %, ring to ck 212-346 ps, the tap slows the ring 2.3-2.7 % (`clkbuf_base.txt`, `clkbuf_new.txt`, `clkbuf_new_s4.txt`). Matt (2026-12-25): B, the 15 % wider last inverter (a minor change before layout).** **Next:** the clock
buffer from the ring (about 48 µm of clock gate, about 100 fF); then the chain's modulus-control logic and the
sigma-delta (Verilog). Figures: `docs/img/divider_options.png`, `div23_waveforms.png`, `div23_blocks.png`,
`tspc_*.png`.

**PFD done at schematic level (Matt's design, `docs/cp_results.md` Result 6).** Standard-cell logic: per side an
edge-to-pulse (clk NAND clk through 5 `inv_1`; 3 is too short, the latch doesn't flip) into a NAND SR latch; reset
R̄ = NAND(AND of both Qs, the same through 2 `inv_1`). Driver per switch gate: an AND (PMOS gates) or OR (NMOS gates)
of the signal and its copy through 2 `inv_1` delays only the turn-off edge (make-before-break at every corner), then a
symmetric 2-stage taper, 2/4 then 7/15 µm (20 ps edge into about 50 fF). Result over tt / ss / ff, Vctrl 0.36-0.84 V:
gates cross at the rails, static charge +0.1 to −3.3 fC (spur about −70 dBc, was −62), UP / DN pulse 292 / 358 / 435
ps. **Kept (Matt):** the −3.3 fC (at Vctrl 0.84 V, not explained yet) and the 292 ps reset (target was 200 ps) are not
worth improving now: the spur is 14 dB under the MOS-leakage floor (−56 dBc); revisit after extraction.
**Pump noise checked (`docs/cp_results.md` Result 7):** simulated, it is 0.22° of the loop's 4.00° rms (under 1 %;
the generic floor assumed 0.58°), so the longer reset is harmless. **Next:** choose the next block, the loop filter's
MOS capacitors or the fractional-N divider.

**Charge pump.** Matt re-sized the dummy buffer: 40/0.45 µm pair, 40 µA tail, Cc 2 pF, now the default in
`sim/cp/cplib.py` (`docs/cp_results.md`, Result 5). It settles between pulses, which the first cut didn't: rms charge error
0.08-0.37 % (was 0.37-0.77 %) over 5 corners, phase margin 58°. Next, in this order:
1. **Replica amplifier: reviewed with Matt (2026-12-21), kept as sized.** Slow first stage (2 µA, 10 pF: slews at
   0.2 V/µs) so that the ×30 of replica gain still lands the loop crossover below the other poles; strong output stage
   (200 µA) to push pb's pole (MPS + MPSr gates, about 2-3 pF) above it. **Decisions (Matt):** the slow start-up
   (about 1.4 µs, once at power-up) is fine; the 200 µA is a possible later saving but only a few % of the power
   budget. Schematics: `docs/img/cp_schematic.png`, `cp_amp_schematic.png`, `cp_repamp_schematic.png`
   (`docs/img/gen_cp_schematic.py`).
1a. **Pump current is about 204 µA at Vctrl 0.6 V, not 178 µA**, and moves 180-210 µA across Vctrl. The replica makes
   UP follow DN's own drift (NMOS r_o). The loop tolerates it: 1.01-1.16 MHz, phase margin 60.0-59.7°. **Kept as it is (Matt,
   2026-12-21):** layout will move it anyway; revisit after extraction.
2. The buffer's offset (up to −7.9 mV): it sets the worst static spur, −72.7 dBc, about 31 dB under the ETSI limit at +5 dBm. **Accepted for now (Matt, 2026-12-21);** recheck with Monte Carlo (random offset adds to it).
2a. **PFD: done at schematic level (2026-12-22), see "Resume here" and `docs/cp_results.md` Result 6.** History: Tri-state PFD (2 DFFs + AND, reset through an inverter delay chain). Dead-zone sweep (`sim/cp/cp_deadzone.py`, `docs/img/cp_deadzone.png`, ideal 30 ps edges): no dead zone even at 50 ps (current steering), but a gain kink near zero (+10-14 % at 50 ps, +1.5-2 % at 150 ps, < 1 % at 200 ps). **Reset target (Matt): 200 ps at ff, about 260 ps at ss.** Recheck with the real PFD's edges. **Drive plan (Matt):** PDK standard cells (`sg13g2_dfrbp_1`, `and2`, inverters / `dlygate`); take only Q, make the complement with an inverter matched by a transmission gate (as the FSK TX driver), then skewed last stages so the switches make-before-break: PMOS switch gates cross low (big NMOS, small PMOS), NMOS switch gates cross high (big PMOS, small NMOS). Hardest at Vctrl 0.36 V (PMOS source about 0.45 V). Sketch `docs/img/gate_crossing.png`. **Standard-cell baseline** (`sim/cp/cp_pfd.py --corners tt,ss,ff --tag base`, unskewed last inverters, `sim/cp/results/cp_pfd_base.txt`, 7 min): reset with NO delay chain already 352 / 433 / 531 ps (ff / tt / ss), about 2 x the 200 ps target; static charge −3.4 to −8.6 fC (ideal drive: about −1.4 fC), so a reference spur up to about −62 dBc; gates cross mid-supply (0.5-0.7 V); x / y jump up to 68 / 111 mV. **Matt's direction:** a custom PFD block (edge-set latch + reset + built-in matched, skewed drivers) instead of standard cells. **Layout matching (Matt, 2026-12-27):** match the UP and DN turn-off paths (reset NAND to each driver, each taper to its switch gate) in wire length and capacitance; a turn-off skew acts like current mismatch (178 µA × 5 ps ≈ 0.9 fC each way, a spur), a turn-on skew only moves the static phase. Check the static charge on the extraction.
3. Monte Carlo of the replica against the main sources, and of the PFD paths; 20-40 °C.
4. The charge error's effect on the PLL's phase noise (sigma-delta folding).

The explainer (`docs/explainer.html`) still quotes the first cut's numbers (−74.7 dBc).

## Where the design is
- **VCO:** a 5-stage single-ended ring (NMOS 2.5/0.13 µm, PMOS 5/0.13 µm) on 1.2 V low-voltage devices, fed from
  its bottom rail vg by a current. 1.74 GHz at tt takes about 205-230 µA. **Layout matching (Matt, 2026-12-27): none needed** (stage mismatch only shifts the free-running frequency, which calibration and the loop absorb; one tap, I/Q from the ÷4).
- **Coarse tuning (Matt's sizing, checked with an ideal source):** a 30 µA always-on base plus a 6-bit current DAC
  with a 7 µA step, 30-471 µA. **Superseded by 6 bits × 1.7 µA with bias B: item 1b of the roadmap.** 1.74 GHz falls at codes 23-28 across ss / tt / ff. The step per code is about 45 MHz
  mid-range (33-70 MHz end to end).
- **Fine tuning:** a small analog current leg driven by the loop filter, sized (next steps, item 1). **Layout matching (Matt, 2026-12-27): none special**: a few % in the 10 : 1 or 1 : 1 mirror moves Kvco and the loop bandwidth by a few % and the frequency by about 0.3 MHz, which the loop absorbs.
- **Rejected:** tuning by one starving transistor's gate voltage. About 200 MHz per 10 mV, and the corners spread
  by more than 3× at the same voltage, against about ±5 % at the same current.

## Open issue: headroom at the slow corner
The DAC needs about 0.14 V on vg to stay saturated. At ss, 1.14 V and 1.74 GHz the schematic leaves 0.149 V
(9 mV spare); each 5 % of extra slowdown from layout parasitics costs about 15-17 mV (`docs/vco_results.md`,
Table VI). The earlier 0.096 V assumed 15 % on top of ss, which double counts: the 15 % is sky130 silicon against
extracted tt (about ss), and GF180 silicon came out near tt (Matt, 2026-12-09). A wider ring NMOS barely helps.
Options (Matt, 2026-12-09: 4 is out; 2 first):
1. Lower the DAC devices' saturation voltage (less overdrive, wider devices; weak inversion needs at least about
   0.1 V). Catch: higher gm/I_D means more thermal noise current at the same current (flicker falls with area).
2. **Done (2026-12-09): headroom closed by layout.** Ring layout `layout/gen/ring5.py` with each PMOS folded into two
   fingers sharing one drain: 8.5 × 9.6 µm, DRC clean, LVS match (mutation test fails as it should). Extracted with
   magic (`layout/pex.sh`), `sim/vco/ring_pex.py`: 1 % *faster* than the schematic (unfolded v1 was 2.9 % slower,
   vg 0.136 V); at ss, 1.14 V, 1.74 GHz: 216 µA, **vg 0.150 V**, the schematic's value. Folding the NMOS too costs
   about 10 mV of vg (narrow fingers), so it stays unfolded. `pre_layout` settled: keep the default 1 with magic and
   kpex (0 drops about 5.9 fF of gate overlap per node that no extractor adds back; notes in
   sim/vco/prelayout/prelayout_findings.txt). Still to add: the DAC and its wiring on vg.
3. Reduce the ring's capacitance per stage or its supply need: e.g. 3 stages instead of 5 (the ÷4 gives the
   quadrature), about 3/5 of the current at the same frequency; likely costs phase noise.
4. A different supply arrangement, after checking what Tiny Tapeout on IHP provides and the device ratings.

## Next steps
0y. **Night 2 (2026-12-26), all clean (no singular, no timestep too small, no transient op):** the sigma-delta on
   mod6 rising passes at ss / tt / ff (N 64 / 127 at 0-5 ns after mod6, 66 / 73 and 69 / 70 at 1 and 3 ns); the
   mixed-signal run (Verilator sigma-delta + transistor 6-cell chain, 60 divisions) matches the model 63 / 63 at all
   three corners. The old mod1 window is gone at ss (fails from 0.1 ns), which backs the mod6 choice. Rows in
   `docs/verification.md`.
0u. **÷4 quadrature divider (Matt, 2026-12-26):** twisted pair A, B (`sg13g2_dfrbp_1`, A.D = B̄, B.D = A; starts
   by itself from any state) plus two plain copies C (D = B) and D (D = C), all on the ring clock. **All four taps are
   Q outputs of identical cells**; loads matched with dummy D inputs; each tap into an `inv_1` buffer. ss to 2.2 GHz
   (fails 2.7, ≥ 1.26× margin), tt 2.7, ff 3.2; phases at 1.74 GHz within 0.04° of 90 / 180 / 270, duty 48.7-49.5 %
   (`sim/quad/tpair_shift.py`). Rejected: twisted-pair Q̄ taps 5-10° early (`twisted_ring_std.py`); 4-flop ring of
   `sdfbbp_1` loaded at reset, exact phases but fails 1.74 GHz at ss (`ring4_std.py`). 8 flip-flops (4 dummies).
   Still to do: the real ring clock edge and its skew to the 4 cells, the tap buffers' real load (phase interpolator).
   **Layout (Matt): symmetric clock to the 4 cells** (one driver, equal branches, cells packed close); skew budget
   6.4 ps per degree at 434 MHz, aim < 6 ps; check on the extraction. Pattern details: Matt at layout time.
0v. **Floorplanning, a new approach (Matt, 2026-12-26):** estimate each block's area first, then lay the tile out
   with Matt's floorplan tool, resizing blocks freely while keeping each one's area the same. Use that floorplan to put
   the IO pins in the right places before the first real layout.
   **First estimate (2026-12-26, `model/area_estimate.py`, from the xschem netlists, before matching):** analog
   33-47k µm² (coarse DAC 16-23k, charge pump 9-13k), digital 33-39k (23.4k of cells at 60-70 %): 67-86k, **52-68 % of
   2×2 with VAPWR** (126,801 µm²). Not yet in it: top-level routing and power trunks, decap, matching (dummies,
   common centroid), the calibration and lock-detector logic, the phase interpolator and TX driver.
0s. **Full PLL at transistor level (2026-12-26, `sim/pll/lock.py`, xschem netlist + sigma-delta RTL in d_cosim):**
   about 3.0 s of wall time per simulated ns (tt, one ngspice; 7.35 with six at once). **Bench fault found 2026-12-27
   (night 3 void):** the transient's start left vg near 0 V; its first-nanosecond step to about 0.28 V kicked the DAC
   base's filtered gate (vbbf, 1.26 MΩ × 10 pF, τ about 13 µs) up by 12 mV, so 212 instead of 177 µA reached the ring
   and then drained away: the ring drifted 8-12 MHz per µs and the loop chased it to the rail (every night 3 run, and
   the earlier code 5 / 10 / 2 sweep, which ran only 20 ns). **Fix:** vg, vbf and vbbf start at their running values
   (`sim/pll/dacstart.py`); both benches print vbbf's drift as a guard (now < 0.1 mV). **Open loop, fixed**
   (`sim/pll/results/open_loop*.txt`, Vctrl 0.64 V): about 10-12 MHz a code; 1.74 GHz at **code 24 (tt), 29 (ss 1.16 V
   40 °C), 22 (ff 1.23 V 20 °C)**, near the design's mid-range again; vg 0.28 / 0.165 / 0.39 V (ss close to the DAC's
   about 0.14 V headroom). Fine-leg gain not resolved: the 2 ps period quantisation gives 6 MHz steps (to improve).
   **On the chip:** the same kick happens when the ring starts, so calibration should wait several × 13 µs first.
   **Night 4 (Matt: tonight, `sim/rerun/jobs_night4.py`):** the six lock / acquisition runs again with these codes.
0t. **Loop-filter R (Matt, 2026-12-26): rppd 0.5 × 123 µm (62.5 kΩ typical)**, chosen for its flat temperature
   coefficient (+0.3 % over 20-40 °C against rhigh's −4.5 %) and because it tracks bias B's rppd: with Icp copied from
   B, Icp × R stays within about ±4 % over the resistor corners (`sim/lf/lf_res.py`, `lf_rscale.py`; rhigh with a
   fixed Icp: −35 / +38 % in R, bandwidth 0.74-1.27 MHz, phase margin 53.7-60°). **Icp from B: yes (Matt).** Parked (Matt): which of the charge pump's five ideal sources (I_nref 178 µA sets Icp; the amplifiers' 40 / 50 / 2 / 200 µA on VAPWR) come from B, and the copy ratio (B gives about 20.5 µA).
0w. **Loop-filter layout matching (Matt, 2026-12-27):** no matched pair; build C2 from the same unit cell as C1 (same W, L, type, orientation) so C1 / C2, which sets the phase margin, tracks the process; common centroid optional (10 % ratio error is about 1.5° of margin).
   **Loop-filter capacitors (Matt, 2026-12-26):** NMOS, gate on Vctrl, source / drain / body to the charge pump's
   ground (a cap to 3.3 V would need hv devices and put VAPWR ripple on Vctrl); fingers 2 × 5 µm; calibrate with
   Vctrl held mid-range, so in use Vctrl stays within about 0.54-0.74 V (half a 10 MHz coarse step at 50 MHz/V,
   ±0.1 V). `sim/lf/lf_moscap.py`: 11.0-12.7 fF/µm² in that band over ss / tt / ff, 20 / 40 °C (91-97 % of the
   value at 1 V; Matt predicted 90 % at 0.54 V: 91-93 %); 72 % at ss 0.34 V. Sized at 11.5 fF/µm² (Matt): **C1 810 µm²
   (81 fingers), C2 63 µm² (6 fingers)**. C1 and C2 track, so bandwidth 0.989-1.006 MHz and phase margin 59.9-60.0°
   over the spread (`sim/lf/lf_cscale.py`). Gate leakage at ff 40 °C: 133 pA/µm² at 0.74 V against 430 at 0.93 V,
   the value behind the −56 dBc spur floor. **Leakage spur redone (`sim/lf/lf_spur.py`, real gate area 873 µm²): worst in the band −67.5 dBc (ff 40 °C, 0.74 V, 116 nA), against −56.1 dBc before (0.93 V, and per-pF leakage taken from C at 0.27 V): 11.4 dB better; −57.3 dBc only if Vctrl reaches 0.93 V.** The UP / DN mismatch spur (about −61 dBc) is now the larger. Channel resistance negligible
   (adds about 1.5 % to R).
0x. **Digital part started (2026-12-26, Claude):** Caio Alonso's `spi_reg` (unchanged, `verilog/rtl/spi/`) + our
   register bank (`pll_regs.v`) + the handshake into the mod6 domain (`sd_xfer.v`) + the sigma-delta, top
   `verilog/rtl/pll_digital.v`. cocotb 7 / 7 (4 mutants fail), handshake proved by sby for any clock ratio. Synthesised:
   888 cells, 227 flip-flops, about 18,300 µm² of cells (before placement) against 127,000 µm² for 2×2 tiles. Still to
   write: calibration, lock detector, N min / max, debug outputs, the tile top (pins), STA of the
   crossing. Open for Matt: the 'to confirm' items in `docs/spi_registers.md`.
   **Frequency counter added (2026-12-26, Claude; `verilog/rtl/freq_cnt.v`, `cnt_clkmux.v`):** counts mod1 or
   `cnt_in_b` over 2^(gate + 8) project-clock cycles, result copied only once the counter has stopped; cocotb 13 / 13
   (counts within ±1 at 25.0 and 27.19 MHz), sby proved with metastable samples modelled; 65 flip-flops, 5,108 µm².
   For Matt: STATUS[7:6] = busy / done, start ignored while busy, count 0 for a stopped input, what `cnt_in_b` is.
   **Area options (2026-12-26, Claude; Matt: leave for now):** (1) drop the transfer register x, refuse holding
   writes while pending (−1,550 µm²); (2) trim unused register bits (−600-1,100); (3) W 14 / 12 (−1,080 / −2,150,
   needs a spur sweep: worst line −69 / −59 dBc against −67 at W = 16 over 4 fracs, `model/sd_width_spurs.py`);
   (4) narrower MASH stages 2-3 (−1,250); (5) latch registers (−1,500, not recommended).
0z. **Tomorrow (2026-12-26): check ngspice `option klu` on SG13** (PSP103 through OSDI): one 6-cell chain deck and one
   extracted-style deck, Sparse against KLU, same results and the speed-up. From the GF180 radio (another session's
   benchmark, mixed-signal skill): Xyce was not faster; KLU gave 3-5× on RC extraction, about 1× on model-bound jobs
   (divider chain, d_cosim). If it holds here, use it for the extracted sign-off (not with `.noise`).
0. **System model started** (`model/pll_model.py`, `model/README.md`): with the assumed numbers the PLL adds
   0.16° rms (0.3 % EVM) over the QPSK signal band and 4.25° over 1 kHz-12.5 MHz. The noise budget therefore has
   to come from out-of-channel specs not chosen yet (emissions, reciprocal mixing, spurs, settling). The reference
   is unmeasured: measure the RP2350's 25 MHz phase noise on the bench.
0a. **TX driver on 3.3 V VAPWR (Matt, 2026-12-20):** hv devices and a level shifter, about +5 dBm; keeps its 12 mA off the ring's 1.2 V supply (on the core it would move the ring about 34 MHz, more than the fine range). PLL against the ETSI mask at +5 dBm: 5.5 dB margin in a 200 kHz channel, 1.3 dB in 100 kHz (`model/pn_mask.py`).
0b. **Transmitter: offset QPSK + RC-smoothed interpolator in a 200 kHz channel (Matt, 2026-12-20)**, from the model (`model/tx_spectrum.py`, `model/README.md` Tables III-VI): offset QPSK
   from the ÷4 taps through a phase interpolator (a current-steering pair per tap, the tail current as the weight),
   each weight smoothed by an RC of about 4 µs on the tail transistor's gate, biased at about 0.4 V when off. Model:
   −57 dBc out of band with no staircase. The pad path is flat across the band (12.6 Ω CMOS5L switch, simulated); a
   board low-pass filter is needed for the harmonics. Against the ETSI EN 300 220-1 masks (`model/etsi_mask.py`): 26.6 dB of margin at +10 dBm in a
   200 kHz channel, in the model. Harmonics need a board low-pass filter (the GF180 one is still a paper design);
   the 2nd harmonic also depends on the output stage's symmetry. Power and duty-cycle rules (ERC/REC 70-03,
   EN 300 220-2) still to confirm.
1. **Fine leg complete (2026-12-12, Matt's sizing; `sim/fine/fine_leg_full.py`):** M1 NMOS 2/0.5 µm + rppd
   0.5 × 14 µm (about 7.2 kΩ, trimmed from 18.5 µm); PMOS mirror 10 : 1 from 2/0.5 µm fingers (diode 10, copy 1); NMOS mirror 1 : 1, 2/0.5 µm,
   output drain on vg. Kvco 40-48 MHz/V in the middle (lower with vg at 0.15 V: the output isn't fully saturated),
   about ±15 % over a 0.4 V window, 15.6-18.6 MHz of range (≥ 1.4 coarse steps) at ss / tt / ff; Vctrl windows
   0.34-0.93 V across corners and vg; M1 VDS ≥ 0.35 V; mirror pole 447 MHz (0.1° at a 1 MHz loop). Schematic only.
2. The coarse DAC with reference B: 6 bits of about 11 MHz (about 1.7 µA), built from 2 µm fingers; re-check the
   NMOS at that finger width (wide single fingers don't scale in the lv models).
2b. **After the fine leg: bias reference B as a schematic** (parked 2026-12-11, Matt). Gaps: no xschem schematic yet
   (netlist only, `sim/bias/biaslib.py` `ref_B`); the output interface to the new DAC (about 20 µA into its diode?);
   a real filter capacitor (MOS cap: no MIM in TT, it needs Metal5); round the summing
   copies to 2 µm fingers and re-find the null; start-up at ss / ff and 20 / 40 °C.
   **Layout matching (Matt, 2026-12-27):** MN1 / MN2 (1 : 4) as D M2 M2 M1 M2 M2 D (common centroid, dummy at each
   end), and more area against Vth mismatch (a few mV gives 10-20 % of PTAT, off the null): size it from a Monte Carlo
   of the null (big-machine queue item 2, not yet run). R1 / R2 from one unit rppd segment (same W, L, orientation;
   counts rounded, null re-found), segments interleaved in common centroid.
   **Monte Carlo of the null (2026-12-27, `sim/bias/ref_b_mc.py`, 200 chips per corner, MOS + resistor mismatch on B
   and the DAC, vg held, code 24 / 29 / 22):** mismatch adds σ 0.79 / 0.76 / 0.85 MHz (tt / ss / ff) of drift over
   20-40 °C, 4σ 3.0-3.4 MHz (σ 25-33 ppm/°C); absolute current σ 1.2-1.4 % (about 18 MHz, removed by the calibration).
   B and DAC contributions not separated. Results `sim/bias/results/ref_b_mc_*.txt`.
   **Matt is re-sizing B himself** (agent's sizes as the check). Done at tt: CTAT branch (`sim/bias/ctat_branch.py`:
   MA 20/1, R2 rppd 0.5 x 175 µm, 2.27 µA, -0.51 %/°C) and PTAT branch (`sim/bias/ptat_branch.py`: MN1 1 x 2/4,
   MN2 4 x 2/4, R1 rppd 0.5 x 96 µm, MP1/MP2 2 x 2/4; 1.76 µA, +0.39 %/°C, n2 0.61 V at 1.14 V, start-up off).
   Summing (`sim/bias/ref_b_sum.py`, CTAT mirror re-sized to 2 x 2/4): **13 PTAT + 8 CTAT fingers of 2/4 um = 20.5 µA,
   -14 to -61 ppm/°C** at tt, 2.4 % over the supply range (the hand ratio a : b = 1.7 : 1 predicted 13 / 8).
   Corners (`ref_b_corners.py`): starts at ss / tt / ff, 20 / 40 °C, 10 µs and 1 ms ramps. **The null must be for
   the ring, not the current:** the ring alone drifts +142 / +244 / +313 ppm/°C (ss / tt / ff, `ring_tempco_check.py`)
   and the placeholder output stage (MD / MO x11) adds about +270 ppm/°C. Reference + output stage + ring together
   (`ref_b_ring.py`): **13 PTAT + 10 CTAT fingers: ring 0.0 / +0.65 / -3.7 MHz over 20-40 °C** (ss / tt / ff), against
   +14 to +16 MHz with 13 + 8. Re-find the finger count once the real DAC replaces MD / MO (its drift adds in).
   Next: output into the DAC, filter capacitor. **Supply sensitivity 3.7 % over 1.14-1.26 V** (channel-length modulation in MN2 and
   MP1, whose VDS follow VDD): the static part is calibrated out; check ripple between the loop bandwidth and the
   bias filter's corner (about 440 MHz/V on the ring) before deciding on a cascode (it fits: n2 has 0.24 V spare).
3. Then ring phase noise, and the loop model with the real Kvco (40 MHz/V needs about 0.8 mA of charge-pump current
   for 1 MHz with 50 pF: `model/kvco_spread.py`; trade Icp against C), then PFD + charge pump, divider, loop filter.

## Roadmap to a finished PLL schematic (2026-12-14)
(sizing) = a design exercise for Matt.
1b. **Coarse DAC sized (2026-12-15, Matt; `sim/dac/coarse_dac.py`):** binary 6 bits of 1.7 µA units, unit 4 x 2/5 um NMOS
   (gm/ID about 17, 40 µm² for 1.25 % matching: no gaps with the fine leg's 1.4 steps), switched at the gate (vb or
   ground); MD 14 units. Base 120 x 2/2 um with its own same-L diode MDB 18 x 2/2 (a second set of bias B copies):
   146 µA at vg 0.15 V, ±2.5 % over corners. Per-finger Monte Carlo (60 chips): 31->32 step σ 0.086 LSB, 4σ 0.66-1.34.
   **Open:** at vg 0.15 V every leg is 8 % below its 0.3 V current (VDS near the weak-inversion knee): stable (negative
   feedback through the ring) but about 1 MHz per mV of supply on the ring, on top of bias B's 0.44 MHz/mV: the
   supply-ripple check (decoupling, a separate analog supply) now matters. vb settling after the MSB switches: to check.
   **Bias B + DAC + ring, all transistor level (`sim/dac/bias_dac_ring.py`):** two copy sets (into MD and MDB),
   DAC drains on vg. Null at **13 PTAT + 12 CTAT fingers: +1.0 / +0.6 / -4.0 MHz over 20-40 °C (ss / tt / ff) at code 16,
   about 1.69-1.73 GHz** (the placeholder stage needed 10; the real DAC's vg dependence and the L = 2 base add drift).
   **Filters (2026-12-19, Matt):** vb → vbf: R_f rhigh 0.5 x 31 µm (about 100 kΩ) + C_f NMOS to ground 1100 µm² (10 pF;
   9.1 fF/µm² at 0.27 V, `sim/bias/moscap_cv.py`; a PMOS to VDD would put 2/3 of VDD ripple on vbf, about 20 MHz/mV),
   plus the on bits' gates (about 0.32 pF per unit): about 100 kHz at code 16. vbb: rhigh about 370 kΩ (0.5 x 114 µm) with
   the base's own 4.3 pF gate. Settling (`sim/dac/vbf_settling.py`, tt): 0 -> 32 dips vbf 0.266 -> 0.204 V, within
   0.1 LSB in 9.9 µs; 15 -> 16 in 6.3 µs. Still to do: xschem.
   **Ring phase noise** (`sim/pn/isf.py`, ISF method ported from the GF180 radio; tt, code 16, 1.706 GHz, schematic):
   -76.0 / -104.0 dBc/Hz at 1 / 10 MHz with the base filter at 370 kΩ (it dominated at 1 MHz, -77.9). **Base filter
   resized (Matt): rhigh 0.5 x 462 µm (1.5 MΩ) + 10 pF NMOS (10/10 um x 10) on vbbf: that term -96.6, total -80.7 /
   -103.9 dBc/Hz** (`sim/pn/results/ring_pn_bf.txt`). Now led by ring PMOS flicker (uncertain), assumed VDD noise and
   ring thermal. Against a typical reference path (-104 dBc/Hz) the crossing is near 10 MHz, above the 1.25-2.5 MHz
   bandwidth limit: the ring's noise sets the output from about 1.25 to 10 MHz. PMOS width sweep 5 / 4 / 3 / 2.5 µm:
   PMOS flicker -84.7 -> -90.3 but the total under 1 dB better and vg 78 mV lower: not worth it.
   **Loop model with the simulated ring** (`model/pll_model.py`, `model/README.md` Table III): 4.03° rms at the
   carrier over 1 kHz - 12.5 MHz at 1 MHz bandwidth (VCO 54 %, ΣΔ 44 %), best bandwidth about 1 MHz (set by the ΣΔ
   noise, not by f_ref / 10); 0.32° over the 50 kHz signal band. K_vco 41 MHz/V makes Icp 889 µA at 50 pF: Icp and C
   still to choose (Matt). **Chosen (Matt, 2026-12-20): C_total 10 pF, I_cp 178 µA** (`model/cp_spurs.py`: at a fixed
   bandwidth the leakage and mismatch spurs don't depend on C; MOS gate leakage sets a −56 dBc floor at ff / 40 °C / 0.93 V).
1. **Bias B:** output into the DAC, MOS filter capacitor, re-find the PTAT / CTAT fingers with the real DAC, xschem. (sizing)
2. **Coarse DAC:** 6 bits of about 11 MHz (about 1.7 µA per LSB) from 2 µm fingers, mirrored from B; headroom under vg at
   ss, 1.14 V. (sizing) **Window off-centre (night 1, 2026-12-23, `sim/dac/results/bias_dac_ring_pvt.txt`):** with
   bcs resistors code 0 is already above 1.74 GHz at 16 of 31 conditions (worst sf 1.26 V 40 °C, 1859 MHz, about 9
   codes); wcs needs up to code 46.7 in spec. The clock-buffer tap (2.5 % slower) moves both ends up about 4 codes.
   **Matt (2026-12-23): lower the always-on base 120 → 108 fingers (about 8.5 codes, about 3 spare at each end), but
   decide the final number only after the ring + tap + DAC wiring are laid out and extracted; no rerun until then.**
3. **Ring phase noise** at 1.74 GHz with the DAC and fine leg attached: sets the loop bandwidth.
4. **Phase-domain loop model (Python):** bandwidth (0.5-1.25 MHz), charge-pump current against filter C, R / C / C2 and
   phase margin, sigma-delta order, its noise and fractional spurs against the ETSI mask.
5. **PFD** with a reset delay (no dead zone). **Done (2026-12-22, Matt's latch PFD and driver).**
6. **Charge pump:** matched up / down over Vctrl 0.34-0.93 V. (sizing) **First simulations done (2026-12-20, `docs/cp_results.md`):** current steering (Matt's topology and switches: PMOS 24/0.13, NMOS 20/0.13 to cancel the injection) + dummy buffer + a replica-bias loop (added after plain mirrors mismatched by up to 25 %: lv NMOS r_o is low even at long L). Both amplifiers 3.3 V hv, output stage hung from 1.2 V, first cut by the AI. Real amplifiers, with Matt's dummy buffer (2026-12-21): DC mismatch ≤ 0.1 %, gain mismatch ≤ 0.7 %, static charge ≤ 2.6 fC, spur −72.7 dBc worst; replica loop PM ≥ 53° (it oscillated at first); 1.9 mW incl. ideal references. **Next: see "Resume here".** **Replica loop margin (2026-12-23):** the old loop-gain bench left MI2's gate load off rep; with Middlebrook double injection (`sim/cp/osc_check.py`, now the default) Cc 10 pF gives only 32-40° (worst ss 1.16 V Vctrl 0.65 V). The second pole is at rep (about 14 MHz, R_rep = MPSr ∥ MNSr r_o, fixed by matching). **Matt: Cc 20 pF, Rz 1 kΩ** (`sim/cp/results/rep_cc_sweep.txt`): 55.7° worst, 63-65° at sf / tt; with Cc −20 % and Rz −10 % 43.4° (`rep_cc20_check.txt`). Recheck after layout (MOS-cap Cc against bias, extraction); `cplib` still holds 10 pF until then. **UP/DN mismatch (night 1 / 1b, `sim/cp/results/cp_mc_*.txt`):** σ 1.32-1.46 % (±4σ ≤ 5.9 %), no systematic corner shift; UP spreads about 2× DN because it passes MNR→MNSr, the replica amplifier's offset and MPSr→MPS, and the 1/4-size replica devices each have 2× the main devices' σ. Spur about −61 dBc (AI estimate, under the −56 dBc floor). **Matt (2026-12-23): keep the 1/4 replica for now; enlarge it (1/2 or 1:1, +45 / +135 µA) only if a fractional-N lock run shows the mismatch costs phase noise.** **Layout matching (Matt, 2026-12-27):** main and replica sources (4 : 1, PMOS and NMOS pairs) in common centroid (M M R M M) with a dummy at each end, no extra area: the 1.4 % σ is random (area only), and common centroid plus dummies keep layout gradients and edge effects from adding to it.
7. **Loop filter:** MOS capacitors, C against Vctrl.
8. **Fractional-N feedback divider:** N about 69.4 (1735.68 / 25 MHz): prescaler at 1.74 GHz, multi-modulus divider,
   sigma-delta modulator (Verilog). **Sigma-delta RTL started (2026-12-25, Claude; Matt's direction: cocotb + sby):** `verilog/rtl/sd_mash111.v`, MASH-1-1-1 clocked by mod1, p = nint + y - 64 registered on the edge (**W = 16, Matt 2026-12-25**: 95 Hz steps at the carrier against the demo board's ±10 ppm crystal, about ±4.3 kHz; finer only helps with a precise external reference; 2 SPI byte writes per update); bit-exact `model/sd_model.py` (frac 27997: N 69.427200, +8 Hz at the ring; N 66-73; low band -98 dB under the high band). cocotb (`verilog/test`, Icarus and Verilator): 3 tests pass, mutant fails 2 of 3. sby (`verilog/formal`): no drift (exact running-sum identity), y -3..+4, N in 64-127 for nint 67-123, frac 0 gives nint: proved by induction at W = 8 and 16; three mutants fail. Next: ngspice + Verilator cosim (d_cosim) with the 6-cell chain. **p-bit reload (`div_chain6.py --toggle`, N 69 / 70 toggling p0 / p1 at mod1 + delay; `div_chain6_reload.txt`):** 0 ns PASS, **1 ns FAIL at ss / tt / ff (68 / 71: mixed bits)**, 10-30 ns PASS. Cell 1's swallow is in the q1 cycle starting about 0.3 ns after mod1 rises, so the prediction 'cell 1 is done before mod1' (Matt and Claude) was wrong; **Fine sweep (tt, `div_chain6_reload_fine.txt`):** 0.1-0.5 ns PASS (the current division), 0.6-1.5 ns FAIL (cells 1 and 2 split across divisions), 2-5 ns PASS one division late; so 10-30 ns passed because every bit lands in the next division. **p5 (69 / 101, `div_chain6_reload_p5.txt`):** a single bit can't split, so 0-20 ns all use the current division, 25-30 ns the next, and 40 ns fails only because it arrives after the next mod1 (a 69 division is 39.7 ns: a bench limit, not the cell's). So each cell samples its bit at a different time after mod1 (cell 1 about 0.5 ns, cell 2 about 1.5-2 ns, cell 6 20-25 ns). **Requirement for the sigma-delta: all bits must land either within about 0.5 ns of mod1 (tt only), or after the last cell's sample (about 25 ns) and before the next mod1 (at least 38 ns at N 66).** Only tt swept finely; the window edges at ss / ff not yet found. Logs clean. **Read times measured (tt, N 69, `div_chain6.py` now saves every cell's hold and AND nodes): cells read in order 1 to 6, at about 0.5, 1.5-2, 3.3, 8.1, 13.0 and 22.4 ns after mod1; none reads from 22.4 ns to just after the next mod1 (39.7 ns).** **Superseded the same evening, Matt: clock the sigma-delta on mod6 rising, through a buffer** (simpler, safer, easier to understand: one edge per division at every N, no gate, no gating check; the read-window model, `model/div_reload_model.py`, `sim/div/results/div_reload_model.txt`, validated against the transistor runs at tt, gives 9.35 ns after the last read and 8.3 ns before the next, worst over N 64-127; NOR(q5, q6) fires twice per division at N 96-127). **STA (Claude, `tools/osic-mac bash verilog/sta/run_sta.sh`, `verilog/sta/results.txt`):** sd_clk = mod6 through one kept `sg13g2_buf_8` (`verilog/rtl/sd_clkgen.v`, `sd_top.v`; buffer size for Matt to review), 382 cells; all checks pass at the PDK's slow / typ / fast libs (wider than our corners), worst slacks: sigma-delta hold 0.20 ns, p[5] into cell 6 setup 7.7 / hold 9.7 ns, p[4:0] within 7.0 ns of sd_clk 5.8 ns; mutants fail (p[5] delayed 30 cells, cell 6 on the wrong q5 edge, too-tight max delay); STA can't tell which q5 edge mod6 follows, the model covers that. cocotb and sby still pass. Earlier choice: **q5 falling while q6 is low** (31.6 ns at N 69: about 9 ns after cell 6's read and 8 ns before cell 1's), not on mod1 and not on q6 falling (0.3 ns after cell 6's read, a hold check: dfrbp_1 hold -0.56 to +0.31 ns over the PDK's slow / typ / fast tables). Python model of the read windows for every N (`model/div_reload_model.py`) in progress. **PFD input (Matt, 2026-12-25): mod1**, the shortest path from the ring (retimed in cell 1), so the least timing variation; q6 picks up the delay variation of all six cells. To check: a buffer so the PFD wire doesn't load cell 1's mod latch, and that the PFD's edge-to-pulse front end works with mod1's 0.6 ns pulse at ss. **SPI decided (Matt, 2026-12-25):** Caio Alonso's silicon-proven SPI peripheral (from calonso88/tt07_alu_74181; on the TT silicon-proven list via TT07 and TTGF0P2; 8-bit registers, 4-bit address, 16-bit frames, mode selectable) on the project clock, moved to the **Tiny Tapeout standard pinout, uio[0..3] = CS, MOSI, MISO, SCK** (the RP2350 then uses PIO or software SPI; the GF180 radio's non-standard order was found too late, mixed-signal skill); frac low / frac high / nint as 3 byte registers into the holding register; **crossing to the mod6 domain by a handshake** (a toggle bit through 2 flip-flops, then copy), not a FIFO. Register map drafted: `docs/spi_registers.md` (Claude; items marked 'to confirm' are Matt's). **Rule (Matt, 2026-12-25): include enough debug registers and outputs to debug the chip if it doesn't work** (ID / scratch, open-loop frequency counter, integer-N mode, N min / max, lock and sticky lock-lost, digital and analog debug outputs). **SPI (later, Matt 2026-12-25):** frac (and nint, so a channel change across a whole number is atomic) written into a holding register and copied into the sigma-delta's register in one go on the last byte write; otherwise a torn write runs at e.g. 0x705D for microseconds (about 9 kHz off at the carrier). Option: a 10-phase (multi-phase) divider from the ring's taps, 20 dB less ΣΔ noise,
   best bandwidth about 2.3 MHz and 2.0° instead of 4.0° (`model/README.md`); **not for this tapeout (Matt, 2026-12-25)**: a glitch-free 57.6 ps phase multiplexer at 1.74 GHz, and tap mismatch gives spurs; whole-cycle steps give 4.0° (EVM about 7 %), well inside QPSK's needs. A later improvement if measured EVM or spurs call for it.
9. **÷4 quadrature divider:** I / Q at 433.92 MHz, 90° apart.
10. **Reference input buffer** for the RP2350's 25 MHz. **Pin: the Tiny Tapeout clk pin (Matt, 2026-12-26)**, so the reference is also the project clock (25 MHz) that the SPI, register bank and frequency counter run on. All TT digital mux pins are identical; only the demo-board connection differs. **Split at the pin (Matt, 2026-12-26):** one branch to the digital clock tree, a separate short branch to the PFD. **Supply (Matt): the PFD, charge pump and reference buffer share a dedicated VDPWR trunk with its own ground, taken straight from the Tiny Tapeout power grid (PDN, power distribution network), not tapped off the digital block's wiring.** Why: a buffer passes timing shifts at its input crossing; the 25 MHz clock tree switches a few hundred ps after the crossing, but the sigma-delta (mod6) and counter (mod1) switch at times not tied to the reference edge. A local regulator from VAPWR stays an open option for the ring. **PFD branch (Matt): two tapered inverters, inv_1 then inv_4, into about 10 fF** (`sim/ref/ref_buf.py`, `sim/ref/results/ref_buf.txt`): output 20-80 % 24 / 29 ps at tt / ss (one buf_1: 49 / 64 ps); ground sensitivity 0.13 ps/mV with a 100 ps input edge, 1.33 ps/mV with 2 ns (tt; Matt predicted 20×, it is 10×: the gate's own delay sets part of the fast case); VDD 4-10× less sensitive than ground on the rising edge. Still to do: the real input edge from the clk pad and mux.
11. **Calibration and control logic (Verilog):** coarse-code search (count the ring against the reference), lock
    detector, SPI registers.
12. **Full lock transient**, power-up → calibration → lock, Verilog in ngspice (big-machine queue).
13. **Corners, supply, temperature, Monte Carlo** on the schematic (big-machine queue).
Then layout per block (DRC / LVS / PEX), floorplan in the TT tiles, extracted re-runs, precheck.

## Decided (2026-12-11): the DAC's bias reference is B
**B** (constant-gm PTAT + VGS/rppd CTAT, about 31 % PTAT, 16 transistors, with an RC filter) over Ap (constant-gm
with rsil + rppd): both null the temperature drift, B also cancels the MOS corner spread and is about 8 × less
supply-sensitive (`sim/bias/results/summary.md`). The rppd corner (±10 %) still moves the ring about ±15 %; the
calibration removes it, and it sets the coarse DAC's range. **Sized (2026-12-11, Matt):** coarse DAC 6 bits of
about 11 MHz (±20 % about 1.74 GHz); drift left with B about 8 MHz (ref 3 + supply step 5); fine leg Kvco about
40-50 MHz/V. **Next:** design the fine leg (Vctrl-controlled current into vg). Side finding: lv models do not scale with width in one
finger; build wide devices from 2 µm fingers and re-check the DAC's 10 µm devices.

## To do (not urgent)
- **Ask IHP about `pre_layout`.** Post on the IHP-Open-PDK GitHub discussions: what is the flag meant for, and should
  it stay 1 for magic- and kpex-extracted netlists? We keep 1 for now (findings: about 5.9 fF of gate overlap per node
  that neither extractor adds back; `sim/vco/prelayout/prelayout_findings.txt`), but IHP doesn't document it.
- **Bring-up guide (to write), items so far:**
  - **Receiver I and Q to the RP2350 ADC with jumper wires** (Matt, 2026-12-31). The chip's analog pins come out on
    the demo board's top analog header (J13); RP2350 ADC1-5 are on the 5×2 "ADC" header (J12, pins 1-5) with GND
    and 3V3. Nothing on the board connects the two. Which J13 letters carry our ua[] is on the project's chip page.
    Each analog line has a 10 MΩ pull-down and a TVS diode. Sources: tt-demo-pcb rev 3.4 netlist and
    tinytapeout.com/guides/get-started-demoboard-etr/#analog.
- **After silicon: a bring-up app (Matt, 2026-12-31).** A small app that talks to the RP2350, or is served from it,
  showing a picture of the radio. Uses for it:
  - read the debug outputs through the RP2350's ADC;
  - set the debug settings (the debug mux, over SPI);
  - work the radio: send pulses, messages and data, and show what is received.
