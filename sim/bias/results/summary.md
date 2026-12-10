# Bias reference for the coarse current DAC: Ap (constant-gm, rsil + rppd) against B (PTAT + CTAT)

2026-12-09, schematic only. The study and this write-up were done by the AI (Claude), set up from Matt's brief; Matt
chooses between the candidates. IHP SG13G2 low-voltage (lv) devices, 1.2 V. PTAT = proportional to absolute
temperature (rises with T); CTAT = complementary to absolute temperature (falls with T).

## Method
- Each reference ends in a PMOS copy of about 20 µA into the DAC diode MD (2 × 10/1 µm), an optional RC filter
  (rhigh about 163 kΩ, ideal 10 pF, corner about 100 kHz), then MO (22 × 10/1 µm), drain held at 0.4 V; its current
  (about 220 µA) is the DAC current. An ideal copy of it feeds the ring of `sim/vco/ring_sensitivity.py`.
- Every device wider than 2 µm is built from 2 µm fingers, because the lv models do not scale with width in a
  single finger (a 32 µm NMOS finger carries 1.87 × the current per µm of 2 µm fingers; PMOS fingers above about
  16 µm carry less current than an 8 µm one).
- Null search at tt, 20 / 30 / 40 °C, with 220 µA held at 30 °C; drift predicted from a 9-point tt ring map
  (`ring_map.py`, agrees with vco_results Table VII). Checked by direct simulation: tt at 20 / 30 / 40 °C; ss and ff
  at 20 / 40 °C with the tt setting kept. Supply, start-up and noise at tt, 30 °C only (laptop-light).

Run: `tools/osic-mac python3 sim/bias/<script>.py > sim/bias/results/<script>.txt` for ring_map, cgm_rmix,
ptat_ctat, then plots. Run times 6 / 13 / 19 s, plots a few seconds.

## Results
- **A, NMOS input (K = 4, PMOS mirror), has no null.** With all of R in rsil the current still rises +204 ppm/°C and
  the ring drifts +14.5 MHz over 20-40 °C at tt. Here the current goes about as R^−1.5, so the null needs a resistor
  of about +3400 ppm/°C; rsil is +3100.
- **Ap, PMOS input** (MP2 in its own n-well, bulk to source): current tempco from +2950 (all rppd) to −1480 ppm/°C
  (all rsil). Null at **75.5 % rsil**, R = 9.52 kΩ: rsil 0.5 × 513 µm + rppd 0.5 × 4.5 µm. MP1 16/4 µm, MP2 4 × MP1,
  NMOS mirror 8/8 µm.
- **B:** null at a **PTAT share of 0.308**. PTAT branch: constant-gm, MN1 4/4 µm, rppd 0.5 × 26 µm, +4430 ppm/°C.
  CTAT branch: VGS/R loop, MA 20/2 µm, MB 20/0.5 µm, rppd 0.5 × 60 µm, −2200 ppm/°C. Copies MP3 10.4/4 µm (PTAT) and
  MP4 23.7/4 µm (CTAT).

Table I. Ap against B (reference only; the output stage is common).

| | Ap | B |
|---|---|---|
| Transistors / resistors | 8 / 2 | 16 / 2 |
| Transistor area (ΣW·L) | 519 µm² (MP2 alone 256) | 535 µm² |
| Resistor area (drawn w·l) | 259 µm² (rsil 0.5 × 513 µm) | 43 µm² |
| Total drawn, before spacing | about 780 µm² | about 580 µm² |
| Ring drift 20-40 °C, tt | 0.00 MHz (0 ppm/°C), bow −0.11 MHz | +0.08 MHz (2 ppm/°C), bow +0.21 MHz |
| ss, tt setting kept | +1.78 MHz (53 ppm/°C) | −0.13 MHz (−3 ppm/°C) |
| ff, tt setting kept | −2.55 MHz (−64 ppm/°C) | −2.89 MHz (−80 ppm/°C) |
| Ring at 20 °C, ss / tt / ff | 1671 / 1833 / 2010 MHz | 1846 / 1833 / 1817 MHz |
| DAC current, 1.14 → 1.26 V | +3.9 % (+53 MHz of ring) | +1.2 % (+17 MHz) |
| With the ring's own −12 MHz | about +41 MHz | about +5 MHz |
| Start-up, tt, 30 °C | settles by about 20 µs at 219.96 µA | the same |
| Current noise at 1 / 10 MHz, no filter | 7.6 / 3.5 × 10⁻¹¹ A/√Hz | 5.6 / 3.6 × 10⁻¹¹ A/√Hz |
| Current noise at 1 / 10 MHz, RC filter | 1.8 / 0.71 × 10⁻¹¹ A/√Hz | the same |

