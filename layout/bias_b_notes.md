# Bias reference B: layout notes (first cut)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

First cut by Claude (Anthropic's AI model, in Claude Code), 2026-12-29, for Matt to review. Generator
`layout/gen/bias_b.py` (helpers and routing scheme in `layout/gen/biaslay.py`), cell `bias_b`, `layout/bias_b.gds`.

## Summary

| | Result |
|---|---|
| Area | 94.56 × 74.17 µm = 7014 µm² (v2, tracks off the matched gates; v1 was 94.56 × 63.92 = 6044 µm²); about 40 % empty, see "Area" |
| KLayout DRC (no density) | 0 violations |
| KLayout LVS | match, no property errors (resistor segments compared one by one) |
| Mutation test | MS5 gate on n1 instead of yc: FAIL; MA L 1.0 → 1.2 µm: FAIL (property mismatch) |
| magic C-only extraction | `layout/pex/bias_b.spice`, 120 devices, 203 C (560 fF; v1 205 C, 550 fF); no "shorted" warnings |
| Metal over the matched gates | none at all: 0 µm² of Metal1-4 on each of the 73 L = 4 µm gates (`layout/gen/bias_gatecheck.py`; v1 had 1.2-4.8 µm² of Metal3 per gate) |
| `sim/bias/ref_b_corners.py` | schematic and extraction agree to 0.01 µA; start-up passes at every corner in both |
| `xschem/gen/sim_check.py dacpex` | bias B + fine leg extracted, DAC sheet: 193.694 µA into vg against 193.693 (schematic) |

## Run commands
```
tools/osic-mac python3 xschem/gen/blocks.py                        # schematics (bias_ref_b has the layout's segments)
tools/osic-mac python3 xschem/gen/check.py --no-mutants            # writes build/xschem/bias_ref_b.spice
tools/osic-mac klayout -b -r layout/gen/bias_b.py                  # layout/bias_b.gds + layout/ref/bias_b.spice
tools/osic-mac layout/drc.sh layout/bias_b.gds bias_b              # --mp=2; about 45 s
tools/osic-mac layout/gen/bias_lvs.sh layout/bias_b.gds layout/ref/bias_b.spice bias_b build/bias_b/lvs   # about 3 s
tools/osic-mac klayout -b -r layout/gen/bias_b.py -rd mutant=gate -rd out=build/bias_b/mut_gate.gds   # or mutant=size
tools/osic-mac layout/pex.sh layout/bias_b.gds bias_b layout/ref/bias_b.spice build/bias_b/pex_rc.spice  # a few s
cp build/pex_bias_b/c/bias_b_c.spice layout/pex/bias_b.spice
tools/osic-mac python3 layout/gen/biaspex.py layout/pex/bias_b.spice build/bias_b/bias_b_bodies.json
MAXPAR=2 tools/osic-mac python3 sim/bias/ref_b_corners.py --ctat 12     # bench netlist (RC one 175 um piece)
MAXPAR=2 tools/osic-mac python3 sim/bias/ref_b_corners.py --block sch   # xschem sheet; about 1-2 min each
MAXPAR=2 tools/osic-mac python3 sim/bias/ref_b_corners.py --block pex   # extraction
tools/osic-mac python3 xschem/gen/sim_check.py dac dacpex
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
- Resistors: all 19 segments vertical, same orientation, 1.4 µm pitch, order D [B A B B A B A B] B [B A B A B B A B] D
  (A = R1, B = RC), symmetric about the middle segment, so both centroids are at the centre. Joints on Metal3 tracks
  above and below the heads; no metal over the bodies. p+ substrate tap rails above and below the array.
- MA (10 × 2/1) and MB (10 × 2/0.5) as two multi-finger devices with shared diffusions, no dummies. Start-up devices
  MS2, MS5 (2 fingers), MS3, MS6 as separate small devices, gate contacted beside the device through a poly bar.
  MS1 / MS4 (0.15 / 40 µm) as single long devices at the top of the n-well.
- Routing: every source / drain lands on a horizontal Metal3 track over its row (two-cut via1 + via2); gates on
  horizontal Metal2 buses above / below the row; all signal nets on vertical Metal4 columns in a 12 µm channel at
  the left edge (Metal3 only horizontal, Metal4 only vertical); vdd and vss as 2 µm Metal4 straps at the right edge.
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
7014 µm² (v1 6044 µm²). The PMOS array (75 µm wide) sets the width; the NMOS rows, start-up devices and resistors under it use
about half of it, so about 40 % of the box is empty. Folding the resistors and NMOS side by side would bring it to
about 4000 µm². Parked for the floorplan (too early to optimise).

## Benches, schematic against extraction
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
- Monte Carlo (`sim/bias/ref_b_mc.py`): too long for this pass.
- Antenna and density not checked.
