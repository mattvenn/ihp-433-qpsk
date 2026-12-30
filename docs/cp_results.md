# Charge pump: first simulations (2026-12-20, dummy buffer re-sized 2026-12-21)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](../README.md#how-it-was-made)

Schematic simulations of the charge pump for the 10 pF / 178 µA loop filter, at 27 °C, with ideal UP / DN drive (30 ps
edges). Matt chose the topology and the switch sizes by hand in a design session; the AI (Claude) sized the current
sources, added the replica-bias loop after the first results, sized both amplifiers as a first cut, and
ran every simulation here. Matt then re-sized the dummy buffer (Result 5); the numbers below are with his sizes. Result 6
adds Matt's PFD and driver in place of the ideal drive. At the time of writing: no layout, no Monte Carlo, no
temperature sweep.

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

| Run (re-sized dummy buffer, 2026-12-21) | 25 MHz spur at the carrier | median between the harmonics |
|---|---|---|
| time step ≤ 200 ps, 3 µs | −106 dBc | 3.6 µV |
| ≤ 5 ps, reltol 1e-5, 3 µs | −111 dBc | 3.5 µV |
| ≤ 5 ps, 10 µs, last 100 cycles | −123 dBc | 2.0 µV |

The first-cut buffer gave −107, −111 and −121 dBc.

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

## Result 6: a real PFD drives the pump (Matt's latch PFD and driver, 2026-12-22)

**Problem.** A phase-frequency detector (PFD) built from the PDK's standard cells (two `sg13g2_dfrbp_1` flip-flops, an
AND, unskewed drivers) resets in 352 / 433 / 531 ps (ff / tt / ss) even with no delay chain, about 2 × the 200 ps
target, and its switch gates cross mid-supply (0.5-0.7 V). Neither switch of a pair is fully on during the
changeover, so the source drains x / y jump by up to 68 / 111 mV and the static charge reaches −8.6 fC (a reference
spur of about −62 dBc) (`sim/cp/results/cp_pfd_base.txt`).

**Fix (Matt's design; the AI built the netlist and ran it).** Standard cells for the logic, a custom driver per
switch gate:
- **Set:** an edge-to-pulse per side, the clock NAND the clock through 5 `inv_1` (odd: an active-low pulse on the rising
  edge only), into a NAND SR latch (S̄ into the Q gate, R̄ into the Q̄ gate), one `inv_1` on each latch output.
  With 3 inverters the pulse is about 60 ps wide and the latch doesn't flip even at tt: Q rises to 0.78 V, Q̄ never
  falls, and the latch falls back. 5 inverters give 96 / 122 / 152 ps (ff / tt / ss); 7 gain nothing.
- **Reset:** the AND of both true Qs; R̄ = NAND(rst, rst through 2 `inv_1`): asserted after the delay, released one
  NAND delay after rst falls. Shared by both latches.
- **Make-before-break:** the turn-off edge of each switch gate is delayed, the turn-on edge isn't, so the incoming
  switch is on before the outgoing one turns off at every corner. PMOS switches turn off on a rising gate: AND(sig,
  sig through 2 `inv_1`) delays the rise. NMOS switches turn off on a falling gate: OR delays the fall.
- **Taper:** two symmetric stages after the AND / OR, NMOS 2 / PMOS 4 µm then NMOS 7 / PMOS 15 µm (L 0.13 µm), sized
  for a 20 ps edge into about 50 fF (24 × 0.13 µm of gate plus overlap and fringe): 60 fC in 20 ps is 3 mA, from
  424 / 209 µA per µm (NMOS / PMOS, gate and drain at 1.2 V, tt). The last stage is unskewed: the AND / OR set the
  crossing.

**Evidence** (`sim/cp/results/cp_pfd_nov.txt`, 27 runs: tt / ss / ff, Vctrl 0.36 / 0.6 / 0.84 V, the divider edge
0 / ±50 ps from the reference, 27 °C, VDD 1.2 V).

**Table VII.** Standard-cell PFD against Matt's latch PFD and driver, worst case over the 27 runs.

| | Standard cells, unskewed drivers | Latch PFD + non-overlap driver |
|---|---|---|
| PMOS switch gates cross at | 0.49-0.58 V | 0.00-0.02 V |
| NMOS switch gates cross at | 0.54-0.73 V | 1.15-1.19 V |
| x / y jump | 68 / 111 mV | 28 / 35 mV |
| Static charge, 0 ps | −3.4 to −8.6 fC | +0.1 to −3.3 fC |
| Reference spur (scaled from −2.55 fC → −72.7 dBc) | about −62 dBc | about −70 dBc |
| UP / DN pulse, ff / tt / ss | 352 / 433 / 531 ps | 292 / 358 / 435 ps |
| Set and reset asserted together | | never |

The charge at ±50 ps is about ±9 fC around the static value (50 ps × 178 µA = 8.9 fC): no kink. The static charge
is near 0 at Vctrl 0.36 V and −2.6 to −3.3 fC at 0.84 V; the pump with ideal drive has the opposite trend (−2.6 fC at
0.34 V, −0.3 to −1.4 fC at 0.93 V), so the real drive interacts with the switches near the top of the range; not
explained yet.

**Decisions (Matt, 2026-12-22).** Kept as above. Neither the −3.3 fC nor the 292 ps reset (against 200 ps) is worth
improving now: the spur is about 14 dB under the floor set by the loop filter's MOS gate leakage (−56 dBc,
`model/cp_spurs.py`) and about 29 dB under the ETSI limit, and the 200 ps was a minimum for linearity, not an
optimum. The longer reset costs pump noise (both currents on for 0.7-1.1 % of the cycle): check it in the loop model.
Revisit both after extraction.