- **Temperature** does not separate them: both stay within 3 MHz over 20-40 °C at every corner checked, under a fifth
  of the 17 MHz budget.
- **Corner spread:** B's CTAT branch follows the threshold voltage, so at ss (higher Vth) it gives more current and
  the slow ring speeds back up: the ring spans 1817-1846 MHz across ss / tt / ff, against 1671-2010 MHz for Ap. The
  calibrated DAC code then lands in about the same place on every chip.
- **Supply:** Ap's sensitivity comes from its loop (MN1's drain follows VDD). An ideal-biased cascode on MN1 cut 3.9 %
  to 1.4 %, cascodes on MN1 and MP2 to 1.0 % (DC test cases only, not built).
- **Noise:** without the filter the reference adds 2-3 × the DAC's own noise at 1 MHz. With the filter both fall to
  the floor of the DAC transistor and the filter resistor (1.9 / 0.73 × 10⁻¹¹ A/√Hz with an ideal reference). At
  6.27 MHz/µA that is 116 / 45 Hz/√Hz of FM, about −82 dBc/Hz at 1 MHz and −110 dBc/Hz at 10 MHz. Either reference
  needs the filter, and its capacitor (roughly 700-1200 µm² as a MOS capacitor) is bigger than either reference.
- **Simplicity:** Ap, one loop and one start-up, 8 transistors against 16. **Area:** about even; Ap's 513 µm rsil
  meander will grow once spaced, B's resistors are small.
- **Mismatch (qualitative):** B's null depends on the ratio of two copies and on two resistors matching; Ap's on the
  rsil/rppd split, and its 4.5 µm rppd segment is about 6 % contact heads, so its null is fragile.

Fig. 1. `docs/img/bias_null_sweep.png`: drift against the knob. Ap crosses zero at 0.755 rsil, B at 0.308 PTAT; A
stays above +14.5 MHz.
Fig. 2. `docs/img/bias_ring_drift.png`: ring drift over 20-40 °C with the tt setting kept. Worst case B at ff,
−2.89 MHz.
Fig. 3. `docs/img/bias_noise.png`: current noise with and without the RC filter; both 1.8 × 10⁻¹¹ A/√Hz at 1 MHz
filtered.
Fig. 4. `docs/img/bias_startup.png`: start-up, tt, 30 °C; both reach 219.96 µA, the DC operating point.

## Limits (at the time of writing)
- Schematic only; the output stage is a stand-in (MO's drain held at 0.4 V, an ideal ×1 copy into the ring). The
  copy ratio moves a few % with the diode's drain voltage (drain-induced barrier lowering at L = 1 µm).
- Whether the single-finger width behaviour is real silicon or a model artefact is unknown.
- rsil minimum width and its real meander area not checked; short rppd segments' modelling not checked.
- B's copy widths are fractional (5.2 and 11.8 fingers); a layout would round them, with R2 as the fine trim.
- Not run (big-machine queue item 2): ss / ff at 30 °C, sf / fs, resistor corners res_bcs / res_wcs (rsil −14 % and
  rppd −10 % skew differently, which moves Ap's null), supply / noise / start-up at ss / ff and 20 / 40 °C, Monte
  Carlo of the null.

## Addendum (2026-12-10): resistor corners
`tools/osic-mac python3 sim/bias/res_corners.py` (22 s; results in `res_corners.txt`): each candidate at its tt
null, ss / tt / ff × res_bcs / res_typ / res_wcs, 30 °C, 1.2 V, ring fed by the real reference.

Table II. Ring frequency (MHz) for B.

| | res_bcs (rppd −10 %) | res_typ | res_wcs (rppd +10 %) |
|---|---|---|---|
| ss | 2140 | 1846 | 1601 |
| tt | 2128 | 1833 | 1588 |
| ff | 2112 | 1815 | 1569 |

- B: the MOS corners still cancel to about ±1 % in each column, but the resistor corner moves the ring by about
  ±15 % (1569-2140 MHz over all nine). Ap: about ±30 % (1358-2494 MHz); rsil moves ±14 % against rppd's ±10 %, and
  the MOS spread adds.
- The global resistor shift is a one-time, chip-to-chip offset: calibration removes it, and it does not move with
  temperature. It sets the coarse DAC's range (about ±15 % for B, ±30 % for Ap, plus layout and margin), so B's
  corner cancellation alone does not allow fewer DAC bits; it does allow more bits of a smaller step (for example 7
  bits of about 15 MHz), keeping the fine leg and Kvco small.
