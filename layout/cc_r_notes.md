# Cc_r: layout notes

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

Cc_r is the replica amplifier's compensation capacitor in the charge pump, between cz_r (Rz_r's far end) and pb.
Layout by Claude (Anthropic's AI model, in Claude Code), 2026-12-30, for Matt to review. Generator
`layout/gen/cc_r.py` (helpers `layout/gen/pfdcp_lib.py`), its own cell `cc_r` (ports cz_r, pb, vss), not merged
into charge_pump.

**Device (Matt, 2026-12-30):** NMOS capacitor `sg13_lv_nmos`, gate on pb, source / drain on cz_r, body on vss,
4 800 µm² of gate, about 20 pF at ss and 51 pF at ff (pb sits at 0.69 / 0.78 / 0.85 V at ss / tt / ff).
**Decision (Matt, 2026-12-30): 10 µm fingers, 240 × 10 / 2 µm (shape `strip10`, now the default).** The replica
loop's phase margin at the worst corner (ss 1.16 V 40 °C, Vctrl 0.65 V, extracted charge pump and extracted cc_r)
is 60.4° with 10 µm fingers against 55.7° with 5 µm (480 × 5 / 2 µm): half the rows, so less pb wiring and less
source / drain junction on cz_r. Swapped in on 2026-12-30: `layout/cc_r.gds`, `layout/ref/cc_r.spice`,
`layout/pex/cc_r.spice` (the generator now writes to `layout/` by default; XOR clean against the strip10 GDS the
first cut left in `build/cp_relayout/`). For benches: `osc_check.py --ccr-mos 10,2,240`.

| | Result |
|---|---|
| Outline (shape `strip10`, the default since 2026-12-30) | **193.74 × 41.48 µm = 8 036 µm²** (5 µm `strip`: 193.74 × 50.12 µm = 9 710 µm²) |
| KLayout DRC (design rule check, no density, `--mp=2`) | 0 violations (strip10, rechecked after the swap-in) |
| KLayout LVS (layout versus schematic) | match, 0 warnings, 0 errors (reference: one device, W 2 400 µm, L 2 µm) |
| Mutation tests | one unit 20 → 21 fingers: FAIL; one unit's gate pb → vss: FAIL (both as they should) |
| magic C-only extraction | `layout/pex/cc_r.spice`, 240 devices, 848 fF of wiring capacitance (cz_r 271, pb 779, vss 647 fF per port node), no "shorted"; 240 "device missing 1 terminal" notes, one per finger (source and drain are both cz_r: expected for a MOS capacitor) |
| Replica loop with it (charge pump v2 extraction, ss 1.16 V 40 °C Vctrl 0.65 V) | **PM (phase margin) 60.4° with strip10**; 55.7°, f_u 10.0 MHz with 5 µm strip; 59.1° with Cc_r as one 5 µm ideal device line (`sim/cp/results/osc_check_cp_v2.txt`) |

## Layout
- Rows of 20-finger units, each finger 5 / 2 µm (the schematic's W and L). Every source / drain strip goes down to
  a cz_r Metal3 track below its row, the gates are joined by a poly bar above the row and taken up to a pb Metal3
  track, and a ptap strip (vss) runs along the top of each row.
- Metal4 straps cross every row: vss, cz_r, pb at the left end, in the middle and at the right end (9 straps, via3
  at each crossing). Pins (Metal4, labelled) at the straps' bottom ends: vss and cz_r on the first strap of each, pb
  on the middle one.
- No matching rule applies (one device, a capacitor), so there are no dummies.

## Shape options (DRC 0 and LVS match on `strip` and `strip10`; the square shapes generated only, not checked)
| shape (`-rd shape=`) | rows × units × fingers | outline | area | note |
|---|---|---|---|---|
| strip | 6 × 4 × 20, 5 µm | 193.74 × 50.12 µm | 9 710 µm² | sits along the charge pump's top edge (246.82 µm wide), pins facing its cz_r / pb ports |
| square | 12 × 2 × 20, 5 µm | 96.78 × 99.08 µm | 9 589 µm² | near square |
| **strip10** (default, Matt's choice) | 3 × 4 × 20, 10 µm | 193.74 × 41.48 µm | 8 036 µm² | 240 × 10 / 2 µm: the same W and L in total, half the rows. PM 60.4° at the worst corner |
| square10 | 6 × 2 × 20, 10 µm | 96.78 × 81.80 µm | 7 917 µm² | |

The 10 µm-finger shapes save about 17 % of the area and have less wiring per µm² of gate. LVS matches them against
the same reference (KLayout adds up parallel devices), but the schematic and the benches use 5 µm × 480, and a
10 µm finger's capacitance per µm² is not quite the same (A0 79.0 against 79.8 dB at ss): changing it is Matt's call.
A strip of 5 rows × 4 units × 24 fingers would be about 232 µm wide and about 42 µm high, closer to the charge
pump's width (not generated).

## Why the extracted cell costs about 3° at the worst corner
| Cc_r in the replica loop (ss 1.16 V 40 °C Vctrl 0.65 V) | PM | f_u |
|---|---|---|
| one ideal device line, 5 / 2 µm m 480 | 59.1° | 9.4 MHz |
| extracted cc_r | 55.7° | 10.0 MHz |
| extracted, without the pb-vss wiring capacitance | 57.0° | 10.0 MHz |
| extracted, without the source / drain junction area | 57.9° | 9.4 MHz |

Both parasitics are on nodes of the replica loop: 0.7 pF more on pb (the replica amplifier's output) and the
junction capacitance of 461 µm² of n+ diffusion on cz_r. Both scale with the number of rows, which is why strip10
does better.

## Run commands (wall times on the Mac)
```
tools/osic-mac klayout -b -r layout/gen/cc_r.py                         # 5 s: layout/cc_r.gds, layout/ref/cc_r.spice (strip10)
tools/osic-mac build/cp_layout/drc.sh layout/cc_r.gds cc_r build/pfd_relayout/v2/drc_cc_r          # 46 s
tools/osic-mac layout/lvs.sh layout/cc_r.gds layout/ref/cc_r.spice cc_r build/pfd_relayout/v2/lvs_cc_r
tools/osic-mac klayout -b -r layout/gen/cc_r.py -rd mut=size -rd ref=0 -rd out=build/pfd_relayout/v2/cc_r_mut_size.gds   # or mut=swap
tools/osic-mac layout/gen/pfdcp_pex.sh layout/cc_r.gds cc_r                # layout/pex/cc_r.spice
tools/osic-mac python3 sim/cp/osc_check.py --pex --corner ss --vdd 1.16 --vctrl 0.65 --temp 40 --ccr-pex layout/pex/cc_r.spice
```
`--ccr-pex` (new, 2026-12-30) puts the extracted cc_r subcircuit in place of Cc_r in `osc_check.py --pex`.

## Open (at the time of writing)
- Where cc_r sits in the floorplan (along the charge pump's top edge is the intent of the strip shape).
- 5 µm or 10 µm fingers: decided, 10 µm (Matt, 2026-12-30).
- The schematic sheet and the benches still draw Cc_r as 5 µm × 480 (LVS matches either way: KLayout adds up the
  parallel devices); `--ccr-mos 10,2,240` simulates the laid-out fingers.
