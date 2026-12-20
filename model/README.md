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
| VCO (voltage-controlled oscillator) | **since 2026-12-20: the simulated ring** (`--vco-file`, default `sim/pn/results/ring_pn_bf.json`); `--vco-file none` gives the old ring FOM −150 dBc/Hz at 0.3 mW, 1/f³ corner 200 kHz | the ISF (impulse sensitivity function) simulation of the ring with bias B, the DAC (digital-to-analog converter) at code 16, the filters and the fine leg, tt, schematic (`sim/pn/isf.py`). Its assumed 100 kΩ Vctrl term is removed: this model adds the real loop-filter R |
| VCO gain of the fine leg | **41.3 MHz/V** at the VCO (was 200 MHz/V before the fine leg was designed) | `sim/pn/isf.py`, code 16, tt |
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

## With the simulated ring (2026-12-20)

```
tools/osic-mac python3 model/pll_model.py --tag _ring
```

The model's defaults now use the simulated ring (Table I). Everything else is as before: reference −140 dBc/Hz,
PFD + charge pump FOM −205 dBc/Hz, MASH-1-1-1, 1 MHz bandwidth, 60° phase margin, C1 + C2 = 50 pF.

![Model phase noise with the simulated ring](../docs/img/model_phase_noise_ring.png)

**Fig. 2.** Carrier phase noise per source with the simulated ring (top) and the bandwidth sweep (bottom): 4.03° rms
over 1 kHz - 12.5 MHz at 1 MHz bandwidth, lowest (4.00°) at about 965 kHz.

**Table III.** rms phase error at the carrier, simulated ring, 1 MHz bandwidth unless stated.

| Case | 1 kHz - 12.5 MHz | VCO share | ΣΔ share | Notes |
|---|---|---|---|---|
| defaults | 4.03° (EVM about 7.0 %) | 54 % | 44 % | Icp 889 µA, C1 46.4 pF, C2 3.6 pF, R 12.8 kΩ |
| Icp 100 µA | 4.03° | 54 % | 44 % | C1 5.2 pF, C2 0.4 pF, R 114 kΩ; R noise still negligible |
| PFD + charge pump FOM −215 | 3.99° | 55 % | 45 % | the reference path is not the limit |
| MASH-1-1 (second order) | 4.15° | 51 % | 47 % | |
| bandwidth 500 kHz | 5.72° (EVM about 10 %) | 98 % | 2 % | the ring's close-in noise is not suppressed enough |
| band 1 kHz - 50 kHz | 0.32° (EVM about 0.6 %) | 91 % | 0 % | the QPSK signal band at 25 k symbols/s |

What this says at the time of writing (one tt schematic case; the ring flicker rows are uncertain):
- **Inside the bandwidth the ring still dominates**, not the reference path: its close-in noise is so high
  (−41 dBc/Hz free-running at 100 kHz) that the loop leaves about −90 dBc/Hz at the carrier around 300 kHz,
  above the PFD + charge pump floor (−106 dBc/Hz at the carrier).
- **Above the bandwidth the ΣΔ's quantisation noise takes over** (it rises 40 dB per decade), so it, not the ring,
  sets the upper limit on the bandwidth: the best is about 1 MHz, well below the f_ref / 10 = 2.5 MHz stability limit.
- **The low K_vco costs charge-pump current:** 889 µA for 50 pF, against 184 µA with the old 200 MHz/V. The
  current and the capacitance trade one for one (Icp / C_total is fixed by the bandwidth); the loop-filter R's
  noise stays negligible down to 100 µA. This choice, and the bandwidth, are still open.

## Phase noise and spurs against the ETSI mask, at two transmit powers (`pn_mask.py`, 2026-12-20)

Transmit power estimated by scaling from earlier radios (not simulated on IHP): about −3 dBm with the driver on the
1.2 V core, about +5 dBm on 3.3 V VAPWR with hv devices (GF180 FSK +6.3 dBm, sky130 OOK +3.2…+4 dBm, both at 3.3 V).
Loop: 10 pF, 178 µA, 1 MHz, 60°. Margin = limit − power in the limit's measurement bandwidth (RBW).

| Channel width | Divider step | −3 dBm: worst margin | +5 dBm: worst margin | where |
|---|---|---|---|---|
| 200 kHz | whole cycle | 13.5 dB | 5.5 dB | 2 MHz, where the RBW becomes 100 kHz |
| 200 kHz | tenth cycle | 15.2 dB | 7.2 dB | 2 MHz |
| 100 kHz | whole cycle | 9.3 dB | **1.3 dB** | 1 MHz, where the RBW becomes 100 kHz |
| 100 kHz | tenth cycle | 9.5 dB | 1.5 dB | 1 MHz |

