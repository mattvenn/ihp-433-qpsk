# Full PLL on the extracted blocks: notes (first cut)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

Assembled and run by Claude (Anthropic's AI model, in Claude Code), 2026-12-29, for Matt to review. Matt's request:
"put them all together (probably with perfect wires) and run the lock test sim".

## What was done
- `sim/pll/lock.py --pex`: every block's schematic subcircuit in the lock bench is replaced by its magic C-only
  extraction (`layout/pex/<cell>.spice`), joined with ideal wires on the same top-level nets. The schematic path is
  the default and its deck is byte-for-byte the same as before (checked with `--deck-only`).
- `sim/pll/pexnet.py`: the assembly. Ports are joined **by name**: each extraction's own `.subckt` order is read
  from its file and each port is looked up in the sheet's port list, so a different port order cannot shift a net.
  Each extracted subckt is renamed `pex_<cell>`; every node that only capacitors touch is tied to vss through 1 TΩ
  (the operating point is otherwise singular; 2 such nodes, both in `pfd_cp`, rppd bodies).
- `sim/pll/pex_check.py`: the structural check (below). `sim/pll/lock_peek.py --pex` reads a running `--pex` run.
- New `lock.py` options: `--pex`, `--pex-keep <cell>` (keep a single-sheet cell as its schematic, for tests),
  `--klu`, `--deck-only <file>`. Runs go to `build/pll_pex/<tag>/`.

## Port mapping

| Extracted cell (instance) | Covers the sheets | Ports, extraction order → top-level net |
|---|---|---|
| `ref_buf` (xref) | ref_buf | in → ref_in, out → ref, vdd, vss → 0 |
| `pfd_cp` (xpc) | pfd + charge_pump | ref → ref, div → mo1buf, vctrl, vdd, vapwr, vss → 0, icp_ref, hv_ref, icp_trim0 → 0, icp_trim1 → vdd (trim code 2), cz_r pb → cp_cz_r cp_pb (Cc_r, below); until 2026-12-30: nb tb sb tb_r sb_r to the ideal bias sources |
| `loop_filter` (xlf) | loop_filter | vctrl, vss → 0 |
| `fine_leg` (xfine) | fine_leg | vctrl, vg, vdd, vss → 0 |
| `bias_b` (xbias) | bias_ref_b | vdd, vss → 0, vb, vbb, icp_ref, hv_ref (since 2026-12-30) |
| `ring_dac` (xrd) | ring_vco + coarse_dac | vg, ck, ck4, vdd, vss → 0, vb, vbb, b0..b5, bn0..bn5 (code bits on vdd / 0) |
| `quad_div4` (xquad) | quad_div4 | ck → ck4, ta tb tc td → ti tq tib tqb, vdd, vss → 0 |
| `divider` (xdiv) | divider | ck, p0..p5, mo1, mo6, q6, vdd, vss → 0 (the new extraction with ck as an input, no tap) |

- pfd_cp is used, not separate pfd + charge_pump: the PFD-to-switch wires (up, upb, dn, dnb) are inside the cell, so
  they are internal nodes now (`xpc.up` etc. in the saved vectors).
- ring_dac is used, not separate ring_vco + coarse_dac: the vg strap and the shared vss spine are in the extraction.
  The clock tap is only in ring_dac; the divider no longer has its own copy.
- Still at the top level, as on the schematic bench: the mo1 buffer (2 × `sg13g2_inv_1`, the standard-cell schematic
  netlist), Cq6 20 fF, the sigma-delta RTL (d_cosim) and its bridges, the supplies and the reference source.

## Not extracted, or left ideal
- ~~The charge pump's five bias current sources~~: gone since the relayout of 2026-12-30 (Claude): the charge pump
  takes icp_ref / hv_ref from the extracted bias B, as the sheet does.
- **Cc_r** (the replica amplifier's compensation): since 2026-12-30 the deck uses its extracted cell (`Xccr cp_cz_r
  cp_pb 0 pex_cc_r`, `layout/pex/cc_r.spice`, 360 × 10 / 2 µm NMOS since 2026-12-30 (was 240), `layout/cc_r_notes.md`) in place of the sheet's
  ideal 20 pF; `lock.py --pex --ccr ideal` puts the ideal capacitor back. No lock run with the cell yet.
- The ring sheet's estimated wire capacitors (Cw1-5 2 fF, Cvg 100 fF) are not in the extraction: they were
  stand-ins for the wiring that the extraction now has. Cc (9 fF) is a drawn comb in ring_dac; the charge pump's
  Cc (2 pF) is a drawn metal-finger capacitor in pfd_cp.
- Wires between blocks are ideal (no R, no C): there is no floorplan yet. No R anywhere (C-only extractions).
- The DAC's complementary bit levels are tied to vdd / 0 (ideal), as before.

## Starting state
- `.ic` nodes mapped to the extraction: xdac.vbf / vbbf → xrd.vbf / vbbf, xvco.n1-n5 → xrd.n1-n5, xpfd.lq* → xpc.lq*,
  xlf.vc1, xdiv.q1 / q2 keep their names.
- **The divider extraction names no TSPC `hold` node.** Without the two `hold` initial conditions, mo1 started low
  and pulsed at 1.9 ns, so the PFD set DN until the first reference edge at 37 ns and pulled Vctrl from 0.64 V to
  0.005 V (first smoke run, stopped at 20 ns, `build/pll_pex/smoke_tt_void1/`). Fix: `pexnet.tspc_hold()` finds each
  hold node by its devices (source / drain of 2 NMOS fingers on the cell's clock and gate of 5 PMOS fingers, the
  signature of `hold` in `layout/pex/tspc23.spice`): x1 `a_3233_1018#`, x2 `a_13841_1018#` in the extraction the
  smoke run used (`a_9505_1018#`, `a_20113_1018#` in the re-ordered one, found the same way). Now mo1 starts high and
  falls at 0.7 ns (schematic 1.2 ns), with no UP or DN pulse before the first reference edge.
- DAC start (`pexnet.dac_start`, op on the extracted bias_b + fine_leg + ring_dac, vg held): vbf 0.26834, vbbf
  0.299974 V, the same as the current sheets to 4 µV.

## Structural check (`tools/osic-mac python3 sim/pll/pex_check.py --mutate`, about 10 s)
Writes both decks with `lock.py --deck-only` and parses them with its own parser (not the assembly's mapping). Each
instance port is labelled (cell, port name) from the `.subckt` line in the deck; the schematic sheets take the
label of the extracted cell that covers them. Result: **PASS** (`build/pll_pex/pex_check.txt`).
- 37 top-level nets in each deck, each joined to the same set of ports; up, upb, dn, dnb are internal to pfd_cp now.
- The 7 extra pfd_cp ports carry exactly the sheet's ideal parts (same names, values and pins; the other pin of each
  on the net the sheet puts it on).
- Devices / C / R per cell equal to the extraction files: ref_buf 10 / 19 / 2, pfd_cp 998 / 770 / 0, loop_filter
  88 / 7 / 0, fine_leg 15 / 32 / 0, bias_b 120 / 272 / 0, ring_dac 589 / 629 / 0, quad_div4 205 / 333 / 0, divider
  660 / 3087 / 0 (2685 devices in all). Rerun at 14:10 on the re-ordered divider (660 / 2892 / 0): PASS, all 10
  mutations fail.
- 2026-12-30 (Claude, PFD v2 + charge pump v2): pfd_cp is now **994 / 918 / 0** (4 devices fewer: the PFD's
  2 × inv_1 reset delay removed, Matt's decision; `layout/pfd_cp_notes.md`); the check reads the same from the file.
  The check as a whole then said FAIL for reasons outside pfd_cp: the hold parts Vhold / Vholdc / Shold on vctrl
  and holdc appear only in the extracted deck. `--mutate` stopped at the ring_dac mutation (its line `X5 vg vbbf
  vss vss` is no longer in the re-extracted ring_dac). Both are left to those blocks' owners.
- 92 subckt names (deck + standard cells), no duplicates, ignoring case.
- Every internal node in .ic / save / wrdata exists in its cell.

Mutations (each must fail, and each does): ring_dac ck / ck4 swapped; pfd_cp ref / div swapped; bias_b vb / vbb
swapped; pfd_cp tb / sb swapped (ideal sources on the wrong nodes); divider p4 / p5 swapped; loop_filter vctrl on its
own net (floating port); fine_leg vg merged into vctrl; ring_dac's `.subckt` port order changed (vb / vbb); one
ring_dac device line removed; with the cc_r cell (2026-12-30): its pb pin moved to vss, cz_r / pb swapped, its vss pin
on pb, one of its device lines removed (with `--ccr ideal`: Cc_r moved to vss). PASS and 13 / 13 mutants fail
(10 / 10 with `--ccr ideal`), 2026-12-30.

## After the relayout of the charge pump, bias B and cc_r (Claude, 2026-12-30)
- The sheets gained icp_ref / hv_ref (bias B to the charge pump) and icp_trim0 / 1 on 2026-12-30; the new
  extractions have them (`layout/charge_pump_notes.md`, `layout/bias_b_notes.md`, `layout/cc_r_notes.md`), so
  `lock.py --pex` builds again. `pexnet.dac_start` passes the six bias_b ports.
- `pex_check.py --mutate`: **PASS**, 41 top-level nets in each deck; pfd_cp 1 027 / 958 / 0, bias_b 156 / 293 / 0,
  cc_r 360 / 3 / 0 (devices / C / R, equal to the files). **15 / 15 mutants fail.** The old mutant "pfd_cp tb / sb
  swapped" is replaced by three: icp_ref / hv_ref swapped on pfd_cp, the same on bias_b, and icp_trim0 / 1 swapped on
  pfd_cp (code 2 → 1). `--mutate --ccr ideal`: PASS, 12 / 12 fail.
- **Lock run, proposed, not run.** `tools/longrun pexlock_tt tools/osic-mac python3 sim/pll/lock.py --pex ...` with
  the night-4 arguments at tt, 3 µs: about 11 h alone at 13.4 s/ns (see "Wall-time estimate" below), 15-20 h for
  tt / ss / ff together; the new extractions add about 190 devices (cc_r +120, pfd_cp +33, bias_b +36) to about
  3 100, so expect about the same, a little more. Overnight or big-machine work (`docs/big_machine_queue.md`), and it needs the codes checked first
  (tt 30). Checklist for that run:
  - the hold switch: run `pex_check.py` with the same `--hold` as the lock run (see "Found on the way");
  - logs: "singular", "timestep too small", "Transient op started";
  - lock time and final Vctrl against the schematic run at the same code;
  - **ff: watch UP / DN tracking during acquisition** (replica loop f_u 5.6 MHz at ff in the schematic, 2.8 MHz with
    the extracted charge pump and cc_r, `layout/cc_r_notes.md`): `v(xpc.rep)` against vctrl;
  - icp_ref / hv_ref steady while UP / DN switch (`v(icp_ref)`, `v(hv_ref)` at the top level).

## Smoke run: tt 1.2 V 27 °C, code 24, `--vg0 0.2805`, 200 ns (the night-4 arguments)
**Which divider:** the run (13:22-14:07) used the first ck-input divider extraction (13:03, 3087 C). The divider agent
replaced `layout/pex/divider.spice` at 13:59 with a re-ordered layout (row 2 right to left, 2892 C), because the
first one divided by 68 instead of 69 at ss 1.16 V 40 °C in `div_chain6 --pex`; its ss re-check was still running
(`layout/divider_notes.md` status line). At tt the first extraction passed (69), so the smoke run's divider is
valid at tt; the deck it ran is `build/pll_pex/smoke_tt/lock_smoke_tt.spice`. Any lock run from now on picks up the
new file.

`MAXPAR=1 NG_LIVE=10e-12 tools/osic-mac python3 sim/pll/lock.py --pex --corner tt --vdd 1.2 --temp 27 --code 24 --vg0 0.2805 --tstop 200e-9 --tag smoke_tt --out build/pll_pex/smoke_tt.txt`

- Log: no "singular", no "timestep too small", no "Transient op started". The op needed true gmin stepping (dynamic
  gmin stepping failed) and printed 4 OSDI vmax warnings on two rhigh devices in ring_dac during it; the transient is clean.
- vbbf guard: 0.29997 → 0.30000 V, drift +0.02 mV (limit 0.5 mV).
- **Wall time: 200 ns in 2686 s, 13.4 s per simulated ns** (one ngspice, but with a second run of mine for part of
  the time and another agent's two divider runs; 21-22 s/ns during the busiest part). The schematic deck today:
  2.92 s/ns. KLU gives the same waveforms and about the same speed (21.2 against 22.4 s/ns on a 5 ns run): the run
  is limited by device-model evaluation, not the matrix solve.
- **The ring does not run near 1735.68 MHz at code 24: 1672.3 MHz open loop (Vctrl 0.64 V, 0-37 ns).** The layout
  is not the cause: **today's schematic sheets give 1671.1 MHz at the same code** (36 ns schematic run,
  `build/pll_pex/schnow_c24.txt`); the extraction is within 0.1 % of the schematic. The sheets have changed since
  the night-4 open-loop sweep that chose code 24 (the ring's clock tap fix: B1 × 3, RFB 0.5 × 12 µm, about −2.5 % in
  `layout/ring_dac_notes.md`; bias B's resistor segments). vg is 0.285 V, not 0.2805.
- The loop responds the right way: the divider is late, UP pulses raise Vctrl from 0.64 to about 1.0-1.1 V and the
  ring from 1672 to 1688 MHz, but the fine leg (about 45 MHz/V) cannot make up 64 MHz, so it does not lock:

| reference edge, ns | divider − reference, ns | ring, MHz | Vctrl, V |
|---|---|---|---|
| 37.44 | 1.359 | 1677.33 | 0.772 |
| 77.44 | 2.493 | 1683.44 | 0.920 |
| 117.44 | 3.474 | 1686.39 | 0.990 |
| 157.44 | 4.975 | 1687.58 | 1.017 |

- **Code 30 on the extraction** (30 ns open loop, `--code 30 --vg0 0.273`, `build/pll_pex/open_c30/`): **1731.1 MHz
  at Vctrl 0.64 V, vg 0.2763 V**, 4.6 MHz under the target (about +0.1 V of Vctrl at 45 MHz/V). So a lock run at tt
  should use code 30 and `--vg0 0.2763`. ss and ff codes need the same short open-loop check on today's sheets
  (the schematic matches the extraction to 0.1 %, so the 3 s/ns schematic bench is good enough for choosing them).

## The timestep stall: found, a simulator timing coincidence, not a circuit fault (Claude, AI, 2026-12-29)
Answers `docs/handoff_ss_stall.md`. ngspice-46, `hpretl/iic-osic-tools:2026.05`, PDK ihp-sg13g2 commit 20aa8ad9, in a
cloud container (x86-64). No circuit, layout or extraction was changed.

**Problem.** The full ss run stops at 21.8966 ns with "Timestep too small". It reproduces here to the same time, step
and node, in the shared library (`NG_LIVE`) and in the plain `ngspice` program.

**Cause.** A digital event lands on the solver's own time grid, but for floating-point rounding.
1. A mo6 edge reaches the p bits after 0.1 ns (adc_bridge) + 0.8 ns (sigma-delta output delay) = 0.9 ns, which is exactly
   450 steps of 2 ps. If no step is cut in between, the event falls on a grid point.
2. The solver reaches that point by 450 additions, each with a rounding error of 1.044e-24 s at this time. The event
   time is one sum. They differ by 450 x 1.044e-24 = **4.698e-22 s**, the event just after the grid point.
3. dac_bridge sets a breakpoint at the event. ngspice drops a breakpoint only if it is within 2e-22 s of the present
   time (10 x its minimum step), so it takes a step of 4.698e-22 s.
4. At that step the capacitor conductances (C / dt) are so large that the last digit of a node voltage is nanoamps of
   current. Newton's iterations never agree on the source currents to 1 pA. ngspice cuts the step further, which makes it worse,
   and stops. The node it names (`vref#branch`) is only the source with the least current to hide the rounding noise.

**Evidence.**
- Newton trace (ngspice-46 rebuilt with print-outs): **no failed step at all from 21.7 ns until one of 4.6984e-22 s**. In
  the failed iterations every node voltage has converged; only branch currents (p-bit bridges, vref, vdd, vap) have not.
- Debugger: the breakpoint is requested by `cm_dac_bridge` for 21.8965599999988977 ns; the last grid point is
  21.8965599999984279 ns.
- From the same saved state at 21.7 ns, moving the time grid by one 0.3 ps step, with nothing else changed, passes.
- **Reproduced without the PLL**: `sim/pll/diag/grid_event.py` (bridges, a buffer and five inverters) takes the same
  4.6e-22 s step. (The small circuit survives it; the PLL does not.)
- The rounding error's sign depends on the time (the size of a double's last digit doubles at 14.9, 29.8, ... ns). With 2 ps
  steps the event falls after the grid point **only at 14.9-29.8 ns and 477-954 ns** (up to 3.8 us). That covers all three stalls:
  ss 21.9 ns, tt 512.2 ns, ff 511.6 ns. The tt / ff runs were not repeated here; the small circuit shows the step at 511 ns.
  A fourth stall, reported after this window was worked out, is also inside it: tt, code 30, 591.7 ns.
- `--pex-keep divider` only moves the edges, so with the 0.8 ns delay such a run can still stall at 477-954 ns.

**The earlier trials, explained.**

| Trial | Why |
|---|---|
| KLU, Gear, abstol, rshunt, 50 ohm, ideal tap resistor, start states | the time grid and the 0.9 ns stay the same |
| 1.5 ps step stalls; 0.5 ps passes (new) | 900 ps is a whole number of both; the rounding error is +9.7e-22 s for 1.5 ps, negative for 0.5 ps |
| fixed p-bit sources pass | no digital event |
| `--pex-keep divider`, `--pex-keep quad_div4` pass | rerun to 24 ns: no event at all in that time, the grid is 2 ps throughout. The edge comes at another time, so neither block is at fault |

**Fix (bench only, `sim/pll/lock.py`).** Sigma-delta output delay 0.801 ns in place of 0.8 ns, so the event falls half a
step off the grid. It applies to the schematic deck too, which has the same delays. 1 ps on a 0.8 ns stand-in delay.
- Full extracted ss deck on the unmodified ngspice: **passes to 28 ns**, smallest step
  after 1 ns 0.2 ps, and every saved node is identical to the stalled run up to 21.8966 ns.
- `.options minbreak=1e-16` also works, but **only with a `.tran` card and `run`**: for a `tran` command inside `.control`
  ngspice-46 ignores it without a message (`CKTnewTask` in `cktntask.c` does not copy it; ngspice-47 has the same code).
  Checked on the full deck to 24 ns: passes, and up to the stall every saved node is within 0.3 uV of the stalled run.
- `sim/div/div_chain6_cosim.py` also has a delay that is a whole number of steps, so it can stall the same way. Not changed.

**Not shown yet:** a full 3 us lock run (hours of processor time, not started), and tt / ff past 512 ns with the fix.

### The nodes outside the rails: real, but not the cause
`sim/pll/diag/tspc_swing.py`: each block alone, ideal clock at 1.7357 GHz with the extracted tap's edges, ss 1.16 V 40 C.

| Node | Schematic | Extraction | Junction charge per clock cycle (upper bound) | Charge stored (estimate) |
|---|---|---|---|---|
| divider cell 1 `hold` (`a_3233_1018#`), lowest | -0.404 V | -0.510 V | 0.006 aC | 24,000 aC |
| divider cell 1 `a` (`a_4416_1200#`), highest | +1.407 V | +1.422 V | below the six worst, not printed | |
| quad_div4 `a`, highest | +1.410 V | +1.434 V | 0.0007 aC | 18,000 aC |
| quad_div4 `bb`, highest | below +1.37 V | +1.372 V | 0.0004 aC | 14,000 aC |

- **The schematic does nearly the same**, so the kick is mostly the clocked transistors' own gate overlap (8 um PMOS, 4 um
  NMOS on `hold`), not wiring. The layout adds 0.02 V on the `a` nodes and 0.11 V on `hold`.
- The junctions carry at most 0.17 nA, so they take a negligible part of the stored charge. Charge lost through the
  channel of the clocked transistor (its gate at 0 V, `hold` at -0.5 V) was not measured separately.
- `a_15995_3391#` is a node between two series NMOS inside a standard-cell latch (0.42 um, 0.01 fF of wiring): it holds
  almost no charge.

### Found on the way
`pex_check.py` has reported FAIL since `--hold` was added: it is on by default with `--pex` only, so the two decks differ
by the hold switch. With `--hold 0` passed to both decks it reports PASS and all 10 mutations fail. Not changed.

## Wall-time estimate for a 3 µs lock run
At 13.4 s/ns (measured, light sharing): **tt about 11 h** (3000 ns × 13.4 s); about 9-10 h on an idle Mac if the rate
reaches 11-12 s/ns, 18 h at the 21-22 s/ns seen with four other ngspice running. ss and ff should cost about the same
per ns (the schematic benches did). Three at once (tt / ss / ff): the schematic slowed from 3.0 to 3.2 s/ns with two
at once and 5 with four, so expect roughly 15-20 h for the batch. That is overnight or big-machine work
(`docs/big_machine_queue.md`), and it needs corrected codes first (tt 30, ss / ff to find).

## Files
- `sim/pll/lock.py` (`--pex`, `--pex-keep`, `--klu`, `--deck-only`), `sim/pll/pexnet.py`, `sim/pll/pex_check.py`,
  `sim/pll/lock_peek.py --pex`.
- Results: `build/pll_pex/smoke_tt.txt`, `build/pll_pex/pex_check.txt`, `build/pll_pex/open_c30/`,
  `build/pll_pex/schnow_c24.txt`, `build/pll_pex/start_tt*/` (5 ns start-up checks, Sparse and KLU).
