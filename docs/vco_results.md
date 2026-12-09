# VCO (voltage-controlled oscillator) results so far

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](../README.md#how-it-was-made)

Schematic simulations of the PLL's (phase-locked loop's) ring oscillator on IHP SG13G2 / CMOS5L 1.2 V low-voltage
devices, from 2026-12-06 to 2026-12-08. All runs use ngspice 46 in the `hpretl/iic-osic-tools:2026.05` image with the
PSP (Penn State Philips) MOS models. Nothing here is extracted from layout yet: every frequency is a schematic number
with a 2 fF per node wiring estimate.

The design goal is a ring VCO at about 1.74 GHz (4 × 433.92 MHz) whose frequency is set by a current. The sections
follow the order the work was done: the plain ring, the device characterisation, a ring tuned by one gate voltage,
then a ring fed by a current digital-to-analogue converter (DAC).

Every script runs from the repo root through `tools/osic-mac`, which starts the pinned tools image with the IHP PDK
selected and copies the tracked `.spiceinit` into `build/`. Generated decks, logs and waveforms go to `build/<name>/`
(not tracked), figures to `docs/img/`, and text results to `sim/<block>/results/`:

```
tools/osic-mac python3 sim/vco/dac_fed_ring.py > sim/vco/results/dac_fed_ring.txt
```

## 1. Plain 5-stage ring
Five inverters, NMOS 2.5/0.13 µm, PMOS 5/0.13 µm, 2 fF of wiring on each node, 1.2 V, 27 °C. The ring is kicked
with alternating initial node voltages and the frequency is measured over 10 cycles at 0.6 V
(`sim/vco/ring_osc_{tt,ss,ff}.spice`: `tools/osic-mac bash -c 'cd build && ngspice -b ../sim/vco/ring_osc_tt.spice'`).

**Table I.** Plain ring at the three process corners.

| Corner | Frequency | Delay per stage | Power |
|---|---|---|---|
| ss | 2.93 GHz | 34.1 ps | 538 µW |
| tt | 3.59 GHz | 27.9 ps | 672 µW |
| ff | 4.40 GHz | 22.7 ps | 843 µW |

The corners sit −18 % / +23 % around tt. Each cycle costs 184-192 fJ at every corner, about 26 fF switched per node.
Five stages reach 1.74 GHz with room to spare.

## 2. Low-voltage device characterisation
`sim/devices/mos_char.py`: sg13_lv_nmos and sg13_lv_pmos, tt, 27 °C, W = 1 µm, L = 0.13 / 0.3 / 0.5 µm. The
threshold voltage V_th is the gate voltage where I_D = 0.1 µA × W/L; the saturation point on the output curves is the
model's own saturation voltage (PSP's `vdss`). Figures for both devices are in `docs/img/`.

![NMOS ID against VGS](img/sg13_lv_nmos_idvg.png)

**Fig. 1.** NMOS current per µm of width against gate voltage, linear (top) and log (bottom), at V_DS = 0.6 V (solid)
and 0.2 V (dashed). The L = 0.5 µm device rises about 10× per 70 mV below threshold.

![NMOS ID against VDS](img/sg13_lv_nmos_idvd.png)

**Fig. 2.** NMOS output curves at 0.1 / 0.2 / 0.3 V above threshold, with the saturation point marked: 0.13-0.24 V.

![NMOS gm/ID](img/sg13_lv_nmos_gmid.png)

**Fig. 3.** NMOS gm/I_D against current density at V_DS = 0.6 V, peaking at about 31 /V for L = 0.5 µm.

**Table II.** Threshold voltage and current density (magnitudes for PMOS; I_D/W at |V_DS| = 0.6 V).

| Device | L (µm) | V_th at 0.2 V | V_th at 0.6 V | I_D/W at V_ov 0.1 / 0.2 / 0.3 V (µA/µm) |
|---|---|---|---|---|
| NMOS | 0.13 | 0.428 | 0.399 | 5.3 / 18.3 / 44.4 |
| NMOS | 0.30 | 0.290 | 0.270 | 3.0 / 11.6 / 28.4 |
| NMOS | 0.50 | 0.248 | 0.231 | 2.0 / 7.7 / 19.0 |
| PMOS | 0.13 | 0.425 | 0.406 | 4.4 / 13.5 / 28.9 |
| PMOS | 0.30 | 0.382 | 0.377 | 2.0 / 6.0 / 12.6 |
| PMOS | 0.50 | 0.365 | 0.363 | 1.3 / 3.8 / 8.0 |

