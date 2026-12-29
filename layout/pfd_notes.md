# PFD: layout notes (first cut)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

First cut by Claude (Anthropic's AI model, in Claude Code), 2026-12-29, for Matt to review. Generator
`layout/gen/pfd.py` (shared helpers `layout/gen/pfdcp_lib.py`), cell `pfd`: Matt's latch PFD with the
make-before-break drivers (`xschem/pfd.sch`, `docs/cp_results.md` Result 6). With the charge pump: `layout/pfd_cp_notes.md`.

| | Result |
|---|---|
| Area | 55.01 × 57.80 µm = 3 180 µm² |
| KLayout DRC (no density, `--mp=2`) | 0 violations (42 s) |
| KLayout LVS | match (std cells against their CDL, custom devices W / L) |
| Mutation test | UP last-stage PMOS 6 → 7 fingers: FAIL; DN latch NAND inputs A / B swapped: FAIL (both as they should) |
| magic C-only extraction | `layout/pex/pfd.spice`, 170 devices, 534 C (195 fF); no "shorted", no extraction notes |
| `cp_pfd.py` (with the charge pump, see `pfd_cp_notes.md`) | static charge and turn-off skew as the schematic; **reset pulse 41 % longer** (357 → 504 ps at tt) |

No schematic change.

## Floorplan and layout choices for Matt to review
- **Two halves from the same code, mirrored about the reset row.** Each half (UP: ref, AND gates, up / upb; DN:
  div, OR gates, dn / dnb) is built and routed in a cell of its own, then placed: UP as it is above the reset row,
  DN mirrored about the x axis below it. So both turn-off paths have the same cells, wiring and neighbours; the
  only difference is the AND / OR gate cell. The reset row (and2 → 2 × inv_1 → nand2 = R bar) sits in the middle,
  under the latch NANDs, so R bar runs the same distance up and down.
- Each half: one standard-cell row of 19 cells, abutted (no gaps, so no fill cells): 5 × inv_1 + nand2 (set
  pulse), 2 × nand2 (latch), 2 × inv_1 (outputs), the dummy and2 on Q bar, inv_1 (complement), then per switch gate
  2 × inv_1 + and2 / or2. Then two Metal4 straps (vss, vdd) that the row's Metal1 rails run into, then the custom
  transistors in an NMOS and a PMOS row at the right edge (TG 0.74 / 1.12 µm, stage 1 2 / 2 × 2 µm, last stage
  2 × 3.5 / 6 × 2.5 µm), with their own straps. The tapers face the right edge, where the charge pump's switches are.
- Standard-cell pins: Via1 + a Metal2 stub from each pin onto the routing grid, labelled with the net name (so the
  extraction keeps the names). The cells' own pin labels are removed when the cells are copied in (flattened, they
  would name the nets A, Y, VDD).
- The custom rows' Metal3 tracks span only their own connections (not the whole row); this took the PFD's wiring
  from 268 to 195 fF.
- Supply pins: vss / vdd at the top ends of the custom rows' straps. Signal pins: ref, div on Metal3 at the left;
  up, upb, dn, dnb on Metal3 at the right.

## Extracted capacitance on the timing nets (fF, `layout/pex/pfd_cp.spice`)
| net | UP side | DN side | largest neighbours |
|---|---|---|---|
| Q (qu / qd) | 14.5 | 11.7 | its TG output (5.6 / 3.3), vss |
| TG output | 10.1 | 10.2 | Q |
| AND / OR output (into stage 1) | 10.2 / 9.8 | 9.4 / 9.5 | the other gate's (4.2 / 3.0) |
| stage-1 output | 10.0 / 10.7 | 10.0 / 10.8 | the other one (3.5) |
| switch gate (in pfd_cp, with its wire) | up 16.0 / upb 16.7 | dn 14.8 / dnb 14.6 | its complement (5.7 / 5.0) |
| R bar | 4.6 | | |

Q is the one asymmetric net (2.8 fF more on UP): its wire to the reset AND runs beside the TG output on the UP side.
The turn-off skew is unchanged by it (table in `pfd_cp_notes.md`). Each switch gate couples 5-6 fF to its
complement, which switches the other way.

## Run commands (wall times on the Mac)
```
tools/osic-mac klayout -b -r layout/gen/pfd.py                         # 4 s: layout/pfd.gds, layout/ref/pfd.spice
tools/osic-mac build/cp_layout/drc.sh layout/pfd.gds pfd build/cp_layout/drc_pfd                   # 42 s
tools/osic-mac layout/lvs.sh layout/pfd.gds layout/ref/pfd.spice pfd build/cp_layout/lvs_pfd        # 5 s
tools/osic-mac klayout -b -r layout/gen/pfd.py -rd mut=size -rd ref=0 -rd out=build/cp_layout/pfd_mut_size.gds  # or mut=swap
tools/osic-mac layout/gen/pfdcp_pex.sh layout/pfd.gds pfd               # 2 s: layout/pex/pfd.spice
tools/osic-mac python3 sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov --dts 0 --corners tt --vctrl 0.6 --pex sep   # 5 min
```
