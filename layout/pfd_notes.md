# PFD: layout notes (relayout v2: no reset delay)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

Layout by Claude (Anthropic's AI model, in Claude Code): first cut 2026-12-29, relayout 2026-12-30 after Matt's
review, v2 the same day after Matt's schematic change, for Matt to review. Generator `layout/gen/pfd.py` (shared
helpers `layout/gen/pfdcp_lib.py`), cell `pfd`: Matt's latch phase-frequency detector (PFD) with the
make-before-break drivers (`xschem/pfd.sch`, `docs/cp_results.md` Result 6). With the charge pump:
`layout/pfd_cp_notes.md`.

**Schematic change (Matt, 2026-12-30): no reset delay.** The 2 × inv_1 between the AND and the reset NAND are gone:
R bar = NAND(rst, rst) (`--rinv 0` in `sim/cp/cp_pfd.py`, now its default; `xschem/gen/logic.py`, `xschem/pfd.sch`,
`docs/img/xschem/pfd.png`; `xschem/gen/check.py` ALL PASS, pfd 58 devices). Schematic check by the main session,
`sim/cp/results/cp_pfd_rinv0.json`, 1.2 V, 27 °C, Vctrl 0.6 V: reset pulse tt 311 / ss 380 / ff 256 ps, static charge
−1.13 / −0.61 / −1.32 fC, the gates still cross at the rails.

| | Relayout v2, no reset delay (2026-12-30) | Relayout v1 (2026-12-30) | First cut (2026-12-29) |
|---|---|---|---|
| Area | **40.82 × 21.32 µm = 870 µm²** | 41.30 × 21.32 µm = 881 µm² | 55.01 × 57.80 µm = 3 180 µm² |
| KLayout DRC (no density, `--mp=2`) | 0 violations | 0 | 0 |
| KLayout LVS | match, 0 warnings, 0 errors | the same | match |
| Mutation test | UP last-stage PMOS 6 → 7 fingers: FAIL; DN latch NAND inputs A / B swapped: FAIL (both as they should) | the same | the same |
| magic C-only extraction | `layout/pex/pfd.spice`, 166 devices, 679 C (150 fF); no "shorted", no extraction notes | 170 devices, 720 C (153 fF) | 170 devices, 534 C (195 fF) |
| Reset pulse, tt, Vctrl 0.6 V (`cp_pfd.py --pex comb`, in pfd_cp) | **409 / 405 ps** (schematic 311) | 469 ps (schematic, with the delay, 357) | 504 ps |

## v2: what changed in the layout
- The reset row lost its two inverters: it is now the reset NAND (both inputs on rst, its output R bar still in the
  Metal2 column of the latch NAND's input) and the AND under Q's fan-out, 4.32 µm of cells instead of 7.2 µm.
  The Metal1 rails run on to the supply straps at the right end of the rows. Everything else (the rows, the mirror
  symmetry, the short Q, the taper rows) is v1's; the block is 0.48 µm narrower (the custom rows sit a little
  further left, as they follow the end of the standard-cell rows).
- The empty patch on the mirror axis grew: 9.6 µm left of the reset row and 2.4 µm right of it, about 45 µm²
  (5 % of the block). Only shared cells can go there; decap cells would fit (a schematic change, Matt's call).
- Reset-loop nets in pfd_cp: R bar 3.06 fF (v1 3.1), rst 2.15 fF (v1 2.45, plus rdl0 1.51 and rdl1 1.75 now gone).
- **Turn-off skew: the output-track swap was tried and dropped.** The brief asked to even out upb (18.6 fF) and dn
  (13.9 fF), as v1's notes suggested. Swapping the two output tracks in the taper rows did that (upb 16.8, dn
  15.3 fF), but the turn-off skew got worse, −8.3 ps against −5.6 ps with v1's order (both extracted, tt; table in
  `layout/pfd_cp_notes.md`). With the swap upb is lighter, so MPU's gate turns off earlier still, and the skew was
  already negative (upb early). The extra capacitance on upb was slowing it towards dn. So v1's track order is kept;
  the skew is in `layout/pfd_cp_notes.md`.

## v2: extracted capacitance on the timing nets (fF, `layout/pex/pfd_cp.spice`)
| net | UP side | DN side |
|---|---|---|
| Q (qu / qd) | 3.37 | 3.79 |
| TG output | 3.92 | 3.88 |
| R bar | 3.06 | |
| AND output (rst) | 2.15 | |
| latch Q bar, latch Q | 3.01, 3.22 | 3.28, 3.22 |
| set (sbu / sbd) | 2.89 | 2.89 |
| switch gate, in pfd_cp with its wire | up 15.4, upb 18.1 | dn 13.9, dnb 16.2 |

## v2: the reset pulse, cells against wiring (tt, 1.2 V, 27 °C, Vctrl 0.6 V, no reset delay)
| | reset pulse t_up / t_dn, ps | R bar low, ps | set pulse, ps |
|---|---|---|---|
| schematic (`sim/cp/results/cp_pfd_rinv0.json`) | 311 / 313 | 211 | 124 |
| schematic with each standard cell replaced by its own magic extraction (no wiring; `build/pfd_relayout/cellpex/bench_rinv0.log`) | 361 / 363 | 244 | 141 |
| relayout v2, extracted (`sim/cp/results/cp_pfd_relay2_pexcomb.txt`) | **409 / 405** | 276 | 155 |

