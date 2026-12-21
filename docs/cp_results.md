# Charge pump: first simulations (2026-12-20, dummy buffer re-sized 2026-12-21)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](../README.md#how-it-was-made)

Schematic simulations of the charge pump for the 10 pF / 178 µA loop filter, at 27 °C, with ideal UP / DN drive (30 ps
edges). Matt chose the topology and the switch sizes by hand in a design session; the AI (Claude) sized the current
sources, added the replica-bias loop after the first results, sized both amplifiers as a first cut, and
ran every simulation here. Matt then re-sized the dummy buffer (Result 5); the numbers below are with his sizes. At the time of writing: no layout, no Monte Carlo, no real PFD drive, no temperature
sweep.

## Topology

A current-steering charge pump. The UP source (PMOS) and the DN source (NMOS) are always on. A steering pair on
each side sends the current either to Vctrl (the loop filter) or to a dummy node. A unity-gain buffer holds the
dummy node at Vctrl, so the sources' drains (nodes x and y) don't jump when the current switches over.

```
              VDD 1.2 V                          VAPWR 3.3 V
               │                                    │
     pb ──┤ MPS 320/0.5 (UP source)          dummy buffer: hv PMOS pair,
               │ x                            output stage hung from 1.2 V
     upb ─┤ MPU   MPUD ├─ up     (24/0.13)          │
          │           │                             │
 Vctrl ───┘           └─────── dummy ◄──────────────┘
          ┌           ┐
     dn ──┤ MNU   MNUD ├─ dnb    (20/0.13)
               │ y
     nb ──┤ MNS 160/1 (DN source)
               │
              VSS
 replica (1/4 size, always on): MPSr - MPUr - rep - MNUr - MNSr; an amplifier drives pb so that rep = Vctrl
```

Run commands are in `docs/verification.md`; the netlist generator is `sim/cp/cplib.py`.

**Table I.** Sizes (W/L in µm, built from 2 µm fingers).

| Device | Size | Who | Why |
|---|---|---|---|
| UP source MPS | 320/0.5 | AI (`sim/cp/cp_size.py`) | V_DSsat 0.13 V at 178 µA, so it and its switch fit in 0.21 V (1.14 − 0.93 V) |
| DN source MNS | 160/1 | AI | V_DSsat 0.13 V |
| UP steering switches MPU, MPUD | 24/0.13 | Matt | ≤ 280 Ω: 50 mV of drop at 178 µA |
| DN steering switches MNU, MNUD | 20/0.13 | Matt | the same channel charge as the PMOS (26 fC), so the injections cancel |
| Replica | 1/4 of each | AI | |
| C_dum on the dummy node | 2 pF (ideal) | AI | absorbs each cycle's ±178 µA for up to about 1 ns |

## Result 1: plain mirror bias doesn't match

With the sources biased as plain mirrors, the DN current rises with Vctrl and the UP current falls near the top
(Fig. 1). The mismatch is 11-25 % over 0.34-0.93 V at every corner (`sim/cp/results/cp_dc.txt`), against a target of a
few %. Longer sources hardly help: the lv NMOS output resistance went only from 23 to 35 kΩ for 4× the length
(`cp_lsweep.txt`). Even a 4 µm-long NMOS gains 16 % in current from V_DS 0.2 to 1.0 V. There is no headroom for a
cascode.

**Fix: a replica-bias loop.** A quarter-size copy of one UP and one DN path is always on. An amplifier adjusts the
UP sources' gate (pb) until the copy's middle node equals Vctrl, so the main sources see the same V_DS as the copy
and match at any Vctrl.

![DC match](img/cp_dc_match.png)

**Fig. 1.** UP and DN currents against Vctrl, tt, 27 °C, VDD 1.14 V. Plain mirrors (solid): 180 / 205 µA at
Vctrl 0.6 V, −20 % at 0.93 V. Replica loop with real amplifiers (dashed): the UP curve lies on the DN curve, ≤ 0.3 %.

**Table II.** UP / DN DC mismatch over Vctrl 0.34-0.93 V, 5 corners × VDD 1.14 / 1.2 / 1.26 V.

| Bias | Worst mismatch | File |
|---|---|---|
| plain mirrors | 24.6 % | `cp_dc.txt` |
| replica loop, ideal amplifier | < 0.05 % | `cp_dc_repideal.txt` |
| replica loop and dummy buffer, both real | 0.1 % | `cp_dc_real.txt` |