Reference spurs at ±25 MHz (−36 dBm): the worst, leakage at ff / 40 °C / Vctrl 0.93 V (−56.1 dBc), has 23 dB of
margin at −3 dBm and 15 dB at +5 dBm. Not included: fractional spurs, the modulation's own spectrum, harmonics.

Both powers pass. The tight spot is the phase noise near the loop bandwidth, where the mask switches to a 100 kHz
bandwidth: with a 100 kHz channel at +5 dBm only 1.3 dB is left, inside the model's uncertainty. The multi-phase
divider helps far out (10 MHz: +13 dB) but hardly at 1-2 MHz, where the ring dominates.

## A multi-phase divider (`--sd-step`, 2026-12-20)

The 5-stage ring has 10 phases a tenth of a VCO period apart. A divider that switches between them changes its count in
tenth-of-a-cycle steps, so the ΣΔ's timing error is 10× smaller and its noise 20 dB lower (`--sd-step 0.1`).

| Divider step | Best bandwidth | rms phase error at the carrier, 1 kHz - 12.5 MHz |
|---|---|---|
| one VCO period | about 965 kHz | 4.00° (VCO 54 %, ΣΔ 44 % at 1 MHz) |
| a tenth (10 phases) | about 2.26 MHz | **2.04°** (at 2 MHz: VCO 66 %, ΣΔ 17 %) |

The bandwidth can then roughly double, so the loop suppresses more of the ring, and the phase error halves. 2.26 MHz
is close to the f_ref / 10 = 2.5 MHz stability guide. The cost is glitch-free phase switching at 1.74 GHz in the
divider (roadmap step 8); not decided.

## Reference spurs against the loop-filter capacitance (`cp_spurs.py`, 2026-12-20)

```
tools/osic-mac python3 sim/bias/moscap_leak.py     # MOS-capacitor gate leakage (sim/bias/results/moscap_leak.txt)
tools/osic-mac python3 model/cp_spurs.py           # model/results/cp_spurs.txt
```

The thin-oxide NMOS capacitor leaks through its gate, and the PSP model includes it: about 1.1 nA/pF at Vctrl 0.6 V
and 10 nA/pF at 0.93 V (tt, 27 °C), 43 nA/pF at ff, 40 °C, 0.93 V, rising steeply with voltage.

**Table VI.** Reference spur at the carrier (±25 MHz) at 1 MHz bandwidth, each source alone. Assumptions: 2 %
up / down mismatch over a 200 ps reset pulse, and 1 fC per cycle of fixed charge (minimum-size switches, coupling).

| C total | I_cp | C2 | R | Area | Leakage tt 0.6 V | tt 0.93 V | ff 40 °C 0.93 V | Mismatch | Fixed 1 fC |
|---|---|---|---|---|---|---|---|---|---|
| 10 pF | 178 µA | 0.72 pF | 64 kΩ | 1,100 µm² | −88 dBc | −69 dBc | −56 dBc | −84 dBc | −81 dBc |
| 20 pF | 356 µA | 1.44 pF | 32 kΩ | 2,200 µm² | −88 dBc | −69 dBc | −56 dBc | −84 dBc | −87 dBc |
| 50 pF | 889 µA | 3.59 pF | 12.8 kΩ | 5,500 µm² | −88 dBc | −69 dBc | −56 dBc | −84 dBc | −95 dBc |

What this says at the time of writing (first-order estimates):
- **At a fixed bandwidth, I_cp scales with C, so the leakage and mismatch spurs do not depend on C.** Leakage
  grows with capacitor area exactly as I_cp does. Only fixed charge that does not scale with I_cp (minimum-size
  switches, coupling from digital nets) favours a large C.
- **Gate leakage sets the spur floor:** −56 dBc at ff, 40 °C, Vctrl 0.93 V. Against the −36 dBm spurious limit
  at ±25 MHz that leaves about 20 dB at 0 dBm output and 10 dB at +10 dBm. It falls steeply at lower Vctrl (−88 dBc at
  0.6 V). Options if needed: C2 as metal fingers (it is small: 0.7-3.6 pF, no leakage), a thick-oxide capacitor for
  C1, or a lower Vctrl window.
- The leakage also costs a static phase offset of up to 97 ps per 40 ns cycle (ff, 0.93 V): the charge pump must
  replace it each cycle.

## Against published ring PLLs (quick review, 2026-12-20)

