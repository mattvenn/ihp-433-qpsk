# IHP 433 MHz PLL

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](#how-it-was-made)

A phase-locked loop (PLL) for a 433.92 MHz quadrature phase-shift keying (QPSK) radio, to be built on IHP CMOS5L
through Tiny Tapeout. The plan is the PLL first, then a QPSK transmitter, then the receiver. At the time of writing
the work is at the voltage-controlled oscillator (VCO): a current-fed ring oscillator at about 1.74 GHz (4 × the
carrier), divided by four for exact 90° I/Q.

| File | What |
|---|---|
| `STATUS.md` | where the design is, the open issue, next steps |
| `docs/results.md` | the simulations so far, with figures and tables |
| `sim/ring_osc/` | plain 5-stage ring at ss / tt / ff |
| `sim/mos_char/` | low-voltage NMOS / PMOS characterisation (I_D-V_GS, I_D-V_DS, gm/I_D) |
| `sim/starved_ring/` | ring tuned by a gate voltage, by an ideal current DAC (digital-to-analogue converter), and headroom checks |

The simulations run in the `hpretl/iic-osic-tools:2026.05` image with ngspice and the IHP SG13G2 open PDK (process
design kit); the run command is at the top of `docs/results.md`.

## How it was made
This is a learning project: Matt Venn chooses the topologies, bias points and sizes and predicts the results by hand.
Claude (Anthropic's AI model, in Claude Code) asked the questions, wrote and ran the simulation scripts, made the
figures and wrote these documents. The numbers in `docs/results.md` come from those simulations, not from silicon.