The current itself still follows the DN source's V_DS: 174-225 µA over corners, supply and Vctrl (±13 %), which moves
the loop bandwidth by about the same.

## Result 2: charge per cycle and linearity

Transient, Vctrl held by a source. UP and DN both pulse for the 200 ps reset time. A phase error dt lengthens UP
(dt > 0) or DN (dt < 0). Q is the net charge into Vctrl over one 40 ns cycle (`sim/cp/cp_tran.py`). The reference
spur uses `model/cp_spurs.py`'s method.

**Table III.** Static charge Q(0), the reference spur it causes, and the UP / DN gain mismatch over ±1 ns.

| | Vctrl | Q(0) | Spur | Gain mismatch |
|---|---|---|---|---|
| ideal amplifiers, tt | 0.34 / 0.6 / 0.93 V | −0.92 / −0.37 / +0.67 fC | −82 / −90 / −84 dBc | +0.5 / +0.3 / −0.2 % |
| real amplifiers, tt | 0.34 / 0.6 / 0.93 V | −2.20 / −1.38 / −0.73 fC | −74 / −78 / −84 dBc | +0.3 / −0.1 / −0.7 % |
| real amplifiers, 45 corner × supply × Vctrl runs | | −2.6 to −0.1 fC | **−72.7 dBc worst** (ss, 1.14 V, 0.34 V) | |

At +5 dBm out, −72.7 dBc is −68 dBm, 32 dB under the −36 dBm limit. Matt's sizing of the DN switch to cancel the UP
switch's channel charge works: the ideal-amplifier case shows under 1 fC, where one 24 µm switch alone would put about
13 fC on Vctrl. With real amplifiers, the buffer's offset (−2 to −8 mV, the dummy node below Vctrl) adds 1-1.5 fC
through the charge on nodes x and y.

![linearity](img/cp_linearity.png)

**Fig. 2.** Charge per cycle minus a straight-line fit against phase error, tt, VDD 1.2 V. The residual stays
within ±0.4 fC over ±1 ns (±210 fC), under 0.2 % nonlinearity, so little folding of the sigma-delta's noise.

## Result 3: the amplifiers

