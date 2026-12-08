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
- **2026-12-08: headroom found to be the limit at the top end.** A wider ring NMOS barely helps (+16 mV for +19 %
  current). The ss / 1.14 V / 15 % slowdown case leaves 0.096 V for the DAC. Open.
