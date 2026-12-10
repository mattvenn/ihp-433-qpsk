# Status (2026-12-08)

Pick up from here. The decisions are in `CLAUDE.md`, the simulation write-up in `docs/vco_results.md`, every check
with its run command in `docs/verification.md`.

## Where the design is
- **VCO:** a 5-stage single-ended ring (NMOS 2.5/0.13 µm, PMOS 5/0.13 µm) on 1.2 V low-voltage devices, fed from
  its bottom rail vg by a current. 1.74 GHz at tt takes about 205-230 µA.
- **Coarse tuning (Matt's sizing, checked with an ideal source):** a 30 µA always-on base plus a 6-bit current DAC
  with a 7 µA step, 30-471 µA. 1.74 GHz falls at codes 23-28 across ss / tt / ff. The step per code is about 45 MHz
  mid-range (33-70 MHz end to end).
- **Fine tuning:** not designed yet. A small analog current leg driven by the loop filter.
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
   build/prelayout/prelayout_findings.txt). Still to add: the DAC and its wiring on vg.
3. Reduce the ring's capacitance per stage or its supply need: e.g. 3 stages instead of 5 (the ÷4 gives the
   quadrature), about 3/5 of the current at the same frequency; likely costs phase noise.
4. A different supply arrangement, after checking what Tiny Tapeout on IHP provides and the device ratings.

## Next steps
0. **System model started** (`model/pll_model.py`, `model/README.md`): with the assumed numbers the PLL adds
   0.16° rms (0.3 % EVM) over the QPSK signal band and 4.25° over 1 kHz-12.5 MHz. The noise budget therefore has
   to come from out-of-channel specs not chosen yet (emissions, reciprocal mixing, spurs, settling). The reference
   is unmeasured: measure the RP2350's 25 MHz phase noise on the bench.
0b. **Transmitter direction from the model** (`model/tx_spectrum.py`, `model/README.md` Tables III-VI): offset QPSK
   from the ÷4 taps through a phase interpolator (a current-steering pair per tap, the tail current as the weight),
   each weight smoothed by an RC of about 4 µs on the tail transistor's gate, biased at about 0.4 V when off. Model:
   −57 dBc out of band with no staircase. The pad path is flat across the band (12.6 Ω CMOS5L switch, simulated); a
   board low-pass filter is needed for the harmonics. Against the ETSI EN 300 220-1 masks (`model/etsi_mask.py`): 26.6 dB of margin at +10 dBm in a
   200 kHz channel, in the model. Harmonics need a board low-pass filter (the GF180 one is still a paper design);
   the 2nd harmonic also depends on the output stage's symmetry. Power and duty-cycle rules (ERC/REC 70-03,
   EN 300 220-2) still to confirm.
1. Quick ring layout and extraction at ss to settle the headroom; then the DAC or ring change only if needed.
2. Re-characterise the NMOS at the finger width the DAC will use (10 µm fingers carried 1.8× the 1 µm current per µm).
3. Size the fine leg: its range must cover at least one coarse step (about 70 MHz at the low end) plus drift.
4. Real current DAC (mirrors), then ring phase noise, then a phase-domain loop model to choose the bandwidth,
   charge-pump current and loop filter.

## Decide next (2026-12-10): the DAC's bias reference
Two candidates, schematic only, in `sim/bias/results/summary.md`: **Ap** (constant-gm with PMOS input, 75.5 % of R
in rsil; 8 transistors) and **B** (constant-gm PTAT + VGS/rppd CTAT, 31 % PTAT; 16 transistors). Both hold the ring
within 3 MHz over 20-40 °C. B also cancels the corner spread (ring 1817-1846 MHz over ss / tt / ff, against
1671-2010) and is about 8 × less supply-sensitive (+5 against +41 MHz over 1.14-1.26 V). Either needs an RC filter,
whose capacitor is the largest part. The plain NMOS-input constant-gm (A) has no null with IHP's resistors.
Resistor corners (2026-12-10, `sim/bias/res_corners.py`): rppd ±10 % moves the ring about ±15 % with B (±30 % with
Ap) whatever the MOS corner; calibration removes it, but the coarse DAC's range must cover it (e.g. 7 bits of about
15 MHz).
Side finding: lv models do not scale with width in one finger; build wide devices from 2 µm fingers and re-check
the DAC's 10 µm devices.

## To do (not urgent)
- **Ask IHP about `pre_layout`.** Post on the IHP-Open-PDK GitHub discussions: what is the flag meant for, and should
  it stay 1 for magic- and kpex-extracted netlists? We keep 1 for now (findings: about 5.9 fF of gate overlap per node
  that neither extractor adds back; `build/prelayout/prelayout_findings.txt`), but IHP doesn't document it.