Both are the same two-stage design (`bufnet` in `sim/cp/cplib.py`): an hv PMOS input pair on VAPWR (so its input
reaches 0.34-0.93 V, which a 1.2 V pair can't: the rail-to-rail gap), an hv NMOS mirror load, and an hv PMOS output
stage whose source is on the 1.2 V rail, so the output can never rise above 1.2 V, even at power-up or with
VDPWR off. Miller compensation with a zero-nulling resistor.

**Table IV.** Sizes: the dummy buffer's input pair, tail and Cc are Matt's (Result 5), the rest is the AI's first cut. Currents are ideal bias sources.

| | Dummy buffer | Replica amplifier |
|---|---|---|
| tail | 40 µA, input pair 40/0.45 µm | 2 µA, 20/1 µm |
| load mirror | 20/2 µm | 20/2 µm |
| output stage | 50/0.45 µm, 50 µA sink | 200/0.45 µm, 200 µA sink |
| Cc / Rz | 2 pF / 2 kΩ | 10 pF / 1 kΩ |
| DC gain, f_u, phase margin | 61-66 dB, 17 MHz, 58° at C_dum 2 pF (42° at 5 pF, 74° at 0.5 pF) | 78-86 dB, 8-16 MHz, **53-81°** over corners, supply and Vctrl |
| offset (systematic) | −1.9 to −7.9 mV (`buf_check.txt`) | (included in Table II) |

**The replica loop oscillated at first** with the buffer's sizes (pb swinging 0.74-0.82 V every cycle): the replica
transistor adds 30-40 dB of gain inside the loop, which pushed its unity-gain frequency to 75 MHz with a negative
phase margin. A slower first stage (2 µA, 10 pF) and a faster output stage (200 µA) give 53° at worst
(`sim/cp/results/rep_stability.txt`, `sim/cp/osc_check.py`). With it, pb moves 2 mV per cycle.

![buffer loop](img/cp_buffer_loop.png)

**Fig. 3.** Dummy buffer open-loop gain and phase, tt, VDD 1.14 V, Vctrl 0.34 V: f_u 14-19 MHz, phase margin 42-74°
depending on C_dum (17 MHz and 58° at the 2 pF used).

## Result 4: closed-loop lock

`sim/cp/cp_lock.py` closes the loop around the transistor charge pump with both amplifiers real and the real loop filter
(C1 9.28 pF, C2 0.718 pF, R 64 kΩ). The rest is behavioural:
- the phase-frequency detector (PFD): two XSPICE flip-flops and an AND gate, 200 ps reset;
- the VCO and divider: one integrator of the divided clock's phase, Kvco 41.3 MHz/V, Vctrl 0.6 V at the centre.

N is continuous (no sigma-delta), so this shows start-up, lock and settling, not fractional spurs.

The sequence:
- the supplies ramp from 0 in 200 ns with the filter capacitors empty;
- the clocks start at 0.4 µs;
- N then steps by +0.4, −0.8 and +0.4, which moves the VCO +10, −20 and +10 MHz.

**Fig. 4.** Closed loop at tt, 1.2 V, 27 °C, one point per reference cycle. The VCO settles to within 100 kHz in
1.7-1.9 µs after each step; the linear model predicts 1.7 µs (`model/pll_model.py settle()`). In lock, the dummy node
sits 4.0-5.2 mV below Vctrl (the buffer's offset) and the replica node 0.8 mV above it.

![closed loop](img/cp_lock.png)

**Fig. 5.** The last 160 ns in lock: equal minimum UP and DN pulses (about 200 ps), and ±3 mV spikes on Vctrl at
each pulse.

![in lock](img/cp_lock_zoom.png)

**Fig. 6.** Frequency domain (`sim/cp/cp_lock_freq.py`):
- (a) phase noise at the carrier from the loop model, for the chosen loop;
- (b) the loop response: −3 dB at 1.55 MHz, 1.7 dB of peaking;
- (c) Vctrl's spectrum in lock from the transistor run.

The run can't resolve the reference spur. Vctrl's energy lies between the 25 MHz harmonics, so it is not periodic:
it comes from the solver placing the PFD's edges only to within a few ps. Taking the largest component near 25 MHz
as if it were the spur bounds it below −100 dBc at the carrier. That is under the −78 dBc estimated from Q(0) at tt
and 0.6 V (Table III), which stays the number to use.

![frequency domain](img/cp_lock_freq.png)

**Is the floor between the harmonics from the simulator?** I re-ran the loop started in lock (`cp_lock.py --locked`)
three ways, and checked the result with `sim/cp/cp_lock_spur.py` (`docs/img/cp_lock_spur.png`).

| Run | 25 MHz spur at the carrier | median between the harmonics |
|---|---|---|
| time step ≤ 200 ps, 3 µs | −107 dBc | 5.8 µV |
| ≤ 5 ps, reltol 1e-5, 3 µs | −111 dBc | 3.0 µV |
| ≤ 5 ps, 10 µs, last 100 cycles | −121 dBc | 2.2 µV |

The table is with the first-cut dummy buffer. With the re-sized one (2026-12-21) the first two runs give −106 and
−111 dBc.

- Tighter steps reduce the floor but don't remove it.
- A longer run doesn't remove it either, so it isn't the loop settling.
- The likely cause is the behavioural PFD: its analog-to-digital bridge sees an edge only at a solver timepoint.

So the run bounds the reference spur below about −105 dBc, but doesn't measure it. A PFD with exact edge timing would.
The 3 µs and 10 µs runs (runtimes 14 s, 2.5 min and 8.3 min) aren't in git: their data is 2-81 MB.

What it shows (`results/cp_lock_tt_1.2.txt`):
- **Start-up is slow, on the replica amplifier's slew rate.** At power-up, pb (the UP source's gate) starts at
  0.51 V. The UP current is far too strong until pb reaches 0.78 V, and that takes about 1.4 µs: the replica
  amplifier's 2 µA tail into its 10 pF Miller capacitor slews at about 0.2 V/µs.
  - Meanwhile the loop over-drives Vctrl and the dummy buffer saturates. Once pb settles, the loop locks.
  - The VCO is within 100 kHz 2.9 µs after the clocks start.
- **Lock holds across the range.** The static phase offset is about +2.5 ps at Vctrl 0.60 V, −0.5 ps at 0.84 V and
  +7.4 ps at 0.36 V. That is the net charge per cycle of Table III, cancelled by a small phase error.
- **pb moves 10 mV between Vctrl 0.36 and 0.84 V.** That is the replica loop correcting the UP source's
  V_DS dependence, which is the point of it.

The limits:
- tt and 1.2 V only;
- a behavioural PFD, so no real gate drive;
- no sigma-delta;
- an ideal VCO, with no noise.

## Result 5: the dummy buffer re-sized (Matt, 2026-12-21)

**Problem.** The earlier transient runs repeated the same phase error every cycle. A sigma-delta changes it every cycle.
With 1 ns DN pulses followed by 1 ns UP pulses (ss, VDD 1.14 V, Vctrl 0.93 V), the first UP pulse delivered 189.5 fC and
the third 194.4 fC: 2.5 % short (`sim/cp/cp_cdum.py`).

**Cause.** The first-cut buffer (7 MHz) had not settled when the next pulse came, 40 ns later. The dummy node, and node x
with it, was about 10 mV from where it should be, and x (about 0.5 pF, estimated from the missing charge) took the
difference from Vctrl. A larger C_dum doesn't help: 7 pF cuts the dummy node's jump from 74 to 26 mV, but the charge error
is 3.3 %.

**Fix.** A faster buffer. Matt chose the three things to change (pair width, tail current, Cc) and picked from a sweep of
12 combinations (`sim/cp/buf_sweep.py`) on phase margin and charge error. Fig. 7 shows why width alone isn't enough.

![3.3 V PMOS gm/ID](img/hv_pmos_gmid.png)

**Fig. 7.** gm/I_D of the 3.3 V PMOS against width at 10 µA, tt. The first cut's 20/1 µm gives 9.7 per volt. 24 per volt,
the value for 20 MHz at this current with Cc 2 pF, needs about 440 µm even at L 0.45 µm.

**Table V.** First cut against the chosen size, 5 corners at Vctrl 0.34 and 0.93 V, mixed phase errors up to ±1 ns
(`sim/cp/buf_verify.py`). The error is the rms charge left after a static fit, as a share of a 1 ns pulse.

| | First cut: 20/1 µm, 20 µA, 2 pF | Chosen: 40/0.45 µm, 40 µA, 2 pF |
|---|---|---|
| f_u | 6.7-7.4 MHz | 16.7-18.3 MHz |
| phase margin | 75-76° | 58-59° |
| charge error, Vctrl 0.34 V | 0.37-0.39 % | 0.08-0.09 % |
| charge error, Vctrl 0.93 V | 0.72-0.77 % | 0.13-0.37 % |

Going faster still made the error worse again, with the opposite sign and less phase margin (43°, +2.0 %).

**What it costs:**
- 40 µA more from VAPWR, half of it the 1:1 bias reference;
- a larger offset (worst −7.9 mV, was −5.3 mV), so a worst static spur of −72.7 dBc (was −74.7 dBc);
- a larger UP / DN gain mismatch at Vctrl 0.93 V with a constant phase error (0.7 %, was 0.15 %);
- 42° of phase margin if C_dum grows to 5 pF, so C_dum should stay near 2 pF.

How much the charge error adds to the PLL's phase noise is not worked out yet.

## Power

**Table VI.** Supply current, tt, Vctrl 0.6 V, idle (`cp_power.txt`).

| | VDD 1.2 V | VAPWR 3.3 V |
|---|---|---|
| everything | 681 µA (0.82 mW) | 335 µA (1.10 mW) |
| of which the dummy buffer | 49 µA | 130 µA |
| of which the replica amplifier | 199 µA | 204 µA |

About a third is ideal reference current fed 1:1 (178 µA per source reference, 200 µA into the replica amplifier's
sink mirror); a real bias network would mirror from a few µA. The replica amplifier's 200 µA output stage is the
largest real cost.

## What's open
- Real PFD drive: the UP / UPb edges come from logic, with skew between them, and the switches' gates are big
  (24 µm, about 40 fF).
- Monte Carlo: random mismatch between the replica and the main sources, and in the amplifiers (σ of the offset).
- The buffer's offset: −2 to −8 mV costs 1-1.5 fC, and the re-sized buffer made it slightly worse; a balanced first stage (the load mirror's V_DS mismatch causes
  it) would help.
- Power: scale the bias references; the replica amplifier's output stage.
- C_dum and C_pb as MOS capacitors; VAPWR ripple from the TX into the amplifiers (an RC on their supply).
- Temperature (20-40 °C), the fixed bias currents from bias B instead of ideal sources.