**Limits.** Schematic only, 27 °C, VDD 1.2 V; no Monte Carlo (the latch and the AND / OR paths' mismatch); the
supply spikes from the 3 mA edges are not modelled (ideal VDD).

    tools/osic-mac python3 sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov --corners tt,ss,ff --tag nov

## Result 7: the pump's noise in the loop (2026-12-22)

**Question.** The latch PFD's reset (292-435 ps) is longer than the 200 ps target, and the pump's sources reach Vctrl
for that long every cycle (0.73-1.09 % of the time). Does its noise matter? The loop model had only a generic floor
for it (a PLL figure of merit of −205 dBc/Hz: −94 dBc/Hz in band at the VCO).

**Method** (`sim/cp/cp_noise.py`). ngspice `.noise` of the real pump (replica amplifier and dummy buffer) with both
switches on, as during the overlap; the output current into Vctrl through a noiseless 1 Ω (a normal 1 Ω's own
4kT/R reads 129 pA/√Hz and swamped the first run). Times the on-time fraction, referred to the input
(÷ (I_cp / 2π)²), into `model/pll_model.py --cp-noise` in place of the generic floor.

**Result.** 28-30 pA/√Hz white above about 300 kHz, rising with flicker noise to 155-172 pA/√Hz at 10 kHz, nearly the
same at every corner and Vctrl. In band at the VCO: −90 to −93 dBc/Hz at 10 kHz, −100 at 100 kHz, −106 at 1 MHz
(`sim/cp/results/cp_noise.txt`). In the loop (I_cp 178 µA, 1 MHz, worst run ss / Vctrl 0.84 V): **0.22° rms of
the 4.00° total, under 1 % of the power** (generic floor: 0.58°, 2 %); the ring and the sigma-delta noise are 55 %
and 45 % (`model/results/pll_model_cpsim.txt`, `docs/img/model_phase_noise_cpsim.png`). Below about 3 kHz the
pump's flicker noise is the largest term at the carrier (−92 dBc/Hz at 1 kHz), which adds little to the integral.

**Conclusion.** The longer reset is harmless: cutting it to 200 ps would lower the pump's noise by about 2.6 dB,
which changes the total by less than 0.01°.

**Limits.** The 178 µA references are ideal (noiseless): the real bias network's noise reaches Vctrl through the
same on-time and is not in this. The PFD's own timing jitter (latch, AND / OR, taper) is not modelled.

![Loop model with the simulated pump noise](img/model_phase_noise_cpsim.png)

**Fig. 8.** Phase noise at the carrier with the simulated pump (pfd_cp, orange): 0.22° rms of 4.00° (top); each
source's rms against loop bandwidth (bottom).

## Result 8: the bias from bias B, no ideal sources (Matt's design, 2026-12-30)

Implemented in the schematic and simulated by Claude (the AI) on 2026-12-30; the design choices are Matt's.

**Problem.** Every bias current of the pump came from an ideal source: I_nref 178 µA, I_tref 40 µA, I_sref 50 µA,
I_tref_r 2 µA and I_sref_r 200 µA (470 µA in all, fed 1:1).

**Fix (Matt).**
- Bias B gets two more outputs of 2/4 µm lv PMOS fingers: icp_ref (9 PTAT (proportional to absolute temperature) + 9
  CTAT (complementary) fingers, about 18 µA) and hv_ref (8 + 8, about 16 µA).
- icp_ref feeds the lv NMOS diode MNR (8 × 2/4 µm, see "Lengths to 4 µm" below). MNS is split for a 2-bit I_cp trim: a base of 68 fingers plus groups
  of 8 (icp_trim0) and 16 (icp_trim1), so 68 / 76 / 84 / 92 fingers at codes 0-3 (×0.85 / 0.95 / 1.05 / 1.15 of 80).
- The replica sink MNSr is trimmed on the same bits: 17 + 2 + 4 fingers, exactly MNS / 4 at every code (Matt's option
  B, chosen after a first version with MNSr fixed at 20 left UP and DN mismatched by −13.5 to +11.4 %).
- Each group's sources go to ground through an lv NMOS switch, 2/0.13 µm, 1 switch finger per 2 sink fingers: 4 and 8
  on MNS, 1 and 2 on MNSr (the AI's sizing: 1.5-2.0 mV drop at code 3).
- hv_ref feeds the hv NMOS diode MHR (8 × 2/4 µm, about 2 µA a finger). MS (25 fingers), MS_r (100) and two new hv
  sinks of 20 and 1 fingers, which pull the tail references out of MTR and MTR_r, mirror it. MSR and MSR_r are gone.
- At the top level the trim is tied to its reset code 2 (×1.05): icp_trim1 to VDD, icp_trim0 to VSS.
- The reference current falls from 470 µA to about 34 µA.

**Evidence.** The sheets match the bench device by device (`xschem/gen/check.py`). The bench and the sheet give
identical currents in the same deck (`sim_check.py cp`: UP 196.699 µA, DN 196.672 µA at tt, Vctrl 0.6 V, code 2).

**Table VII.** Operating point at Vctrl 0.6 V, VAPWR 3.3 V, resistors typical, mirrors 4 µm long
(`sim/cp/results/cp_bias_real_op.txt`). The ideal sources give I_UP = I_DN = 204.5 µA at tt.

| corner | I_cp (UP = DN) at codes 0 / 1 / 2 / 3 | I_DN / I_UP − 1 | icp_ref |
|---|---|---|---|
| tt 1.2 V 27 °C | 160.2 / 178.4 / 196.7 / 214.9 µA | < 0.05 % | 18.02 µA |
| ss 1.16 V 20 °C | 176.2 / 196.2 / 216.2 / 236.0 µA | < 0.05 % | 20.43 µA |
| ss 1.16 V 40 °C | 173.6 / 193.3 / 213.0 / 232.6 µA | < 0.05 % | 20.07 µA |
| ff 1.23 V 40 °C | 140.3 / 156.5 / 172.6 / 188.7 µA | < 0.05 % | 15.41 µA |

- **UP and DN match at every code.** I_UP is 4 × the replica's current, and the replica sink now scales with MNS.
- **Trim steps** against code 2 are 0.81 / 0.91 / 1 / 1.09 (finger ratios 0.81 / 0.90 / 1 / 1.10).
- **hv mirrors.** At tt MS carries 49.5 µA and MS_r 196.3 µA; the tails carry 40.6 µA and 2.07 µA.
- **Headroom.** MNS's drain y keeps at least 0.125 V above the model's saturation voltage over Vctrl 0.34-0.93 V (worst
  ss 1.16 V 40 °C, Vctrl 0.34 V); the replica's yr the same.
- **Ratings.** The lv devices see at most VDD between any two terminals. The hv devices see at most 2.71 V.
- **Replica loop.** Phase margin 63.6° worst (ss 1.16 V 20 °C) with Cc_r 30 pF; 64.5° at ss 1.16 V 40 °C, 77.3° at
  tt, 77.6° at ff 1.23 V 40 °C. See "Cc_r to 30 pF" below.
- **PFD + pump at tt** (`cp_pfd.py ... --tag realbias`). Static charge −1.13 fC, the same as with the ideal sources
  (−3.46 fC with MNSr fixed at 20). Reset 312 / 312 ps.
- **Start-up.** VDD and VAPWR ramped from 0 V in 10 µs and in 1 ms, at tt, ss 1.16 V 20 °C and 40 °C. Every current
  ends within 0.01 % of its operating point (`sim/cp/results/cp_bias_startup.txt`).

![Start-up of bias B and the charge pump](img/cp_bias_startup.png)

**Fig. 9.** Bias B's two outputs, the replica current and MS_r while VDD and VAPWR ramp in 10 µs: the currents start at
VDD ≈ 0.5 V and reach 18.04 µA (icp_ref, tt) and 20.45 µA (ss 1.16 V 20 °C) at the end of the ramp.

**Lengths to 4 µm (Matt, 2026-12-30).**
- *Problem.* With 2/1 µm fingers the mirrors' outputs sat at a different V_DS from their diodes: MNS's drain y at about
  0.53 V against MNR's 0.31 V, the hv tails at 2.5-2.6 V against MHR's 0.73 V. Channel-length modulation made I_cp
  14 % high at tt (215.8 against 189.4 µA from icp_ref × 84 / 8) and 21 % high at ff; the tails ran +19 / +24 % at tt.
- *Fix.* Every mirror finger 2/4 µm, same counts: MNR, MNS and its groups, MNSr and its groups (lv), MHR, MS, MS_r,
  MTS, MTS_r (hv). The trim switches and MTR / MTR_r are unchanged.
- *Evidence* (code 2; mirror ratio = output current against the diode's current × the finger ratio):

| | 2/1 µm | 2/4 µm |
|---|---|---|
| I_cp, tt / ss 1.16 V 20 °C / ff 1.23 V 40 °C | 215.8 / 226.8 / 196.2 µA (×1.139 / 1.056 / 1.211) | 196.7 / 216.2 / 172.6 µA (×1.039 / 1.008 / 1.066) |
| tails MT / MT_r, tt | ×1.194 / 1.239 | ×1.032 / 1.053 |
| hv_ref, ss 1.16 V 20 °C | 17.94 µA | 17.36 µA (−3.2 %) |
| replica phase margin, worst (ss 1.16 V 20 °C) | 57.7° | 50.5° |
| static charge, tt | −1.38 fC | −1.13 fC |

  - The mirror error drops to a quarter or less at every corner. The y disturbance at switching stays 30 mV: the extra
    gate area hangs on icp_ref, not on y.
  - Cost, as Matt expected: MHR's V_GS rises to 0.94-0.95 V at ss 1.16 V, leaving bias B's hv_ref fingers 0.21-0.22 V.
    The CTAT finger is then 17-24 mV below the model's saturation voltage and hv_ref loses about 3 %.
  - Cost not expected: the replica loop's phase margin drops by 7° at ss and 14° at tt. A split run puts it on the lv
    side (lv 4 µm with hv 1 µm: 47.9°; lv 1 µm with hv 4 µm: 60.2°, ss 1.16 V 20 °C). The AI's unchecked guess is that
    the longer MNSr raises the impedance at the replica's rep node and lowers its pole. Open for Matt.

**Cc_r to 30 pF (Matt, 2026-12-30).**
- *Problem.* With the 4 µm mirrors the replica loop's phase margin fell to 50.5° (ss 1.16 V 20 °C). The AI's
  diagnosis (`sim/cp/results/cp_bias_real.txt` item 8): MNSr's longer channel raises its output resistance from 38 to
  94 kΩ, so the resistance at `rep` rises 39 % (ss) to 92 % (tt) at the same capacitance. The replica stack's pole falls
  from 22 to 16 MHz, and the extra gain lifts the unity-gain frequency towards it. Swapping MNSr's length alone, at the
  same current, moves the whole loss.
- *Fix.* The replica amplifier's compensation capacitor Cc_r from 20 to 30 pF; Rz_r stays 1 kΩ.
- *Evidence.*

| corner | phase margin, Cc_r 20 pF | Cc_r 30 pF | f_u at 30 pF |
|---|---|---|---|
| ss 1.16 V 20 °C | 50.5° | 63.6° | 16.8 MHz |
| ss 1.16 V 40 °C | 51.0° | 64.5° | 14.1 MHz |
| tt 1.2 V 27 °C | 63.5° | 77.3° | 10.0 MHz |
| ff 1.23 V 40 °C | 66.0° | 77.6° | 5.6 MHz |

  The operating point, the static charge (−1.13 fC) and the start-up do not change. The cc_r layout cell is 30 pF
  since the relayout (below).

**Layout (first cut by Claude, the AI, 2026-12-30; the choices are listed for Matt in `layout/charge_pump_notes.md`,
`layout/bias_b_notes.md`, `layout/cc_r_notes.md`).**
- *What changed.* The charge pump's mirrors are two common-centroid arrays of 2/4 µm fingers (lv: MNR, MNS, MNSr and
  the trim groups, 5 rows; hv: MHR, MS, MS_r, MTS, MTS_r, 7 rows), with a dummy at each row end. Bias B's two new
  outputs are spread through its PMOS array, now 5 rows. cc_r is 360 × 10/2 µm for 30 pF.
- *Area.* charge_pump 14 276 → 28 437 µm², bias_b 5 224 → 7 867 µm², cc_r 8 036 → 12 011 µm² (pfd_cp 16 815 →
  32 851 µm²). Information only, nothing compacted yet.
- *Checks.* KLayout and magic DRC 0, antenna 0, LVS match with a mutant that fails, for every cell.
- *Evidence, extracted against schematic.*

| bench | schematic | extracted |
|---|---|---|
| I_cp at tt code 2 (`sim/cp/cp_bias_pex.py`, bias B and charge pump both extracted) | 196.70 µA | 196.81 µA |
| I_DN / I_UP − 1, 4 corners × codes 0-3 | −0.018 to +0.007 % | the same to 0.001 % |
| icp_ref / hv_ref currents, every corner and code | | identical to 1 nA |
| replica loop phase margin, ss 1.16 V 20 °C / 40 °C / tt / ff 1.23 V 40 °C (`osc_check.py --pex --ccr-pex`) | 63.6 / 64.5 / 77.3 / 77.6° | **60.1** / 63.0 / 77.2 / 79.1° |
| replica loop f_u, same corners | 16.8 / 14.1 / 10.0 / 5.6 MHz | 9.4 / 7.9 / 5.0 / 2.8 MHz |
| PFD + pump at tt (`cp_pfd.py --pex comb --relax`): static charge, reset UP / DN | −1.13 fC, 312 / 312 ps | −1.21 fC, 407 / 405 ps |
| start-up at tt, VDD and VAPWR ramps 10 µs and 1 ms (`cp_bias_startup.py --pex`) | ends at the operating point | ends at the operating point (0.00 %) |
| ring temperature null, 20 → 40 °C at ss / tt / ff (`sim/bias/ref_b_seg_null.py`) | +1.66 / +1.27 / −3.43 MHz | +1.82 / +1.45 / −3.21 MHz |

  The worst phase margin is 3.5° lower on the layout and f_u halves: the cc_r cell's MOS capacitor and wiring lower
  the replica amplifier's gain by 5.5-7.6 dB (the AI's reading). The longer reset pulse comes from the PFD's
  extraction, as before the relayout (409 / 405 ps).

**Limits at the time of writing.** No Monte Carlo of the new mirrors on the layout's arrangement and no lock run on
the extracted PLL (proposed in `layout/pll_pex_notes.md`: about 11 h at tt). The blocks are not floorplanned, so the
icp_ref / hv_ref wires from bias B to the charge pump are ideal.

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
- Real PFD drive: done (Result 6). Still open there: the −3.3 fC at Vctrl 0.84 V, the PFD's mismatch, and the
  supply spikes from the drivers' 3 mA edges (local decoupling).
- Monte Carlo: random mismatch between the replica and the main sources, and in the amplifiers (σ of the offset).
- The buffer's offset: −2 to −8 mV costs 1-1.5 fC, and the re-sized buffer made it slightly worse; a balanced first stage (the load mirror's V_DS mismatch causes
  it) would help.
- Power: scale the bias references; the replica amplifier's output stage.
- C_dum and C_pb as MOS capacitors; VAPWR ripple from the TX into the amplifiers (an RC on their supply).
- Temperature (20-40 °C). The bias currents now come from bias B (Result 8); the trim is decided (option B); the tail mirrors' +17-21 % is open.