A quick literature check by the AI, not a full survey. FOM (figure of merit) = L(Δf) − 20 log(f0 / Δf) + 10 log(P / 1 mW).

**Table IV.** Free-running ring VCOs.

| Design | f0 | Phase noise | Power | FOM |
|---|---|---|---|---|
| this ring, with its feed (simulated, tt, schematic) | 1.71 GHz | −80.7 dBc/Hz at 1 MHz; −103.9 at 10 MHz | 0.24 mW | −152 / −155 dB |
| Nandwana et al., JSSC 2015 (simulated) | 4.75 GHz | −87 dBc/Hz at 1 MHz (about −96 scaled to 1.74 GHz) | not stated | – |
| Kong and Razavi, ISSCC 2015 | 2.4 GHz | −121 dBc/Hz at 10 MHz | 3.1 mW | about −164 dB (computed here) |
| typical range quoted in the literature | | | | −140 to −160 dB |

**Table V.** Ring-VCO fractional-N PLLs.

| Design | Output | rms jitter | Power | Notes |
|---|---|---|---|---|
| this PLL (model, 1 MHz bandwidth) | 1.74 GHz (433.92 MHz carrier) | about 26 ps (4.03° at the carrier, 1 kHz - 12.5 MHz) | ring about 0.3 mW; the rest not designed | conventional charge pump, MASH-1-1-1 |
| Nandwana 2015, conventional baseline (simulated) | 4.75 GHz, 50 MHz reference | about 10 ps at 250 kHz bandwidth (ring-limited); more than 7 ps at 2 MHz (ΣΔ-limited) | | the same trade-off as Fig. 2 here |
| Nandwana 2015, measured | 4.25-4.75 GHz | 1.5 ps; in-band floor −104 dBc/Hz | 11.6 mW | phase-interpolator cancellation of the ΣΔ error, 10× reference multiplier |

What this says: the ring's FOM is ordinary; it is noisy because it runs on about a tenth of a published ring's power.
The whole loop behaves as the conventional architecture does in the literature; the published low-jitter designs
cancel the ΣΔ error so the loop can be widened, at several mW. Those are clock generators, where wideband jitter is
the spec; for this transmitter the in-band phase error (0.32°) and the emissions mask matter instead.

