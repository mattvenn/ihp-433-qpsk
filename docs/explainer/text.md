<!-- The explainer's words, one section per page in tour order. Edit here, or press e on the page (served by
     docs/explainer/edit.py) to type into it. Format and placeholders: textfile.py.
     Style: Matt's voice (first person where it is his view, plain and factual, concrete numbers), every acronym expanded
     at first use on each page, British spelling, a spaced hyphen rather than an em dash. Credit the AI for its work. -->

## intro
name: A 433.92 MHz PLL on a tiny open-source chip
short: The idea
cap: The frequency synthesiser for my next radio chip: a ring oscillator at 4 × 433.92 MHz, locked to a 25 MHz clock from the RP2350. Nothing here is made yet.

This is the start of my third radio chip. It will send quadrature phase-shift keying (QPSK) at 433.92 MHz, on IHP's open 130 nm process (CMOS5L) through Tiny Tapeout. I'm building it in stages: the phase-locked loop (PLL) first, then the transmitter, then a receiver.

The PLL makes a clean, exact carrier from a 25 MHz clock that the RP2350 on the demo board provides. A ring of five inverters runs at 1735.68 MHz, 4 × the carrier. The loop divides it by 69.4272 on average, compares it with the 25 MHz reference and nudges the ring until they agree. A divide-by-4 then gives four copies of the carrier exactly 90° apart, which the transmitter blends to set the phase of each symbol.

**The chip is not made yet**, and most blocks are not designed yet. Each block on the diagram is marked: simulated at transistor level, written in Verilog and tested (the digital parts), sized or modelled, or planned. Every number on these pages comes from a simulation or a model, at the time of writing.

This is a learning project, and I'm designing it myself: I choose the topologies, bias points and sizes, and predict the results by hand before simulating. An AI coaches me, writes and runs the simulations and reviews my reasoning. Where the AI designed part of a block, that block's page says so. The AI also built this explainer and drafted its words from the repo's notes.

## chip
name: The whole chip
short: Chip
cap: The whole PLL and transmitter as decided so far. Solid outlines are simulated, dashed are sized or modelled, dotted are planned. Click any block.

Every block of the PLL and the transmitter as decided so far. The outline and the tag say how far each one has got: solid for simulated at transistor level, dashed for sized or modelled, dotted for planned. Click a block for its page.

## chip:loop
name: Reference and loop
sub: 25 MHz in, Vctrl out
cap: The loop compares the divided ring with the 25 MHz reference and moves the control voltage until they agree.

The loop: the [[ref|reference]] and the [[div|divided ring]] meet in the [[pfd|phase-frequency detector]], which turns their timing difference into UP and DN pulses. The [[cp|charge pump]] turns those into current, and the [[lf|loop filter]] into the control voltage Vctrl.

## ref
name: Reference input
short: reference
sub: 25 MHz from the RP2350
cap: The RP2350 on the demo board provides the 25 MHz reference. Its 17th and 18th harmonics fall 8.9 and 16.1 MHz either side of the carrier.

The reference is a 25 MHz clock from the RP2350 microcontroller on the demo board. 433.92 MHz isn't a whole multiple of 25 MHz, so the PLL (phase-locked loop) has to be fractional-N. The nearest harmonics of the clock, 425 and 450 MHz, are 8.92 and 16.08 MHz away from the carrier.

Inside the loop bandwidth the reference's phase noise is copied to the output, multiplied by the division ratio: 69.43 at the ring, 17.36 at the carrier. The RP2350's 25 MHz comes from its own PLL, and **I haven't measured its phase noise yet**: the model assumes a clean clock, and this is its weakest assumption.

The input buffer's branch to the phase-frequency detector (PFD) is simulated at schematic level; the rest of the input path is not designed yet.

- Pin (Matt, 2026-12-26): the Tiny Tapeout clk pin, so the 25 MHz is also the project clock for the SPI (Serial Peripheral Interface) registers and the frequency counter. Split at the pin: one branch to the digital clock tree, a separate short branch to the PFD.
- PFD branch (Matt): two tapered inverters, `inv_1` then `inv_4`, into about 10 fF. It shares a dedicated VDPWR trunk and ground with the PFD and the charge pump, taken straight from Tiny Tapeout's power grid, not from the digital block's wiring.
- The AI's bench (`sim/ref/ref_buf.py`): output edge (20-80 %) 24 / 29 ps at tt / ss, against 49 / 64 ps for one `buf_1`. Ground sensitivity 0.13 ps/mV with a 100 ps input edge, 1.33 ps/mV with a 2 ns edge (tt); the supply is 4-10 × less sensitive than ground on the rising edge (`sim/ref/results/ref_buf.txt`).
- Still to do: the real input edge from the clk pad and the multiplexer.

## pfd
name: Phase-frequency detector
short: PFD
sub: UP and DN pulses, latch PFD, 256-380 ps reset
cap: Whichever edge arrives first turns on UP or DN; when both have arrived, a reset clears them a few hundred picoseconds later.

The phase-frequency detector (PFD) compares the rising edges of the reference and the divided ring. Whichever arrives first turns on UP (the ring is late) or DN (the ring is early). When the second edge arrives, both are on, and a reset clears them a few hundred picoseconds later.

That reset delay is on purpose. With no delay, a very small phase error would make pulses too short for the charge pump to respond to, and the loop would wander inside that dead zone. With it, both pulses are always long enough and only their difference carries the error.

