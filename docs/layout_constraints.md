# Layout constraints

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

The rules the layout and the floorplan must follow, collected as each block is designed, so they are in one place when
layout starts. Matt makes the layout decisions; Claude (Anthropic's AI model, in Claude Code) keeps this file. Each
entry says who decided it and when, and where the reason is. Entries marked **(proposed)** are suggestions from the
AI that Matt has not decided yet.

The whole design (phase-locked loop (PLL), transmitter (TX) and receiver (RX)) goes into one Tiny Tapeout project:
aim for 2 × 2 tiles, up to 3 × 2 (6 tiles) is fine (Matt, 2026-12-27). Matt (2026-12-31): always 2 high, then 2, 3 or maybe 4 wide; he runs Tiny Tapeout, so a 3 × 2 or 4 × 2 VAPWR (the
3.3 V analog supply) template for CMOS5L is his decision.

## 1. Matching (per block)

| Block | Devices | Rule | Decided | Why / source |
|---|---|---|---|---|
| Coarse current DAC (digital-to-analog converter) | bit cells | common centroid, so a gradient cancels at the 31 → 32 code step | Matt, 2026-12-27 (matching session) | Monte Carlo step σ 0.086 LSB (least significant bit), STATUS roadmap 1b |
| Charge pump (CP) | main and replica current sources, PMOS pair and NMOS pair, each 4 : 1 | M M R M M, a dummy at each end, no extra area | Matt, 2026-12-27 | the 1.4 % UP / DN σ is random (area only); common centroid and dummies stop layout adding to it. STATUS item 6 |
| Phase-frequency detector (PFD) | UP and DN turn-off paths: reset NAND to each driver, each taper to its switch gate | equal wire length and capacitance; mirror the layout about the reset NAND; tapers next to their switches; same layers and neighbours for both paths | Matt, 2026-12-27 | a turn-off skew acts like current mismatch (178 µA × 5 ps ≈ 0.9 fC each way, a reference spur); a turn-on skew only moves the static phase. STATUS item 2a |
| Loop filter | C1 (81 fingers) and C2 (6 fingers) | build C2 from the same unit cell as C1 (same W, L, type, orientation); common centroid optional | Matt, 2026-12-27 | C1 / C2 sets the phase margin; a 10 % ratio error costs about 1.5°. STATUS item 0w |
| Bias reference B | MN1 : MN2 (1 : 4, constant-gm core) | D M2 M2 M1 M2 M2 D, and more area against threshold-voltage mismatch | Matt, 2026-12-27 | a few mV of mismatch is 10-20 % of the PTAT current (proportional to absolute temperature), off the null. Size from the Monte Carlo (`sim/bias/ref_b_mc.py`: mismatch adds 4σ 3.0-3.4 MHz of drift over 20-40 °C, B and DAC together). STATUS item 2b |
| Bias reference B | R1 (rppd 0.5 × 96 µm) and R2 (rppd 0.5 × 175 µm) | one unit rppd segment for both (same W, L, orientation, so the contact heads scale too); segments interleaved in common centroid, dummy segments at the ends | Matt, 2026-12-27 | the temperature null depends on R1 / R2. STATUS item 2b |
| Bias reference B | PMOS mirror on the core; PTAT and CTAT summing copies | 4 rows × 7 two-finger units (2/4 µm) sharing a drain: rows A B A \| MPA \| A B A, B A B \| MPB \| B A B, B A B \| MP2 \| B A B, A B A \| MP1 \| A B A (A = MCPA + MCCA on vb, B = MCPB + MCCB on vbb), both copy groups symmetric about both axes, diodes MP2 / MPB in the middle cells, a dummy at each row end; the 13th MCPA / MCPB finger at a row end | Matt, 2026-12-29 (the AI's first-cut proposal, accepted) | the copies set the PTAT share (0.308) and so the null. `layout/bias_b_notes.md` |
| Bias reference B | matched devices: the PMOS mirror / copies and MN1 : MN2 | no metal above Metal1 over their gates, and the same metal over every one of them: Metal1 source / drain straps only, the Metal3 tracks in channels beside the rows | Matt, 2026-12-29 | bias B's accuracy ripples into every other block, so it is worth the area (+1000 µm², `layout/bias_b_notes.md`) |
| Fine tuning leg | PMOS 10 : 1, NMOS 1 : 1 | none special | Matt, 2026-12-27 | a few % only moves Kvco and the loop bandwidth by a few % and the frequency by about 0.3 MHz, which the loop absorbs |
| Ring oscillator | the 5 stages | none needed | Matt, 2026-12-27 | stage mismatch only shifts the free-running frequency (calibration and the loop absorb it); one tap, I/Q from the ÷4 |
| ÷4 quadrature divider | clock to the 4 flip-flops | symmetric clock: one driver, equal branches, cells packed close; pattern details at layout time | Matt, 2026-12-26 | skew budget 6.4 ps per degree at 434 MHz, aim < 6 ps; check on the extraction. STATUS item 0u |
| Reference path vs divider path into the PFD | | none (a delay difference is only a static phase offset) | Matt, 2026-12-27 | |

## 2. Supplies and grounds

| Rule | Decided | Why / source |
|---|---|---|
| TX driver on 3.3 V VAPWR with high-voltage devices and a level shifter from 1.2 V; its own supply and return | Matt, 2026-12-20 | its 12 mA through about 5 Ω of grid on the 1.2 V core would move the ring about 34 MHz (more than the fine range), and modulation-dependent current would frequency-modulate the ring. STATUS 0a, CLAUDE.md |
| PFD, charge pump and reference buffer share a dedicated VDPWR trunk with its own ground, straight from the Tiny Tapeout power grid, not tapped off the digital block's wiring | Matt, 2026-12-26 | a buffer passes timing shifts at its input crossing; digital switching not tied to the reference edge would move it. STATUS item 10 |
| Loop-filter MOS caps: gate on Vctrl, source / drain / body to the charge pump's ground | Matt, 2026-12-26 | a cap to 3.3 V would need hv devices and put VAPWR ripple on Vctrl. STATUS 0w |
| The charge pump's two amplifiers on VAPWR (hv), output stage from 1.2 V | first cut by the AI, kept | STATUS item 6 |
| A local regulator from VAPWR for the ring: open option | Matt to decide | CLAUDE.md decisions table |
| Every block supply lands on a strap with enough Via3 cuts for its current (2 × margin); only a named allow-list of tiny blocks may be wired by the signal router | (proposed, from the mixed-signal skill) | a rotated block on an earlier chip reached ground through 17.6 Ω, invisible to LVS |
| A dedicated ground trunk for each sensitive block (ring, bias B, charge pump / loop filter) | (proposed, from the mixed-signal skill) | on the OOK radio sensitive blocks were 27-67 Ω from their supply through other blocks' rails |

## 3. Net classes

**Sensitive** (keep short, away from aggressors; shield or space where they run near one):
- Vctrl and the loop filter's internal node (high impedance; any coupled charge is a spur)
- vg (the ring's low-side node, fed by the DAC and the fine leg)
- the DAC's filtered gates vbf and vbbf (1.26 MΩ × 10 pF, τ about 13 µs: a coupled step takes tens of µs to decay, as the night-3 bench fault showed)
- bias B's internal nodes and outputs: n1, n2, nr, xc, yc, zc, vb, vbb
- the charge pump's replica and bias lines: rep, pb, nb
- the reference into the PFD (timing: any coupled edge is phase noise)

**Aggressors:**
- the ring's 5 nodes and its clock tap (1.74 GHz, rail to rail)
- ck, the ÷2/3 chain and mo1 / mo6
- the ÷4 outputs and later the phase interpolator
- the TX driver and its level shifter (3.3 V, the largest current swing)
- the digital block (sigma-delta, SPI, register bank, counters) and the 25 MHz clock tree
- the PFD's UP / DN and their drivers (fast edges into large gates)

**Supplies:** VDPWR (1.2 V core), VAPWR (3.3 V), the dedicated PFD / CP / reference trunk, VGND.

## 4. Keep-outs and placement (proposed until the floorplan)

- Ring and divider prescaler close together (short 1.74 GHz clock wire); ring away from the TX driver.
- Loop filter next to the charge pump output and the fine leg input (short Vctrl).
- Bias B away from hot spots (TX driver, the 120-finger DAC base) so its temperature null sees the ring's temperature.
- No debug pin on a high-impedance node (Vctrl, vbf, vbbf, bias nodes): pad leakage (nA) × MΩ = mV. Tap a low-impedance node through a debug-only switch.
- Pins: standard Tiny Tapeout pinouts (SPI on uio[0..3]); 6 analog pins; the reference on the clk pin (Matt, 2026-12-26).

## 5. Check on the extraction

- Charge pump: static charge (−3.3 fC in the schematic), UP / DN mismatch, the replica loop's phase margin (Cc 20 pF MOS cap against bias).
- PFD: UP / DN turn-off skew.
- ÷4: clock skew to the 4 cells (< 6 ps).
- Ring: vg headroom at ss (each 5 % of slowdown costs 15-17 mV; 9 mV spare in the schematic without the clock tap). **Sign-off check (Matt, 2026-12-29):** the first-cut block extraction leaves about 3 mV at ss 1.14 V (vg 0.143 V against the DAC's about 0.14 V; more at 1.16 V); accepted for now, recheck on the full extraction. After the clock-tap fix (B1 3× wider, same day) it is about 1 mV at ss 1.14 V and 19 mV at 1.16 V.
- Bias B: the temperature null with the real copy finger counts.
- Coarse DAC always-on base finger count (120 drawn; Matt's 108 pending since 2026-12-23): **decide at sign-off on the full extraction (Matt, 2026-12-29).** After the first-cut layout and the clock-tap fix the lock codes moved up about 6 (tt 24 → 30 on today's sheets and the extraction), so the window is now off-centre the other way from the 2026-12-23 finding; pick the count that centres the codes over every corner, with the layout's slowdown included.

## 6. Shape flexibility for the floorplan

The block layouts of 2026-12-29 are a first cut by the AI (Claude) with no floorplan behind them. Matt (2026-12-29):
mark which blocks are easy or cheap to reshape, so the floorplan knows which to bend. "Easy" means the generator can
re-flow the block with no schematic change; "moderate" means a small schematic change or a matching pattern to keep;
"costly" means sizing or performance work.

| Block | First-cut size | Reshape cost | How |
|---|---|---|---|
| Loop filter | 165 × 13 µm (R one straight 123 µm rppd) | easy | split R into 2 × 61.5 µm in series (schematic: two resistors, one more pair of contact heads, R up slightly) and stack the capacitor rows; C2 stays at the Vctrl end. Matt: keep as it is until the floorplan |
| ÷4, reference buffer | 78 × 8 µm, 7 × 4 µm (standard-cell rows) | easy | re-flow the rows; keep the ÷4's balanced clock tree (equal leaf lengths) |
| Bias reference B | 95 × 74 µm (7014 µm², some space unused) | moderate | the matched arrays (PMOS copies, MN1 : MN2, R1 / R2 segments) keep their common-centroid patterns; the rest re-flows |
| Coarse DAC | 147 × 160 µm (with the ring 147 × 175 µm) | moderate | the bit array's rows and columns can change if the common centroid is kept; vg stays short to the ring. **Growth margin (Matt, 2026-12-29): reserve room for one more always-on base row (23 finger pairs, 46 fingers of 2/2 µm, about +60 µA, about 35 codes of range) next to the base rows,** so the base can grow at sign-off without moving other blocks |
| Ring VCO | 30 × 12 µm | fixed (tiny) | keep; place it at the DAC's vg spine and next to the divider's first cell |
| Fine leg | 27 × 19 µm | easy | small, no matching |
| Charge pump + PFD | (pending) | | |
| Divider + clock buffer | (pending) | | |

## 7. Decoupling per block (padding for the floorplan)

Matt (2026-12-29): don't pack the blocks together and fill the gaps with decap afterwards. Each block states how much
decoupling it wants, and the floorplan uses that as the padding around the block (decap cells placed at the block's
own supply pins, where they help; decap behind 10-20 Ω of mesh does little, mixed-signal skill). Decaps are easy to add
at layout time, so the numbers only need to be estimates now. Decap cells go on the schematic sheets too, so LVS
still matches.

Way to estimate each block's figure (AI's suggestion, confirmed by Matt 2026-12-29): the charge Q the block draws from
its supply in one fast edge (switched capacitance × VDD, or the current step × edge time), against an allowed local
supply bounce ΔV (say 10 mV on the 1.2 V core): C_decap ≥ Q / ΔV, then turn it into an area at the decap cell's
fF/µm² and round up.

| Block | Supply | Switched C or current step | Preferred decap | Padding area | Notes |
|---|---|---|---|---|---|
| Ring VCO + tap | VDPWR (ring) | (to estimate) | | | rail to rail at 1.74 GHz, the largest aggressor in the PLL |
| Divider first cells + clock buffer | VDPWR | (to estimate) | | | 1.74 GHz, about 100 fF of clock gate |
| ÷4 | VDPWR | (to estimate) | | | 1.74 GHz clock; about 37 µm of spare row in the first cut |
| PFD + charge pump + reference buffer | dedicated VDPWR trunk | (to estimate) | | | fast edges into large switch gates; their own trunk and ground |
| Bias B, DAC, fine leg, loop filter | VDPWR | DC | little or none | | quiet blocks: keep aggressors' decap off their rails |
| Digital (sigma-delta, SPI, registers) | VDPWR | (from synthesis) | | | 25 MHz clock tree, mod1 / mod6 |
| TX driver (later) | VAPWR | about 12 mA | | | its own supply and return |

