# Verification: every check and how to run it

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](../README.md#how-it-was-made)

All commands run from the repo root. `tools/osic-mac` starts the pinned `hpretl/iic-osic-tools:2026.05` image with
the IHP SG13G2 PDK. Judge a run by its output file and log tail, not the exit code: each script stops on "rror",
"singular", "Transient op started" or "too small" in its ngspice log (`build/<name>/*.log`).

At the time of writing every check is a schematic simulation at 27 °C; there is no layout, extraction, Monte Carlo
or temperature sweep yet.

**Table I.** Checks so far.

| Check | Command | Output | Last result (date) | Run time (Mac, Docker) |
|---|---|---|---|---|
| Plain ring, ss / tt / ff | `tools/osic-mac bash -c 'cd build && for c in tt ss ff; do ngspice -b ../sim/vco/ring_osc_$c.spice; done'` | console (freq, tpd, power) | 2.93 / 3.59 / 4.40 GHz (2026-12-08) | a few seconds |
| lv NMOS / PMOS characterisation | `tools/osic-mac python3 sim/devices/mos_char.py` | `docs/img/sg13_lv_*.png`, console table | Table II of `vco_results.md` (2026-12-08) | about 3 s |
| Ring tuned by a gate voltage | `tools/osic-mac python3 sim/vco/starved_ring.py > sim/vco/results/starved_ring.txt` | `docs/img/starved_ring_sweep.png` | 2.64 GHz at 0.325 V tt (2026-12-08) | about 2 min |
| Ring fed by an ideal 6-bit current DAC | `tools/osic-mac python3 sim/vco/dac_fed_ring.py > sim/vco/results/dac_fed_ring.txt` | `docs/img/dac_fed_ring.png` | 1.74 GHz at codes 23-28 (2026-12-08) | about 9 min (3 corners in parallel) |
| Ring NMOS width vs headroom, 1.2 V | `tools/osic-mac python3 sim/vco/nmos_width_sweep.py > sim/vco/results/nmos_width_sweep.txt` | `docs/img/nmos_width_sweep.png` | ss vg 0.108-0.124 V at 2.3 GHz (2026-12-08) | about 7 min |
| 1.74 GHz at ss, 1.14 V with 15 % on top (double counted, superseded by the next row) | `VDD=1.14 WN=2.5 TARGET=2.05e9 TAG=_1v14 tools/osic-mac python3 sim/vco/nmos_width_sweep.py > sim/vco/results/nmos_width_sweep_1v14.txt` | `docs/img/nmos_width_sweep_1v14.png` | **ss vg 0.096 V, below 0.14 V: open** (2026-12-08) | about 2 min |
| vg against extra slowdown, ss, 1.14 V | `REPLOT=1 VDD=1.14 WN=2.5 CORNERS=ss TARGET=<1.74e9, 1.83e9, 1.93e9, 2.05e9> TAG=_1v14 tools/osic-mac python3 sim/vco/nmos_width_sweep.py` (re-plots the figure: `git checkout` it after) | console | 0.149 / 0.134 / 0.117 / 0.096 V (2026-12-09) | a few seconds each |
| Ring supply and temperature sensitivity at 220 µA | `tools/osic-mac python3 sim/vco/ring_sensitivity.py > sim/vco/results/ring_sensitivity.txt` | the text file | −84 / −102 / −120 MHz/V, +0.25 / +0.45 / +0.61 MHz/°C (ss / tt / ff, 2026-12-09) | about 2 min |
| Ring layout DRC | `tools/osic-mac layout/drc.sh` | KLayout report | 0 violations (2026-12-09) | 14 s |
| Ring layout LVS (+ mutation: MP3 w=4.5u must fail) | `tools/osic-mac layout/lvs.sh` | PASS / FAIL line | PASS; mutant FAIL (2026-12-09) | 2 s |
| Ring extraction | `tools/osic-mac layout/pex.sh` | `layout/pex/ring5.spice` | magic 8.3.642, pre_layout=1 (2026-12-09) | 1 s |
| Ring extracted vs schematic | `tools/osic-mac python3 sim/vco/ring_pex.py` (`REPLOT=1` re-measures) | `sim/vco/results/ring_pex.txt` | v2 folded PMOS: 1 % faster than schematic; ss 1.14 V 1.74 GHz: 216 µA, vg 0.150 V (v1: 2.9 % slower, 0.136 V) (2026-12-09) | 13 min |
| Device tempcos (VGS, resistors) | `tools/osic-mac python3 sim/devices/tempco.py` | `sim/devices/results/tempco.txt` | VGS −0.56…−1.06 mV/°C; rsil +3100, rppd +140, rhigh −2300 ppm/°C (2026-12-09) | seconds |
| Bias reference Ap / B null and checks | `tools/osic-mac python3 sim/bias/{ring_map,cgm_rmix,ptat_ctat,plots}.py` | `sim/bias/results/*.txt`, `summary.md` | Ap null 75.5 % rsil, B 0.308 PTAT; ≤ 3 MHz over 20-40 °C at ss/tt/ff (2026-12-09) | under 1 min |
| Bias Ap / B over MOS × resistor corners | `tools/osic-mac python3 sim/bias/res_corners.py` | `sim/bias/results/res_corners.txt` | B 1569-2140 MHz (±15 %), Ap 1358-2494 MHz (±30 %) at 30 °C (2026-12-10) | 22 s |
| Fine leg, complete (M1 + R, PMOS 10:1, NMOS 1:1 into vg) | `tools/osic-mac python3 sim/fine/fine_leg_full.py` | `sim/fine/results/fine_leg_full.txt` | rppd 14 µm: Kvco 40-48 MHz/V mid, 15.6-18.6 MHz range at ss/tt/ff, vg 0.15/0.28 V (2026-12-12) | seconds |
| PLL phase-domain model (defaults) | `tools/osic-mac python3 model/pll_model.py > model/results/pll_model_default.txt` | `docs/img/model_phase_noise.png` | 4.25° rms 1 kHz-12.5 MHz; 0.16° over 1-50 kHz (2026-12-08) | a few seconds |
| Transmit spectrum + pad path | `tools/osic-mac python3 model/tx_spectrum.py > model/results/tx_spectrum_default.txt` | `docs/img/tx_spectrum.png` | out of band: QPSK −26.7 dBc, interpolator 8 steps −33.3, continuous −70.8; pad path −7.5 dB at the carrier (2026-12-08) | about 10 s |
| Interpolator variants with RC | `tools/osic-mac python3 model/tx_rc_variants.py > model/results/tx_rc_variants.txt` | the text file | offset QPSK, abrupt + RC τ 4 µs: −56.8 dBc out of band (2026-12-08) | about 1 min |
| Spectra against the EN 300 220-1 masks | `tools/osic-mac python3 model/etsi_mask.py > model/results/etsi_mask.txt` | `docs/img/etsi_mask.png` | offset QPSK abrupt + RC 4 µs: 26.6 dB margin at +10 dBm (2026-12-08) | about 30 s |
| IHP analog pad cell C | `tools/osic-mac bash -c 'cd build && ngspice -b ../sim/pad/pad_analog_ac.spice'` | `sim/pad/results/pad_analog_ac.txt` | 0.245 pF at 434 MHz (2026-12-08) | a few seconds |
| TT CMOS5L analog switch `tt_asw_3v3` | `tools/osic-mac bash -c 'cd build && ngspice -b ../sim/pad/tt_asw_3v3.spice'` | `sim/pad/results/tt_asw_3v3.txt` | 12.6 Ω at 0.6 V, 17.4 Ω max; 0.16 pF off; 0.60 pF on, `tt_asw_3v3_on_c.spice` (2026-12-08) | a few seconds |
| Charge-pump source sizing | `tools/osic-mac python3 sim/cp/cp_size.py > sim/cp/results/cp_size.txt` | the text file | PMOS 320/0.5, NMOS 160/1: V_DSsat 0.13 V at 178 µA (2026-12-20) | seconds |
| Charge pump DC match, plain mirrors | `tools/osic-mac python3 sim/cp/cp_dc.py > sim/cp/results/cp_dc.txt` | text + json | **24.6 % worst** (2026-12-20) | about 1 min |
| ... source length sweep | `tools/osic-mac python3 sim/cp/cp_lsweep.py > sim/cp/results/cp_lsweep.txt` | the text file | NMOS r_o 23 → 35 kΩ for 4× L (2026-12-20) | seconds |
| ... replica loop, ideal / real amplifiers | `tools/osic-mac python3 sim/cp/cp_dc.py --replica ideal > sim/cp/results/cp_dc_repideal.txt`; `... --replica real --buffer real > sim/cp/results/cp_dc_real.txt` | text + json | < 0.05 % / 0.1 % (2026-12-20; real rerun 2026-12-21 with the re-sized buffer) | about 1 min each |
| Charge per cycle and linearity | `tools/osic-mac python3 sim/cp/cp_tran.py --replica ideal > sim/cp/results/cp_tran_repideal.txt`; `... --replica real --buffer real > sim/cp/results/cp_tran_real.txt` | text + json | real: Q(0) −2.2 / −1.4 / −0.7 fC, gain mismatch ≤ 0.7 % (2026-12-21, re-sized buffer) | about 2 min each |
| ... over corners and supply | `tools/osic-mac python3 sim/cp/cp_tran.py --replica real --buffer real --corners > sim/cp/results/cp_tran_real_corners.txt` | the text file | Q(0) −2.6 to −0.1 fC, spur −72.7 dBc worst (2026-12-21, re-sized buffer) | about 3 min |
| ... with the phase error changing by ±1 ns from cycle to cycle, C_dum 2 and 7 pF | `tools/osic-mac python3 sim/cp/cp_cdum.py > sim/cp/results/cp_cdum.txt` | the text file | ss, 1.14 V, Vctrl 0.93 V: the dummy node rises 74 mV (2 pF) / 26 mV (7 pF) from its starting point; first-cut buffer: the first UP pulse after DN pulses delivers about 5 / 6 fC (2.5 / 3.3 %) less than the third, so the larger capacitor doesn't help (2026-12-21) | 34 s |
| Dummy buffer sizing sweep: input pair width, tail current, Cc | `tools/osic-mac python3 sim/cp/buf_sweep.py > sim/cp/results/buf_sweep.txt` | the text file | ss, 1.14 V: charge error after a change of pulse direction −2.5 % (first cut, 6.7 MHz) → about +0.2 % at 16.5 MHz (20/0.45 µm, 20 µA, 1 pF, phase margin 55°; or 40/0.45 µm, 40 µA, 2 pF, 58°). It changes sign near there, so it needs checking at other corners and pulse patterns (2026-12-21) | 19 s |
| Dummy buffer, Matt's choice (40/0.45 µm, 40 µA, 2 pF) over corners, mixed ±1 ns pulses | `tools/osic-mac python3 sim/cp/buf_verify.py > sim/cp/results/buf_verify.txt` | the text file | rms charge error 0.08-0.37 % of the 1 ns charge (first cut 0.37-0.77 %), phase margin ≥ 57.6°, 16.7-18.3 MHz; worst at ff, 1.26 V, Vctrl 0.93 V. 27 °C, no mismatch (2026-12-21) | 66 s |
| 3.3 V PMOS gm/I_D against width at 10 µA | `tools/osic-mac python3 sim/devices/hv_pmos_gmid.py > sim/devices/results/hv_pmos_gmid.txt` | text + `docs/img/hv_pmos_gmid.png` | tt: 20/1 µm 9.7 /V; 24 /V needs about 440 µm at L 0.45 µm (2026-12-21) | 2 s |
| Dummy buffer DC and loop gain | `tools/osic-mac python3 sim/cp/buf_check.py > sim/cp/results/buf_check.txt` | the text file | offset −1.9 to −7.9 mV; 17 MHz, PM 58° at C_dum 2 pF, 42° at 5 pF (2026-12-21, re-sized buffer) | about 1 min |
| Replica loop stability | `for c in tt ss ff sf fs; do for v in 1.14 1.26; do for vc in 0.34 0.93; do echo "$c $v $vc $(tools/osic-mac python3 sim/cp/osc_check.py --only-ac --corner $c --vdd $v --vctrl $vc \| tail -1)"; done; done; done > sim/cp/results/rep_stability.txt` | the text file | PM 53-81° (2026-12-20); `osc_check.py` without `--only-ac` also runs 20-cycle transients | about 3 min |
| Closed-loop lock (transistor charge pump, behavioural PFD / VCO / divider) | `tools/osic-mac python3 sim/cp/cp_lock.py > sim/cp/results/cp_lock_tt_1.2.txt`; `tools/osic-mac python3 sim/cp/cp_lock_plot.py` | text + json, `docs/img/cp_lock*.png` | VCO within 100 kHz in 1.7-1.9 µs after 10-20 MHz steps; start-up 2.9 µs (replica amplifier slews); static phase offset −0.5 to +7.4 ps (2026-12-21, re-sized buffer; `--first-cut` runs the old one) | about 3 min |
| Lock, frequency domain (model phase noise + loop response; Vctrl spectrum and spur bound from the lock run) | `tools/osic-mac python3 sim/cp/cp_lock_freq.py` | `docs/img/cp_lock_freq.png` | −3 dB 1.55 MHz, peaking 1.7 dB; spur unresolved by the run, bound < −100 dBc (2026-12-20) | seconds |
| Lock spur floor: is it the simulator? (started in lock, normal / tight steps / 10 µs) | `tools/osic-mac python3 sim/cp/cp_lock.py --locked --tstop 3e-6 --keep 2.2e-6 --tag _std`; `... --tmax 5e-12 --reltol 1e-5 --tag _tight`; `... --tstop 10e-6 --keep 4.2e-6 --tmax 5e-12 --reltol 1e-5 --tag _tight10`; then `sim/cp/cp_lock_spur.py --runs std,tight,tight10` (table: `--cycles 100 --runs tight10` for the last row) | `docs/img/cp_lock_spur.png` | spur bounded below about −105 dBc; floor from the behavioural PFD edge timing (2026-12-21, re-sized buffer) | 14 s / 2.5 min / 8.3 min |
| Charge-pump power | `tools/osic-mac python3 sim/cp/cp_power.py > sim/cp/results/cp_power.txt` | the text file | 0.82 mW VDD + 1.10 mW VAPWR incl. ideal references (2026-12-21, re-sized buffer) | seconds |
| Charge-pump figures | `tools/osic-mac python3 sim/cp/cp_plots.py` | `docs/img/cp_{dc_match,linearity,buffer_loop}.png` | | seconds |

`REPLOT=1` in front of the `dac_fed_ring.py` and `nmos_width_sweep.py` commands re-measures and re-plots the data
already in `build/` without running ngspice.
