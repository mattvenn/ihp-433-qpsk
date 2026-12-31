# Project rules: IHP QPSK PLL

A phase-locked loop (PLL) for a 433.92 MHz quadrature phase-shift keying (QPSK) radio, on IHP CMOS5L through Tiny
Tapeout. Built in stages: **the PLL first, then a QPSK transmitter, then the receiver.** Matt's previous radio
(`mattvenn/gf-433-fsk-radio`, GF180, FSK) is the reference for flow, style and verification habits.

## How this project works: a learning project, and Matt designs it
- **Matt leads the schematic design.** He chooses topologies, bias points and sizes, predicts results by hand, then
  simulates. Claude asks the questions, checks the reasoning and reviews; it does not design blocks for him unless
  asked. Help him build "design muscles": characterise devices, then size from current density and gm/I_D.
- **Before any teaching or review session, read the teaching notes** at the top of
  `../circuit-design-learnings/razavi_progress.md` (the private repo `mattvenn/circuit-design-learnings`, cloned next
  to this one). They say how Matt likes to be taught; this repo is public, so they are kept there.
- **Learning tracking lives in that repo**, never here: `razavi_progress.md` (scores, drill and design-exercise rows,
  the "ask again" list, teaching notes), `formula_sheet/` (add formulas as they come up, with a "valid when" line),
  `interactive/pole-zero-playground.html`, and `README.md` (learning goals, this project's decisions).
- Figures with matplotlib, in blue, orange and black with line styles and labels; never red or green.
- Expand every acronym at first use.
- **Commit and push only when Matt asks**, or as part of a task he asked for. Stage named files only, never
  `git add -A`.

## Repo layout (as the GF180 radio, `mattvenn/gf-433-fsk-radio`)
- Run everything from the repo root with `tools/osic-mac <command>` (pinned `hpretl/iic-osic-tools:2026.05`, PDK
  ihp-sg13g2). The tracked root `.spiceinit` is copied into `build/` and into each script's `build/<name>/`.
- `sim/<block>/` scripts and decks, `sim/<block>/results/` text results; `docs/img/` figures; `build/` generated, not
  tracked. Long jobs: `tools/longrun <name> tools/osic-mac ...` (log and done-marker in `build/`).
- `STATUS.md` short and current; `docs/vco_results.md` (and later one results doc per block); `docs/verification.md`
  every check with its run command; `docs/history.md` per-block history; `docs/agent_start.md` for a new session.
- `xschem/`, `layout/`, `model/`, `verilog/` and the Tiny Tapeout template files arrive as the work reaches them.

## Decisions so far (2026-12-08)
| | Choice | Why |
|---|---|---|
| Carrier | 433.92 MHz | the same band as the FSK radio |
| Reference | 25 MHz from the RP2350 | harmonics at 425 / 450 MHz, 8.9 MHz clear of the carrier |
| Divider (input decided 2026-12-22, Matt) | fractional-N **from the ring: N ≈ 69.43** (1735.68 / 25 MHz), first stage at 1.74 GHz | 433.92 isn't a whole multiple of 25. From the ÷4 output (N ≈ 17.36, 434 MHz, standard cells) each step is 4 × longer (2300 against 575 ps): sigma-delta noise +12 dB, 11.1° rms at 1 MHz (6.3° at its best bandwidth, 550 kHz) against 4.0° (`model/pll_model.py --sd-step 4`) |
| VCO | **ring only**, at about 1.74 GHz (4 × carrier) | Tiny Tapeout reserves the top metals: no usable inductor |
| Quadrature | ÷4 divider from the 4× ring | exact 90° I/Q (the FSK radio's 5-stage taps gave 72°) |
| Tuning | segmented current DAC (coarse band, calibrated once) + a small analog current leg on the loop filter (fine, low VCO gain) | Matt's GF180 approach, known to work |
| Coarse DAC (2026-12-08, Matt; ideal-source check only) | 30 µA always-on base + 6-bit DAC, 7 µA step (30-471 µA), about 45 MHz per code mid-range | current tuning is about 6-7 MHz per µA and holds the corners within about ±5 %; 6 bits leave about 15 codes of margin at each end |
| Tuning range | was ±30 % (1.3-2.3 GHz); **under review**: with current tuning the need is 1.74 GHz at every corner plus layout slowdown | the ±30 % came from gate-voltage tuning's corner spread |
| Loop bandwidth | about 0.5–1.25 MHz, final value where the ring's phase noise crosses the reference path's | ring VCOs are noisy: wide loop; f_ref / 10 (f_ref / 20 for fractional-N) ceiling |
| Symbol rate | 25 k symbols/s (50 kbit/s); 50 k stretch | the RP2350 ADC (500 kS/s shared by I and Q, 4 samples per symbol) caps a later receiver at about 62 k |
| Budget (updated 2026-12-20, Matt) | **2 tiles high (all analog projects are); aim for 2×2 = 4 tiles, at most 3×2 = 6**; 6 analog pins | 6 tiles is the usual maximum for an analog project; the CMOS5L multiplexer branch generates analog templates only 1×2 and 2×2 so far |
| Fine tuning (2026-12-09, Matt; resized 2026-12-11) | low-drift bias reference (B) **and** automatic coarse recalibration; coarse DAC **6 bits of about 11 MHz** (covers ±20 % about 1.74 GHz: rppd ±15 % plus margin); fine leg **Kvco about 40-50 MHz/V** (one step + about 8 MHz drift over 0.6 V, with margin) | B cancels the MOS corners and the temperature drift, so only the resistor corner sets the range; a low Kvco keeps the control line's noise and ripple small. The 30 µA + 6 × 7 µA DAC row below predates B |
| DAC bias reference (2026-12-11, Matt; reconfirmed 2026-12-13) | **B: PTAT + CTAT sum** (constant-gm + VGS/rppd), with an RC filter on its output. **Main reason: it cancels the process corners** (allowing 11 MHz coarse steps and a low Kvco); also continuous TX without recalibrating (self-heating 1-2.5 °C: 9-17 MHz with a plain reference, < 0.5 MHz with B, `model/self_heating.py`) | nulls the ring's temperature drift, cancels the MOS corner spread (±1 %) and is about 8 × less supply-sensitive than the constant-gm + rsil option; rppd's ±10 % corner still moves the ring about ±15 %, which the calibration removes (`sim/bias/results/summary.md`) |
| Supply / temperature (supply updated 2026-12-23, Matt) | **regulator 1.2 V ± 2 %, minus about 15 mV of drop through Tiny Tapeout's power network (about 0.1 V at 20 mA; the PLL draws about 1-3 mA): corners 1.16 / 1.2 / 1.23 V** (rounded outwards), regulated and steady after calibration; **room temperature, 20-40 °C** (bench use) | Matt's boards read 1.20 V (±0.4 % meter resolution); ±2 % is a typical datasheet guarantee. Was ± 5 % (1.14 / 1.26 V, as the GF180 radio) until night 1. Recheck the drop with the layout. Temperature widened from 27 °C on 2026-12-09 |
| Loop filter (2026-12-20, Matt; starting point) | **C_total 10 pF (C1 9.3 pF, C2 0.72 pF, R 64 kΩ), I_cp 178 µA**, at 1 MHz bandwidth and 60° phase margin (third-order passive filter) | at a fixed bandwidth I_cp scales with C, so the leakage and mismatch spurs do not depend on C (`model/cp_spurs.py`): pick the smallest C that stays well above parasitics. MOS-capacitor gate leakage sets the spur floor, −56 dBc at ff / 40 °C / Vctrl 0.93 V |
| Supply on the CMOS5L shuttle (2026-12-20, from the TT team) | **core VDPWR 1.2 V confirmed; a 3.3 V VAPWR rail is available on tiles 2 high** (not on 6×4 / 8×4) | VAPWR powers only our project and the analog muxes; **nothing from Tiny Tapeout puts noise on VDPWR** (the TT mux is a plain multiplexer, no other design runs: Matt, 2026-12-30, third reminder), so its noise is our own digital's. VAPWR is a bit quieter, and our current can be measured on its own. The VAPWR gate costs 15.36 µm of width: 2×2 is 419.52 × 313.74 µm without, 404.16 × 313.74 µm with (−3.7 %). Open options (Matt to decide): a regulator from 3.3 V for a quiet ring supply; a 3.3 V TX output stage later. tnt on the TT Discord; `tt-multiplexer` branch `dev-ihp-sg13cmos5l` |
| Modulation and channel (2026-12-20, Matt; direction from 2026-12-08) | **offset QPSK from the ÷4 taps through a current-steering phase interpolator, tail weights RC-smoothed (about 4 µs); 200 kHz operating channel** | 99 % bandwidth 122 kHz, so 100 kHz doesn't fit; modulation 26.6 dB under the ETSI mask at +10 dBm (`model/etsi_mask.py`); PLL phase noise 5.5 dB under it at +5 dBm (1.3 dB in a 100 kHz channel). About 8 channels in the 1.74 MHz band |
| TX driver supply (2026-12-20, Matt) | **separate: 3.3 V VAPWR with hv devices**, level shifter from 1.2 V; about +5 dBm (scaled from GF180 +6.3 / sky130 +3.2…+4 dBm), so the 2×2 VAPWR template (404.16 × 313.74 µm) | on the 1.2 V core its 12 mA through about 5 Ω of grid drops 60 mV, which moves the ring about 34 MHz (K_vdd 563 MHz/V) against a fine range of about 25 MHz, and the modulation-dependent current would frequency-modulate the ring; +8 dB of range. ETSI: 5.5 dB of phase-noise margin in a 200 kHz channel (`model/pn_mask.py`). Cost: the level shifter (the OOK radio's lost 1.5 dB until resized) |
| Capacitors (2026-12-12, Matt) | **no MIM**: CMOS5L has Metal1-4 + TopMetal1 (no Metal5, where SG13G2's MIM sits) and the top metal carries Tiny Tapeout's power grid. Use MOS capacitors (about 10-15 fF/µm², voltage-dependent) or interleaved metal fingers on Metal1-4 (about 1-2 fF/µm²) | the loop filter's tens of pF must be MOS caps to fit; check how C varies over Vctrl 0.34-0.93 V |
| PFD (2026-12-22, Matt) | **standard-cell logic (edge-to-pulse with 5 `inv_1` into a NAND SR latch; reset = NAND of the AND and its copy through 2 `inv_1`) + custom driver per switch gate: AND (PMOS) / OR (NMOS) with a 2-`inv_1` copy delays only the turn-off edge, then a 2-stage taper 2/4 → 7/15 µm** | standard-cell flip-flops reset in 352-531 ps and crossed mid-supply (−8.6 fC, about −62 dBc); this crosses at the rails, −3.3 fC worst (about −70 dBc, under the −56 dBc leakage floor), reset 292-435 ps, kept over the 200 ps target (`docs/cp_results.md` Result 6) |
| Receiver IF (2026-12-31, Matt) | **low IF: the receiver LO about 50 kHz off the carrier, signal at about 25-75 kHz**; the PLL corrects the crystal offset (up to about ±17 kHz) so the IF stays near 50 kHz; the RP2350 removes the remaining 50 kHz (digital mixer) and does carrier recovery | zero IF puts QPSK at 0 Hz once locked, on top of DC offsets, LO self-mixing and flicker, and a high-pass would remove the data; at low IF coupling caps work as in the FSK radio. Cost: the image 100 kHz below the carrier, rejected only as well as I and Q match; the ÷4 LO is near-perfect, so the baseband paths set it (next: their matching for about 35 dB). Keeps the band under the RP2350 ADC's 125 kHz Nyquist limit (250 kS/s per channel) |
| Process | IHP CMOS5L = SG13G2 MOS without bipolar, 5 metals; fast ring on 1.2 V low-voltage devices (min L 0.13 µm) | |

## Status, results and next steps
- **`STATUS.md`**: where the design is, the open issue, next steps. Keep it short and current.
- **`docs/vco_results.md`**: every simulation so far with figures, tables and run commands (technical-writing style).
- The teaching log (what Matt answered, slips, "ask again" items) is in `circuit-design-learnings/razavi_progress.md`,
  session rows from 2026-12-06 on, not here.

Summary (2026-12-08):
- Plain 5-stage ring (NMOS 2.5/0.13 µm, PMOS 5/0.13 µm, 2 fF per node, 1.2 V): ss 2.93, tt 3.59, ff 4.40 GHz.
- Device characterisation at W = 1 µm (`sim/devices/mos_char.py`). **10 µm fingers carry 1.8× the current per µm of the 1 µm
  device (narrow-width effect): re-characterise at the finger width used.**
- Gate-voltage tuning (one 160/0.5 µm starving NMOS) rejected: about 200 MHz per 10 mV, corners spread more than 3×.
- Current tuning: about 6-7 MHz per µA, corners within about ±5 % at the same current. Ideal 30 µA + 6-bit × 7 µA
  feed: 1.74 GHz at codes 23-28 (ss / tt / ff).
- **Headroom:** at ss, 1.14 V, 1.74 GHz the schematic leaves 0.149 V on vg (DAC needs about 0.14 V); each 5 % of extra
  slowdown from layout parasitics costs 15-17 mV. The earlier "15 % on top of ss" double counted (15 % = sky130
  silicon vs extracted tt; GF180 silicon came out near tt). Next: a quick ring layout and extraction.

## Next steps
1. **Resume at (2026-12-12):** bias reference B as a schematic (STATUS item 2b), then the coarse DAC with it. The fine
   leg is complete at schematic level (Kvco about 40-48 MHz/V, ≥ 1.4 coarse steps, `sim/fine/fine_leg_full.py`).
2. Re-characterise the NMOS at the DAC's finger width; then the real current DAC (mirrors) and its headroom.
3. Ring phase noise; then a phase-domain Python model of the loop to choose the bandwidth, charge-pump current, R, C
   and C2; then PFD + charge pump, the divider, the loop filter; then a full lock transient (long run: big machine).

## Simulation habits (from the FSK radio)
- Iterate at 27 °C on tt / ss / ff; full PVT and Monte Carlo on the extracted layout only for sign-off.
- **Keep the laptop light.** Heavy runs (full PVT, MC, long transients, anything over about 30 min) go on the queue
  in `docs/big_machine_queue.md` and run as one batch on the big machine (Matt, 2026-12-09).
- Judge runs by their output files and log tails, not exit codes; check for "singular" and "Transient op started".
- Measure ring frequency at mid-swing of the actual swing: rail to rail here (0.6 V), but vg…VDD in a starved ring.
- Models: `.lib $PDK_ROOT/ihp-sg13g2/libs.tech/ngspice/models/cornerMOSlv.lib mos_tt` (`mos_ss`, `mos_ff`);
  devices `sg13_lv_nmos` / `sg13_lv_pmos`; PSP model loaded through `.spiceinit` (psp103 .osdi).

## Public docs
Matt's global rules: the **Made with Gen AI** badge on anything shared publicly; write "Zero to ASIC Course", never
"Zero to ASIC"; his technical-writing style (plain and factual, acronyms expanded, problem → fix → evidence, honest
limits, "Fig. N." captions with the measured value).
