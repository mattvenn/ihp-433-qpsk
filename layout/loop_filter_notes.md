# Loop filter layout: first cut

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

First cut by the AI (Claude, Anthropic's AI model, in Claude Code), 2026-12-29, from `docs/handoff_layout.md`. Matt
reviews it. Cell `loop_filter`, `layout/loop_filter.gds`, generator `layout/gen/loop_filter.py`.

## Circuit
- C2 = 6 × sg13_lv_nmos 2 / 5 µm (gate vctrl), C1 = 81 × the same unit (gate vc1), R1 = rppd 0.5 × 123 µm from vctrl
  to vc1. Every source, drain and body on vss (the charge pump's ground). Ports: vctrl, vss.
- **Schematic change:** R1 was an ideal 64 kΩ marked "PENDING"; it is now the rppd 0.5 × 123 µm Matt chose (STATUS
  0t). Changed in `xschem/gen/analog.py` `loop_filter()` (and its hand reference `ref_lf()` in `xschem/gen/check.py`);
  `xschem/loop_filter.sch` regenerated on its own (not the whole of `blocks.py`). check.py: loop_filter MATCH.

## Area
- 165.16 × 13.16 µm = 2174 µm² (gate area 870 µm², 40 % of the cell). Long and thin: see "Choices" below.

## Layout choices for Matt to review
- **Unit array:** three Activ rows (W = 2 µm each) crossed by 29 gate-poly fingers 5 µm wide, so each finger is three
  2 / 5 µm units: 29 × 3 = 87 = 81 + 6. Every unit has the same W, L, orientation and neighbours, and C2 is built from
  C1's unit (`docs/layout_constraints.md`). 0.5 µm of diffusion between fingers (one contacted strip).
- **C2 at the left end (fingers 0-1), not common centroid** (Matt: optional). The gradient over 160 µm is far below the
  10 % ratio error that costs 1.5° of margin. A centred C2 would need its gate contacts off the shared gap buses.
- **Gate buses:** the gate contacts sit in the two gaps between the rows (14 contacts per finger per gap), each gap with
  a Metal1 bus: vctrl over fingers 0-1, vc1 over the rest. A Metal1 bar at the left joins the vctrl buses and R1's
  left end; one at the right joins the vc1 buses and a Metal1 wire from R1's right end. vctrl and vc1 come within 0.6 µm
  of each other only at the bus split (0.4 fF between them in the extraction, across R1: harmless).
- **R1:** one straight rppd (PDK pcell, rotated) under the rows, so no series split. Its pcell head contacts are the
  pcell's own (one bar contact each end).
- **Shielding:** a Metal2 ground plate over the rows, the gaps (the vc1 / vctrl buses) and R1, and a Metal3 ground plate
  over the whole cell. The Metal3 plate also covers the left vctrl bar and the vctrl pin, and gives the top level a vss
  landing anywhere. Metal4 is left free for routing over the block. Nothing else crosses vctrl or vc1.
- **Substrate:** a p+ tap strip between R1 and the rows, and a p+ guard ring all round (its top side is row C's tap).
  The left side of the ring has no Metal2 (the vctrl pin crosses it on Metal2); it connects through its Metal1.
- **Pins:** vctrl on Metal2 at the left edge (mid-height); vss on Metal2 and Metal3 at the right edge (full height).
  Put the charge-pump output and the fine leg near the left edge.
- **Aspect:** the single straight rppd (123 µm) set the 160 µm length. If the floorplan wants it squarer, split the
  array into two stacks of rows and R1 into two series 61.5 µm segments (that needs the schematic split too).

## Checks (run from the repo root)
| Check | Command | Result | Wall time |
|---|---|---|---|
| Generate | `tools/osic-mac klayout -b -r layout/gen/loop_filter.py` | 165.16 × 13.16 µm | about 5 s |
| LVS reference | `tools/osic-mac python3 layout/gen/loop_filter_ref.py` (xschem netlist → `layout/ref/loop_filter.spice`) | 3 devices | about 2 s |
| KLayout DRC, no density, `--mp=2` | `run_drc.py --path=layout/loop_filter.gds --topcell=loop_filter --no_density --mp=2` (`layout/drc.sh` has `--mp=4` hard-coded) | **0 violations** | 27 s |
| KLayout LVS | `tools/osic-mac layout/lvs.sh layout/loop_filter.gds layout/ref/loop_filter.spice loop_filter build/loop_filter/lvs` | **match**, 0 warnings; layout W = 12 / 162 µm, L = 5 µm, rppd w 0.5 l 123 b 0: no property mismatch | 2 s |
| Mutation | `klayout -b -r layout/gen/loop_filter.py -rd mutate=1 -rd out=build/loop_filter/mutant.gds`, then LVS | bus split moved one finger (C2 9 units, C1 78): **FAIL (netlists do not match)**, as it should | 2 s |
| magic extraction, C only | `tools/osic-mac layout/gen/loop_filter_pex.sh` → `layout/pex/loop_filter.spice` | no "shorted" warnings; 87 "device missing 1 terminal; connecting remainder to node vss" (source = drain = vss on every MOS cap: benign) | about 1 s |

- magic gives R1's poly body its own node (19.7 fF to substrate, 0.64 fF to vc1, 0.08 fF to vctrl) and leaves it out
  of the rppd line; `loop_filter_pex.sh` lumps each body cap half onto each end of R1 (a pi model) instead of leaving a
  floating node.
- **Added capacitance (extraction):** vctrl +25.4 fF to vss (15.6 fF wiring + 9.8 fF of R1's body), vc1 +202 fF to
  vss (192 fF wiring and gate poly over field + 9.8 fF of R1's body), 0.4 fF vctrl-vc1. That is +3.6 % on C2 and
  +2.1 % on C1 (C1 / C2 moves 1.5 %).

## Bench: schematic against extraction
`tools/osic-mac python3 sim/lf/lf_block.py` (new; result in `sim/lf/results/lf_block.txt`). AC impedance from vctrl to
vss, 10 kHz-100 MHz, Vctrl 0.64 V, 27 °C; C1, C2, R and a leakage conductance G fitted to it; bandwidth and phase
margin from the simulated Z itself in the open loop of `model/pll_model.py` / `lf_cscale.py` (Icp 178 µA, Kvco
41.3 MHz/V, N 69.43). Corners: MOS tt / ss / ff with rppd typ / wcs (R high) / bcs (R low).

| Corner | View | C1 pF | C2 pF | R kΩ | zero kHz | pole MHz | bandwidth MHz | phase margin ° |
|---|---|---|---|---|---|---|---|---|
| tt | schematic | 9.542 | 0.720 | 62.40 | 267.3 | 3.810 | 0.984 | 60.47 |
| tt | extraction | 9.741 | 0.746 | 62.41 | 261.8 | 3.682 | 0.980 | 60.28 |
| ss / R high | schematic | 9.223 | 0.691 | 72.90 | 236.7 | 3.398 | 1.113 | 59.86 |
| ss / R high | extraction | 9.424 | 0.716 | 72.90 | 231.7 | 3.279 | 1.108 | 59.52 |
| ff / R low | schematic | 9.696 | 0.750 | 53.03 | 309.5 | 4.314 | 0.866 | 59.67 |
| ff / R low | extraction | 9.890 | 0.775 | 53.04 | 303.4 | 4.174 | 0.862 | 59.62 |

- The layout costs 3-5 kHz of bandwidth and 0.05-0.34° of phase margin. The fit's worst error is 0.4-1.9 %. The
  leakage conductance G (25 / 98 / 373 nS at ss / tt / ff) is the same in both views (same devices).
- The device-level benches (`lf_moscap.py`, `lf_res.py`, `lf_spur.py`, `lf_cscale.py`, `lf_rscale.py`) characterise
  the device models or use ideal values. They take no netlist, so they have no extraction path; the layout does not
  change their inputs (same devices, same gate area for the leakage spur).

## Not done / open
- magic DRC not run (KLayout only, as in the handoff). Antenna: not checked (870 µm² of gate on short Metal1 / Metal2,
  so the ratio is tiny).
- No RC extraction (C only, as asked). R1's distributed RC (62.5 kΩ × 20 fF, about 130 MHz) is lumped as a pi.
- Substrate coupling is not modelled by magic: the guard ring and the ground plates are the protection.
