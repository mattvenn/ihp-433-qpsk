![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg)

# IHP 433 MHz QPSK radio: PLL

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](#how-it-was-made)

A phase-locked loop (PLL) for a 433.92 MHz quadrature phase-shift keying (QPSK) radio, to be built on IHP CMOS5L
through Tiny Tapeout. The plan is the PLL first, then a QPSK transmitter, then the receiver. At the time of writing
the work is at the voltage-controlled oscillator (VCO): a current-fed ring oscillator at about 1.74 GHz (4 × the
carrier), divided by four for exact 90° I/Q.

| Path | What |
|---|---|
| `STATUS.md` | where the design is, the open issue, next steps |
| `docs/vco_results.md` | the VCO simulations so far, with figures and tables |
| `docs/verification.md` | every check with its run command |
| `docs/history.md` | per-block history and decisions |
| `docs/agent_start.md` | rules and what to read first, for anyone (or any AI session) picking up the work |
| `sim/devices/` | low-voltage NMOS / PMOS characterisation (I_D-V_GS, I_D-V_DS, gm/I_D) |
| `sim/vco/` | ring oscillator benches: plain ring, gate-voltage tuning, ideal current DAC (digital-to-analogue converter), headroom |
| [`xschem/`](xschem/README.md) | xschem schematics of every analog block and the top level, generated from the bench netlists and checked device by device against them |
| `model/` | PLL phase-domain system model: noise budget per block, bandwidth sweep, settling |
| `tools/` | `osic-mac` (runs a command in the pinned tools image), `longrun` (detached long jobs), `rawread.py` |
| `info.yaml`, `docs/info.md`, `src/`, `.github/` | Tiny Tapeout IHP analog template (CMOS5L), not filled in yet |
| `.spiceinit` | ngspice start-up file for the IHP models, copied into `build/` for each run |

Simulations run in the `hpretl/iic-osic-tools:2026.05` image with ngspice and the IHP SG13G2 open PDK (process
design kit), started from the repo root with `tools/osic-mac` (Docker on a Mac; directly when already inside the
image). Generated files go to `build/`, which is not tracked.

## How it was made
This is a learning project: Matt Venn chooses the topologies, bias points and sizes and predicts the results by hand.
Claude (Anthropic's AI model, in Claude Code) asked the questions, wrote and ran the simulation scripts, made the
figures and wrote these documents. The numbers in `docs/vco_results.md` come from those simulations, not from silicon.