Two things to know when using these numbers:
- **Short NMOS devices have a higher V_th**, 0.40 V at L = 0.13 µm against 0.23 V at 0.5 µm, visible in subthreshold
  as well, so it is not only the W/L in the threshold rule. They also show 29 mV of drain-induced barrier lowering
  between V_DS = 0.2 and 0.6 V.
- **The data is for a 1 µm wide device, which under-predicts wide devices.** Per µm, a 10 µm finger carries 1.8× the
  current of the 1 µm device at the same bias (3.51 against 1.94 µA/µm, L = 0.5 µm, V_GS = 0.331 V, V_DS = 0.6 V,
  checked 2026-12-08). This is the narrow-width effect. The characterisation should be repeated at the finger width
  that will be used.

## 3. Ring tuned by one gate voltage
`sim/vco/starved_ring.py`: the same ring with one shared NMOS (160/0.5 µm, 16 fingers) from the ring's
bottom rail vg to ground. Its gate is the control voltage. Sized for about 320 µA at 0.1 V above threshold.

![Starved ring sweep](img/starved_ring_sweep.png)

**Fig. 4.** Frequency, supply current and vg against the control voltage. The gain is about 200 MHz per 10 mV, and at
0.30 V the corners run at 0.96 / 2.05 / 3.47 GHz (ss / tt / ff).

The design was predicted to run at about 1 GHz at 0.33 V and ran at 2.64 GHz (361 µA). The gap is the 1.8×
narrow-width factor above, partly offset by the lower current at V_DS = 0.2 V (about × 0.7). Above about 0.35 V (tt)
vg falls below 0.1 V, the starving transistor leaves saturation, and the ring runs at its unstarved speed.

Tuning with a gate voltage is not usable on its own: the gain is far too high, and the starving transistor's
threshold voltage spreads the corners by a factor of more than 3. Against current, the same data gives a steady
6-7 MHz per µA. This is why the tuning moved to current.

## 4. Ring fed by a current DAC (ideal current source)
`sim/vco/dac_fed_ring.py`: the starving transistor is replaced by an ideal current of 30 µA + code × 7 µA
(6-bit code, 30-471 µA), with 100 fF on vg, about what the 160/0.5 µm device's drain adds. 64 codes × 3 corners took
about 9 minutes with the corners in parallel.

![DAC-fed ring](img/dac_fed_ring.png)

**Fig. 5.** Frequency, step per code and vg against the coarse code. 1.74 GHz falls at codes 23-28 across ss / tt / ff.

**Table III.** First code at or above each frequency.

| Corner | 1.3 GHz | 1.74 GHz | 2.3 GHz | Code 0 | Code 63 |
|---|---|---|---|---|---|
| ss | 18 | 28 | 42 | 0.34 GHz | 3.03 GHz |
| tt | 16 | 26 | 39 | 0.37 GHz | 3.18 GHz |
| ff | 15 | 23 | 36 | 0.40 GHz | 3.36 GHz |

- The hand sizing held: at tt, 1.3 GHz needs 142 µA (predicted 140) and 2.3 GHz about 303 µA (predicted 300).
- At the same current the corners sit within about ±5 % (about 250 µA: 1.89 / 2.05 / 2.16 GHz), against a factor of
  more than 3 at the same gate voltage.
- The step per code is not constant: about 70 MHz at code 1, about 45 MHz mid-range, about 33 MHz at code 63.
- The ripple on vg is 5-21 mV peak to peak.

**Headroom.** As the current rises, the ring's NMOS need more gate-source voltage. Their gates cannot rise above
the supply, so vg falls. A real DAC transistor at 0.1 V of overdrive needs about 0.14 V. At ss, vg drops below that
above code 36 (about 2.1 GHz); at tt above code 48.

## 5. Headroom at the top of the range
`sim/vco/nmos_width_sweep.py`: the ring NMOS width is swept with the ideal current feed. The current for a
target frequency, and the vg left there, are found by interpolation (220-480 µA in 20 µA steps).

![NMOS width sweep](img/nmos_width_sweep.png)

**Fig. 6.** Current and vg against frequency for ring NMOS widths of 2.5, 3 and 4 µm (PMOS kept at 5 µm). At 2.3 GHz
on ss, vg rises from 0.108 V to only 0.124 V.

**Table IV.** At 2.3 GHz, 1.2 V, 27 °C.

