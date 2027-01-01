# pll_digital hardened as a macro: reports and power

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](../../README.md#how-it-was-made)

Hardening, analysis and write-up by Claude (AI), 2026-12-30, at Matt's request. The question: does a hardened macro
(placed, clock tree built, routed, parasitics extracted) give a different supply current from the synthesis-level
estimate in `sim/supply/` (the supply-estimate agent's work), and what else do the reports show?

**Short answer:** yes. In the locked state the hardened macro draws **469 µA (18.8 pC per 40 ns cycle)** against
**205 µA (8.2 pC)** for the same netlist before place and route with the same stimulus, and against **264 µA
(10.6 pC)** in `sim/supply/results/dig_charge.txt` (which adds a hand estimate of the clock trees). Almost all of the
difference is the clock tree that clock tree synthesis (CTS) builds: 300 µW of the 563 µW. Smaller clock-tree buffers
bring it to 366 µA (440 µW) with timing still met.

## How it was made

| Step | Command | Wall time (Mac, Docker) |
|---|---|---|
| Hardening (LibreLane 3.0.3 classic flow, OpenROAD 26Q2) | `tools/osic-mac bash verilog/harden/run.sh` | about 2 min 45 s |
| Variant with smaller clock-tree buffers | `TAG=leancts tools/osic-mac bash verilog/harden/run.sh -c CTS_ROOT_BUFFER=sg13g2_buf_4 -c 'CTS_CLK_BUFFERS=["sg13g2_buf_2","sg13g2_buf_4"]'` | 2 min 46 s |
| Gate-level simulations and power (both runs: `TAG=leancts` for the variant) | `tools/osic-mac bash verilog/harden/power.sh` | about 3 min each |
| Timing per clock domain at three corners | `tools/osic-mac bash -c 'for c in slow typ fast; do CORNER=$c sta -no_init -exit verilog/harden/timing.tcl; done' \| grep ^SLACK > verilog/harden/timing.txt` | seconds |
| Figure 1 | `tools/osic-mac python3 verilog/harden/plot_power.py` | seconds |

- Config: `verilog/harden/config.json`. Constraints: `verilog/harden/pll_digital.sdc`. The run is in
  `build/harden/runs/main/`, the power results in `build/harden/power/<run>/{nodef,pdk}/summary.txt`.
- **PDK:** the flow ran with `ihp-sg13g2`. The image's `sg13cmos5l_stdcell` liberty and LEF files are identical to
  `sg13g2_stdcell` apart from the cell names, so the cells, timing and power are the same. Routing stops at Metal4
  (`RT_MAX_LAYER`), because TopMetal1 carries Tiny Tapeout's grid on CMOS5L. The DRC and LVS decks were the SG13G2 ones.
- **Die:** 250 × 250 µm, sized from the synthesis area (24 505 µm² in LibreLane's own synthesis) for about 47 %
  starting utilisation.
- **Power grid:** LibreLane's default for a macro (`PDN_MULTILAYER: false`): Metal1 rails and vertical Metal4 straps,
  2.2 µm wide at a 75.6 µm pitch, 3 VPWR and 3 VGND; no core ring.
- **Clocks:** clk 40 ns (the 25 MHz project clock); mod6 36.8 ns (the shortest division, N = 64) through the kept
  `sg13g2_buf_8`; the counter's two sources mod1 and cnt_in_b at 37 ns through the kept `sg13g2_mux2_1`, physically
  exclusive. All asynchronous to each other. Clock uncertainty is 0.25 ns, the PDK default. p[5:0] must settle within
  7.0 ns of mod6 (as `verilog/sta/sd_clk.sta.tcl`), rst_n and the SPI inputs are false paths, and the slow register
  outputs get one project-clock period.

## Result 1: the flow is clean

| Check | Result |
|---|---|
| Lint | 0 errors, 3 warnings (unused bits of `p_next` and of a function variable; `u_cnt.sdr` used as both a synchronous and an asynchronous signal, which is intended) |
| Setup / hold, max slew, max capacitance | no violations at any corner |
| Max fanout | 2 violations: the root clock buffers of clk and sd_clk drive 16 buffers against a limit of 8 (not a timing problem) |
| Detailed routing | 0 DRC errors after 4 iterations (492 at the first) |
| DRC (magic and KLayout, SG13G2 decks) | 0 |
| LVS (netgen) | clean: no device, net or pin differences |
| Antenna | 0 violating nets, 0 diodes inserted |
| IR drop (LibreLane, default activity, no supply locations given) | 3.2 mV worst on VPWR, 0.8 mV on VGND |

## Result 2: area and cells

**Table I.** Cells in the hardened macro (default run).

| Kind | Count | Notes |
|---|---|---|
| Flip-flops (`dfrbpq_1`) | 295 | clk 188, sd_clk 86, cnt_clk 21 |
| Logic and tie cells | 969 | 62 of them tie cells |
| Hold buffers (`dlygate4sd3_1`) | 416 | 288 in the project-clock domain, 96 in the sigma-delta's, 32 in the counter's |
| Resizer buffers (`buf_1`) | 136 | 94 fanout, 38 on outputs, 4 on inputs |
| Clock-tree buffers | 71 | 39 `buf_16` and 32 `buf_8`: 49 for clk, 17 for sd_clk, 5 for cnt_clk |
| Clock-tree dummy loads (`inv_1`) | 17 | for balancing |
| The two kept cells | 2 | `sg13g2_buf_8` (sd_clk) and `sg13g2_mux2_1` (counter clock) |
| **Total, without fill and decap** | **1 906** | 1 266 after synthesis |
| Decap / fill | 1 283 / 953 | |

- The standard-cell area grows from 24 505 µm² after synthesis to 34 904 µm², so utilisation grows from about 47 %
  to 67 % of the 52 197 µm² core. The added area is about 7 800 µm² of repair buffers (mostly the hold buffers) and
  2 524 µm² of clock-tree buffers.
- The 250 × 250 µm die is 47 % of a 2×2 analog template (131 600 µm²). This is information only: it is too early to
  optimise.
- **Why so many hold buffers:** before repair the worst hold slack was −0.063 ns at typ (280 endpoints). It comes
  from flop-to-flop paths (synchronisers, shift registers, the counter's chain) that have almost no logic, measured
  against the 0.25 ns clock uncertainty plus LibreLane's 0.1 ns hold margin. The real clock skew among the flops is
  10-40 ps.

## Result 3: timing

**Table II.** Worst slack in ns, hardened netlist with extracted wires (`verilog/harden/timing.txt`), against the
synthesis-level STA (`verilog/sta/results.txt`, sigma-delta only).

| Check | slow | typ | fast | STA before hardening: slow / typ / fast |
|---|---|---|---|---|
| sigma-delta flop to flop, setup (36.8 ns) | 27.616 | 30.873 | 32.804 | 29.903 / 32.343 / 33.838 |
| sigma-delta flop to flop, hold | 0.586 | 0.269 | 0.091 | 0.463 / 0.299 / 0.200 |
| p[5:0] settled within 7.0 ns of mod6 | 6.115 | 6.412 | 6.588 | 5.841 / 6.244 / 6.497 (p[4:0]) |
| p[5:0] min delay > 0 | 0.850 | 0.561 | 0.394 | 1.127 / 0.730 / 0.486 |
| project clock flop to flop, setup / hold | 32.619 / 0.636 | 35.238 / 0.305 | 36.758 / 0.122 | not timed before |
| counter flop to flop, setup / hold | 32.252 / 0.636 | 33.922 / 0.305 | 34.869 / 0.121 | not timed before |
| sd_clk slew at a flop (ns, not a slack) | 0.045 | 0.030 | 0.021 | 0.225 / 0.152 / 0.103 |

- Every check still passes with several ns to spare. The hardened slacks include the 0.25 ns uncertainty, which the
  earlier STA did not have.
- The sigma-delta's setup slack falls by about 2 ns: the hold buffers sit on its paths.
- The p[5:0] slack is about 0.2-0.3 ns larger here because the macro's mod6 is a port with no latency. The earlier
  STA traced mod6 from q5 through divider cell 6's latch.
- The CTS tree makes sd_clk's edge 5 times sharper than the lone `buf_8` gave (0.045 against 0.225 ns at slow).

## Result 4: power, synthesis against hardened, with the same activity

**The library problem.** The supply-estimate agent found that OpenSTA 3.1.0 adds each pin's unconditional
`internal_power` group on top of the matching state's group in the IHP liberty as shipped. For an idle flip-flop that
gives 53.6 fJ per cycle instead of 20.9 fJ. **OpenROAD's report_power does the same:** on the hardened netlist with
the same VCD it gives 801 µW with the library as shipped and 563 µW with the corrected copy, identical to OpenSTA.
LibreLane's own power report therefore counts the flip-flops' internal power about twice too. Corrected numbers come
first below. The copy is made by `verilog/harden/lib_nodefault.py`, the supply agent's script with its own output file.

**Activity.** I used the supply agent's own stimulus, the "locked" test of `sim/supply/tb/test_power.py` imported
unchanged: frac 27997, nint 69, third order, SPI idle, counter idle (mod1 still clocks the counter side), all clocks at
25 MHz. Each netlist was simulated at gate level in Icarus, giving one VCD per netlist (2-42 µs, 100 % of pins
annotated). The supply agent's RTL VCD (`sim/supply/locked_rtl.vcd`, Verilator) annotated only 53 pins here:
LibreLane's flattened netlist names its flip-flop outputs `u_sd.acc[3]` as one escaped name, which does not match the
VCD's hierarchy. OpenSTA then has to guess the logic's activity by propagation, which gave 160 µW for the sigma-delta
logic against 39 µW from the gate-level VCD, so it is not used.

**Table III.** Average power in µW at the typical corner (1.20 V, 25 °C), locked state (`build/harden/power/*/summary.txt`).

| Netlist and activity | corrected liberty | liberty as shipped | I_avg (corrected) | Q per 40 ns cycle |
|---|---|---|---|---|
| Supply agent's netlist and gate-level VCD, no wires, run through my script (bridge) | 243 | 479 | 203 µA | 8.1 pC |
| LibreLane synthesis netlist, gate-level VCD, no wires | 246 | 479 | 205 µA | 8.2 pC |
| Supply agent's result: its cells with 5 fF of wire per net + hand-estimated clock trees (1.3 pF on clk) | 317 | | 264 µA | 10.6 pC |
| Hardened, gate-level VCD, pin capacitance only | 531 | 769 | 443 µA | 17.7 pC |
| **Hardened, gate-level VCD, extracted wires (SPEF)** | **563** | 801 | **469 µA** | **18.8 pC** |
| Hardened with buf_2 / buf_4 clock-tree buffers, SPEF | 440 | 676 | 366 µA | 14.7 pC |
| Flow default activity (LibreLane's report, its own SDC periods) | | 787 | | |
| Default activity (OpenSTA's 0.1 propagation), hardened, SPEF | 808 | 1 060 | | |

- The bridge row agrees with LibreLane's synthesis netlist to 1 %: the two syntheses are equivalent for power.
- The default-activity rows are guesses at activity, not a measurement. LibreLane's flow report (787 µW) and the same
  default recomputed from the final views (1 060 µW in both OpenSTA and OpenROAD) disagree on the logic (52 against
  332 µW). I did not trace why.

**Table IV.** Split of the hardened macro's power by clock domain and kind of cell, corrected liberty, SPEF, locked (µW).

| Domain | Clock network | Flip-flops | Hold buffers | Other logic | Total | Q per cycle | I_avg |
|---|---|---|---|---|---|---|---|
| project clock clk (188 flops) | 214.6 (66 cells) | 101.9 | 0.1 | 0.1 | 316.6 | 10.6 pC | 264 µA |
| sigma-delta sd_clk (86 flops) | 58.9 (18) | 81.5 | 22.6 | 45.6 | 208.7 | 7.0 pC | 174 µA |
| counter cnt_clk (21 flops) | 25.5 (6) | 11.7 | 0.0 | 0.0 | 37.2 | 1.2 pC | 31 µA |
| same, synthesis netlist (clk / sd / cnt totals) | 0 / 11.7 / 2.4 | 98.9 / 81.7 / 11.5 | none | 0.1 / 39.2 / 0.0 | 99.0 / 132.6 / 13.9 | 3.3 / 4.4 / 0.5 pC | |

By OpenSTA's groups, the hardened macro is 430 µW internal, 132 µW switching and 1.4 µW leakage. Its clock group
(300 µW) is 203 µW internal and 96 µW switching.

![Figure 1](../../docs/img/harden_power.png)

**Fig. 1.** (a) Average power by clock domain and kind of cell, locked state, corrected liberty: synthesis 246 µW,
hardened 563 µW, hardened with smaller clock-tree buffers 439 µW. (b) Estimated supply current after a rising clock
edge of the hardened macro, all three domains' edges aligned: 47 mA in the worst 50 ps bin, 35 mA averaged over
200 ps.

**Why the hardened macro draws more (563 against 246 µW, +317 µW):**
1. **The clock trees: +286 µW.** At synthesis the project clock is an ideal port: the 188 clock pins' charge is drawn
   through the input port and is not counted in the macro, and sd_clk is one `buf_8`. CTS adds 71 buffers (39 of them
   `buf_16`) and 17 dummy loads as H-trees of about 6 flops per leaf buffer. Most of their power is the large buffers'
   internal power (203 µW). The supply agent's hand estimate charged 1.3 pF on clk as C × V², 47 µW. The tree that was
   actually built costs 215 µW, 4.6 times more. With buf_2 / buf_4 the clk tree halves to 110 µW.
2. **Hold buffers: +22.6 µW**, all from the 96 in the sigma-delta domain, whose data toggles every division. The 288
   in the project-clock domain cost 0.1 µW, because SPI and the register bank are idle in lock.
3. **Wires: +32 µW** (531 to 563 µW), against the supply agent's flat 5 fF per net (+19 µW over pins only).
4. **Placer resizing and buffering:** small. The flip-flops are unchanged (194 against 192 µW), and the sigma-delta
   logic rises from 39 to 46 µW, wires included.
5. **Activity source:** the same stimulus, simulated per netlist. Zero-delay simulation, so there is no glitch power
   in either.

## Result 5: charge per clock edge and peak current

Charge per 40 ns cycle (I_avg / f, corrected, hardened, SPEF; Table IV): **clk 10.6 pC, sd_clk 7.0 pC, cnt_clk 1.2 pC,
18.8 pC in total.** The supply agent has 5.0 / 5.0 / 0.5 pC (10.6 pC). The clock network's share falls about half on
each clock edge. The flip-flops' and the logic's share falls on the rising edge.

Peak current per edge (quick estimate, `verilog/harden/power_summary.py`). Each cell's average charge per cycle is
spread over its window after the edge: from its earliest input arrival (a flop's CLK pin) to its latest output arrival
plus its output slew, using OpenSTA arrival times at typ with SPEF. The windows are then summed in 50 ps bins.

| Domain | Worst 50 ps bin | Averaged over 200 ps | When |
|---|---|---|---|
| clk | 31 mA | 23 mA | 0.30 ns after the edge at the pin (the tree's insertion delay) |
| sd_clk | 14 mA | 12 mA | 0.30 ns |
| cnt_clk | 1.7 mA | 1.7 mA | 0.30 ns |
| all three aligned (worst phase) | 47 mA | 35 mA | 0.30 ns |
| same, smaller clock-tree buffers | 31 mA | 26 mA | |

The supply agent's estimate for the clk rising edge was 22 mA over 0.3 ns. This one is close to that, because a
balanced H-tree with 10-40 ps of skew fires all 188 flops together. Most of the current flows within about 0.2-0.7 ns
of the edge.

## Limits (at the time of writing)

- One corner for power (typical, 25 °C). The timing used the slow / typ / fast libraries with the nominal SPEF only.
- Zero-delay gate-level activity, so no glitch power. The SDF from the flow was not used.
- The peak-current estimate lumps each cell's charge evenly into a window built from arrival times. It is not a
  transistor-level or SPICE simulation of the macro, and it ignores the macro's own decap (1 283 decap cells; about
  37 pF from their gate area and the MOS capacitance density in the skill notes, a rough figure) and the grid's
  impedance.
- Pin placement is LibreLane's default, not the final floorplan. Clock-tree length and the macro's position will move
  with the floorplan.
- The DRC and LVS decks were SG13G2's. The macro needs CMOS5L sign-off before tape-out (LibreLane's CMOS5L config in
  the image marks LVS as not yet available).

## For Matt to decide

1. **Clock-tree buffer size:** the default `buf_16` / `buf_8` tree costs 300 µW. buf_2 / buf_4 costs 176 µW (440 µW
   in total, 366 µA) with setup at 5.87 ns and hold at 0.110 ns worst. Larger sink clusters or lower-drive leaf
   buffers may save more (not tried).
2. **Hold margin:** the PDK's 0.25 ns clock uncertainty plus LibreLane's 0.1 ns margin produced 416 hold buffers
   (about 6 000 µm²). Only the sigma-delta's 96 cost power (22.6 µW). A smaller hold uncertainty is a choice of
   margin.
3. **Clock gating of the idle project-clock registers** (the supply agent's what-if). Done (2026-12-30): see "Clock gating" below. The case for it is stronger
   now: in lock the clk domain is 317 of 563 µW, and only 0.2 µW of that is data.
4. Feed the hardened charge per cycle (18.8 pC, or 14.7 pC with smaller clock-tree buffers) and the 0.3 ns, roughly
   35-47 mA edge into the supply agent's ripple model in place of its 10.6 pC.

## Clock gating (2026-12-30)

Design, tests, hardening and analysis by Claude (AI), at Matt's request: "clock-gate the idle registers, as on the FSK
radio" (`tx_cg` in `gf-433-oscillator/src/tx_fine.v`). The problem: in lock the project-clock domain drew 317 of
563 µW, almost all of it clocking registers that do not change, and each clock edge's supply current becomes an FM
spur on the ring (shared 1.2 V rail). The +50 MHz spur failed ETSI's −54 dBm broadcast-band limit.

**Short answer:** in lock the hardened macro now draws **275 µW, 229 µA, 9.2 pC per 40 ns cycle** (was 563 µW,
469 µA, 18.8 pC); with buf_2 / buf_4 clock-tree buffers **239 µW, 8.0 pC**. The project clock falls from 316.6 to
61.6 µW and the counter's clock from 37.2 µW to 0. The outputs are cycle-for-cycle those of the ungated design. What
is left is the sigma-delta (209 µW), so the +50 MHz spur in case b still misses by 2.0 dB (0.9 dB with the smaller
buffers); the digital RC feed (case d) keeps 11.7 dB.

### The gating plan

An integrated clock gate (ICG), `verilog/rtl/pll_cg.v`: the library's `sg13g2_lgcp_1` (CLK, GATE → GCLK; latch
transparent while CLK is low) under `SYNTHESIS`, a behavioural model of it otherwise. Parameter `ON` (passed down as
`CG` from `pll_digital`): `CG = 0` builds the ungated reference, used only by the equivalence checks. Each enable is
"some register behind this gate could change at this edge", so a gated register's next value always equals its
present one when its clock is stopped, and the design is equivalent for any input sequence, not only legal ones.

**Table V.** The four gates and the counter's clock, project-clock domain (188 → 207 flip-flops: 18 added, below).

| Gate | Registers | Enable (from flip-flops on clk) | Why this enable |
|---|---|---|---|
| `g_spi` (`pll_digital.v`) | Caio's `spi_reg`, all 45 flops, and the 16-flop shadow below | `~cs_s \| ~cs_q \| (sck_s ^ sck_q) \| (sh_st != IDLE) \| wr` | spi_reg changes while CS_n is low (sampling, shifting), in the cycle after CS_n rises (its edge detectors and eof), when SCK changes even with CS_n high (its SCK edge detectors), while its state machine is not idle, and to clear its write strobe |
| `g_reg` (`pll_regs.v`) | the register bank, 60 flops | `wr \| go \| cnt_start \| lock_lost_evt \| n_range_evt` | it changes only on a write and the cycle after a strobe (go and cnt_start fall back to 0); the status events are tied off until the lock detector exists. Two cycles per write frame |
| `g_xfer` (`sd_xfer.v`) | the crossing's project side: x, req, deferred (25 flops) | `go \| deferred` | they change only then |
| `g_cnt` (`freq_cnt.v`) | the counter's project side, 44 flops with the new `off_q` | `start \| busy \| ~off_q` | IDLE with no start and no pending restart changes nothing; `~off_q` keeps it open for the one cycle after a measurement that switches the counted clock off |
| `cnt_off` (`freq_cnt.v`, `cnt_clkmux.v`) | the counter side, 21 flops on cnt_clk | the mux selects a tied-off input (now an `sg13g2_mux4_1`, A2 = A3 = 0) | idle, these flops are held in reset but mod1 still clocked them and their tree (37 µW) |
| on clk, not gated | the 3 input synchronisers (6 flops), `cs_q` and `sck_q` (copies of spi_reg's edge-detector flops, for the enable), the 2 ack synchronisers (4 flops) | | synchronisers stay on clk, as on the FSK radio |

- **Why the shadow (16 flops on `g_spi`, plus `cs_q`, `sck_q` on clk).** "CS_n low plus a few cycles" (the FSK
  radio's rule) is not equivalent here. Caio's state machine can stay out of idle with CS_n high: a read frame cut
  after its address byte leaves it in its transmit state with a zero bit count, reloading the transmit buffer, so
  MISO, from the register mux every cycle (status and count bits can change meanwhile) until a later frame; a frame
  cut right at the eighth bit moves from the command state a cycle after eof. Its state is internal and the copied
  file stays unchanged, so `pll_digital.v` keeps an exact shadow of its state, bit counter, receive shift register
  and read / write bit (the same logic on the same gated clock; the cocotb test checks the shadow against spi_reg's
  state every cycle). A version that merged the two data states diverged after a cut write frame; found while
  writing it, not in silicon.
- **Counter clock: tied-off mux input, not an ICG.** An ICG on cnt_clk would have an enable from the project-clock
  domain, asynchronous to the counted clock. The mux select already has a proven rule: it changes only while the
  counter side is held in reset. `cnt_off` follows it: it falls together with `src_q` (IDLE → ARM, one cycle before
  run releases the reset) and rises one cycle after run has fallen. New formal property `a_on` (the counted clock is
  on whenever the counter side is out of reset) and `a_src` extended to `cnt_off`.
- **The sigma-delta domain (mod6) is not gated**, as asked (changed later the same day: `nint_m` / `frac_m` gated, Result 9). Idle in lock in it: 30 of its 86 flops (the
  crossing's `nint_m` / `frac_m`, 23, which load only on a copy; the req / ack synchroniser, 3; the reset
  synchroniser, 2; `o2_s`, 2), 16.2 µW of flop power plus roughly 20 µW of their share of its 59 µW tree. `nint_m` /
  `frac_m` could take an ICG on sd_clk with the enable `req_s2 ^ ack_s3` (both on sd_clk, so synchronous): about
  28 µW, 0.9 pC a cycle, an estimate from the per-cell power, not built.
- Cost: synthesis area 24 505 → 25 318 µm² (+3 %); hardened standard-cell area 34 904 → 37 496 µm², utilisation
  67 → 72 % of the 250 × 250 µm die; 4 `sg13g2_lgcp_1`.

### Result 6: tests and formal

Every earlier check passes unchanged on the gated design, and every earlier mutant still fails (`docs/verification.md`,
"Regression after the clock gating"): `verilog/test_spi` 14 / 14 (Verilator), `verilog/test` 5 / 5 (Icarus and
Verilator), `sd_xfer.sby` / `freq_cnt.sby` (gates now inside, so the proofs cover them) / `sd_mash111.sby` PASS,
`verilog/sta/run_sta.sh` results unchanged.

New checks:
- **`verilog/test_cg/`** (cocotb, Verilator): both designs side by side on the same inputs; every output and every
  register of both compared at each project-clock falling edge, p at each mod6 falling edge. Seed 1 compares
  132 647 cycles and 117 554 mod6 edges over 140 writes, 101 reads, 86 cut frames (20 reads cut after the address
  byte), 37 SCK bursts with CS_n high, 35 random wiggles of the three pins at up to the clock rate, 11 asynchronous
  resets, 19 mod6 stops and 21 counter runs on a stopped clock: no difference (seeds 2 and 3 too). A second test
  checks the locked state: no edge on any gated clock or on cnt_clk over 400 cycles.
- **Mutants** that `test_cg` must catch: `CG_GO` (the register bank's gate shuts a cycle early, before go clears:
  fails, `u_regs.go` stays 1), `CG_EOF` (the SPI gate shuts as CS_n rises, a cycle early: fails, spi_reg's CS_n edge
  detector misses eof), `CG_SHADOW` (the SPI gate ignores spi_reg's state: fails after a cut read frame). `CG_GO` and
  `CG_EOF` also fail 3 and 13 of the 14 test_spi tests.
- **`verilog/formal/cg_equiv.sby`**: the same two copies in a formal miter, every input and four clocks free,
  asynchronous resets; outputs and the internal buses asserted equal. bmc PASS to 40 steps (20 project-clock cycles);
  `cg_eof` FAILs at step 38. Limit: a whole 16-bit frame takes about 35 cycles and the solver passes a minute a step
  beyond 50, so writes and counter runs are covered by `test_cg` only.
- `freq_cnt.sby`: new mutant `offlate` (counted clock switched on as the counter side leaves reset) FAILs on a_src.

### Result 7: hardened again, timing and power

Same flow and stimulus as Results 1-5 (`TAG=cg`, `TAG=cg_leancts`). DRC (magic, KLayout) 0, LVS clean, antenna 0, no
slew or capacitance violations. CTS put 4 `buf_16` delay buffers on the clk root to balance the 12 ungated flops
against the gated branches (17.5 µW, a third of the remaining clk domain; `power.tcl` now counts `delaybuf*` and the
ICGs as clock network).

**Table VI.** Worst slack in ns, hardened with gating, extracted wires (`verilog/harden/timing_cg.txt`,
`timing_cg_leancts.txt`).

| Check | slow | typ | fast | buf_2 / buf_4: slow / typ / fast |
|---|---|---|---|---|
| sigma-delta setup / hold | 27.499 / 0.596 | 30.808 / 0.279 | 32.733 / 0.107 | 27.467 / 0.602, 30.789 / 0.282, 32.719 / 0.110 |
| p[5:0] within 7.0 ns / min delay | 6.129 / 0.842 | 6.427 / 0.549 | 6.604 / 0.380 | 5.886 / 1.066, 6.270 / 0.693, 6.502 / 0.472 |
| project clock setup / hold | 32.695 / 0.638 | 35.294 / 0.306 | 36.800 / 0.123 | 32.635 / 0.647, 35.258 / 0.312, 36.779 / 0.125 |
| counter setup / hold | 32.200 / 0.640 | 33.896 / 0.308 | 34.858 / 0.123 | 32.224 / 0.650, 33.910 / 0.314, 34.866 / 0.126 |
| clock-gate enable setup / hold (new) | 37.488 / 0.638 | 38.320 / 0.306 | 38.790 / 0.131 | 37.328 / 0.843, 38.228 / 0.426, 38.739 / 0.203 |

**Table VII.** Locked-state power by clock domain (µW) and charge per 40 ns cycle (pC), corrected liberty, SPEF
(`build/harden/power/<run>/nodef/summary.txt`).

| Run | project clock | sigma-delta | counter | Total | I_avg | Q per cycle | Peak, all edges aligned (50 ps / 200 ps) |
|---|---|---|---|---|---|---|---|
| before, default tree (`main`) | 316.6 (10.55 pC) | 208.7 (6.96) | 37.2 (1.24) | 563 | 469 µA | 18.8 | 46.7 / 34.8 mA |
| **gated, default tree (`cg`)** | **61.6 (2.05)** | 212.9 (7.10) | **0** | **275** | **229 µA** | **9.2** | **16.6 / 13.6 mA** |
| before, buf_2 / buf_4 (`leancts`) | 211.1 (7.04) | 206.4 (6.88) | 21.2 (0.71) | 440 | 367 µA | 14.7 | 31.2 / 26.4 mA |
| **gated, buf_2 / buf_4 (`cg_leancts`)** | **29.1 (0.97)** | 209.1 (6.97) | **0** | **239** | **199 µA** | **8.0** | **13.4 / 12.0 mA** |

Peak per edge (`power_summary.py`, worst 50 ps bin): project clock 31.0 → 2.6 mA (16.7 → 1.2 mA with buf_2 / buf_4),
sigma-delta 14-15 mA unchanged, counter 1.7 → 0 mA. Of the gated project clock's 61.6 µW, 54.1 µW is its clock
network (the root, the 4 delay buffers, the 4 ICGs at 0.4 µW each, the gated trees' static stubs) and 7.3 µW the 12
ungated flops.

![Figure 2](../../docs/img/harden_cg.png)

**Fig. 2.** (a) Locked-state power of the hardened macro by clock domain: 562 µW before gating, 274 µW gated, 439 /
238 µW with buf_2 / buf_4 clock-tree buffers, 206 µW with the sigma-delta word registers gated too (Result 9, now
the default) (OpenSTA's rounded totals). (b) Supply current after the rising edges, all three domains aligned:
46.7 mA peak before, 11.6 mA in the current default, now set by the sigma-delta.

### Result 8: spurs at the carrier

`sim/supply/pdn_ripple.py` (the supply agent's model, unchanged apart from taking its input file as an argument) fed
with the hardened macro's own per-domain current after each edge (`sim/supply/dig_charge_hardened.py`, from the
`pnr_vcd.edge.csv` of each run), placed as `dig_charge.py` does: all three rising edges together (worst) or the
median over random phases. The transistor blocks (divider, PFD, reference buffer) are the supply agent's. Note the
"before" rows here use the hardened 18.8 pC, not the 10.6 pC of `sim/supply/results/summary.txt`, so they are worse
than its table.

Digital current harmonics, aligned (µA, 25 / 50 / 75 / 100 MHz): before 460 / 903 / 442 / 876, gated 268 / 444 /
252 / 418, gated with buf_2 / buf_4 267 / 384 / 252 / 358.

**Table VIII.** Margin to the ETSI limit at +5 dBm (dB, worst-case sum; ±25 MHz: −36 dBm; +50 MHz: −54 dBm,
broadcast band) (`sim/supply/results/pdn_ripple_hard_{main,cg,leancts,cg_leancts}.txt`).

| Case | ±25 MHz before / gated | +50 MHz before / gated | +50 MHz, buf_2 / buf_4: before / gated |
|---|---|---|---|
| a shared strap pair | +7.6 / +11.5 | −11.0 / **−5.6** | −9.1 / −4.5 |
| b separate straps / ring trunk | +12.1 / +15.9 | −7.4 / **−2.0** | −5.5 / −0.9 |
| c b + 1 nF at the ring | +12.5 / +16.3 | −6.0 / **−0.5** | −4.1 / +0.5 |
| d b + digital RC feed 200 Ω, 300 pF | +24.9 / +26.5 | +10.0 / **+11.7** | +10.7 / +12.0 |
| b with Tiny Tapeout's 5 Ω figure | +2.8 / +6.7 | −12.1 / −6.7 | −10.2 / −5.6 |

- ±25 MHz passes in every case, now with 4 dB more.
- +50 MHz improves by 5.4 dB in case b and still fails by 2.0 dB (+75 MHz: +1.8 dB, +100 MHz: −2.6 dB, both
  broadcast band). Gating has done what it can for the project clock: the digital's 50 MHz line is now 7.1 of
  9.2 pC sigma-delta.
- Only the digital RC feed (case d) gives margin at every harmonic, as before.

### Limits (at the time of writing)

- The equivalence is shown by simulation over three random sequences and a 20-cycle bounded formal check, not proved
  for all time (an inductive proof would need spi_reg's internal state, which the unchanged copy does not expose).
- Power and spur numbers: as Results 4-5 (one corner, zero-delay activity, lumped windows, 25 MHz periodic mod6).
- Behavioural ICG model in RTL simulation; the gate-level power simulation used the PDK's `sg13g2_lgcp_1` model.

### For Matt to decide (items 1-5 decided 2026-12-30, Result 9; item 6 open)

1. **The SPI gate's enable.** The exact rule needs a 16-flop shadow of Caio's state machine (clocked only in frames)
   and 2 flops on clk. The FSK radio's simpler "CS_n low + 2 cycles" would differ only after a frame cut short or
   with SCK toggling while CS_n is high (MISO while CS_n is high, and which frame spi_reg treats as the next): legal
   firmware never does that. Exactness was kept here so the equivalence holds for any input.
2. **How many cycles after CS_n:** none fixed; the enable follows the events (one cycle after CS_n rises, plus
   anything still pending: the write strobe, the state machine). The register bank gets exactly its two cycles.
3. **The counter's clock:** tied-off mux input (chosen, reasons above) or an ICG.
4. **Smaller clock-tree buffers** with the gating: 275 → 239 µW, +50 MHz case b −2.0 → −0.9 dB, timing still met.
5. **Gate `nint_m` / `frac_m` in the sigma-delta domain** (about 28 µW, 0.9 pC, an estimate), which is otherwise
   left ungated as asked.
6. **The +50 MHz spur still needs more** in cases a-c: the digital RC feed (case d), a quieter sigma-delta (its
   data and its 102 hold buffers, 25 µW), or the ETSI limit's applicability confirmed.

### Result 9: buf_2 / buf_4 by default, and the sigma-delta's word registers gated (2026-12-30)

Matt's decisions on the list above: keep the exact SPI rule (1) and the tied-off counter clock (3) as built, make
the buf_2 / buf_4 clock tree the default (4: `CTS_ROOT_BUFFER` and `CTS_CLK_BUFFERS` in
`verilog/harden/config.json`, so `run.sh` builds it without options), and gate the sigma-delta domain's idle
registers (5). Work by Claude (AI).

- **What is gated:** `nint_m` / `frac_m` in `sd_xfer.v`, 23 flops, through a fifth `pll_cg` on sd_clk with the
  enable `req_s2 ^ ack_s3`: exactly the condition under which they load, and both flops are on sd_clk, so the
  enable is synchronous. In lock no copy is in flight and their clock stops.
- **What stays on sd_clk** (the other 7 idle-in-lock flops): the req synchroniser and ack (`req_s1`, `req_s2`,
  `ack_s3`), the accumulators' reset synchroniser (`sdr`) and `o2_s`. Each is a synchroniser whose enable would be
  "the asynchronous input differs from the first stage", asynchronous to sd_clk, so it can't drive a clock gate
  safely; together they cost about 4 µW. The rest of the sigma-delta (accumulators, carries, p) changes every
  division.
- **Tests:** `test_cg` 2 / 2 at seeds 1, 2, 3 (with `nint_m` / `frac_m` compared every cycle as before; the
  locked-state test now also counts edges on the new gate: 0 in 400 cycles); new mutant `CG_SD` (the gate opens one
  sd_clk edge early and is shut at the load) fails 2 / 2 there (`u_xfer.nint_m` gated 69, ungated 0 after the first
  copy) and 3 / 14 in `test_spi`. `test_spi` 14 / 14 and its mutants as in Result 6; `verilog/test` 5 / 5 on both
  simulators, NTF fails 3.
- **Formal:** `sd_xfer.sby` prove PASS with both gates inside; direct, nowait and the new `cg_sd` FAIL (`cg_sd` on the
  helper h_load at step 7); `freq_cnt.sby`, `sd_mash111.sby` as before; `cg_equiv.sby` bmc PASS to 40 steps (76 s with
  the Mac also running three ngspice jobs), `cg_eof` FAIL at step 38. STA (`run_sta.sh`) results unchanged.
- **Hardened** (`TAG=cgsd`, the new default config): DRC (magic, KLayout) 0, LVS clean, antenna 0, no slew or
  capacitance violations, 5 `sg13g2_lgcp_1`, no `buf_8` / `buf_16` in the trees (the only `buf_8` is the kept
  sd_clk buffer). Standard-cell area 36 085 µm², 69 % utilisation. Timing (`verilog/harden/timing_cgsd.txt`): worst
  setup 5.685 ns (p[5:0] within 7.0 ns, slow), worst hold 0.107 ns (sigma-delta, fast), clock-gate enable hold
  0.149 ns (fast).

**Table IX.** Locked-state power by clock domain (µW), corrected liberty, SPEF, the same VCD stimulus.

| Run | project clock | sigma-delta | counter | Total | I_avg | Q per cycle | Peak, all edges aligned (50 ps) |
|---|---|---|---|---|---|---|---|
| before gating, default tree (`main`) | 316.6 | 208.7 | 37.2 | 563 | 469 µA | 18.8 pC | 46.7 mA |
| gated, buf_2 / buf_4 (`cg_leancts`) | 29.1 | 209.1 | 0 | 239 | 199 µA | 8.0 pC | 13.4 mA |
| **+ sigma-delta word gated, the default now (`cgsd`)** | **27.9** | **177.8** | **0** | **207** | **172 µA** | **6.9 pC** | **11.6 mA** |

- The sigma-delta domain drops 31 µW: its clock network 55.8 → 38.1 µW, its flops 81.3 → 69.4 µW. The idle flops'
  share falls from 16.2 to 4.4 µW (the 7 synchronisers left).
- Digital current harmonics, aligned (µA, 25 / 50 / 75 / 100 MHz): 267 / 384 / 252 / 358 → 244 / 331 / 231 / 307.

**Table X.** Spur margin to the ETSI limit at +5 dBm, worst-case sum (dB; `sim/supply/results/pdn_ripple_hard_cgsd.txt`).

| Case | ±25 MHz | +50 MHz: before gating / gated, buf_2 / buf_4 / now | +75 MHz now | +100 MHz now |
|---|---|---|---|---|
| a shared strap pair | +12.1 | −11.0 / −4.5 / **−3.5** | −0.1 | −2.3 |
| b separate straps / ring trunk | +16.6 | −7.4 / −0.9 / **+0.1** | +2.4 | −0.5 |
| c b + 1 nF at the ring | +17.0 | −6.0 / +0.5 / **+1.5** | +5.2 | +3.6 |
| d b + digital RC feed 200 Ω, 300 pF | +26.7 | +10.0 / +12.0 / **+12.2** | +13.3 | +11.5 |
| b with Tiny Tapeout's 5 Ω figure | +7.3 | −12.1 / −5.6 / −4.6 | +3.8 | +6.1 |

- Case b now meets +50 MHz, by 0.1 dB: no margin. +100 MHz still misses by 0.5 dB in case b. Cases c (1 nF at the
  ring) and d pass at every harmonic; case a does not.
- What is left at 50 MHz is the sigma-delta's switching (5.9 of 6.9 pC): its adders, carries and p every division,
  and its 101 hold buffers (24 µW).
