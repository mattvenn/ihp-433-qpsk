# quad_div4 layout notes (first cut, TSPC version)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

First cut of the ÷4 quadrature divider (`xschem/quad_div4.sch` with `xschem/quad_ff.sch`, STATUS item 0u), made by
Claude (Anthropic's AI model, in Claude Code) on 2026-12-29 for Matt to review. Generator `layout/gen/quad_div4.py`
(it uses `layout/gen/divlib.py`, the divider's TwoRow chains, unchanged), output `layout/quad_div4.gds`, top cell
`quad_div4`, subcell `quad_ff`.

**History.** The first layout used `sg13g2_dfrbp_1` flip-flops. On its extraction the ÷4 failed at ss 1.16 V 40 °C
at 1.74 GHz (cause: the standard cells' internal parasitics, not the routing). Matt's decision (2026-12-29): swap them
for his TSPC (true single-phase clock) flip-flop. The dfrbp numbers are kept below for comparison; its generator,
GDS and extraction are saved in `build/quad_div4/old/` (not tracked).

## Result in one look
| | dfrbp_1 (old) | TSPC (new) |
|---|---|---|
| Area | 77.56 × 8.00 µm = 620 µm² | 97.07 × 12.90 µm = 1252 µm² |
| DRC (KLayout, `--mp=2`) / LVS (deep, W and L checked) / mutations | 0 / match / fail as they should | 0 / match / fail as they should |
| PEX (C only) | 280 devices, 152.9 fF | 205 devices, 177.9 fF |
| ck pin C (extracted, wire + gates' overlap) | 9.9 fF | 36.9 fF (gate area 112 µm of 0.13 µm devices on top) |
| Highest f still dividing, schematic: ss / tt / ff (GHz) | 2.2 / 2.7 / 3.2 | 3.2 / ≥ 4.2 / ≥ 4.2 |
| Highest f still dividing, extraction (C and R + C): ss / tt / ff (GHz) | **1.6** (fails 1.74) / 2.2 / 2.7 | **2.7** (fails 3.2) / 3.7 / ≥ 4.2 |
| Phases B / C / D at tt 1.74 GHz, extraction (rising edges) | 89.61 / 180.03 / 270.02° | 90.02 / 180.00 / 269.99° |
| Clock skew (R + C, ideal 40 ps source) | < 0.001 ps | 0.03-0.07 ps (0.03-0.04 ps with a 200 Ω source) |
| Duty, tt 1.74 GHz, A, schematic / extraction | 49.10 / 49.65 % | 47.8 / 47.6 % |
| Power-up from all 4 (qa, qb) states | not checked (had a reset) | ÷4 within 4.2 clocks at every corner, phases as above |

- **At ss on the extraction, 1.74 GHz now has margin: it divides to 2.7 GHz (55 % above), fails at 3.2 GHz.** Between
  2.7 and 3.2 was not narrowed down.
- The ss limit drops from between 3.2 and 3.7 GHz (schematic) to between 2.7 and 3.2 GHz (extraction).

## The circuit (schematic change, authorised by Matt 2026-12-29)
- `quad_ff` (new sheet, `xschem/gen/logic.py` `quad_ff()`): the main flip-flop of the ÷2/3 cell
  (`sim/div/tspclib.py`), used as a plain D flip-flop. S1, S2 PMOS-clocked, S3, S4 NMOS-clocked; NMOS 2 / PMOS 4 µm,
  stacked devices doubled, the 4th stage doubled again. In 2 µm fingers: S1, S2 PMOS 4 × 2 µm stacked with the clock,
  NMOS 1 × 2 µm; S3 PMOS 2 × 2, NMOS 2 × 2 stacked; S4 PMOS 4 × 2, NMOS 4 × 2 stacked.
- **B̄ from a small side inverter** (PMOS 2 × 2 µm, NMOS 1 × 2 µm) inside every `quad_ff`, not an inverting TSPC
  variant. It keeps the four flip-flops identical: every q sees the same load (next d, side inverter, tap inverter).
  The cost: an extra inverter delay in the A.d path (B.q → B.qn → A.d), which sits inside the half-period window and
  did not limit the speed.
- **Tap inverters** inside the cell, at `inv_1` sizes as transistors (PMOS 1.12, NMOS 0.74 µm), output t.
- `quad_div4` sheet: A (d = B.qn), B (d = qa), C (d = qb), DD (d = qc), and a dummy D1 (d = qd, clock tied to vss)
  so qd has the same next-d load. No reset: a 2-bit twisted ring has no illegal state (00 → 10 → 11 → 01).
- Bench `sim/quad/tspc_quad.py` with the netlist in `sim/quad/tspcq.py`. `xschem/gen/check.py` (netlist compare,
  80 devices, with a mutation inside quad_ff) and `sim_check.py quad` (B / C / D 90.01 / 180.00 / 270.00°, identical
  to the bench) pass. The old bench `sim/quad/tpair_shift.py` is left as the dfrbp record.

## Floorplan
```
     ta          tb          tc          td                     tap pins (Metal3, top edge)
  ---- Metal4: qbn (B.qn -> A.d) ---------------------------
  ==== Metal4: vdd shield, full width =======================
  ---- Metal4: qa->B.d | qb->C.d | qc->DD.d | qd->D1.d -------  four identical hops
  [ A quad_ff ][ B quad_ff ][ C quad_ff ][ DD quad_ff ][ D1 ]   19.29 µm pitch, translated copies, rails abut
      \___ Metal4 ___/            \___ Metal4 ___/              clock branches, under the row
             \________ Metal3 trunk ______/
                          |
                          ck pin (Metal3, bottom edge, centre)
```
- **quad_ff:** PMOS row over NMOS row (divlib.TwoRow), left to right S1, S2, S3, S4, side inverter, tap inverter;
  19.29 × 8.40 µm between the rails. d, q, qn and t leave as Metal3 columns at the top, ck at the bottom.
- **Q nets matched by translation:** each hop q(k) → d(k+1) is the same shape (D1 is qd's next d). Extracted C:
  qa 9.12, qb 9.13, qc 9.12, qd 9.10 fF. Without the shield track, qbn ran beside the qa hop and qa came out
  9.4 against 8.4 fF; the vdd shield between the two tracks made them equal (+0.7 fF each, +0.7 µm of height).
- **qbn not matched to anything** (it is the only Q_N in use): 10.6 fF. It loads B's side inverter, not B's q, so it
  delays A's d but not the q edges.
- **Clock (Matt's rule: one driver, equal branches, cells packed close):** a balanced H-tree under the row. Each ck
  column drops to a Metal4 branch (A..B and C..DD), the branch midpoints go up on Metal3 to a Metal3 trunk, and the
  trunk's midpoint goes down to the ck pin. Every flip-flop is the same wire length from the pin. D1's ck is tied to
  the VSS rail and does not load ck.
- **Supplies:** the cells' Metal1 + Metal2 rails abut along the row; pins vdd / vss on Metal2 at the left edge. The
  shield track joins the VDD rail at every cell's left edge.
- **For Matt:** the cell is 2.5 × the area of the old row; the channel above could be shared with the top level, and
  the D1 dummy could be cut down to only its input stage (S1), if the qd load match can be shown another way.

## Checks (run from the repo root)
| Check | Command | Result | Wall time |
|---|---|---|---|
| Netlist the sheets | `tools/osic-mac bash -c 'cd xschem && xschem -n -s -q -x -o ../build/quad_div4/xschem quad_div4.sch'` | | 2 s |
| Generate | `tools/osic-mac klayout -b -r layout/gen/quad_div4.py` | GDS + `layout/ref/quad_div4.spice` | 3 s |
| DRC | `layout/drc.sh` with `--mp=2` (`build/quad_div4/drc2.sh layout/quad_div4.gds quad_div4 build/quad_div4/drc`) | 0 violations | 30 s |
| LVS | `build/quad_div4/lvs2.sh layout/quad_div4.gds layout/ref/quad_div4.spice quad_div4 build/quad_div4/lvsd --run_mode=deep` | match | 20 s |
| Mutation 1 | `-rd mutate=1` (ta / tc pins swapped) | LVS FAIL, as it should | 20 s |
| Mutation 2 | reference copy with S4's clocked NMOS m = 4 → 3 (`build/quad_div4/ref_mutW.spice`) | LVS FAIL, as it should | 20 s |
| PEX | `tools/osic-mac layout/pex.sh layout/quad_div4.gds quad_div4 build/quad_div4/ports.spice build/quad_div4/quad_div4_rc.spice`; copy `build/pex_quad_div4/c/quad_div4_c.spice` to `layout/pex/quad_div4.spice`; R + C: see below; `python3 layout/gen/pex_float_tie.py <f> <f>` on both | 205 devices, 333 C, 177.9 fF; no "shorted" warnings | 1 min |

- The LVS reference is the sheets' xschem netlist (quad_div4 + quad_ff, hierarchical) with X MOS lines as M lines.
- **R + C fix.** `layout/rcfix.py` (run by `pex.sh`'s rc mode) only matches a substrate named "VSS"; here it is
  "vss", so it did nothing and the R + C netlist kept magic's double-counted C to the substrate (256.9 fF total
  against 177.9 fF C only; ck 0.275 of it real). Redone with the ring agent's `layout/gen/rd_rcfix.py`:
  `python3 layout/gen/rd_rcfix.py build/pex_quad_div4/rc/quad_div4_raw.spice build/pex_quad_div4/c/quad_div4_raw.spice <out>`,
  then `python3 layout/pexfix.py <out> build/quad_div4/ports.spice layout/pex/quad_div4_rc.spice` and
  `pex_float_tie.py`. Total C now 177.9 fF, equal to the C-only run. The old dfrbp R + C file had the same fault;
  it was used only for the clock tree's R (skew), which the extra C to ground barely moves.

## Benches, schematic against extraction
`sim/quad/tspc_quad.py [--pex [netlist]] [--rsrc Ω] [--freqs ...] [--no-powerup]`: an ideal 40 ps clock, 48 cycles,
ss 1.16 V 40 °C / tt 1.2 V 27 °C / ff 1.23 V 20 °C. Results: `sim/quad/results/tspc_quad.txt` (schematic, 5 min),
`tspc_quad_pex.txt` (C only, about 20 min with the Mac shared, MAXPAR=2), `tspc_quad_pex_rc.txt` (R + C, also the
clock delay to every clock gate, about 20 min), `tspc_quad_pex_rc_r200.txt` (R + C with a 200 Ω clock source).
No "singular" or "timestep too small" in any log.

| corner | f (GHz) | schematic: B / C / D (°) rising edges | extraction C only | extraction R + C |
|---|---|---|---|---|
| ss | 1.74 | 90.02 / 180.00 / 270.00 | 90.04 / 180.00 / 269.99 | 90.04 / 180.00 / 269.99 |
| ss | 2.70 | 90.05 / 180.01 / 270.02 | 90.02 / 179.96 / 269.94 | 90.02 / 179.96 / 269.94 |
| ss | 3.20 | 90.00 / 179.95 / 269.97 | **FAIL** | **FAIL** |
| ss | 3.70 | FAIL | FAIL | FAIL |
| tt | 1.74 | 90.01 / 180.00 / 270.00 | 90.02 / 180.00 / 269.99 | 90.02 / 180.00 / 269.99 |
| tt | 3.70 | 90.05 / 180.02 / 270.03 | 89.98 / 179.94 / 269.92 | 89.97 / 179.93 / 269.91 |
| tt | 4.20 | 89.99 / 179.96 / 269.98 | FAIL | FAIL |
| ff | 1.74 | 90.00 / 180.00 / 270.00 | 90.01 / 180.00 / 269.99 | 90.01 / 180.00 / 269.99 |
| ff | 4.20 | 90.03 / 180.02 / 270.03 | 90.03 / 180.02 / 270.00 | 90.03 / 180.02 / 270.00 |

- **I / Q phase at 1.74 GHz, every corner, extraction: within 0.04° on rising edges (0.07 ps)**, against the old
  dfrbp layout's 0.39° (B early).
- **Duty cycle: 46.9-48.0 % at 1.74 GHz on the extraction (ss to ff), the same for all four outputs to 0.1 %.** It
  is the TSPC rise / fall clock-to-Q difference. The falling edges and the fundamental (complex amplitude at f / 4,
  last 32 clocks) of D come out 0.2-0.5° early because D's duty is 0.1 % lower than A's (D's q drives the dummy D1).
  At 1.74 GHz the fundamental gives B / C / D = 89.99-90.01 / 180.02-180.04 / 269.54-269.59°: the asymmetry moves the
  duty, not the I-to-Q spacing, as long as the flip-flops are identical, as Matt expected.
- Near each corner's limit the falling edges drift first (ss 2.7 GHz: falling-edge B 85.1°, rising 90.0°), so the
  ÷4 is near its limit some way before it stops dividing.
- **Clock skew:** the delay from the ck pin to the 56 clock gates is 0.16-0.40 ps with an ideal source; the per
  flip-flop means differ by 0.03-0.07 ps. With a 200 Ω source (24-26 ps of delay) the spread stays 0.03-0.04 ps.
- **Power-up:** from each `.ic` (qa, qb) = 00, 10, 11, 01 at 1.74 GHz, at every corner, schematic and both
  extractions: every A period is 4 clocks from clock 0.1-4.2 on, with the same phases.

## Not done
- magic DRC and antenna check (only KLayout DRC was asked for).
- The real ring clock edge and driver into ck: the TSPC load (36.9 fF of extracted ck, plus gate C) is about 4 × the
  old one; the ring's output buffer must be sized for it.
- The tap buffers' real load (phase interpolator).
- The exact ss limit between 2.7 and 3.2 GHz.
