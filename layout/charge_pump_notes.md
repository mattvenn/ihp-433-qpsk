# Charge pump: layout notes (v3: the bias from bias B, 2026-12-30)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

## v3: the bias from bias B (Claude, 2026-12-30)

Re-laid out by Claude (Anthropic's AI model, in Claude Code) after Matt's schematic change of the same day
(`docs/cp_results.md` Result 8): the ideal current sources are gone, icp_ref and hv_ref come from bias B, every
mirror finger is 2/4 µm, MNS and MNSr carry the 2-bit trim (icp_trim0 / icp_trim1). A first cut for Matt to review,
like 2026-12-29: the choices are listed below. Old GDS, reference and extraction: `build/relayout_bias/old/`.

| | v2 (ideal sources) | **v3** |
|---|---|---|
| Outline | 246.82 × 57.84 µm = 14 276 µm² | **282.79 × 100.56 µm = 28 437 µm²** (+99 %) |
| Ports | up upb dn dnb vctrl vdd vapwr vss nb tb tb_r sb sb_r cz_r pb | up upb dn dnb vctrl vdd vapwr vss **icp_ref hv_ref icp_trim0 icp_trim1** cz_r pb |
| KLayout DRC (no density, `--mp=2`) | 0 | 0 |
| magic DRC; antenna (magic on a flattened copy, KLayout `--antenna_only`) | - | 0; 0 and pass |
| KLayout LVS | match | match, 0 warnings, 0 errors |
| Mutation tests | `size`, `swap`: FAIL | `size` (MPUr 3 → 4 fingers): FAIL; new `trim` (one MNSr2 finger's source tsr0 → tsr1): FAIL (as they should) |
| magic C-only extraction | 828 devices, 3.09 pF | 861 devices, 294 C, 4.31 pF; no "shorted" |

Schematic changes made for the layout (`xschem/gen/analog.py`, `xschem/gen/check.py`; `check.py --no-mutants` ALL
PASS): MNSdum m 4 → 10 (the lv array's row-end dummies); new MHdum, hv NMOS 2/4 µm m 15, all terminals on vss (the hv
array's row-end dummies).

### Floorplan
- **lv mirror array** (MNR 8, MNS 68 + 8 + 16, MNSr 17 + 2 + 4 fingers, all 2/4 µm): 5 rows at the bottom left,
  x 1.9-138.4 µm, y 3.5-47.3 µm, rows A B C B A. Each row is mirror-symmetric about one vertical axis, and rows 1 / 5 and 2 / 4 are
  the same, so every device's centroid is at the array centre. MNSr's odd finger is the centre unit of row C. An
  MNSdum finger at each row end.
- **trim switches** (MSW0 4, MSW1 8, MSWr0 1, MSWr1 2 fingers, 2/0.13 µm) in their own row above the array, at the
  left end under the switch rows.
- **hv mirror array** (MHR 8, MS 25, MS_r 100, MTS 20, MTS_r 1 fingers, 2/4 µm hv): 7 rows above the amplifier
  column (above ho2), x 150.2-282.4 µm, y 44.8-102.1 µm, rows 1 2 3 4 3 2 1, each mirror-symmetric, MHdum at the
  row ends.
- The amplifier rows sit at the bottom right (y 3.5-43.5 µm) beside the lv array. The switch rows, PMOS source rows,
  C_dum, Cc and Rz / Rz_r keep v2's arrangement (switch rows left-aligned), moved up above the lv array.
- Ports: vctrl, icp_ref, hv_ref, icp_trim0, icp_trim1, pb, cz_r on Metal4 at the top edge.

### Extracted nets (fF)
| net | v2 | v3 | note |
|---|---|---|---|
| rep | 41.3 | 69.7 | icp_ref's Metal3 runs beside it (20.9 fF) |
| vctrl | 69.6 | 74.9 | |
| pb | 171.0 | 355.3 | the hv array above the amplifiers: pb to dummy 37.9, to tb 15.3, to hv_ref 12.0 fF |
| y / yr | 60.7 / 16.2 | 146.6 / 106.8 | the lv array; y to yr only 2.3 fF (a vss track between their tracks) |
| icp_ref / hv_ref | - | 440.6 / 478.5 | the diodes' gate lines across the arrays (no ac signal) |
| cz_r | 5.2 | 10.0 | |

**A trial that made it worse.** Keeping other nets' Metal3 off the rows beside each gate track (and moving
icp_ref's pin over the core) took rep from 69.7 to 45.6 fF, but the replica loop's phase margin fell from 60.1° to
53.8° (ss 1.16 V 20 °C, extracted cc_r; f_u 9.4 → 11.2 MHz). The extra capacitance on rep lowers the loop's unity-gain
frequency more than it moves the pole. Reverted; the vss track between y and yr (y to yr 57.3 → 2.3 fF) is kept and
changes no bench result. Not checked further: why rep's capacitance helps is the AI's reading of f_u, not a pole
analysis.

### Choices for Matt to review
1. The lv array: rows A B C B A with each row mirrored (above), MNSr's odd finger at the centre. The trim groups are
   spread over all five rows like the base devices.
2. Dummies: an MNSdum finger at each lv row end (10), an MHdum at each hv row end (15). None at the trim-switch row
   (switches, not matched), none in the PMOS rows beyond v2's.
3. The hv array above the amplifier column: pb and dummy (MS, MS_r into the output stage) stay short; tb / tb_r
   (MTS, MTS_r into the tails, at the bottom of the column) run up to the array's height, up to about 60 µm.
4. MTS_r is one finger: it sits beside the axis in row 4, with an MS finger and an MHdum completing the centre group,
   so its centroid is one finger pitch off the array centre.
5. No guard rings added (each row keeps its tap strip, as v2); the hv array's nearest corner is about 12 µm from the
   lv array's.
6. Area doubled (+14 161 µm²): 123 lv and 154 hv fingers of 2/4 µm. Empty space (`docs/img/layout_charge_pump.png`):
   the bottom right of the amplifier column (about x 220-282 µm, y 20-44 µm), above Cc (x 98-150 µm, y 70-100 µm),
   and between C_dum and Cc. Parked (too early to optimise).
7. rep's coupling to icp_ref (above): kept because it helps the margin; a fixed metal capacitor on rep would do the
   same without the coupling, if Matt prefers.

### Run commands (wall times on the Mac)
```
tools/osic-mac klayout -b -r layout/gen/charge_pump.py                      # 10 s: layout/charge_pump.gds, layout/ref/charge_pump.spice
tools/osic-mac build/cp_layout/drc.sh layout/charge_pump.gds charge_pump build/relayout_bias/drc_charge_pump      # about 40 s
tools/osic-mac layout/lvs.sh layout/charge_pump.gds layout/ref/charge_pump.spice charge_pump build/relayout_bias/lvs_charge_pump
tools/osic-mac klayout -b -r layout/gen/charge_pump.py -rd mut=trim -rd out=build/relayout_bias/cp_mut.gds -rd refout=build/relayout_bias/cp_mut_ref.spice   # or mut=size; LVS must FAIL
tools/osic-mac layout/gen/pfdcp_pex.sh layout/charge_pump.gds charge_pump layout/ref/charge_pump.spice layout/pex/charge_pump.spice
tools/osic-mac python3 sim/cp/cp_bias_pex.py                                # 1 min: sim/cp/results/cp_bias_pex.txt
tools/osic-mac python3 sim/cp/cp_bias_startup.py --pex                      # 1 min: sim/cp/results/cp_bias_startup_pex.txt
```
Benches on this extraction: `docs/cp_results.md` Result 8, "Layout".

## v2 (2026-12-30)


Layout v2 by Claude (Anthropic's AI model, in Claude Code), 2026-12-30, after Matt's review of the first cut
(2026-12-29: "move the 2 big caps (top left: C_dum, Cc) into the gap between the core (left) and the amplifiers
(right), to lose about 1/4 of the height"). Generator `layout/gen/charge_pump.py` (cell `charge_pump`, helpers
`layout/gen/pfdcp_lib.py`). The schematic does not change. Cc_r is now its own cell, `cc_r`
(`layout/cc_r_notes.md`). Swapped in on 2026-12-30 (Claude): `charge_pump_v2.py` became `charge_pump.py` and its
outputs moved from `build/cp_relayout/` to `layout/`; regenerated from the new generator, it XORs clean against the
v2 GDS. The first-cut notes below still hold for everything not listed in the v2 sections.

| | First cut (2026-12-29) | v2 (2026-12-30) |
|---|---|---|
| Outline | 246.82 × 80.88 µm = 19 963 µm² | **246.82 × 57.84 µm = 14 276 µm²** (height −28.5 %) |
| KLayout DRC (design rule check, no density, `--mp=2`) | 0 | 0 |
| KLayout LVS (layout versus schematic) | match, no W / L property mismatch | match, no W / L property mismatch (same reference netlist, byte for byte) |
| Mutation tests (MPUr 3 → 4 fingers; MI2_r gate rep → dummy) | FAIL, FAIL | FAIL, FAIL (as they should) |
| magic C-only extraction | 828 devices, 3.14 pF; no "shorted" | 828 devices, 3.09 pF; no "shorted"; the same 16 "missing terminal" notes at the end dummies |
| Cc (metal fingers, cz to dummy) | 864 µm², 2.026 pF | 866 µm², 2.032 pF |
| Replica loop, ss 1.16 V 40 °C Vctrl 0.65 V, Cc_r NMOS 5 / 2 µm m 480 | PM 58.5°, f_u 10.0 MHz | PM 59.1°, f_u 9.4 MHz |
| The same with cc_r's own extraction | - | PM 55.7°, f_u 10.0 MHz |
| The same with cc_r's extraction, 10 µm fingers (strip10, Matt's choice 2026-12-30, now `layout/cc_r.gds`) | - | PM 60.4° |

PM = phase margin, f_u = unity-gain frequency.

## What moved
- **C_dum** (NMOS capacitor 4 × 8.75 / 5 µm) from the top left to 4 µm right of the switch rows, level with them.
  Its gate is on dummy, which the switch rows' MNUD / MPUD drains also drive, so its wire is short.
- **Cc** (metal-finger capacitor, Metal1-4) into the right of the gap, above the NMOS source rows: 80 × 47 grid
  (38.4 × 22.6 µm), right edge 6.2 µm from the amplifier rows, left edge about 76 µm from the switch rows.
- **Rz / Rz_r** (rppd) above Cc, beside the amplifiers' output rows: o1 drops from 41.8 to 30.0 fF, o1_r from
  78.6 to 61.0 fF.
- The core rows, the amplifier rows, the straps and the ports did not move, so the switch rows' gate rows are where
  `pfd_cp.py` expects them. pfd_cp is rebuilt with v2 and the relaid-out PFD: `layout/pfd_cp_notes.md`.

## Checks Matt asked for
- **Well and hv / lv spacing in the gap:** Cc is metal only (no well, no implant). C_dum (lv, low-voltage, NMOS in
  the p substrate) is about 90 µm from the hv (high-voltage, 3.3 V VAPWR) amplifier rows. The nearest device to
  the hv rows is Rz (rppd, x up to about 144 µm) against the amplifiers' thick-gate-oxide and NWell edge at about
  146.7 µm. DRC is clean.
- **Cc's wiring to its amplifier:** cz runs from Cc's top spine up to Rz (Metal2, then Metal3, about 40 µm), Rz
  sits next to MO's gate row (o1). dummy reaches Cc's bottom spine from the dummy tree.
- **Net area drops:** 19 963 → 14 276 µm² (−5 687 µm², −28.5 %). The width is unchanged (the amplifiers' bottom row
  sets it).
- **Cc away from the switch rows:** about 76 µm. Coupling of the switch gates to cz is 0 fF; to vctrl 0.04 / 0.33 /
  0.39 / 0.03 fF (up / upb / dn / dnb), as the first cut.
- **A keep-out round Cc** (no other net's Metal3 in the two rows above and below its spines, no Metal2 / Metal4 in
  the three columns left of its fingers). Without it vctrl and rep ran along Cc's top spine: vctrl to cz was 8.7 fF,
  rep 42.2 fF. With it: vctrl to cz 0.17 fF.

## Sensitive nets, extracted (fF)
| net | first cut | v2 | note |
|---|---|---|---|
| rep | 37.3 | 41.3 | rep runs past Cc's left edge and over it to MI2_r: +4 fF (rep to cz 2.1, to dummy 4.1 against 2.4) |
| vctrl | 69.4 | 69.6 | |
| pb | 174.3 | 171.0 | |
| o1 | 41.8 | 30.0 | Rz beside the amplifiers |
| o1_r | 78.6 | 61.0 | Rz_r beside the amplifiers |
| cz_r | 13.0 | 5.2 | |
| x / xr / y / yr | 103.4 / 23.3 / 60.7 / 16.0 | 103.7 / 26.1 / 60.7 / 16.3 | |

rep is still the replica loop's second pole. Its long run (switch rows at the far left, MI2_r at the right) is the
first cut's open item and is not changed by v2: the options in `layout/charge_pump_notes.md` (right-align the switch
rows, or move MI2_r next to them) are still Matt's to choose.

## Replica loop (`sim/cp/results/osc_check_cp_v2.txt`)
| condition | first cut, NMOS line | v2, NMOS line | v2, cc_r extraction |
|---|---|---|---|
| tt 1.2 V 27 °C, Vctrl 0.60 V | 91.4°, 5.3 MHz | 90.8°, 5.3 MHz | 90.3°, 5.3 MHz |
| **ss 1.16 V 40 °C, Vctrl 0.65 V** | 58.5°, 10.0 MHz | **59.1°, 9.4 MHz** | **55.7°, 10.0 MHz** |
| ss 1.16 V 40 °C, Vctrl 0.93 V | 90.5°, 3.5 MHz | 90.1°, 3.5 MHz | 89.9°, 3.5 MHz |
| ss 1.16 V 40 °C, Vctrl 0.34 V | 94.7°, 2.4 MHz | 94.6°, 2.4 MHz | 94.3°, 2.2 MHz |
| ff 1.23 V 20 °C, Vctrl 0.34 V | 98.8°, 2.4 MHz | 98.6°, 2.4 MHz | 98.2°, 2.2 MHz |
| ff 1.23 V 20 °C, Vctrl 0.65 V | 95.6°, 4.2 MHz | 95.1°, 4.2 MHz | 94.8°, 4.2 MHz |
| ff 1.23 V 20 °C, Vctrl 0.93 V | 90.3°, 5.6 MHz | 89.6°, 5.6 MHz | 89.0°, 5.6 MHz |

"NMOS line" is Cc_r as one ideal device line (`--ccr-mos 5,2,480`); "cc_r extraction" is the laid-out cell
(`--ccr-pex`), which adds its own wiring (pb to vss 725 fF) and source / drain junction (461 µm² on cz_r). Each
costs about 1-2° at the worst corner (57.0° without the first, 57.9° without the second). With the ideal 20 pF the
worst corner is 47.4° on v2 against 47.5° on the first cut. Logs clean ("singular", "timestep too small": none).

## Run commands (wall times on the Mac)
```
tools/osic-mac klayout -b -r layout/gen/charge_pump.py                      # 7 s: layout/charge_pump.gds, layout/ref/charge_pump.spice
tools/osic-mac build/cp_layout/drc.sh layout/charge_pump.gds charge_pump build/pfd_relayout/v2/drc_charge_pump      # 27-37 s
tools/osic-mac layout/lvs.sh layout/charge_pump.gds layout/ref/charge_pump.spice charge_pump build/pfd_relayout/v2/lvs_charge_pump   # 6 s
tools/osic-mac klayout -b -r layout/gen/charge_pump.py -rd mut=size -rd ref=0 -rd out=build/pfd_relayout/v2/charge_pump_mut_size.gds   # or mut=swap
tools/osic-mac layout/gen/pfdcp_pex.sh layout/charge_pump.gds charge_pump  # 3 s: layout/pex/charge_pump.spice
build/cp_relayout/osc_all.sh            # with EXTRA="--ccr-mos 10,2,240" or EXTRA="--ccr-pex layout/pex/cc_r.spice": 7 AC runs, under 1 min
tools/osic-mac klayout -zz -rd gds=layout/charge_pump.gds -rd png=build/cp_relayout/charge_pump.png -rd w=2400 -r tools/render_gds.py
```
The placement knobs are `-rd cdum_dx / cdum_dj / cc_dx / cc_dj / rz_dx / rz_dj` (defaults in the generator).

## Not done (at the time of writing)
- `cp_dc.py` / `cp_tran.py` on the v2 extraction (the core rows and their wiring did not move; the 45 min transient
  set was not rerun).
- The rep wire (see above).

## First cut (2026-12-29)

First cut by Claude (Anthropic's AI model, in Claude Code), 2026-12-29, for Matt to review. Generator
`layout/gen/charge_pump.py` (shared helpers `layout/gen/pfdcp_lib.py`: transistor rows, std cells, a grid router),
cell `charge_pump`. The PFD is in `layout/pfd_notes.md`, the two together in `layout/pfd_cp_notes.md`.

| | Result |
|---|---|
| Area | 246.82 × 80.88 µm = 19 963 µm² (information only; most of the width is the 135 µm NMOS source rows and the 12 µm gap to the amplifiers) |
| KLayout DRC (no density, `--mp=2`) | 0 violations (44 s) |
| KLayout LVS | match, no W / L property mismatch |
| Mutation test | MPUr 3 → 4 fingers (W 6 → 8 µm): FAIL; MI2_r gate rep → dummy: FAIL (both as they should) |
| magic C-only extraction | `layout/pex/charge_pump.spice`, 828 devices, 246 C (3.14 pF incl. the 2.03 pF Cc); no "shorted"; 16 "device missing 1 terminal" notes, all at the end dummies (every terminal on one rail) |
| `cp_dc.py`, `cp_tran.py` | extraction within 0.4 µA and 0.25 fC of the schematic (tables below) |
| `osc_check.py` (replica loop) | **phase margin 3-8.5° lower on the extraction**: 47.1° at the worst corner (ss 1.16 V, Vctrl 0.65 V) against 55.6° |

### Schematic changes (xschem/gen/analog.py, charge_pump only; check.py MATCH with the changes listed)
- C_dum 2 pF → an NMOS capacitor 4 × 8.75 / 5 µm (gate on dummy, source / drain / body on vss; about 2 pF inverted,
  dummy sits at 0.33-0.93 V).
- Rz 2 kΩ → rppd 1 × 7.5 µm (about 2.0 kΩ); Rz_r 1 kΩ → rppd 1 × 3.66 µm (about 1.0 kΩ).
- End dummies: MNSdum (2 / 1 µm, m 4), MNUdum (2.5 / 0.13 µm, m 2), MPUdum (2 / 0.13 µm, m 2), MPSdum (2 / 0.5 µm, m 4),
  every terminal on its rail.
- Cc (2 pF) is a metal-finger capacitor in the layout (Metal1-4, 864 µm², 2.03 pF extracted); the schematic keeps a
  plain capacitor (C-only extraction checks the value).
- `sim/cp/cplib.py`: replica Cc 10 → 20 pF (Matt's 2026-12-23 choice; the file still held 10 pF).

### Layout choices for Matt to review
- **Cc_r (20 pF) is not laid out**: ports cz_r and pb for a capacitor outside the cell. **Correction (Claude,
  2026-12-30):** the C-V check behind the earlier "NMOS about 1 %, PMOS 20-33 %" had the MOS pins in the wrong order
  (d g s b). Redone: an NMOS with its gate on pb (0.69 / 0.78 / 0.85 V at ss / tt / ff), S/D on cz_r and body at 0
  gives 4.2 / 8.9 / 10.8 fF/um2 (12.7 full); a PMOS with gate on pb and well on cz_r a flat 2.85. **Matt (2026-12-30):
  NMOS, gate on pb, sized for 20 pF at ss: W 5 um L 2 um m 480 (4 800 um2; about 51 pF at ff).** Replica loop on the
  extraction with it: PM 58.5 deg / f_u 10.0 MHz at ss Vctrl 0.65 (ideal 20 pF: 47.5 deg / 11.9 MHz), at least 90 deg
  elsewhere, f_u 2.4-10 MHz (`sim/cp/results/osc_check_ccr_nmos.txt`). To lay out.
- The ideal current sources stay outside: ports nb (178 µA in), tb / tb_r (40 / 2 µA out), sb / sb_r (50 / 200 µA in).
- Core column (bottom to top): two NMOS source rows (D MNS MNS MNSr MNS MNS D, then MNR), the NMOS switch row
  (D UD U UD U R U UD U UD D), the PMOS switch row (same), two PMOS source rows (D MPS MPS MPSr MPS MPS D). Each
  matched row is mirror-symmetric about its replica unit, dummy at each end (the 4 : 1 common-centroid rule).
- Finger splits: MNS / MPS 4 × 10 fingers each split over the two rows (20 fingers per row); MNU 20 µm as 2.5 µm
  fingers in units of 2 (the schematic draws 2 µm × m, so W = 20 µm is kept; L 0.13); MPU 24 µm as 2 µm × 3-finger
  units. MNUr m 2.5 is drawn as 2 × 2.5 µm (5 µm, as the schematic's W × m).
- Amplifiers (hv, VAPWR) right of the core, 12 µm away: loads, sinks, tails, the input pairs in their own NWells
  (t, t_r), the output PMOS (body vdd), then C_dum, Rz / Rz_r and Cc at the top left.
- The MI1 / MI2 input pairs are side by side, not interleaved (no matching rule given for them).
- Supplies: Metal4 straps vss / vdd over the core and over the amplifiers, vapwr over the amplifiers; pins at the
  straps' top ends. Signal ports: Metal4 along the top (vctrl, nb, pb, cz_r, tb, sb, tb_r, sb_r), Metal3 at the
  left for up / upb / dn / dnb.
- Every transistor row's Metal3 tracks span only their own connections, not the whole row (the first version ran
  them full width: rep 48.6 → 37.3 fF, o1_r 137 → 79 fF, pb 222 → 174 fF, and the worst-case phase margin 40.9 →
  47.1°).
- Sensitive nets: Vctrl's coupling to the switch gates is 0.02-0.39 fF (in pfd_cp: up 0.0, upb 0.33, dn 0.39 fF);
  its largest couplings are to rep (15.8 fF) and dummy (7.3 fF), which follow it.

### Why the replica loop lost margin (ss 1.16 V, Vctrl 0.65 V; what-if: one net's extracted capacitance removed)
| removed | PM | f_u |
|---|---|---|
| nothing (extraction) | 47.1° | 12.6 MHz |
| rep (37.3 fF: 124 µm of Metal3 from the switch rows to MI2_r; 15.8 fF of it to vctrl) | 54.7° | 14.1 MHz |
| x, xr | 49.6° | 12.6 MHz |
| o1_r (78.6 fF: its wire to Rz_r at the far left) | 48.3° | 12.6 MHz |
| pb (174 fF) | 48.0° | 12.6 MHz |
| rep, x, xr, o1_r, pb, t_r, cz_r, o1a_r, sb_r, tb_r together | 58.0° | 15.8 MHz |
| schematic | 55.6° | 15.0 MHz |

rep is the loop's second pole (R_rep = MPSr ∥ MNSr r_o, about 14 MHz), and its wire alone accounts for the loss:
the switch rows sit at the left end of the 135 µm source rows and the amplifiers at the right. Options (not done,
Matt to choose): right-align the switch rows next to the amplifiers (rep, vctrl and dummy then run about 20-40 µm;
the PFD's four gate wires get longer instead), or move the replica amplifier's input pair next to the switch rows,
or a larger Cc_r (a schematic change). Moving Rz / Rz_r beside the amplifiers would give about 1° more (o1_r).

### Run commands (wall times on the Mac)
```
tools/osic-mac klayout -b -r layout/gen/charge_pump.py                  # 7 s: layout/charge_pump.gds, layout/ref/charge_pump.spice
tools/osic-mac build/cp_layout/drc.sh layout/charge_pump.gds charge_pump build/cp_layout/drc_cp     # 44 s
tools/osic-mac layout/lvs.sh layout/charge_pump.gds layout/ref/charge_pump.spice charge_pump build/cp_layout/lvs_cp   # 6 s
tools/osic-mac klayout -b -r layout/gen/charge_pump.py -rd mut=size -rd ref=0 -rd out=build/cp_layout/cp_mut_size.gds  # or mut=swap
tools/osic-mac layout/gen/pfdcp_pex.sh layout/charge_pump.gds charge_pump     # 3 s: layout/pex/charge_pump.spice
tools/osic-mac python3 sim/cp/cp_dc.py --replica real --buffer real          # schematic; --pex for the extraction
tools/osic-mac python3 sim/cp/cp_tran.py --replica real --buffer real        # schematic; --pex (about 45 min, 27 runs)
tools/osic-mac python3 sim/cp/osc_check.py --only-ac --bufreal --corner ss --vdd 1.16 --vctrl 0.65   # schematic
tools/osic-mac python3 sim/cp/osc_check.py --pex --corner ss --vdd 1.16 --vctrl 0.65                 # extraction
tools/osic-mac python3 xschem/gen/sim_check.py cp cppex
```
`build/cp_layout/drc.sh` is `run_drc.py --no_density --mp=2`.

### Benches, schematic against extraction (27 °C; schematic = real replica amplifier and dummy buffer, Cc_r 20 pF)

DC (`sim/cp/results/cp_dc_real_cc20.txt`, `cp_dc_pex.txt`), I_up / I_dn in µA, tt:

| VDD | Vctrl 0.34 V sch / pex | 0.60 V sch / pex | 0.93 V sch / pex |
|---|---|---|---|
| 1.14 V | 179.9/179.7 // 180.0/179.8 | 200.8/200.7 // 201.1/201.1 | 204.6/204.5 // 205.1/204.9 |
| 1.20 V | 180.2/180.1 // 180.3/180.2 | 204.5/204.4 // 204.8/204.7 | 209.9/209.8 // 210.3/210.2 |
| 1.26 V | 180.5/180.4 // 180.5/180.4 | 206.9/206.8 // 207.1/207.0 | 215.0/215.0 // 215.4/215.4 |

Worst |mismatch| over 5 corners × 3 supplies × 3 Vctrl: 0.1 % on both.

Transient, ideal drive, t_rst 200 ps (`cp_tran_real_cc20.txt`, `cp_tran_pex.txt`):

| Vctrl | static Q(0) sch / pex | spur sch / pex | gain mismatch ±1 ns sch / pex |
|---|---|---|---|
| 0.34 V | −2.20 / −2.33 fC | −74.0 / −73.5 dBc | +0.28 / +0.31 % |
| 0.60 V | −1.38 / −1.38 fC | −78.1 / −78.1 dBc | −0.06 / −0.13 % |
| 0.93 V | −0.73 / −0.48 fC | −83.6 / −87.2 dBc | −0.65 / −0.88 % |

`xschem/gen/sim_check.py cp cppex` (tt, 1.2 V, 20 °C, Vctrl 0.6 V): UP / DN current 204.08 / 204.03 µA on the
xschem sheet, 204.37 / 204.31 µA on the extraction; pb 0.7735 / 0.7734 V.

Replica loop, Middlebrook (`sim/cp/results/osc_check_layout.txt`):

| condition | sch: A0, f_u, PM | pex: A0, f_u, PM |
|---|---|---|
| tt 1.2 V, Vctrl 0.60 | 78.4 dB, 8.9 MHz, 81.7° | 78.2 dB, 7.9 MHz, 75.2° |
| ss 1.16 V, Vctrl 0.65 | 85.2 dB, 15.0 MHz, 55.6° | 85.2 dB, 12.6 MHz, 47.1° |
| ff 1.23 V, Vctrl 0.34 | 72.4 dB, 4.5 MHz, 91.4° | 72.4 dB, 4.5 MHz, 88.2° |
| ss 1.16 V, Vctrl 0.93 | 75.2 dB, 6.0 MHz, 84.6° | 75.3 dB, 6.0 MHz, 79.5° |

Notes on the decks: magic names each rppd body as a node with only capacitors on it; `cplib.float_ties` ties such
nodes to vss through 1 TΩ so the operating point is not singular. The first schematic `cp_dc` run of the day printed "singular" warnings for every corner; a rerun (tt, 3 supplies)
is clean and gives the same currents, and the extraction's runs are clean.
