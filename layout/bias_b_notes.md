# Bias reference B: layout notes

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

First cut by Claude (Anthropic's AI model, in Claude Code), 2026-12-29, for Matt to review; re-laid out by Claude
2026-12-30 after Matt's review (v3, see "Matt's review and v3"). Generator `layout/gen/bias_b.py` (helpers and routing
scheme in `layout/gen/biaslay.py`), cell `bias_b`, `layout/bias_b.gds`.

## v4: the charge pump's outputs icp_ref and hv_ref (Claude, 2026-12-30)

Re-laid out by Claude (Anthropic's AI model, in Claude Code) after Matt's schematic change of the same day
(`docs/cp_results.md` Result 8): bias B gets two more outputs of 2/4 µm PMOS finger pairs, icp_ref (9 PTAT + 9 CTAT
fingers, about 18 µA, to the charge pump's MNR) and hv_ref (8 + 8, about 16 µA, to MHR). A first cut for Matt to
review. Old GDS and extraction: `build/relayout_bias/old/`.

| | v3 | **v4** |
|---|---|---|
| Outline | 94.56 × 55.25 µm = 5 224 µm² | **118.86 × 66.19 µm = 7 867 µm²** (+51 %) |
| Ports | vdd vss vb vbb | vdd vss vb vbb **icp_ref hv_ref** |
| KLayout DRC (no density, `--mp=2`); magic DRC | 0 | 0; 0 |
| antenna (magic, flattened; KLayout) | not checked | 0; pass |
| KLayout LVS (`layout/gen/bias_lvs.sh`, segments one by one) | match | match, no property errors |
| Mutation test | | `mutant=gate`: FAIL (as it should) |
| Metal over the matched gates (`bias_gatecheck.py`) | 0 µm² on 73 gates | **0 µm² on each of 109 L = 4 µm gates** |
| magic extraction | 120 devices | 156 devices (rc deck), 293 C in the C-only deck; `biaspex.py` moved 79 caps off the 19 resistor bodies |

Schematic change for the layout (`xschem/gen/analog.py`, `xschem/gen/check.py`): MPD (PMOS dummies, all terminals on
vdd) m 6 → 8, for the wider rows' ends. `check.py --no-mutants`: bias_ref_b MATCH, 45 devices.

### PMOS array (5 rows × 9 two-finger units; A = (MCPA, MCCA) on vb, B = (MCPB, MCCB) on vbb, I on icp_ref, H on hv_ref)
| row | columns 0-3 | col 4 (centre) | columns 5-8 | ends |
|---|---|---|---|---|
| P4 (top) | B A I B | MPA (yc) | A H B A | dummies |
| P3 | I B A H | MPB (zc, diode) | H B A I | dummies |
| P2 (middle) | I A B H | I | H B A I | 13th MCPA (left), 13th MCPB (right) |
| P1 | I A B H | MP2 (n2, diode) | H A B I | dummies |
| P0 | A B H A | MP1 (n1) | B I A B | dummies |

- A and B 12 units each, I 9, H 8: the centroid of each of the four groups is at the array centre (checked by
  coordinates: every group sums to 0 in x and y). The ninth icp_ref unit is the array's centre cell.
- The core devices stay in the centre column as v3 (MP1 / MP2 / MPB / MPA), one row further apart.
- Routing as v3: no metal over the matched gates; the two new outputs are horizontal Metal3 tracks in the rows'
  channels (track order vdd, vb, vbb, icp_ref, hv_ref) and vertical Metal4 columns in the left channel up to pins
  at the top edge, beside vb and vbb.

### Benches, schematic against extraction (v4)
- `ref_b_corners.py --ctat 12 --block pex --tag _pex_v4` (`sim/bias/results/ref_b_corners_pex_v4.txt`): every current and tempco equal to v3's extraction to
  0.01-0.02 µA and 6 ppm/°C (e.g. tt 1.14 V 24.51 against 24.52 µA); start-up reaches the operating point in all 12
  cases; logs clean. The new outputs are left open in this bench.
- `sim_check.py dacpex`: 193.63 µA into vg against 193.629 (schematic); vb / vbb identical to 1 µV.
- `sim_check.py cppex` (`cppex_bias`: extracted bias B into the extracted charge pump): I_UP 196.812 against
  196.699 µA (schematic), icp_ref 0.370959 V and hv_ref 0.880547 V against 0.370959 / 0.880546 V.
- `sim/cp/cp_bias_pex.py`: icp_ref and hv_ref currents identical to the schematic (to 1 nA) at 4 corners × 4 codes.
- `ref_b_seg_null.py 12` (ring temperature null, `sim/bias/results/ref_b_seg_null_v4.txt`, 1.5 min): ring drift
  20 → 40 °C with the v4 extraction **ss +1.82, tt +1.45, ff −3.21 MHz** (v3 extraction +1.69 / +1.33 / −3.28;
  schematic now +1.66 / +1.27 / −3.43); logs clean. The null moves by at most 0.16 MHz. icp_ref / hv_ref are open in
  this bench.

### Choices for Matt to review
1. The 5-row PMOS array above (the I and H groups spread over every row and both halves).
2. The two 13th fingers at the middle row's ends, now about 48 µm off centre (v3: about 35 µm).
3. Two more MPD dummies (m 8) for the row ends.
4. icp_ref and hv_ref leave at the top-left corner beside vb / vbb. Both carry DC only, but they run to the charge
   pump's MNR / MHR gates at the top level, which is not floorplanned yet: their length and shielding is open.
5. Area +2 643 µm²: the width follows the middle row (22 gates), the height the fifth row. Parked.

## Matt's review and v3 (2026-12-30)
- **Matt (2026-12-29):** "about 40 % empty. Move the resistor array from the bottom left to the bottom right, into
  the empty space there, and shrink the block. Keep the matching (resistor interleave, PMOS array, no metal above
  Metal1 over matched gates); re-check the temperature null after."
- **Done by Claude (v3):** the resistor array now sits at the bottom right, its right edge flush with the PMOS
  array's, beside the NMOS stack (start-up NMOS, MA / MB, MN1 : MN2) instead of under it. The PMOS array moved down
  onto it. **94.56 × 74.17 µm = 7014 µm² → 94.56 × 55.25 µm = 5224 µm² (−1790 µm², −25.5 %)**; same width.
- **Matching kept, unchanged:** the resistor order and pitch, the PMOS array, the MN1 : MN2 row and every device are
  the same as v2 (only moved). Still 0 µm² of Metal1-4 on each of the 73 L = 4 µm gates
  (`bias_gatecheck.py`), and 0 µm² of Metal1-4 over the 19 resistor bodies.
- **New: a vss spine.** The stack's vss (tap rails, sources) used to run right to the vss strap on Metal3 / Metal1;
  with the resistors in the way those tracks would have crossed the resistor bodies. Instead a vertical Metal4 vss
  column (1.2 µm) between the stack and the resistors takes them, and the resistors' bottom vss track (already
  running to the vss strap) is extended left to it. nr and xc leave the resistors on bottom tracks that run under
  the stack to the left channel; the stack starts one track pitch above them.
- **What limits the shrink:**
  - width: the PMOS array (74.76 µm of 2/4 µm fingers, 17 gates in the widest row), plus the 12 µm signal channel
    and the two supply straps. Unchanged, because the array is the matching.
  - lower section height: the resistor array, 22.1 µm (y 0.9-22.9 µm: 16 µm segments, the head contacts, the Metal3 joint
    tracks above and below and a tap rail at each end). The NMOS stack beside it ends 1.2 µm lower, so it does
    not set the height.
  - the no-metal-over-matched-gates rule did not limit the move: its track channels (+2 µm per matched row) are
    in the PMOS rows (+8 µm of height, as in v2) and in the MN1 : MN2 row, which sits in the stack and has room.
  - what is still empty: the right half of the start-up and MA / MB rows, an 8 µm gap between the stack and the
    spine, and the right half of the MS1 / MS4 rows at the top. Using it would need a change to the schematic
    (shorter resistor segments, MS1 / MS4 as folded devices) or to the PMOS array; not done.
- Old (v2) GDS and extraction kept in `build/bias_relayout/bias_b_old.gds`, `build/bias_relayout/bias_b_old_pex.spice`;
  renders `build/bias_relayout/bias_b_old.png`, `build/bias_relayout/bias_b_new.png`.

## Summary

| | Result |
|---|---|
| Area | **v3: 94.56 × 55.25 µm = 5224 µm²** (resistors beside the NMOS stack); v2 94.56 × 74.17 = 7014 µm² (tracks off the matched gates); v1 94.56 × 63.92 = 6044 µm² |
| KLayout DRC (no density) | 0 violations |
| KLayout LVS | match, no property errors (resistor segments compared one by one) |
| Mutation test | MS5 gate on n1 instead of yc: FAIL; MA L 1.0 → 1.2 µm: FAIL (property mismatch); v3 rechecked |
| magic C-only extraction | `layout/pex/bias_b.spice`, 120 devices, 203 C (v3 569 fF; v2 560 fF; v1 205 C, 550 fF); no "shorted" warnings |
| Metal over the matched gates | none at all: 0 µm² of Metal1-4 on each of the 73 L = 4 µm gates (`layout/gen/bias_gatecheck.py`; v1 had 1.2-4.8 µm² of Metal3 per gate) |
| `sim/bias/ref_b_corners.py` | schematic and extraction agree to 0.01 µA; start-up passes at every corner in both; v3 extraction identical to v2 |
| `xschem/gen/sim_check.py dacpex` | bias B + fine leg extracted, DAC sheet: 193.694 µA into vg against 193.693 (schematic) |

## Run commands
```
tools/osic-mac python3 xschem/gen/blocks.py                        # schematics (bias_ref_b has the layout's segments)
tools/osic-mac python3 xschem/gen/check.py --no-mutants            # writes build/xschem/bias_ref_b.spice
tools/osic-mac klayout -b -r layout/gen/bias_b.py                  # layout/bias_b.gds + layout/ref/bias_b.spice
tools/osic-mac layout/drc.sh layout/bias_b.gds bias_b              # --mp=2 (MP=1 for 1 core); about 35-45 s
tools/osic-mac layout/gen/bias_lvs.sh layout/bias_b.gds layout/ref/bias_b.spice bias_b build/bias_b/lvs   # about 3 s
tools/osic-mac klayout -b -r layout/gen/bias_b.py -rd mutant=gate -rd out=build/bias_b/mut_gate.gds   # or mutant=size
tools/osic-mac layout/pex.sh layout/bias_b.gds bias_b layout/ref/bias_b.spice build/bias_b/pex_rc.spice  # a few s
cp build/pex_bias_b/c/bias_b_c.spice layout/pex/bias_b.spice
tools/osic-mac python3 layout/gen/biaspex.py layout/pex/bias_b.spice build/bias_b/bias_b_bodies.json
MAXPAR=2 tools/osic-mac python3 sim/bias/ref_b_corners.py --ctat 12     # bench netlist (RC one 175 um piece)
MAXPAR=2 tools/osic-mac python3 sim/bias/ref_b_corners.py --block sch   # xschem sheet; about 1-2 min each
MAXPAR=2 tools/osic-mac python3 sim/bias/ref_b_corners.py --block pex   # extraction
tools/osic-mac python3 xschem/gen/sim_check.py dac dacpex
tools/osic-mac klayout -b -r layout/gen/bias_gatecheck.py            # metal over the 73 matched gates (all 0)
```
- LVS uses `bias_lvs.sh` = `layout/lvs.sh` plus `--no_series_res`: the layout labels the resistor joints (r1_1 ...,
  rc_1 ...), so each 16 µm segment is compared with its schematic segment.
- `biaspex.py`: magic reports each rppd body as its own node that no device line touches (ngspice's operating point
  was singular). It moves each body's caps half onto each end of its resistor (a pi model).
- Dummies with every terminal on one net (RD1, RD2, MND, MPD) are dropped by KLayout's extraction, so the reference
  leaves them out (listed in its header). They are in the schematic and in the layout.

## Schematic changes (xschem/gen/analog.py `bias_ref_b`, `bias_layout_devices`; check.py `ref_bias`)
- **R1 = 6 and RC (the constraints' R2) = 11 series rppd 0.5 × 16 µm segments**, one unit for both. Lengths: R1 96 µm
  (unchanged), **RC 176 µm (was 175, +1 µm, within one unit's rounding)**. Values (tt, res_typ, 27 °C, ngspice):
  R1 48.89 → 49.59 kΩ (+1.43 %), RC 89.01 → 90.92 kΩ (+2.14 %); R1 / RC 0.5493 → 0.5455 (−0.7 %). Most of the change
  is the extra contact heads (12 and 22 instead of 2 and 2); it is the price of one unit for both, which makes the
  heads scale with the bodies as the constraint asks.
- Two dummy rppd segments (RD1, RD2) with both ends on vss.
- Dummy MOS: MND (NMOS 2/4, m = 2, all terminals vss) beside MN1 / MN2; MPD (PMOS 2/4, m = 6, all on vdd) at the
  PMOS row ends; MPDA / MPDB (PMOS 2/4, gate and source on vdd, off) whose drain diffusion is shared with the 13th
  MCPA (vb) / MCPB (vbb) finger at a row end.
- check.py applies these as intended changes to the bench reference (printed); `bias_ref_b MATCH (41 devices)`.

## Layout choices for Matt to review (not in docs/layout_constraints.md)
- **PMOS mirror and summing copies: accepted by Matt (2026-12-29), now in `docs/layout_constraints.md`.** 4 rows of 2/4 µm fingers, each a
  two-finger unit sharing its drain; A = (MCPA, MCCA) on vb, B = (MCPB, MCCB) on vbb, core units in the middle column:

  | row | columns 0-2 | col 3 (core) | columns 4-6 | ends |
  |---|---|---|---|---|
  | P3 (top) | A B A | MPA (yc) | A B A | dummy, dummy |
  | P2 | B A B | MPB (zc, diode) | B A B | dummy; 13th MCPB + half dummy at the right |
  | P1 | B A B | MP2 (n2, diode) | B A B | 13th MCPA + half dummy at the left; dummy |
  | P0 | A B A | MP1 (n1) | A B A | dummy, dummy |

  A and B are each 12 units, symmetric about the vertical axis and about the middle of the 4 rows, so the copy
  groups' centroids sit at the array centre; inside a unit the PTAT finger is on the outer side (mirrored left /
  right). The two diodes (MP2, MPB) are the two middle cells. Limits: MP1 / MP2 and MPA / MPB are single
  two-finger units, side by side vertically, not common centroid (that needs single-finger islands, more area);
  the odd 13th finger of each PTAT copy sits at a row end, about 35 µm off centre. Gradients over 20 µm should be
  small against the random mismatch; the Monte Carlo (`sim/bias/ref_b_mc.py`, not run here) is the check.
- MN1 : MN2 as D M2 M2 M1 M2 M2 D (as decided), one activ island per finger at a constant 5.38 µm pitch, every
  finger source left / drain right (same current direction), dummies with all terminals on vss.
- Resistors (bottom right since v3): all 19 segments vertical, same orientation, 1.4 µm pitch, order D [B A B B A B A B] B [B A B A B B A B] D
  (A = R1, B = RC), symmetric about the middle segment, so both centroids are at the centre. Joints on Metal3 tracks
  above and below the heads; no metal over the bodies. p+ substrate tap rails above and below the array.
- MA (10 × 2/1) and MB (10 × 2/0.5) as two multi-finger devices with shared diffusions, no dummies. Start-up devices
  MS2, MS5 (2 fingers), MS3, MS6 as separate small devices, gate contacted beside the device through a poly bar.
  MS1 / MS4 (0.15 / 40 µm) as single long devices at the top of the n-well.
- Routing: every source / drain lands on a horizontal Metal3 track over its row (two-cut via1 + via2); gates on
  horizontal Metal2 buses above / below the row; all signal nets on vertical Metal4 columns in a 12 µm channel at
  the left edge (Metal3 only horizontal, Metal4 only vertical); vdd and vss as 2 µm Metal4 straps at the right edge
  (since v3 the NMOS stack's vss lands on a Metal4 vss spine between the stack and the resistors).
  Two cuts on every via drawn here. Exceptions from the PDK cells: MS1 / MS4 (0.15 µm wide) have one contact per
  source / drain, and the rppd heads have the PDK's own contact.
- **No metal above Metal1 over the matched gates (Matt, 2026-12-29; v2).** In the 4 PMOS rows and the MN1 : MN2 row
  every source / drain strip runs up on Metal1 between the top gate pads into a channel of Metal3 tracks above the
  row, under the tap rail (`Band(..., out=True)` in `biaslay.py`). Nothing lies over any matched gate (checked:
  0 µm² of Metal1-4 on each of the 73 L = 4 µm gates, `tools/osic-mac klayout -b -r layout/gen/bias_gatecheck.py`),
  so every matched device has the same surroundings. Cost: about +2 µm per row, 5 rows, +10.25 µm of height,
  +970 µm². MA / MB, the start-up devices and the fine leg keep the tracks over their activ (not matched).
- Pins: vb and vbb on Metal4 at the top edge (left channel); vdd, vss on the Metal4 straps (pins at the top, straps
  full height for the top level to land on). Internal nets labelled (text only) for LVS and the extraction.
- Sensitive nets: all of B's nodes are inside the block; vb and vbb leave at the top-left corner, away from the
  supply straps. Nothing switches inside the block.

## Area
v3 5224 µm² (v2 7014 µm², v1 6044 µm²). v2 had the resistors under the NMOS stack, both using about half of the PMOS
array's width, so about 40 % of the box was empty; v3 puts them side by side (Matt's review, above). What limits it
now is listed in "Matt's review and v3".

## Benches, schematic against extraction
**v3 (resistors at the bottom right, 2026-12-30):** the new extraction gives the same numbers as v2 in both benches.
`ref_b_corners.py --block pex --tag _pex_v3` (`sim/bias/results/ref_b_corners_pex_v3.txt`): every current and tempco
in the table below equal to the printed 0.01 µA / 1 ppm/°C; start-up reaches the operating point in all 12 cases
(only ss 40 °C end current 27.80 against the schematic's 27.79 µA); no "singular", no "Transient op started" in the
logs. `ref_b_seg_null.py` (`sim/bias/results/ref_b_seg_null_v3.txt`): extraction ring drift 20 → 40 °C **ss +1.69,
tt +1.33, ff −3.28 MHz, the same as v2** to 0.01 MHz (schematic +1.62 / +1.26 / −3.36); logs clean. The
temperature null is unchanged by the move.

v2 (tracks off the matched gates, 2026-12-29) and v1 give the same `ref_b_corners.py` numbers to the printed
0.01 µA and 1 ppm/°C (the extraction column below is both); the null check's extraction column moved by at most
+0.02 MHz. v1's GDS and extraction are kept in `build/bias_b/bias_b_v1.gds`, `build/bias_b/bias_b_v1_pex.spice`.
`sim/bias/ref_b_corners.py` (resistors typical, 13 PTAT + 12 CTAT fingers into vb at 0.5 V, vbb also into 0.5 V in
the block runs; full table `sim/bias/results/ref_b_corners_layout.txt`):

| corner, VDD | bench (RC 175 µm, one piece) I30 / tempco | schematic (segments) | extraction |
|---|---|---|---|
| ss 1.14 V | 28.35 µA / −760 ppm/°C | 27.72 / −746 | 27.72 / −746 |
| tt 1.14 V | 25.08 / −971 | 24.52 / −960 | 24.52 / −959 |
| tt 1.26 V | 25.59 / −917 | 25.02 / −905 | 25.02 / −905 |
| ff 1.26 V | 22.33 / −1279 | 21.83 / −1272 | 21.83 / −1272 |

Start-up (10 µs and 1 ms ramps, 20 / 40 °C, ss / tt / ff): reaches the operating point in all 12 cases, schematic
and extraction (end currents equal to 0.01 µA). The segmented resistors lower the current by 2.2 % and change the
current's tempco by about 1 %. This bench's tempco is the current's, not the ring's: the ring's null is in the next
section.

### Ring temperature null with the segmented resistors (Matt accepted the segments, 2026-12-29)
`sim/bias/ref_b_seg_null.py` (new; the circuit of the bench that found the null, `sim/dac/bias_dac_ring.py` main():
bias B + inline DAC with the bit gates straight on vb, no filters, so no start-up kick on vbbf, + the ideal-source
ring; code 16, 1.2 V, resistors typical, 13 PTAT + 12 CTAT copy fingers; `sim/bias/results/ref_b_seg_null.txt`;
24 decks, 1.5 min at MAXPAR=4, logs clean). Ring drift 20 → 40 °C:

| corner | single-piece R1 / RC (bench) | segments (bench netlist) | schematic sheet | extraction (bias_b) |
|---|---|---|---|---|
| ss | +0.96 MHz (1688.2 MHz at 20 °C) | +1.62 (1663.6) | +1.62 (1663.6) | +1.69 (1663.9); v1 +1.67 |
| tt | +0.59 (1712.0) | +1.26 (1687.2) | +1.26 (1687.2) | +1.33 (1687.6); v1 +1.32 |
| ff | −4.03 (1732.2) | −3.36 (1707.4) | −3.36 (1707.4) | −3.28 (1707.9); v1 −3.28 |

The single-piece column reproduces the 2026-12-15 null (`sim/dac/results/bias_dac_ring_code16.txt`) exactly. The
segments shift every corner's drift by +0.66 to +0.67 MHz (more PTAT-like, as R1 / RC fell 0.7 %), and the ring is
about 25 MHz slower at code 16 (the 2.2 % lower current). The extraction adds +0.07 to +0.08 MHz (v1: +0.05 to +0.08). The shift is under
the 1 MHz threshold, so the copy fingers were not swept; the spread across corners (ss +1.7 to ff −3.3 MHz) is
still the ff corner's, as before. Finger counts unchanged (Matt's decision).

`xschem/gen/sim_check.py` (bias B + coarse DAC code 16 + fine leg, vg 0.29 V): bench 197.89 µA, schematic 193.69,
extraction (bias B and fine leg) 193.69 µA; vbf 0.2696 / 0.2683 / 0.2683 V; vb 0.2696 / 0.2684 / 0.2684 V.

Logs: one "singular matrix" warning during gmin stepping at one operating point (schematic dc_tt, extraction dc_ff;
node rc_7 / rc_8), recovered by source stepping; those points agree with the transients' end values. No "timestep
too small".

## Not done
- v4: Monte Carlo of the new outputs (with `sim/cp/cp_bias_mc.py`'s chain) on the layout's arrangement.
- Monte Carlo (`sim/bias/ref_b_mc.py`): too long for this pass.
- Antenna and density not checked.
- v3: `xschem/gen/sim_check.py dacpex` (bias B + fine leg extracted) not rerun; the fine leg is being re-laid out at the same time.