- Simulated at schematic level, Matt's design (2026-12-22); the AI built the netlist and ran it (`docs/cp_results.md` Result 6).
- Standard-cell logic: per side an edge-to-pulse (5 `inv_1`) into a NAND SR latch; the reset is the AND of both outputs into a NAND, R̄ = NAND(rst, rst).
- No reset-delay inverters (Matt, 2026-12-30): until then the AND went through 2 `inv_1` before the reset NAND.
- A custom driver per switch gate (AND or OR with a delayed copy, then a 2-stage taper) delays only the turn-off edge, so each steering pair makes before it breaks.
- The first try, standard-cell flip-flops: reset 352-531 ps, gates crossing mid-supply, static charge down to −8.6 fC, spur about −62 dBc (`sim/cp/results/cp_pfd_base.txt`).
- Matt's PFD with the earlier 2-inverter reset delay, tt / ss / ff, 1.2 V, 27 °C: gates cross at the rails, static charge +0.1 to −3.3 fC (spur about −70 dBc), UP / DN pulse 292 / 358 / 435 ps (ff / tt / ss) (`cp_pfd_nov.txt`).
- Without the delay inverters (1.2 V, 27 °C, Vctrl 0.6 V, `sim/cp/results/cp_pfd_rinv0.json`): UP / DN pulse 256 / 311 / 380 ps (ff / tt / ss), static charge −1.32 / −1.13 / −0.61 fC, gates still cross at the rails.
- Over 5 corners × 1.14 / 1.2 / 1.26 V × 20 / 40 °C × 3 Vctrl (the earlier ±5 % supply corners): static charge −4.25 to +0.53 fC, pulse 265-495 ps (`sim/cp/results/cp_pfd_nov_pvt.txt`; with the earlier reset delay, not rerun).
- Kept (Matt): the reset is longer than the 200 ps target, but the pump noise it adds is 0.22° of the loop's 4.00° rms (Result 7), and its spur, about −70 dBc, is under the loop's larger ones: the UP / DN mismatch spur (about −61 dBc) and the loop filter's leakage spur (−67.5 dBc in the Vctrl band, redone 2026-12-26; the −56 dBc floor compared with here before was too pessimistic). Revisit after extraction.
- The closed-loop runs on the charge pump page still use a behavioural PFD. The whole-loop runs on the [[lock|whole loop page]] use this PFD at transistor level, still with the earlier reset delay.
- Extracted (the AI's relayout, 2026-12-30, in pfd_cp; `sim/cp/results/cp_pfd_relay2_pexcomb.txt`): reset pulse 409 ps at tt (504 ps on the first cut, with the delay); static charge −0.85 fC; turn-off skew −5.6 ps, about 0.5 fC.
- Layout by AI, relaid out after Matt's review (2026-12-30): 40.8 × 21.3 µm = 870 µm² (first cut 3 180 µm²): a short reset loop with Q kept short, the UP and DN sides mirrored about the reset row (`layout/pfd_notes.md`).
- Layout matching (Matt, 2026-12-27): the UP and DN turn-off paths (the reset NAND to each driver, each taper to its switch gate) matched in wire length and capacitance. A turn-off skew acts like current mismatch (178 µA × 5 ps ≈ 0.9 fC each way, a spur); a turn-on skew only moves the static phase. Check the static charge on the extraction.

## cp
name: Charge pump
short: charge pump
sub: 178 µA, current steering with a replica-bias loop
cap: Plain current mirrors mismatched UP and DN by up to 25 %. A replica-bias loop brings it to 0.1 %, and the closed loop locks in simulation at every corner tried.

The charge pump pushes 178 µA into the loop filter while UP is on and pulls it out while DN is on. Any difference between the two currents puts a little charge on the control voltage every cycle, which shows up as a spur 25 MHz either side of the carrier.

I chose a current-steering topology: the UP and DN current sources stay on, and a pair of switches on each side steers their current either into the loop filter or into a dummy node. A unity-gain buffer holds the dummy node at the same voltage as the control voltage Vctrl, so the sources never see a jump when the current switches over. I sized the steering switches so the NMOS and PMOS inject the same channel charge and cancel.

The AI sized the current sources, and the first results were bad: with plain mirrors, UP and DN disagreed by up to 25 % over Vctrl 0.34-0.93 V. The low-voltage NMOS has little output resistance, even when long, and there's no headroom for a cascode. **The AI added a [[rep|replica-bias loop]]**: a quarter-size copy of one UP and one DN path, always on, with an amplifier that moves the UP source's gate (pb) until the copy's middle node equals Vctrl. It also did a first cut of both amplifiers, for me to review. Both run on the 3.3 V VAPWR supply with high-voltage (hv) input pairs, with their output stages hung from 1.2 V.

- Matt re-sized the dummy buffer (40/0.45 µm pair, 40 µA tail, Cc 2 pF): it now settles between pulses, rms charge error 0.08-0.37 % (was 0.37-0.77 %) (`docs/cp_results.md` Result 5).
- Systematic UP / DN mismatch with the replica loop: at most 0.13 % over Vctrl 0.34-0.93 V (both amplifiers real, earlier ±5 % corners). More on its own page: [[rep|replica biasing]].
- Random mismatch, Monte Carlo (200-1000 chips per condition, `sim/cp/results/cp_mc_*.txt`): σ 1.32-1.46 %, ±4σ up to 5.9 %. Spur from it about −61 dBc (AI estimate): now the largest reference spur, since the loop filter's leakage spur was redone at −67.5 dBc in the Vctrl band (it was −56 dBc).
- Worst static reference spur over 45 corner × supply × Vctrl runs: −72.7 dBc (ss, 1.14 V, Vctrl 0.34 V), set by the dummy buffer's offset (up to −7.9 mV). Was −74.7 dBc with the first-cut buffer (Table III).
- The pump current is about 204 µA at Vctrl 0.6 V, not the 178 µA design value, and moves 180-210 µA across Vctrl: the loop still has 1.01-1.16 MHz and 59.7-60.0° (STATUS.md). Kept until after layout (Matt).
- Closed-loop lock, transistor pump with a behavioural PFD and VCO (voltage-controlled oscillator), 31 conditions (5 corners × 1.14 / 1.2 / 1.26 V, the earlier ±5 % corners, × 20 / 40 °C, plus ss 1.1 V 40 °C): within 100 kHz 2.7-3.2 µs after the clocks start, and 1.6-2.1 µs after each ±10 / 20 MHz step (`sim/cp/results/lock_pvt/`).
- The plot: pick a corner and a supply to compare plain mirrors with the replica loop. The AI re-ran these DC sweeps at the new supply corners, 1.16 / 1.2 / 1.23 V, 27 °C (`sim/cp/cp_dc_pb.py`): plain mirrors 15.5-24.2 % worst, replica loop at most 0.12 %. The spur, Monte Carlo and lock numbers above are still from the earlier ±5 % corners.
- Layout matching (Matt, 2026-12-27): the main and replica sources (4 : 1, PMOS and NMOS pairs) in common centroid, M M R M M, with a dummy at each end, and no extra area: the 1.4 % σ is random, and common centroid plus dummies keep gradients and edge effects from adding to it.
- A lock run with Matt's PFD is now done, in the whole loop at transistor level ([[lock|whole loop page]]).
- Still open: the pump's five bias currents are still ideal sources (deferred), not yet taken from the real reference.
- Layout by AI, relaid out after Matt's review (2026-12-30): 246.8 × 57.8 µm = 14 276 µm² (first cut 19 963 µm²), with the two large capacitors moved into the gap between the core and the amplifiers; with the PFD (pfd_cp) 290.7 × 57.8 µm = 16 815 µm² (`layout/charge_pump_notes.md`, `pfd_cp_notes.md`).
- Cc_r, the replica amplifier's compensation capacitor, is now a real cell, outside pfd_cp: more on the [[rep|replica page]].

## rep
name: Replica biasing
short: replica
sub: a copy of the circuit, held to the right condition by a loop
cap: A small always-on copy of the charge pump, an amplifier that makes the copy's middle node equal Vctrl, and the same gate voltage sent to the real pump: UP then matches DN at any Vctrl.

- The idea: a small, always-on copy (replica) of a circuit; a loop adjusts a bias until the copy meets a condition; the same bias goes to the real circuit.
- Here (added by the AI after the first results, `docs/cp_results.md` Result 1): a 1/4-size copy of one UP and one DN path; an amplifier moves the UP sources' gate pb until the copy's middle node equals Vctrl, so UP = DN at that Vctrl.
- Why: the low-voltage NMOS has little output resistance (23-35 kΩ, even 4 × longer), so DN rises with Vctrl; no headroom for a cascode.
- Plain mirrors: 15.5-24.2 % UP / DN mismatch (worst over Vctrl 0.34-0.93 V, 5 corners × 1.16 / 1.2 / 1.23 V, 27 °C, `sim/cp/results/cp_dc_pb.txt`, run by the AI for this page).
- Replica loop, both amplifiers real: at most 0.12 %. pb moves only 10-14 mV across the window.
- Not fixed by it: the current itself, 180-210 µA across Vctrl (178 µA design value).
- Loop stability: the first cut oscillated; the AI's fix was a slow first stage (2 µA, 10 pF) and a 200 µA output stage (start-up about 1.4 µs). Corrected bench (2026-12-23): 32-40° at Cc 10 pF; Matt chose Cc 20 pF, Rz 1 kΩ: 55.7° worst (`rep_cc_sweep.txt`). Recheck after layout.
- Cc_r as built (Matt, 2026-12-30): an NMOS capacitor, gate on pb, 240 × 10/2 µm, about 20 pF at ss; its own cell, 193.7 × 41.5 µm, laid out by the AI. With the extracted charge pump and the extracted Cc_r, the replica loop has 60.4° of phase margin at ss, 1.16 V, 40 °C (`layout/cc_r_notes.md`).

**Elsewhere** (background from the AI, not simulated here): Maneatis's self-biased delay cells; swing control in current-mode logic; a reference buffered through a replica of its load; bandgap and LDO (low-dropout regulator) replicas of the pass device; replica delay lines in DLLs (delay-locked loops) and memories.

**What it can't fix:**

- Random mismatch: Monte Carlo σ 1.32-1.46 %, ±4σ up to 5.9 % (200-1000 chips per condition, earlier ±5 % corners, `cp_mc_*.txt`). UP spreads about 2 × DN: it passes the replica path and the amplifier's offset, and the 1/4-size devices each have 2 × the σ. Spur about −61 dBc (AI estimate), now larger than the loop filter's leakage spur (−67.5 dBc in the Vctrl band; the earlier −56 dBc floor was redone on 2026-12-26).
- The amplifiers' offsets: the dummy buffer's (−1.9 to −7.9 mV) sets the worst static spur, −72.7 dBc.
- Fast switching: charge injection, the jumps on nodes x and y, the buffer's settling between pulses (Results 2, 5, 6).
- Matt (2026-12-23): keep the 1/4 replica; enlarge it only if a fractional-N lock run shows the mismatch costs phase noise.

## lf
name: Loop filter
short: loop filter
sub: third-order passive, 1 MHz bandwidth, 60°; NMOS capacitors
cap: Three parts turn the charge pump's current into the control voltage. With this filter the loop crosses 0 dB at 1 MHz with 60° of phase margin; the NMOS capacitors keep that within about 1 % over their spread.

The loop filter turns the charge pump's current pulses into the control voltage Vctrl. It is third order and passive: C1 9.28 pF in series with R 64 kΩ, C2 0.72 pF across them.

The values come from the loop model, for a 1 MHz bandwidth and 60° of phase margin. The bandwidth is a balance: wide enough to clean up the ring's noise near the carrier, narrow enough to filter the sigma-delta's noise further out.

I chose the smallest capacitance that stays well above the parasitics, 10 pF in all. At a fixed bandwidth the charge-pump current scales with the capacitance, so the leakage and mismatch spurs don't depend on it; 10 pF needs 178 µA.

CMOS5L has no MIM (metal-insulator-metal) capacitors, so C1 and C2 are MOS capacitors. The gain and phase plots are computed in the page from the values.

- The capacitors (Matt, 2026-12-26): NMOS, gate on Vctrl, source, drain and body to the charge pump's ground; fingers 2 × 5 µm. A capacitor to 3.3 V would need high-voltage (hv) devices and put VAPWR ripple on Vctrl.
- A MOS capacitor's value changes with its voltage. The coarse calibration is done with Vctrl held mid-range, so in use Vctrl stays within about 0.54-0.74 V (half a 10 MHz coarse step at 50 MHz/V, ±0.1 V).
- In that band, 11.0-12.7 fF/µm² over ss / tt / ff and 20 / 40 °C, 91-97 % of the value at 1 V (Matt predicted 90 % at 0.54 V: 91-93 %). At ss and 0.34 V it falls to 72 % (`sim/lf/results/lf_moscap.txt`, transistor level).
- Sized at 11.5 fF/µm² (Matt): C1 810 µm² (81 fingers), C2 63 µm² (6 fingers), 873 µm² in all.
- C1 and C2 are the same device, so they move together: over the spread the bandwidth stays 0.989-1.006 MHz and the phase margin 59.9-60.0° (`sim/lf/results/lf_cscale.txt`).
- Gate leakage at ff, 40 °C: 133 pA/µm² at 0.74 V against 430 at 0.93 V, the value behind the earlier −56 dBc spur floor.
- The leakage spur redone by the AI with the real gate area: worst in the band −67.5 dBc (ff, 40 °C, 0.74 V, 116 nA), 11.4 dB better than before; −57.3 dBc only if Vctrl reached 0.93 V (`sim/lf/results/lf_spur.txt`). The UP / DN mismatch spur, about −61 dBc, is now the larger one.
- The resistor R (Matt, 2026-12-26): rppd, 0.5 × 123 µm, 62.5 kΩ typical. Chosen for its flat temperature coefficient (+0.3 % over 20-40 °C, against −4.5 % for rhigh) and because it tracks bias B's rppd: with the pump current copied from B, I_cp × R stays within about ±4 % over the resistor corners (rhigh with a fixed pump current: bandwidth 0.74-1.27 MHz, phase margin 53.7-60°; `sim/lf/lf_res.py`, `lf_rscale.py`).
- The filter with its MOS capacitors and the rppd R now runs in the whole loop at transistor level ([[lock|whole loop page]]), so this page is marked simulated.
- First-cut layout by AI, 2026-12-29: 165 × 13.2 µm, not floorplanned yet (the thumbnail opens it in 3D).

## div
name: Feedback divider and ΣΔ
short: divider
sub: ÷ 69.4272 on average
cap: The divider can only count whole cycles, so a third-order sigma-delta modulator changes N every cycle to average 69.4272.

The divider brings the 1735.68 MHz ring down to 25 MHz so the PFD (phase-frequency detector) can compare it with the reference. 1735.68 / 25 = 69.4272, which isn't a whole number. A sigma-delta (ΣΔ) modulator changes the count every reference cycle, so the average comes out at 69.4272.

- Input straight from the 1.74 GHz ring (Matt, 2026-12-22): from the ÷4 output each step would be 4 × longer, ΣΔ noise +12 dB, 11.1° against 4.0° rms (`model/pll_model.py --sd-step 4`).
- A multi-modulus chain of six ÷2/3 cells, N 64-127 (`STATUS.md`): how it works on the next two pages, [[mmd|with a fixed N]] and [[mmdsd|driven by the ΣΔ]].
- Cells 1 and 2: Matt's TSPC cell (below); cells 3-6: the same logic in IHP standard cells (`sim/div/div_chain6.py`). With the bits fixed, 13 values of N from 64 to 127 come out exact at ss (1.16 V, 40 °C), tt and ff (1.23 V, 20 °C); sf / fs exact after the first period; from 8 random power-up states (N 69, tt and ff) it settles within one period.
- The first cell at 1.74 GHz must be custom: a standard-cell ÷2/3 fails at 1.80 GHz at ss in ÷3, no margin for layout (`sim/div/div23_std.py`).
- Matt's TSPC (true single-phase clock) ÷2/3 cell, 30 transistors: ÷2 and ÷3 work at tt and ff from 1.2 to 3.2 GHz; at ss (1.14 V, 40 °C, the earlier ±5 % low corner) to 2.7 GHz in ÷2 and 2.9 GHz in ÷3, about 1.55 × margin before the clock buffer and layout (`sim/div/results/div23_tspc_corners.txt`).
- The clock buffer from the ring: Matt's option B, the last inverter 15 % wider (`sim/div/results/clkbuf_new_s4.txt`).
- The ΣΔ is in Verilog: MASH-1-1-1, 16-bit accumulators (95 Hz steps at the carrier), checked against a bit-exact Python model (`verilog/rtl/sd_mash111.v`, `model/sd_model.py`). A register bit, `CTRL[0]`, switches it to second order for bench comparison (Matt, 2026-12-30).
- It is clocked by mod6 rising (Matt, 2026-12-25): one edge per division at every N, in the divider's quiet window, when no cell is reading its bit.
- Overnight (2026-12-26), the transistor-level chain with the bits changed just after mod6 passed at ss, tt and ff: N 64 / 127, 66 / 73 and 69 / 70 (`sim/div/results/div_chain6_reload_m6_*.txt`).
- Mixed-signal run: the Verilog ΣΔ (Verilator, inside ngspice through d_cosim) driving the transistor-level chain for 60 divisions. At ss, tt and ff all 63 divisions after reset equal the bit-exact model, N 67-72 (`sim/div/results/div_chain6_cosim_{ss,tt,ff}.txt`).
- The earlier choice, reloading the bits on mod1, passes at 0 ns but fails at ss from 0.1 ns after mod1 (`sim/div/results/div_chain6_reload_fine_ss_*.txt`): no margin, which backs the mod6 choice.
- In the whole loop at transistor level, this chain and the Verilog ΣΔ hold the ring on 1735.68 MHz at tt, ss and ff, on the schematic and on the extracted layout ([[lock|whole loop page]]).
- Still to do: a buffer so the PFD's wire doesn't load cell 1, a check that the PFD's front end works with mod1's 0.6 ns pulse at ss, then the layout and extraction.

The ΣΔ, in the model a third-order MASH (multi-stage noise shaping), in Verilog, pushes its quantisation noise up in frequency, where the loop filter removes most of it. In the model, at 1 MHz bandwidth, the phase error at the carrier is 4.03° rms over 1 kHz - 12.5 MHz: 54 % from the ring, 44 % from the ΣΔ.

An option, not for this tapeout (Matt, 2026-12-25): use the ring's ten phases and divide in tenths of a cycle. That makes the ΣΔ noise 20 dB lower, lets the bandwidth roughly double, and halves the phase error to 2.04° in the model. The cost is glitch-free phase switching at 1.74 GHz.

## mmd
name: Divider chain: a fixed N
short: ÷2/3 chain
sub: six ÷2/3 cells, N = 64-127
cap: Six ÷2/3 cells in a row. A cell with its program bit set divides by 3 once per output period, adding 1, 2, 4 … 32 ring cycles, so N = 64 + the bits.

- The structure: Vaucher's modular multi-modulus divider (C. S. Vaucher et al., "A family of low-power truly modular programmable dividers in standard 0.35-µm CMOS technology", IEEE JSSC (Journal of Solid-State Circuits), vol. 35, no. 7, July 2000).
- Six cells: N = 2^6 + p5·2^5 + … + p0·2^0 = 64-127. N − 64 in binary gives p5…p0, p0 to the first, fastest cell. N = 69: 69 − 64 = 5 = 000101, so p2 = p0 = 1.
- Each cell: a clock in (the ring for cell 1, the faster cell's out otherwise), out (the next cell's clock), p (its program bit), mod_in from the slower cell, mod_out to the faster cell. The last cell's mod_in is tied high.
- A cell divides by 3 for one output period (it swallows one input cycle) only when p = 1 and mod_in is high at its decision point. mod_out is mod_in gated by the cell's own state, so each faster cell gets one window, one of its own output periods long, per chain period. The cell with p_k adds 2^k ring cycles.
- Input frequencies, cell 1 to 6: about 1.74 GHz, 870, 435, 220, 110 and 55 MHz; the output about 25 MHz. Only cell 1 runs at the ring's speed.
- The plot is the AI's ideal behavioural model: logic levels at each ring edge, no gate delays. It is not a simulation of the transistor circuit. Pick N or click the bits; drag the cursor across the diagram. The 2-cell chain (N 4-7) is the same thing, small.
- The AI's test, `docs/explainer/test_divider.mjs`, runs this model for every N from 64 to 127: each output period is exactly N ring cycles, and each cell swallows at most once (exactly p_k times) per period.
- Matt's TSPC (true single-phase clock) ÷2/3 cell (`sim/div/tspclib.py`), as it is now (2026-12-24): the swallow gate is NAND(q, p, mod_in), and mod_out = AND(d, mod_in) passes through a latch that changes on the clock's falling edge, so mod_out's edges land clear of the faster cell's decision.
- Cells 1 and 2 are TSPC cells, cells 3-6 the same logic in IHP standard cells (Matt). The transistor-level chain gives the same N as this model at ss, tt and ff ([[div|divider page]]).

## mmdsd
name: Divider chain with ΣΔ
short: ΣΔ chain
sub: a new N every reference cycle, 69.4272 on average
cap: The sigma-delta modulator picks a whole N every reference cycle; the program bits change each cycle and the average comes out at 69.4272, so the output averages 25 MHz.

- 1735.68 / 25 = 69.4272 isn't a whole number. A ΣΔ (sigma-delta) modulator gives a whole N every reference cycle; the bits p5…p0 are N − 64, as on the [[mmd|previous page]].
- The buttons are an illustration of the orders; the Verilog is third order (MASH 1-1-1, below), with a register bit for second order. First order (one accumulator): N 69-70. MASH (multi-stage noise shaping) 1-1, second order: N 68-71. MASH 1-1-1, third order, as in the loop model: N 66-73.
- All three average 69.4272; the higher the order, the wider N swings and the further up in frequency its quantisation noise goes, where the loop filter removes it (`model/pll_model.py`).
- The numbers here are the AI's model: 24-bit accumulators, no dither, starting at zero.
- When the bits may change, in the model: the cells decide one after another through each chain period, the slowest first, the first cell last. The bits are reloaded when the first cell's mod_out rises, after the period's last decision; they set the next period (one period of latency). Reloading at the output edge instead gives wrong periods.
- In the chip it is different: the transistor-level cells read their bits at their own times, cell 1 first, about 0.5 ns after mod1, and cell 6 last, about 22.4 ns after (tt). Nothing reads from then until just after the next mod1, so the ΣΔ is clocked by mod6 rising, inside that quiet window (Matt, 2026-12-25). This ideal model has no gate delays and can't show that.
- Reloading on mod1, as here, has no margin in the real chain: at ss it passes at 0 ns but fails from 0.1 ns after mod1 (`sim/div/results/div_chain6_reload_fine_ss_*.txt`). On mod6 it passes at ss, tt and ff (`div_chain6_reload_m6_*.txt`).
- The RTL ΣΔ is MASH 1-1-1 with 16-bit accumulators; run with the transistor-level chain (mixed signal, 60 divisions) it matched its bit-exact model 63 / 63 at ss, tt and ff.
- Orders in the chip (Matt, 2026-12-30): one bit, `CTRL[0]` (sd_o2), switches to second order (MASH 1-1, N 68-71); third order is the default; no first order. Tested (cocotb 5 / 5, the bit toggled at random, bit-exact) and proved (sby).
- The AI's test, `docs/explainer/test_divider.mjs`, runs the modulator's sequence through the chain: every period equals the N loaded for it, and the average is 69.4272 to 4 decimals (2^20 cycles of the modulator).
- The timing diagram is the AI's ideal behavioural model, not a simulation of the transistor circuit.

## lock
name: The whole loop at transistor level
short: whole loop
sub: locked at tt, ss and ff, schematic and extracted layout
cap: Every analog block from the xschem schematics, with the ΣΔ's Verilog running inside the simulator: at tt and ss the ring settles onto 1735.68 MHz within a few hundred nanoseconds. The extracted layout locks at tt, ff and ss.

- The AI's bench (2026-12-27, `sim/pll/lock.py`): every analog block netlisted from `xschem/pll_top.sch`, with the ΣΔ (sigma-delta) Verilog running inside ngspice (d_cosim); N = 69 + 27997 / 65536.
- Still ideal: the charge pump's bias sources, the DAC's (digital-to-analog converter's) complementary bit levels, the supplies and the 25 MHz reference.
- Coarse code set by hand (no calibration yet): 24 at tt (1.2 V, 27 °C), 29 at ss (1.16 V, 40 °C). Vctrl starts at Matt's hold point, 0.64 V.
- Ring mean over 1-3 µs: 1735.64 MHz (tt), 1735.48 MHz (ss), against 1735.68 MHz. The frequency settles within about 200-400 ns. Vctrl averages 0.61 / 0.56 V, inside the [[lf|loop filter's]] 0.54-0.74 V band.
- Cycle to cycle the ring moves 1732.8-1738.2 MHz and the divider's edge scatters 0.42 ns rms: the ΣΔ's N pattern (one ring cycle is 0.576 ns).
- What went wrong first: the night 3 runs were void. vg started near 0 V; its step to about 0.28 V kicked the DAC base's filtered gate (vbbf, τ about 13 µs) up by 12 mV, so 212 instead of 177 µA reached the ring and drained away. The ring drifted 8-12 MHz per µs and the loop chased it to the rail.
- The AI's fix: vg and the filtered gates start at their running values (`sim/pll/dacstart.py`), and the benches print vbbf's drift as a guard (0.01 mV here). On the chip the same kick happens at start-up, so the calibration should wait several × 13 µs.
- Open loop with the fixed bench (Vctrl 0.64 V): 1.74 GHz at code 24 / 29 / 22 (tt / ss / ff), near mid-range; vg 0.28 / 0.165 / 0.39 V, at ss close to the DAC's 0.14 V headroom (`sim/pll/results/open_loop*.txt`).
- Run since, not written up here yet: the schematic lock at ff (`sim/pll/results/lock_ff.txt`) and acquisition from Vctrl 0.45 V at ss / tt / ff (`acq_*.txt`).
- On the extracted layout (the AI, 2026-12-30, layouts from before that day's relayout): every block C-only extracted (`sim/pll/pexnet.py`), ideal wires between blocks, ideal charge-pump bias sources and Cc_r. Coarse codes 30 / 29 / 35 (tt / ff / ss), about 6 above the schematic's.
- It locks at tt, ff and ss: Vctrl 0.79 / 0.68 / 0.64 V, divider edge 0.43-0.46 ns rms, as the schematic (`sim/pll/results/pexlock_*.txt`, `docs/img/pexlock_summary.png`). At tt Vctrl sits above the 0.54-0.74 V band; the codes are set by hand (no calibration yet).
- tt and ff settle to a few degrees at the carrier in about 2 µs; ss starts close to its operating point.
- Ring phase from those runs (`sim/pll/diag/ring_pn.py`, `docs/img/pexlock_ring_pn.png`): 1.7 / 1.9 / 2.5° rms at the carrier over 2-3 µs (ss / tt / ff). The spectrum is at or a few dB under the model's ΣΔ term at 2-10 MHz. The transient has no device noise, so this is the ΣΔ and spurs only (1 MHz bins).
- Each extracted run took about 10 hours (37,218 s at tt).

## chip:vco
name: VCO and tuning
sub: 1.74 GHz, set by current
cap: The ring's speed is set by the current drawn from its bottom rail: a calibrated coarse current, plus a small fine current from the loop.

The ring runs at 4 × the carrier and its speed is set by the current drawn from its bottom rail, vg. A [[bias|bias reference]] and a [[cdac|coarse DAC]] set most of it once, by calibration; the [[fine|fine leg]] adds a small current that follows the loop's control voltage.

## bias
name: Bias reference B and its filters
short: bias B
sub: PTAT + CTAT, so the ring doesn't drift
cap: Two currents with opposite temperature coefficients add up so that the ring, not just the current, stays put from 20 to 40 °C.

The ring speeds up as it warms, so a plain current would let its frequency drift. Bias reference B adds a current that rises with temperature (PTAT, proportional to absolute temperature) to one that falls (CTAT, complementary to absolute temperature), in the ratio that cancels the ring's own drift. It also cancels most of the spread between process corners.

The AI studied two candidate references, and I chose B for that corner cancellation. I sized its PTAT and CTAT branches myself, with the AI's sizes as a check. The null has to be for the ring, not for the current: with bias B, the coarse DAC at code 16 and the ring all at transistor level, 13 PTAT and 12 CTAT fingers keep the ring within +1.0 / +0.6 / −4.0 MHz over 20-40 °C at ss / tt / ff. Try 11 or 13 CTAT fingers to see the null move.

- The slider and corner buttons (added by the AI, 2026-12-23): the same circuit swept 10-50 °C in 5 °C steps at ss / tt / ff, 1.2 V, code 16, resistors typical, with an ammeter on every branch (`sim/bias/bias_tc_sweep.py`, 27 runs, about 1 minute). Between the steps the page interpolates.
- 20 to 40 °C, the copies into the DAC: PTAT +7.7 to +7.9 %; CTAT −7.8 % (ss), −10.2 % (tt), −14.5 % (ff).
- The sum is not flat: it falls 1.5 / 1.9 / 2.6 % (ss / tt / ff) from 20 to 40 °C, on purpose, because the ring itself speeds up as it warms (+142 to +313 ppm/°C alone). The ring moves +0.96 / +0.59 / −4.03 MHz.
- Across corners at 30 °C the sum is 28.7 / 25.5 / 22.2 µA (ss / tt / ff), but the ring is 1689 / 1712 / 1731 MHz: the sum moves about ±13 %, the ring about ±1.2 %. That is the corner cancellation.
- Outside 20-40 °C the ff ring drifts faster (−8.6 MHz from 10 to 50 °C); the chip is for bench use at room temperature.
- The currents shown are the copies into the bits' diode MD; the copies into the base's diode MDB are the same to within 0.1 %.
- The schematic (drawn by the AI, 2026-12-23) is `circuit()` in `sim/dac/bias_dac_ring.py`; each label is that branch's simulated current (`sim/bias/bias_tc_sweep.py`).
- Start-up devices MS1-MS6 not drawn: once running they leak at most 0.25 nA (MS6, ff, 50 °C).
- Monte Carlo of the null (the AI, 2026-12-27, `sim/bias/ref_b_mc.py`): 200 chips per corner, MOS and resistor mismatch on bias B and the coarse DAC, vg held, code 24 / 29 / 22 (tt / ss / ff). Mismatch adds σ 0.79 / 0.76 / 0.85 MHz of drift over 20-40 °C (4σ 3.0-3.4 MHz, σ 25-33 ppm/°C), well inside the fine leg's 15.6-18.6 MHz.
- The absolute current spreads σ 1.2-1.4 % (about 18 MHz), which the calibration removes. B's and the DAC's shares are not separated (`sim/bias/results/ref_b_mc_*.txt`).
- Layout matching (Matt, 2026-12-27): MN1 / MN2 (1 : 4) as D M2 M2 M1 M2 M2 D (common centroid, a dummy at each end), with more area against threshold-voltage mismatch (a few mV moves the PTAT current 10-20 %, off the null). R1 and R2 from one unit rppd segment (same width, length and orientation), interleaved in common centroid.
- Layout by AI, relaid out after Matt's review (2026-12-30): 94.6 × 55.3 µm = 5 224 µm² (was 7 014 µm²), the resistors beside the NMOS stack, no metal over the matched gates (`layout/bias_b_notes.md`).

Two RC filters keep the reference's noise off the ring: about 100 kΩ and a 10 pF MOS capacitor on the bits' bias line vbf (about 100 kHz), and 1.5 MΩ with 10 pF on the base's line. I sized the second one up after the phase-noise simulation showed the first-cut filter dominating at 1 MHz offset.

Still to do: the resistor corner (rppd ±10 % moves the ring about ±15 %, which the calibration removes).

## cdac
name: Coarse DAC
short: coarse DAC
sub: 6 bits of about 1.7 µA, plus a base of about 146 µA
cap: A fixed base current plus 6 binary bits, drawn from the ring's bottom rail. Calibration picks the code once.

The coarse DAC (digital-to-analog converter) sets most of the ring's current: a base of about 146 µA, always on, plus 6 binary-weighted bits of about 1.7 µA each. The calibration picks the code once, to cover the resistor corner that bias B can't cancel, about ±20 % around 1.74 GHz.

I sized it from 2 µm-wide fingers (wide single fingers don't scale in these models): each unit is 4 × 2/5 µm, about 40 µm² for 1.25 % matching. The bits are switched at the gate, between the filtered bias vbf and ground, so no switch sits in the current path. The base is 120 × 2/2 µm.

- Monte Carlo with mismatch, 200 chips at each of 20 conditions (5 corners × 20 / 40 °C × vg 0.15 / 0.13 V): all pass; every step's mean ± 4σ stays within 0.61-1.39 LSB, under the fine leg's 1.4 steps (no gaps) and above 0 (never goes backwards) (`sim/dac/results/coarse_dac_mc_pvt.txt`).
- The readouts on the right are the first run: tt, 27 °C, 200 chips, largest step 1.30, smallest 0.61 LSB (`coarse_dac.txt`).
- The window is off-centre: with the resistors at their fast corner, code 0 is already above 1.74 GHz at 16 of 31 conditions (worst 1859 MHz, about 9 codes); at the slow corner it needs up to code 46.7 (`sim/dac/results/bias_dac_ring_pvt.txt`, earlier ±5 % supply corners).
- Matt's plan (2026-12-23): lower the always-on base from 120 to 108 fingers (about 8.5 codes, about 3 spare at each end), choosing the final number after the ring, clock-buffer tap and DAC wiring are laid out and extracted.
- Layout by AI, relaid out 2026-12-30: 146.7 × 146.3 µm = 21 461 µm² (was 23 480 µm²); with the ring (ring_dac) 23 292 µm² (`layout/ring_dac_notes.md`).
- On the full extraction the codes for 1.74 GHz moved up about 6, to 30 / 29 / 35 (tt / ff / ss). Matt (2026-12-30): revisit the base's finger count at the final floorplan, when the wiring is final.

One thing to keep an eye on: at vg 0.15 V every leg is about 8 % below its current at 0.3 V, which makes the ring about 1 MHz per mV of supply.

## fine
name: Fine tuning leg
short: fine leg
sub: Vctrl → current, 40-48 MHz/V
cap: The loop's control voltage drives a small extra current into vg: about 16-19 MHz of range, enough for 1.4 coarse steps.

The fine leg is how the loop steers the ring. It turns the control voltage Vctrl into a small current with a transistor and a resistor (M1 2/0.5 µm and rppd 0.5 × 14 µm, about 7.2 kΩ), mirrors it 10 : 1 in PMOS and 1 : 1 in NMOS, and draws it from the ring's bottom rail vg.

I kept its gain low on purpose: 40-48 MHz/V at the ring. With bias B and the calibration taking care of the corners and temperature, the loop only needs one coarse step plus a little drift. A low gain keeps the control line's noise and ripple from moving the ring.

Over a 0.4 V window it covers 15.6-18.6 MHz at ss / tt / ff, at least 1.4 coarse steps. The mirror's pole is at 447 MHz, about 0.1° of lag at a 1 MHz loop. Schematic only.

- Layout matching (Matt, 2026-12-27): nothing special. A few % of error in the 10 : 1 or 1 : 1 mirror moves the gain and the loop bandwidth by a few % and the frequency by about 0.3 MHz, which the loop absorbs.
- Layout by AI, relaid out 2026-12-30: 16.8 × 5.6 µm = 94 µm² (was 501 µm², `layout/fine_leg_notes.md`).

## ring
name: Ring VCO
short: ring VCO
sub: five inverters at 1.74 GHz, fed from the bottom
cap: Five inverters in a loop. The current drawn from their bottom rail sets the speed: about 5.8 MHz per µA.

The VCO (voltage-controlled oscillator) is a ring of five inverters on 1.2 V low-voltage devices, NMOS 2.5/0.13 µm and PMOS 5/0.13 µm. Tiny Tapeout reserves the top metals, so there's no room for a good inductor, and a ring at 4 × the carrier gives exact 90° I and Q after a divide-by-4.

The inverters' sources sit on a shared bottom rail, vg, and the DAC and the fine leg draw current out of it: more current, faster ring. Tuning by current holds the corners within about ±5 %; tuning one transistor's gate voltage spread them more than 3 ×, so I rejected that.

The ring core has a first layout, 8.5 × 9.6 µm, with each PMOS folded into two fingers. Extracted, it runs 1 % faster than the schematic.

Rings are noisy. With bias B, the filters, the DAC and the fine leg attached, the phase noise is {pn1} at 1 MHz offset and {pn10} at 10 MHz, by the ISF (impulse sensitivity function) method on the schematic. Its figure of merit is ordinary; it is noisy because it runs on about a quarter of a milliwatt. The loop has to clean up the noise near the carrier, which is why the bandwidth is as wide as 1 MHz.

- Layout by AI (2026-12-30): the ring with its clock tap, `ring_vco`, 37.1 × 9.6 µm = 358 µm², now with its feedback resistor inside the outline (was 382 µm²); with the coarse DAC, `ring_dac`, 147.0 × 158.4 µm = 23 292 µm² (was 25 726 µm², `layout/ring_dac_notes.md`).

## chip:tx
name: Transmitter
sub: offset QPSK, about +5 dBm
cap: The divide-by-4 makes four carrier phases; the interpolator blends them for each symbol; the driver sends it off chip.

The transmitter turns the ring into a 433.92 MHz carrier whose phase carries the data. The [[quad|divide-by-4]] makes four phases, the [[pi|interpolator]] blends neighbouring ones for each symbol, and a [[ls|level shifter]] and the [[drv|driver]] on 3.3 V send it to the [[board|board]]. The [[rx|receiver]] comes later.

## quad
name: Divide by 4 for I and Q
short: ÷ 4
sub: four phases of 433.92 MHz, 90° apart
cap: Two flip-flops count the ring's cycles. Each output is high for two cycles in four, and one is a ring cycle behind the other: exactly 90°.

Two flip-flops in a ring (a Johnson counter) divide the 1735.68 MHz ring by 4. Their outputs, I and Q, are square waves at 433.92 MHz, and Q is always one ring cycle behind I: a quarter of the carrier's period, 90°, whatever the ring's duty cycle. With the inverses, that's four phases.

My FSK radio took its I and Q straight from a 5-stage ring's taps, which are 72° apart. Dividing a faster ring by 4 fixes that. Simulated at schematic level (below); the plot is an ideal illustration.

- The circuit (Matt, 2026-12-26): a twisted pair A, B (A.D = B̄, B.D = A; it starts by itself from any state, no reset) plus two plain copies, C (D = B) and D (D = C), all on the ring clock.
- The flip-flops (Matt, 2026-12-29): his TSPC (true single-phase clock) flip-flop, the main flip-flop of the divider's ÷2/3 cell used as a plain D flip-flop. Each has a small side inverter for Q̄ and an `inv_1`-sized tap inverter inside, so all four are identical and every Q sees the same load; a fifth, dummy flip-flop (clock tied low) loads D's output like the others (`xschem/quad_div4.sch`, `quad_ff.sch`).
- Why: the first version, `sg13g2_dfrbp_1` standard-cell flip-flops, failed at 1.74 GHz at ss on its extracted layout, from the cells' own parasitics (`layout/quad_div4_notes.md`).
- The AI's bench on the extracted layout, R and C (`sim/quad/tspc_quad.py`, ideal 40 ps clock edges, 1.74 GHz): phases within 0.04° of 90 / 180 / 270° on the rising edges at ss, tt and ff (0.29° on the falling edges, 0.45° for the fundamental), duty cycle 46.8-48.0 %. It divides up to 2.7 / 3.7 / 4.2 GHz at ss / tt / ff (ss fails at 3.2 GHz; 4.2 GHz was the highest tried). From all four power-up states it divides by 4 within 4.2 clocks.
- First-cut layout by AI (2026-12-29): 97.1 × 12.9 µm = 1 252 µm²; clock skew to the four cells 0.03-0.07 ps.
- Rejected: taking the twisted pair's Q̄ outputs as taps (5-10° early, `sim/quad/twisted_ring_std.py`); a ring of four `sdfbbp_1` flip-flops loaded at reset (exact phases, but fails at 1.74 GHz at ss, `sim/quad/ring4_std.py`).
- Layout (Matt): a symmetric clock to the 4 cells (one driver, equal branches, cells packed close). 1° at 434 MHz is 6.4 ps of skew; the aim is under 6 ps, checked on the extraction.
- Still to do: the real ring clock edge, and the tap buffers' real load (the phase interpolator).

## pi
name: Phase interpolator
short: interpolator
sub: offset QPSK, tap weights smoothed by an RC
cap: Blending two neighbouring phases sets the carrier's phase. Smoothing the blend with an RC of about 4 µs keeps the spectrum narrow.

QPSK (quadrature phase-shift keying) sends two bits per symbol as one of four carrier phases, at 25 k symbols/s. Switching between the taps abruptly would splatter power across the band, so the plan is a phase interpolator: a current-steering pair for each tap, with its tail current as the tap's weight. Blending two neighbouring taps gives any phase between them.

In the model, each weight is smoothed by an RC of about 4 µs on its tail transistor's gate. With offset QPSK, where Q changes half a symbol after I, the move is always between neighbouring taps and never through the middle, so the RC alone does all the smoothing. The 99 % bandwidth is 122 kHz, which needs a 200 kHz channel; against the ETSI EN 300 220-1 masks it has 26.6 dB to spare at +10 dBm.

Sized and modelled in Python, not designed at transistor level yet.

## ls
name: Level shifter
short: level shifter
sub: 1.2 V to 3.3 V
cap: The interpolator runs on 1.2 V and the driver on 3.3 V, so the 433.92 MHz signal has to be lifted in between.

The interpolator runs on the 1.2 V core and the driver on the 3.3 V VAPWR supply, so the 433.92 MHz signal needs a level shifter in between. Planned.

The level shifter is a known weak spot. On my OOK (on-off keying) radio it cost 1.5 dB of output power until it was resized.

## drv
name: TX driver and pads
short: TX driver
sub: 3.3 V VAPWR, hv devices, about +5 dBm
cap: The driver gets its own 3.3 V supply, so its 12 mA doesn't move the ring. About +5 dBm, estimated from my earlier radios.

The transmit (TX) driver is planned on the 3.3 V VAPWR supply with high-voltage (hv) devices. About +5 dBm is an estimate, scaled from my earlier radios at 3.3 V: the FSK radio on GF180 simulated +6.3 dBm, the OOK radio on sky130 about +3.2 to +4 dBm.

Why not the 1.2 V core: the driver's 12 mA through about 5 Ω of supply grid would drop 60 mV, which moves the ring about 34 MHz, more than the fine leg's whole range. And because that current changes with the data, it would frequency-modulate the ring. On VAPWR it is off the ring's supply, and the output gains about 8 dB.

The output leaves through Tiny Tapeout's analog switch and pad. The switch is 12.6 Ω (simulated), so the pad path is flat to 0.004 dB across the band. At +5 dBm the PLL's phase noise has 5.5 dB of margin to the ETSI mask in a 200 kHz channel.

## board
name: Board filter and antenna
short: board
sub: low-pass filter, then the antenna
cap: The driver's square wave carries strong harmonics, so the demo board needs a low-pass filter before the antenna.

The driver's output is a square wave, so its 3rd harmonic reaches the load at about −11.7 dBc. Above 1 GHz the limit is −30 dBm, so the demo board needs a low-pass filter with about 20-30 dB of loss at the 3rd harmonic.

My FSK radio's board filter (fifth order, 550 MHz corner) gives −55 to −60 dBc at the 3rd harmonic in simulation, with ideal parts. That filter is a paper design: not built or measured yet.

## rx
name: Receiver
short: receiver
sub: a later stage
cap: The receiver comes after the transmitter, from the same I and Q clocks.

The receiver comes later: first the PLL, then the transmitter, then the receiver. It will use the same I and Q clocks from the divide-by-4 to drive its mixers. A later decoder on the RP2350 limits the symbol rate: its ADC (analog-to-digital converter) at 500 kS/s, shared by I and Q with 4 samples per symbol, allows about 62 k symbols/s.

- Its channel filter: the [[cfilt|complex filter]] (next page).

## cfilt
name: Complex filter
short: complex filter
sub: telling the wanted signal from its image
cap: After the mixers the wanted signal turns one way and the image the other. A complex filter centred at +50 kHz keeps one and rejects the other.

- The receiver (Matt, 2027-01-01): low IF (intermediate frequency), limiting. LNA (low-noise amplifier) → I/Q (in-phase / quadrature) mixer → IF amplifier → complex filter → limiters → the RP2350's PIO (programmable input / output) times the edges.
- The receiver's LO (local oscillator) sits about 50 kHz off the carrier, so the wanted signal arrives at about 25-75 kHz.
- I and Q together make an arrow: I across, Q up. The wanted signal turns anticlockwise, +50 kHz. A signal 100 kHz below the carrier (the image) lands at the same 50 kHz but turns clockwise, −50 kHz.
- An ordinary low-pass filter on I and on Q sees only how fast the arrow turns, not which way. Centred at 0 Hz, the wanted signal and the image both lose about 9.8 dB.
- The complex filter cross-couples each pair of integrators: −ωc·Q into I and +ωc·I into Q, with ωc = 1 / (R_x C). A damping resistor R_d sets the bandwidth. That moves the low-pass up to +fc: it passes arrows turning anticlockwise near fc and cuts those turning the other way.
- Starting point (Matt): 3 poles, ±35 kHz about +50 kHz. The AI's model: 27.4 dB of image rejection for a tone at 50 kHz (Butterworth poles, ideal parts; about 24 dB weighted over the signal's spectrum, the AI's sketch).
- Untrimmed, R × C spreads about ±20 %, and the centre and the bandwidth both scale with 1 / RC. Resistors 20 % high: centre 41.7 kHz, ±29.2 kHz, the 75 kHz band edge 5.1 dB down, 29.8 dB of rejection. 20 % low: 62.5 kHz, ±43.8 kHz, 24.6 dB, the 25 kHz edge 1.5 dB down.
- So the resistors get a trim (Matt): 4 settings (2 bits), calibrated with a tone from the RP2350 switched into the filter's input and read on the debug mux.
- A 5 % mismatch in the cross-coupling resistors costs only 0.4 dB: the leak it makes is well under the image, and the two add as power.
- The view is the AI's ideal model (integrators, no noise, no clipping), slowed down: a 50 kHz arrow takes about 3.3 s per turn. It is not a circuit simulation; the filter has no transistor-level design yet.

## chip:dig
name: Digital and supplies
sub: control logic, and the two supply rails
cap: The control logic calibrates, watches the lock and sets the divider each cycle. Two supplies: 1.2 V for the core, 3.3 V for the amplifiers and the driver.

The [[ctl|control logic]], in Verilog and partly written, calibrates the ring, watches the lock and sets the divider's count every cycle. The chip has [[supply|two supplies]]: 1.2 V for the core, 3.3 V for the analog amplifiers and the TX driver.

## ctl
name: Calibration and control logic
short: control logic
sub: Verilog: SPI, ΣΔ and a frequency counter tested; calibration and lock detector planned
cap: The logic will find the coarse code once and check the lock; it already talks to the RP2350 over SPI and drives the divider's ΣΔ, in simulation.

The control logic is in Verilog. At power-up the coarse-code search (planned) counts the ring against the 25 MHz reference and picks the coarse DAC (digital-to-analog converter) code nearest 1735.68 MHz; then the loop takes over. A lock detector (planned) checks that the divided ring stays in step. The RP2350 sets the codes and reads the status through SPI (Serial Peripheral Interface) registers.

The sigma-delta modulator for the divider sits here too. How the data symbols reach the interpolator's weights isn't decided yet.

- Built so far (2026-12-26), written by the AI from Matt's decisions (`verilog/rtl/`): Caio Alonso's silicon-proven SPI peripheral `spi_reg` (from `calonso88/tt07_alu_74181`, on Tiny Tapeout's silicon-proven list), copied unchanged, our own register bank, a handshake into the ΣΔ's clock domain, the ΣΔ and a frequency counter.
- Pins: the Tiny Tapeout standard, uio[0..3] = CS, MOSI, MISO, SCK (Matt). 16-bit frames: 16 registers of 8 bits (table below, `docs/spi_registers.md`; every open field decided by Matt on 2026-12-30).
- A new channel {nint, frac} is written into holding registers, then copied into the ΣΔ in one go, so a change across a whole number can't tear. The copy crosses into the mod6 clock by a handshake: a toggle bit through 2 flip-flops, then the copy (Matt).
- The frequency counter: counts mod1 (or a second clock, still to be chosen) over 256-32768 project-clock cycles. With the loop open and a manual coarse code it measures the ring at every code; later the calibration will use it.
- Debug (Matt's rule: enough to find out what's wrong if the chip doesn't work): the ID and scratch registers and the counter are built; frac = 0 gives integer-N exactly (proved); N min / max and the digital and analog debug outputs have registers in the map but are not wired yet.
- Decided 2026-12-30 (Matt): `CTRL[0]` (sd_o2) selects second-order MASH, third order by default; the sd_en and sd_order fields are gone. A counter start while it is busy restarts the measurement (the start bit always reads 0; busy is STATUS[6]); sticky status bits are cleared by writing 1; a stopped clock gives a count of 0.
- Debug outputs (decided, not wired yet): digital, mod1, the reference, UP, DN and mod6 on 5 dedicated uo pins; analog, a mux to an analog pin for Vctrl, the ring's vg or bias B. Not the replica: the pin's load could make the replica loop oscillate.
- Tests: cocotb (a Python testbench) on Verilator, 14 / 14 pass (2026-12-30); deliberately broken versions (mutants) each fail 1-6 tests; one more is caught only by the formal proof. The ΣΔ alone: 5 / 5 against its model, with the second-order bit. Formal proofs (sby): the handshake and the counter's clock crossing, for any clock ratio and phase, and the ΣΔ.
- Size: about 23,400 µm² of standard cells before placement (1,159 cells, 292 flip-flops), against about 127,000 µm² for 2 × 2 tiles. Not optimised yet (Matt: too early).
- Not done yet: the coarse calibration, the lock detector, N min / max, the debug outputs, the tile's top level and pins, placement.

## supply
name: Supplies
short: supplies
sub: VDPWR 1.2 V and VAPWR 3.3 V
cap: The core runs on 1.2 V. A separate 3.3 V supply feeds the amplifiers and the TX driver, away from the ring.

Tiny Tapeout on CMOS5L gives a 1.2 V core supply (VDPWR) and, on tiles two high, a 3.3 V supply (VAPWR) that only our project and the analog multiplexers use. The core runs on VDPWR at 1.2 V.

- Supply corners (Matt, 2026-12-23): regulator 1.2 V ± 2 %, minus about 15 mV of drop through Tiny Tapeout's power network, so 1.16 / 1.2 / 1.23 V (rounded outwards). Was ± 5 % (1.14 / 1.26 V) until then.
- Matt's boards read 1.20 V; ± 2 % is a typical regulator datasheet guarantee. Recheck the drop with the layout.
- Some simulations on these pages were run at the earlier ± 5 % corners: each page says so.

VAPWR powers the charge pump's two amplifiers, whose hv input pairs need it to reach the whole Vctrl range, and the TX driver. It costs 15.36 µm of the 2 × 2-tile width. Still open: an RC filter on the amplifiers' VAPWR, against the driver's ripple, and maybe a regulator from 3.3 V for a quieter ring supply.

## more
name: More
short: More
cap: The repo has every simulation, its run command and the reasoning behind each decision.

Everything here comes from the repo: the simulation scripts, their results files and the notes on why each choice was made. The status file is the best place to see what's next.

Thanks for reading. I'll update this explainer as the blocks move from planned to simulated, and then to layout.