The cells' own parasitics cost 50 ps and the wiring and custom devices 48 ps (v1, with the delay: 56 and 56 ps).
Removing the two inverters took 60 ps off the extracted reset pulse (469 → 409 ps), about what it took off the
schematic (357 → 311 ps, 46 ps) plus their wiring.

## Relayout v1 (2026-12-30), for reference
The v1 sections below describe the floorplan, which v2 keeps; v1's numbers include the 2 × inv_1 reset delay.

### Matt's review (2026-12-29) and how each point was handled
- **"Far too big vertically. Squeeze the 3 digital blocks on the left together, and the 4 on the right; move the
  top and bottom blocks further right so the whole block is rectangular."** The three standard-cell blocks are now
  five abutted-or-close rows (UP outer, UP inner, reset, DN inner, DN outer); each side's custom transistors are an
  NMOS row and a PMOS row side by side (the PMOS rows, top and bottom before, moved right of the NMOS rows). The
  block is a 41.30 × 21.32 µm rectangle, 72 % smaller. One empty patch is left: the reset row has 4 cells (7.2 µm)
  in a band 16.8 µm wide, so 9.6 × 3.8 µm left of it is empty (about 4 % of the block). Only shared cells can go
  there (it is the mirror axis); decap cells would fit, but that is a schematic change, Matt's call.
- **Short reset loop, keep Q short (the main ask).** The reset NAND sits right under the latch NAND it drives, with
  its output (R bar) in the same Metal2 column as the latch NAND's input, so R bar is one straight vertical wire up
  and down. The AND and its two inverters sit under the Q fan-out. The transmission gate (TG) moved from the custom
  rows into the standard-cell row, right next to the Q inverter, as a custom 5-site cell (its devices, 0.74 / 1.12 µm,
  are the same sizes as an inv_1's, so it fits the row height). Q now runs about 4 µm along the TG and the
  complement inverter and drops into the AND below. Q went from 14.5 / 11.7 fF to 3.4 / 3.8 fF, the TG output from
  10 to 3.9 fF. No cell sizes or inverter counts changed.
- **Keep the UP / DN mirror symmetry.** Both sides are still built and routed by the same code, the DN side mirrored
  about the reset row's centre line. The vdd / vss joins are drawn inside each side, so they mirror too. The DN side
  routes its nets in the UP side's order, and the dummy AND's vdd input is tied by a local Metal2 jumper. The set,
  latch, Q bar and complement nets now extract the same on both sides to within 0.01 fF (sbu / sbd 2.89, qub / qdb
  2.11, u_inv / d_inv 3.30 fF), the latch Q bar nets to within 0.3 fF. The remaining differences come from the
  AND / OR gate cells (different pin positions): Q 3.4 / 3.8 fF, TG output 3.91 / 3.88 fF.
- **Keep the taper rows on the charge-pump edge.** They are on the right edge; up, upb, dn and dnb leave on Metal3
  from the rows next to the axis, with each side's supply track between its outputs and the other side's (shield:
  without it upb and dnb coupled 1.3 fF).

### Floorplan (for Matt to review)
- **Rows, top to bottom:** UP outer (flipped; inv_1 × 4 of the set-pulse chain, then per switch gate 2 × inv_1 +
  and2), UP inner (inv_1, nand2 set pulse, dummy and2, inv_1 Q bar, the two latch NANDs, inv_1 Q, TG, inv_1
  complement), the reset row (flipped, so the AND's qu input sits nearest the UP side: nand2 R bar, and2 (v1 also
  had 2 × inv_1 between them); mirrored cells so the pins run right to left), then DN inner and DN outer as a mirror image. 0.96 µm between the
  reset row and each inner row: the reset row's nwell faces the DN inner row's substrate tap.
- **TG cell** (`tg_cell()` in `pfd.py`): sg13g2 rails, taps, nwell and pSD as inv_1; NMOS and PMOS at inv_1's
  places, left strips joined (Q side), right strips joined (TG output); each gate poly runs right to a contact,
  Metal1 takes the NMOS gate up to vdd and the PMOS gate down to vss. DRC-clean on the first run; LVS sees the two
  devices as the schematic's MTGn / MTGp.
- **Custom transistors** (stage 1 2 / 4 µm, last stage 7 / 15 µm): NMOS row then PMOS row, their Metal3 tracks on
  the same grid rows (the output, stage-1 and gate nets join across in a straight line).