Sources: [Nandwana et al., JSSC 2015](https://web.engr.oregonstate.edu/~anandt/papers/nandwana_jssc_2015.pdf),
[Kong and Razavi, ISSCC 2015](https://www.seas.ucla.edu/brweb/papers/Conferences/LK_ISSCC15.pdf).

## Transmitted spectrum and pad path (`tx_spectrum.py`)

```
tools/osic-mac python3 model/tx_spectrum.py > model/results/tx_spectrum_default.txt
tools/osic-mac python3 model/tx_spectrum.py --r-mux 50 --t-tr 0.5 --tag _try   # any knob, see --help
```

The output stage is a limiter, so the transmitted signal is constant-envelope: only its phase carries the data. The
model compares abrupt tap switching (QPSK, and offset QPSK, where Q is delayed by half a symbol) with a phase
interpolator that steps the weights of two neighbouring taps in N steps over 0.4 of a symbol. It then passes the
carrier through a ladder model of the pad path.

**Table III.** Pad path assumptions (2026-12-08).

| Element | Value | Source |
|---|---|---|
| output stage | 50 Ω Thevenin source | a guess for a strong buffer |
| tile wiring + the switch's own C when on | 250 fF + 600 fF | wiring: the sky130 Tiny Tapeout figure (`mixed-signal-asic` skill); switch: **simulated**, `sim/pad/tt_asw_3v3_on_c.spice` |
| Tiny Tapeout analog switch `tt_asw_3v3` | 12.6 Ω (17.4 Ω at most over 0-1.2 V) | **simulated**, `sim/pad/tt_asw_3v3.spice`: the transmission gate from `TinyTapeout/tt-multiplexer`, branch `dev-ihp-sg13cmos5l`, `asw/ihp-sg13cmos5l` (thick-oxide PMOS 375.44/0.4 µm, NMOS 131.22/0.45 µm, gates at 3.3 V) |
| analog bus | 1 pF | assumed: chip-long wiring plus other projects' off switches, 0.16 pF each (simulated); 0.3-3 pF moves the carrier loss by under 0.4 dB |
| `sg13g2_IOPadAnalog` | 0.26 pF | **simulated**, `sim/pad/pad_analog_ac.spice` (0.245 pF at 434 MHz, tt) |
| bond-pad metal | 0.2 pF | assumed |
| bond wire and package lead | 1.5 nH | assumed |
| package pin and board | 3 pF | assumed |
| load | 50 Ω | an antenna or a spectrum analyser |

![Transmit spectrum](../docs/img/tx_spectrum.png)

**Fig. 2.** Transmitted spectrum (top two panels, 25 kHz moving average), phase against time, and the pad path's
transfer: QPSK and offset QPSK are identical, a continuous interpolator puts 70.8 dB less power outside the band, and
the pad path is 0.004 dB from flat across the band.

**Table IV.** Spectrum at 25 k symbols/s (power in 25 kHz at each offset, and outside 433.05-434.79 MHz, relative to
the total).

| Scheme | 99 % bandwidth | 100 kHz | 200 kHz | 500 kHz | Out of band |
|---|---|---|---|---|---|
| QPSK, abrupt | 491 kHz | −25.0 dBc | −31.0 dBc | −38.7 dBc | −26.7 dBc |
| offset QPSK, abrupt | 491 kHz | −25.0 | −31.0 | −38.7 | −26.7 |
| interpolator, 2 steps | 282 kHz | −29.6 | −33.8 | −38.9 | −28.9 |
| interpolator, 4 steps | 108 kHz | −42.7 | −40.4 | −38.9 | −31.4 |
| interpolator, 8 steps | 99 kHz | −43.0 | −51.8 | −41.8 | −33.3 |
| offset QPSK + interpolator, 8 steps | 73 kHz | −46.5 | −52.0 | −38.7 | −34.0 |
| interpolator, continuous weights | 96 kHz | −42.4 | −55.4 | −69.8 | −70.8 |

What this says at the time of writing:
- **Offset QPSK alone changes nothing** with a limiting output. With abrupt switching, each of I and Q is still a
  rectangular pulse a symbol long; delaying Q moves the jumps but not the pulse shape, so the spectrum is the same
  sinc². Offset QPSK helps when the signal is filtered first and then limited or amplified non-linearly, because the
  envelope never passes through zero; it also makes an interpolator simpler (only neighbouring taps).
- **The interpolator narrows the main lobe** (99 % bandwidth from 491 to about 100 kHz), but a staircase of N steps
  leaves images at about N / (0.4 symbol) out: with 8 steps over 16 µs, at 500 kHz and 1 MHz. Those images limit the
  out-of-band power to about −33 dBc unless the steps are finer or smoothed.
- **The pad path does not filter the modulation.** It is a few hundred MHz to GHz wide, so across ±870 kHz around
  433.92 MHz it is flat to 0.004 dB. At the carrier it loses 7.5 dB: 6 dB is the 50 Ω source dividing into the 50 Ω
  load, and about 1.5 dB is the path (the switch is only 12.6 Ω). It takes only 2-3 dB more off the 3rd to 7th
  harmonics.
- **Why sky130's analog pins roll off from about 50 MHz and these don't:** the corner is set by the resistance that
  charges the pad capacitance. sky130's switch is under 500 Ω with under 5 pF; into a 1 MΩ + 10 pF probe the same
  ladder gives a 19 MHz corner. IHP's switch is 12.6 Ω, and a 50 Ω load swamps the capacitance: the corner is about
  1.7 GHz (641 MHz with a weaker 200 Ω source). The output stage's source resistance is the assumption to check.
- **Harmonics of the square-wave output reach the load at about −11.7 dBc (3rd) and −17 dBc (5th).** A board
  low-pass filter is needed for those, as for any square-wave transmitter.
- **An RC on each tap weight removes most of the staircase images** (Table V). τ = 1 µs (corner 159 kHz) takes the
  8-step interpolator from −33.3 to −48.3 dBc out of band; each doubling of τ gains about 6 dB, as a first-order
  filter should, until the weights have not settled by the time the symbol is read: a worst shortfall of 0.9 % at τ = 4 µs, 7.3 %
  at 8 µs.

**Table V.** RC on each tap weight, QPSK, 8 steps over 16 µs (a step every 2 µs); shortfall of I and Q against the
ideal, read at 0.75 of a symbol.

| τ | Corner | 500 kHz | Out of band | Shortfall, rms / worst |
|---|---|---|---|---|
| none | - | −41.8 dBc | −33.3 dBc | 0 % / 0 % |
| 0.5 µs | 318 kHz | −46.9 | −42.6 | 0 % / 0 % |
| 1 µs | 159 kHz | −51.8 | −48.3 | 0 % / 0 % |
| 2 µs | 80 kHz | −57.5 | −54.2 | 0.01 % / 0.01 % |
| 4 µs | 40 kHz | −63.3 | −60.4 | 0.41 % / 0.90 % |
| 8 µs | 20 kHz | −69.4 | −67.4 | 4.31 % / 7.34 % |

- **Offset QPSK lets the RC do all the smoothing.** Switching the tap weights abruptly (no staircase) and smoothing
  them with the RC alone gives −56.8 dBc out of band at τ = 4 µs with offset QPSK, but stays at about −35 dBc with
  plain QPSK (Table VI). A plain QPSK 180° move blends opposite taps, whose sum passes through zero, and the limiter
  turns that back into an instant flip; offset QPSK only ever blends neighbouring taps. With the staircase kept, offset
  QPSK is within about 1 dB of plain QPSK. A shorter staircase leaves the RC more time to settle (8 steps over 0.2 of a
  symbol: −62.0 dBc, 0.15 % worst shortfall at τ = 4 µs).

**Table VI.** RC-smoothed variants (`model/tx_rc_variants.py`): out-of-band power / worst decision shortfall.

| Variant | τ = 2 µs | τ = 4 µs | τ = 6 µs |
|---|---|---|---|
| QPSK, 8 steps over 0.4 symbol | −54.2 dBc / 0.01 % | −60.4 / 0.90 % | −64.3 / 3.61 % |
| QPSK, 8 steps over 0.2 symbol | −55.2 / 0.00 % | −62.0 / 0.15 % | −66.4 / 1.26 % |
| QPSK, abrupt + RC only | −34.8 / 0.00 % | −34.3 / 0.05 % | −34.8 / 0.65 % |
| offset QPSK, 8 steps over 0.4 symbol | −55.1 / 0.01 % | −61.0 / 0.53 % | −64.6 / 2.80 % |
| offset QPSK, abrupt + RC only | −50.8 / 0.00 % | −56.8 / 0.05 % | −60.4 / 0.65 % |

- The pass/fail limits are not in the model yet: the 433 MHz band's out-of-band and spurious limits (ETSI EN 300 220
  for Europe) need looking up and adding as lines.

## Against the EU masks (`etsi_mask.py`)

```
tools/osic-mac python3 model/etsi_mask.py > model/results/etsi_mask.txt
```

Limits from ETSI EN 300 220-1 V3.1.1 (2017-02): the out-of-band masks of the operating channel (0 dBm / 1 kHz at the
channel edges, falling to −36 dBm / 1 kHz at ±2.5 × the channel width; Table 15, Fig. 5) and of the band
433.05-434.79 MHz (Fig. 6), the spurious limit (−36 dBm below 1 GHz, −30 dBm above; Tables 19 and 20), and 99 % of
the power inside the declared channel (clause 5.6). The power and duty-cycle limits come from ERC/REC 70-03 and
EN 300 220-2 and are not checked here.

**Table VII.** Worst margin to the masks within ±1.6 MHz (positive passes).

| Scheme | Channel width | 99 % bandwidth | At 0 dBm | At +10 dBm |
|---|---|---|---|---|
| QPSK, abrupt | 500 kHz | 491 kHz | 10.2 dB | 0.2 dB |
| QPSK, 8 steps + RC 4 µs | 200 kHz | 82 kHz | 37.5 dB | 27.5 dB |
| offset QPSK, abrupt + RC 4 µs | 200 kHz | 122 kHz | 36.6 dB | 26.6 dB |
| offset QPSK, abrupt + RC 4 µs | 100 kHz | 122 kHz (too wide for the channel) | 24.2 dB | 14.2 dB |

At the time of writing: inside ±1.6 MHz even abrupt QPSK meets the masks at 0 dBm, and the smoothed schemes pass
with about 27 dB to spare at +10 dBm. The harmonics do not: a square wave's 3rd harmonic at −11.7 dBc against
−30 dBm above 1 GHz needs about 20-30 dB of board filtering, and the 2nd (867.84 MHz, −36 dBm) depends on the
output's duty cycle, which this model does not include. The GF180 radio's board low-pass (5th-order Butterworth pi,
550 MHz corner; `gf-433-fsk-radio` `docs/tx_harmonics.md`) gives the 3rd harmonic −55 to −60 dBc and about 20 dB at
the 2nd in simulation, with ideal parts. **That filter is a paper design: not built or measured**, so "passes" here
means the model with a simulated filter. Abrupt QPSK's sinc² tail beyond the model span is close to the
−36 dBm / 100 kHz limit at +10 dBm (an estimate, not modelled).
