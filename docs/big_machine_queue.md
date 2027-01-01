# Big-machine queue

Heavy or sign-off simulations wait here and run together in one batch on the big machine, so the laptop stays
light and the big machine is booked once (Matt, 2026-12-09; batch planned for a few weeks from then).

**What goes here:** full process / voltage / temperature (PVT) sweeps, Monte Carlo (MC), long transients (a PLL
lock, phase noise), field-solver extraction, and anything whose laptop run would take more than about 30 minutes.
**What stays on the laptop:** tuning at tt, spot checks of ss / ff at the end points, single extractions.

Before the batch: each entry needs a script that runs unattended, an estimated run time from the last measured run,
and a pass criterion. Results go to `sim/<block>/results/` and a line in `docs/verification.md`.

| # | Item | Why it is heavy / important | Ready? | Prerequisite |
|---|---|---|---|---|
| 1 | Ring, extracted vs schematic, full PVT: ss / tt / ff / sf / fs × 1.14 / 1.2 / 1.26 V × 20 / 30 / 40 °C, current to 1.74 GHz and vg left | headroom sign-off (with the DAC on vg) | no | DAC layout |
| 2 | Bias reference: the chosen candidate over full PVT, MC of the temperature null, start-up at every corner | the null may move with mismatch and corner; include sf / fs, resistor corners res_bcs / res_wcs, supply / noise / start-up at ss / ff and 20 / 40 °C | no | B chosen (2026-12-11); needs its final sizes |
| 3 | Coarse current DAC: MC of step size and monotonicity (every code ±1 step), with the bias reference | trim range must hold mean ± 4σ | no | DAC design |
| 4 | Ring phase noise (periodic steady state or long noisy transient) at tt / ss / ff | sets the loop bandwidth | no | ring + bias + DAC |
| 5 | Phase interpolator tail currents: MC of the subthreshold weights (10 mV of Vth gives about 40 %) | TX spectrum and error vector magnitude | no | TX design |
| 6 | Full PLL lock transient, transistor level, tt and the worst corner | system check | no | all PLL blocks |
| 7 | Optional: kpex field-solver (FasterCap) extraction of the ring, against magic and kpex 2.5D | settles the last 1-2 % of gate-fringe double count | no | none |
| 8 | RX I/Q matching in both IF gain modes (IF amplifier on and bypassed; Matt, 2027-01-01): gain and phase I vs Q, antenna to limiter input, extracted, corners and Monte Carlo; image rejection in each mode | the bypass switches and the amplifier are separate paths per arm, and image rejection (about 24 dB target) depends on I and Q matching | no | RX chain schematic and layout |
