# History

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](../README.md#how-it-was-made)

Per-block history: what was tried, what was decided and why. Newest at the bottom of each block. The numbers and
figures are in `docs/vco_results.md`.

## VCO (voltage-controlled oscillator)
- **2026-12-06: ring only, 4 × the carrier.** Tiny Tapeout reserves the top metals, so there is no usable on-chip
  inductor. A ring at about 1.74 GHz divided by four gives exact 90° I/Q (the GF180 radio's 5-stage taps gave 72°).
- **2026-12-06: plain 5-stage ring** (NMOS 2.5/0.13 µm, PMOS 5/0.13 µm): 2.93 / 3.59 / 4.40 GHz at ss / tt / ff,
  so five stages reach 1.74 GHz with room for tuning and layout.
- **2026-12-06: device characterisation** at W = 1 µm for sizing by current density and gm/I_D.
- **2026-12-08: one starving NMOS tuned by its gate voltage**, sized by hand (160/0.5 µm, 0.1 V of overdrive, 0.2 V
  of headroom). Rejected: about 200 MHz per 10 mV and a corner spread of more than 3× at the same voltage. It also
  showed the narrow-width effect: 10 µm fingers carry 1.8× the current per µm of the 1 µm characterisation.
- **2026-12-08: tune with current instead** (about 6-7 MHz per µA, corners within about ±5 % at the same current).
  Coarse DAC sized by hand: from 5 bits with a 110 µA base, to 130 µA for layout slowdown, to 6 bits when the needed
  span outgrew 5 bits, then a 30 µA base to centre the range. Checked with an ideal current source.
- **2026-12-08: supply and temperature spec:** 1.2 V ± 5 %, 27 °C only.
- **2026-12-09: temperature widened to room temperature, 20-40 °C** (Matt); the supply at the pins is regulated
  and steady after calibration, but the on-chip grid drops about 0.1 V per 20 mA (Tiny Tapeout), so switching the
  transmitter on still steps the ring's supply. Ring at a fixed 220 µA: −84 / −102 / −120 MHz/V (ss / tt / ff;
  faster at lower supply) and +0.25 / +0.45 / +0.61 MHz/°C (`sim/vco/ring_sensitivity.py`). First estimate of the
  fine leg's range: one coarse step (about 45 MHz) + about 6 MHz supply step + about 12 MHz temperature + margin,
  before the DAC reference's own temperature drift.
- **2026-12-08: headroom found to be the limit at the top end.** A wider ring NMOS barely helps (+16 mV for +19 %
  current). The ss / 1.14 V / 15 % slowdown case leaves 0.096 V for the DAC. Open.
- **2026-12-09: the 15 % slowdown was double counted.** It is sky130 silicon against extracted tt (about the ss
  corner); GF180 silicon came out near tt (Matt). At ss, 1.14 V and 1.74 GHz with no extra slowdown, vg is 0.149 V
  (9 mV spare); each 5 % of parasitic slowdown costs 15-17 mV. Matt: a supply change is out; next a quick ring layout
  and extraction, then decide between a lower-V_DSsat DAC and a 3-stage ring if needed.
- **2026-12-09: fine-leg drift strategy (Matt):** both a low-drift bias reference and automatic coarse recalibration,
  to keep Kvco low. A constant-gm reference holds gm, so its current rises as mobility falls with temperature.
- **2026-12-09: first ring layout and extraction.** 2.2-2.6 fF per node (guess 2 fF), 2.9 % slower than the
  schematic; ss / 1.14 V / 1.74 GHz leaves vg 0.136 V. `pre_layout` question open (0.208 V if it should be 0).
- **2026-12-09: `pre_layout` settled.** Keep 1 (the default) for magic and kpex netlists. Op-point: pre_layout=1 adds
  about 3.5 fF of gate overlap per inverter; on the ring it is worth about 5.9 fF per node, against 0.7 fF (magic)
  or 1.55 fF (kpex 2.5D) of extracted wiring, so 0 under-counts badly. Neither extractor adds gate-to-diffusion or
  gate-to-contact C; IHP does not document the flag's intent (probably meant for its commercial decks).
- **2026-12-09: ring v2, folded PMOS.** Two 2.5 µm fingers with a shared drain halve the PMOS drain junction
  (AD 1.70 → 0.95 µm², PD 10.7 → 5.8 µm) and cut wiring C to VDD 1.05 → 0.80 fF per node. Extracted ring now 1 %
  faster than the schematic; ss / 1.14 V / 1.74 GHz vg back to 0.150 V. Folding the NMOS as well: 0.4 % faster but
  about 10 mV less vg (probably the narrow-width effect), not adopted. Scripts moved to `layout/` (drc.sh, lvs.sh,
  pex.sh, pexfix.py, rcfix.py) and `tools/render_gds.py`.
- **2026-12-09: bias reference candidates (AI study, Matt to choose).** Ap (constant-gm, PMOS input, rsil + rppd)
  and B (PTAT + CTAT) both null the ring's temperature drift; B also flattens the corner spread and the supply
  sensitivity. NMOS-input constant-gm cannot null with rsil (+3100 ppm/°C; needs about +3400). Summary in
  `sim/bias/results/summary.md`.
- **2026-12-11: bias reference B chosen (Matt).** PTAT + CTAT sum over the constant-gm with rsil + rppd. Resistor
  corners checked first (2026-12-10): rppd ±10 % moves the ring ±15 % with B, ±30 % with Ap.
- **2026-12-11: coarse DAC and fine leg resized (Matt).** With B the coarse DAC only covers the resistor corner:
  6 bits of about 11 MHz over ±20 %. Drift left about 8 MHz, so the fine leg needs Kvco about 40-50 MHz/V (was
  130 MHz/V with a 45 MHz step and 35 MHz of drift).
- **2026-12-21: dummy buffer re-sized (Matt).** Its charge depended on the previous pulse (2.5 % after a change of
  direction) because the 7 MHz first cut didn't settle in 40 ns. A larger C_dum didn't help. Chosen from a sweep: 40/0.45 µm
  pair, 40 µA tail, Cc 2 pF: 17 MHz, 58°. Cost: 40 µA and 2 dB of static spur (`docs/cp_results.md`, Result 5).