| Corner | NMOS W | Current | vg left |
|---|---|---|---|
| ss | 2.5 µm | 320 µA | 0.108 V |
| ss | 3 µm | 339 µA | 0.119 V |
| ss | 4 µm | 380 µA | 0.124 V |
| tt | 2.5 µm | 299 µA | 0.197 V |
| tt | 3 µm | 316 µA | 0.208 V |
| tt | 4 µm | 354 µA | 0.214 V |

A wider NMOS needs less gate voltage per µA, but adds capacitance that needs more µA per GHz. The two nearly cancel:
+16 mV for +19 % current. Widening alone does not fix the top end.

**Worst case for the 1.74 GHz target.** The supply and temperature spec is 1.2 V ± 5 % at 27 °C. The first
version of this check assumed silicon 15 % slower than the schematic on top of the ss corner, so 1.74 GHz needed
about 2.05 GHz on the schematic. That double counts (corrected 2026-12-09, below): the 15 % is sky130 silicon against
its extracted typical speed, which is what the ss corner already represents; GF180 silicon came out near typical. Same script, run as
`VDD=1.14 WN=2.5 TARGET=2.05e9 TAG=_1v14 tools/osic-mac python3 sim/vco/nmos_width_sweep.py`:

![Worst case at 1.14 V](img/nmos_width_sweep_1v14.png)

**Fig. 7.** The ring at 1.14 V. At 2.05 GHz, ss leaves 0.096 V on vg, below the 0.14 V a DAC transistor needs.

**Table V.** At 2.05 GHz, 1.14 V, 27 °C, ring NMOS 2.5 µm.

| Corner | Current | vg left |
|---|---|---|
| ss | 273 µA | 0.096 V |
| tt | 255 µA | 0.181 V |

**Correction (2026-12-09).** The ss corner already stands for slow silicon, so the extra slowdown to allow for is
only the layout parasitics beyond the 2 fF per node estimated here. The same 1.14 V data re-measured at other targets
(`REPLOT=1 VDD=1.14 WN=2.5 CORNERS=ss TARGET=<f> TAG=_1v14 tools/osic-mac python3 sim/vco/nmos_width_sweep.py`):

**Table VI.** ss, 1.14 V, 27 °C, ring NMOS 2.5 µm: vg left against the extra slowdown on top of ss.

| Extra slowdown | Target on the schematic | Current | vg left |
|---|---|---|---|
| none | 1.74 GHz | 220 µA | 0.149 V |
| 5 % | 1.83 GHz | 235 µA | 0.134 V |
| 10 % | 1.93 GHz | 252 µA | 0.117 V |
| 15 % | 2.05 GHz | 273 µA | 0.096 V |

At the time of writing: with no extra slowdown the DAC has 9 mV to spare; each further 5 % costs about 15-17 mV. A
layout extraction of the ring sets the real number.

## 6. Supply and temperature sensitivity at a fixed current
`tools/osic-mac python3 sim/vco/ring_sensitivity.py > sim/vco/results/ring_sensitivity.txt` (about 2 min): the
same ring and ideal feed held at 220 µA, the supply stepped 1.14-1.26 V at 27 °C and the temperature 17 / 27 / 37 °C
at 1.2 V.

**Table VII.** Ring at a fixed 220 µA.

| Corner | f at 1.2 V, 27 °C | Supply | Per 50 mV | Temperature | Over 20-40 °C |
|---|---|---|---|---|---|
| ss | 1738 MHz | −84 MHz/V | 4.2 MHz | +0.25 MHz/°C | 5 MHz |
| tt | 1831 MHz | −102 MHz/V | 5.1 MHz | +0.45 MHz/°C | 9 MHz |
| ff | 1940 MHz | −120 MHz/V | 6.0 MHz | +0.61 MHz/°C | 12 MHz |

With the current fixed, a lower supply makes the ring slightly faster (a smaller swing to charge). Both effects are
small against the 45 MHz coarse step. They exclude the feed current's own drift: the real DAC mirrors a bias
reference, and at about 6.5 MHz/µA a 1 % change of 220 µA is 14 MHz.

## Limits of these results
- Schematic only, with a guessed 2 fF of wiring per node; no layout extraction yet.
- The DAC is an ideal current source with 100 fF on vg; real current mirrors, their output resistance and mismatch are
  not modelled.
- 27 °C only (the agreed spec); no supply sweep apart from the 1.14 V check, no Monte Carlo.
- Device data at W = 1 µm, which under-predicts the current of wider fingers by up to 1.8×.
