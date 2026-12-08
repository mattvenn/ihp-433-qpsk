# PLL system model

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](../README.md#how-it-was-made)

`pll_model.py` is a linear phase-domain model of the PLL (phase-locked loop) in lock. It turns each block's noise
into phase noise at the 433.92 MHz carrier, so every block gets a budget before it is designed. It does not model
spurs, cycle slips, the charge pump's mismatch or the sigma-delta's (ΣΔ's) fractional spurs.

```
tools/osic-mac python3 model/pll_model.py                       # defaults: Table I
tools/osic-mac python3 model/pll_model.py --f-hi 50e3 --tag _band50k
tools/osic-mac python3 model/pll_model.py --help                # every knob
```

The loop filter is designed from the bandwidth and phase margin (the zero and the third pole placed symmetrically
about the bandwidth); the charge-pump current follows from the total filter capacitance, or the other way round with
`--icp`.

**Table I.** Assumptions (2026-12-08). Each is a knob; replace it with a measured or simulated number.

| Knob | Default | Where it comes from |
|---|---|---|
| reference | 25 MHz, −140 dBc/Hz floor, 1 kHz 1/f corner | a guess for a clean clock. **The RP2350's 25 MHz output is not measured yet**; it comes from the RP2350's own PLL and may be far worse |
| PFD (phase/frequency detector) + charge pump | figure of merit −205 dBc/Hz | a middling published value; a guess |
| VCO (voltage-controlled oscillator) | ring FOM −150 dBc/Hz at 0.3 mW, 1/f³ corner 200 kHz | between the GF180 ring's device-only −156 and its with-bias −145 (`gf-433-fsk-radio` `docs/pn_results.md`); 0.3 mW from about 250 µA × 1.2 V |
| VCO gain of the fine leg | 200 MHz/V at the VCO | the fine leg must cover one coarse step (up to about 70 MHz) plus drift over a few hundred mV; not designed yet |
| ΣΔ | MASH-1-1-1 (third order) at 25 MHz | the usual choice for fractional-N |
| loop | 1 MHz bandwidth, 60° phase margin | the earlier estimate (0.5-1.25 MHz; f_ref / 20 for fractional-N) |

The ΣΔ and reference formulas are textbook single-sideband forms; treat absolute levels as good to about 3 dB.

## First results (defaults)

![Model phase noise](../docs/img/model_phase_noise.png)

**Fig. 1.** Carrier phase noise per source (top) and each source's rms phase error against loop bandwidth (bottom),
integrated 1 kHz to 12.5 MHz: 4.25° rms in total at 1 MHz bandwidth.

**Table II.** rms phase error at the carrier, 1 MHz bandwidth.

| Band | Total | VCO | ΣΔ | PFD + charge pump | Reference | Loop-filter R |
|---|---|---|---|---|---|---|
| 1 kHz - 12.5 MHz | 4.25° (EVM about 7.4 %) | 3.24° | 2.67° | 0.58° | 0.21° | 0.05° |
| 1 kHz - 50 kHz | 0.16° (EVM about 0.3 %) | 0.13° | 0.00° | 0.09° | 0.03° | 0.00° |

Loop components at the default point: Icp 184 µA, C1 46 pF, C2 3.6 pF, R 12.8 kΩ, zero 268 kHz, pole 3.7 MHz. A
1 MHz frequency step settles to within 1 kHz in about 2.6 µs (linear model).

What this says at the time of writing:
- **Over the QPSK signal band the PLL's phase noise hardly matters** (0.3 % EVM at 25 k symbols/s). The wideband
  number is 25× larger in angle because it counts noise hundreds of kHz to MHz away, which a receiver's channel
  filter removes.
- So the noise budget has to come from somewhere else: emissions outside the channel, a future receiver mixing
  strong neighbours onto its own channel (reciprocal mixing), fractional spurs, and the settling time. None of those
  specs is chosen yet.
- Over the wide band, the VCO dominates inside the loop bandwidth and the ΣΔ above it; the best bandwidth for these
  assumptions is about 840 kHz.
- The reference assumption is the weakest: a noisy RP2350 clock would be multiplied by N = 69.4 (+37 dB).