- **Supplies:** Metal4 vss and vdd straps over the right end of the standard-cell rows (each Metal1 rail via-stacked
  up to them, the reset row's too), a vss strap over the NMOS rows, a vdd strap over the PMOS rows, joined by Metal3
  tracks on the NMOS tap row (vss) and just above the shared vdd rail (vdd). Supply pins: vss / vdd at the top ends
  of the custom straps. Signal pins: ref, div on Metal3 at the left; up, upb, dn, dnb on Metal3 at the right.

### v1: extracted capacitance on the timing nets (fF, v1's `layout/pex/pfd_cp.spice`, relayout against first cut)
| net | UP side, new / old | DN side, new / old | largest neighbours (new) |
|---|---|---|---|
| Q (qu / qd) | **3.4** / 14.5 | **3.8** / 11.7 | vss, vdd, its TG output (0.6 / 0.7) |
| TG output | 3.9 / 10.1 | 3.9 / 10.2 | vdd, vss, Q |
| AND / OR output (into stage 1) | 7.0, 5.7 / 10.2, 9.8 | 7.0, 5.8 / 9.4, 9.5 | each other (2.2), vdd |
| stage-1 output | 10.3, 10.3 / 10.0, 10.7 | 10.3, 10.3 / 10.0, 10.8 | each other (3.0), vdd, vss |
| switch gate (in pfd_cp, with its wire) | up 15.5, upb 18.6 / 16.0, 16.7 | dn 13.9, dnb 16.2 / 14.8, 14.6 | its complement (7.3 / 6.7) |
| R bar | 3.1 / 4.6 | | |
| AND output (rst), rdl0, rdl1 | 2.45, 1.51, 1.75 / 2.41, 1.43, 1.66 | | |
| latch Q bar, latch Q | 3.0, 3.3 / 3.1, 3.5 | 3.3, 3.2 / 3.1, 3.4 | each other (0.8), vdd |

The small reset-loop nets (rst, rdl0, rdl1, the latch nets) did not get smaller: most of their capacitance is
inside the standard cells (each cell's own Metal1 and poly, 0.1-0.4 fF per node in a magic extraction of the
cell alone), plus a via stack and stub per pin.

### v1: the reset pulse, cells against wiring
Reset pulse (how long Q stays high at dt = 0), tt, 1.2 V, 27 °C, Vctrl 0.6 V:

| | reset pulse, ps | R bar low, ps | set pulse, ps |
|---|---|---|---|
| schematic (`cp_pfd_lay_sch.txt`) | 357 | 224 | 124 |
| schematic with each standard cell replaced by its own magic extraction (no wiring) | 413 | 261 | 141 |
| relayout, extracted (`cp_pfd_relay_pexcomb.txt`) | 469 | 296 | 155 |
| first cut, extracted (`cp_pfd_lay_pexcomb.txt`) | 504 | 326 | 151 |

So the cells' own parasitics (which the PDK's schematic cell netlists leave out; their junction areas are already
in) cost 56 ps of the 112 ps that remain, and the wiring and the custom devices the other 56 ps. The first cut's
wiring cost 91 ps, so the relayout took 35 ps (38 %) off the wiring part. The rest of the wiring part is mostly the
pin stubs and vias on each net, about 1 fF per small net. Getting closer to 357 ps now needs stronger cells (inv_2
on Q, and2_2, or one inverter less), which is a schematic decision for Matt. The 56 ps from the cells shows up in
any layout, so a schematic simulation with extracted cells (as above) is a better reference than 357 ps.

How the "cells only" row was made (a check, not kept in the repo): magic extracted sg13g2_inv_1, nand2_1, and2_1
and or2_1 from the PDK GDS on their own, and a copy of the PDK cell library took those four subcircuits (ports
remapped to the PDK's order). A copy of `sim/cp/cp_pfd.py` with only the library path changed ran the schematic
bench on it: `build/pfd_relayout/cellpex/` (`run.sh`, `mklib.py`, `cp_pfd_cellpex.py`, `bench.log`).

## Run commands (wall times on the Mac)
```
tools/osic-mac klayout -b -r layout/gen/pfd.py                         # 3 s: layout/pfd.gds, layout/ref/pfd.spice
tools/osic-mac build/cp_layout/drc.sh layout/pfd.gds pfd build/pfd_relayout/v2/drc_pfd              # 26 s
tools/osic-mac layout/lvs.sh layout/pfd.gds layout/ref/pfd.spice pfd build/pfd_relayout/v2/lvs_pfd   # 5 s
tools/osic-mac klayout -b -r layout/gen/pfd.py -rd mut=size -rd ref=0 -rd out=build/pfd_relayout/v2/pfd_mut_size.gds  # or mut=swap
tools/osic-mac layout/gen/pfdcp_pex.sh layout/pfd.gds pfd               # 2 s: layout/pex/pfd.spice
build/pfd_relayout/check_all.sh          # all of the above for pfd, charge_pump, cc_r, pfd_cp (CELLS="pfd pfd_cp" for some), about 5 min
MAXPAR=1 tools/osic-mac python3 sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov --dts 0 --corners tt --vctrl 0.6 --tag relay2 --relax --pex comb   # 5 min
```
`--rinv 0` is now the default. Without `--relax` the v2 extraction stopped with "timestep too small" at 1.05 ns;
with it (chgtol 1e-16, rshunt 1e14) it runs clean, and the cells-only deck gives the same numbers either way.
Layout pictures for review: `build/pfd_relayout/pfd_v2.png` (v1 `pfd_new.png`, first cut `pfd_old.png`).
