# Fine tuning leg: layout notes (first cut)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

First cut by Claude (Anthropic's AI model, in Claude Code), 2026-12-29, for Matt to review. Generator
`layout/gen/fine_leg.py` (helpers `layout/gen/biaslay.py`, the same scheme as bias B), cell `fine_leg`.

| | Result |
|---|---|
| Area | 26.98 × 18.56 µm = 501 µm² |
| KLayout DRC (no density) | 0 violations |
| KLayout LVS | match, no property errors |
| Mutation test | FPC drain on vg instead of fm: FAIL; FM1 L 0.5 → 0.6 µm: FAIL. (A first mutant, swapping FND's and FNO's drains, passed: with both gates on fm the two circuits are the same, so it was no test.) |
| magic C-only extraction | `layout/pex/fine_leg.spice`, 15 devices, 27 C (32 fF); no "shorted" warnings |
| `sim/fine/fine_leg_full.py` | DC identical on schematic and extraction; mirror pole 447 → 266 MHz |

No schematic change.

## Run commands
```
tools/osic-mac klayout -b -r layout/gen/fine_leg.py          # layout/fine_leg.gds + layout/ref/fine_leg.spice
tools/osic-mac layout/drc.sh layout/fine_leg.gds fine_leg
tools/osic-mac layout/gen/bias_lvs.sh layout/fine_leg.gds layout/ref/fine_leg.spice fine_leg build/fine_leg/lvs
tools/osic-mac klayout -b -r layout/gen/fine_leg.py -rd mutant=net -rd out=build/fine_leg/mut_net.gds   # or size
tools/osic-mac layout/pex.sh layout/fine_leg.gds fine_leg layout/ref/fine_leg.spice build/fine_leg/pex_rc.spice
cp build/pex_fine_leg/c/fine_leg_c.spice layout/pex/fine_leg.spice
tools/osic-mac python3 layout/gen/biaspex.py layout/pex/fine_leg.spice build/fine_leg/fine_leg_bodies.json
tools/osic-mac python3 sim/fine/fine_leg_full.py 14 --block sch      # and --block pex, --block bench
```
All of these run in seconds (DRC about 40 s).

## Layout choices for Matt to review
- Rows: FR (rppd 0.5 × 14 µm, vertical) at the left; NMOS band N0 = FM1 (gate Vctrl from below); band N1 = FND + FNO
  sharing their vss diffusion (gates fm); PMOS band = FPD (10 fingers) and FPC (1 finger) in one 11-finger row
  sharing diffusions, FPC at the right end. No dummies (no matching rule for this block).
- **Vctrl enters on a Metal4 column at the left edge, vg leaves on one at the right edge** (opposite sides); pins at
  the bottom edge. vdd and vss as 2 µm Metal4 straps at the right, pins at the top.
- Routing as bias B: Metal3 tracks over the rows, Metal2 gate buses, Metal4 columns; two cuts on every via drawn
  here. The PMOS row's Metal3 tracks and Metal2 bus run over FR's body on their way to the left columns.
- Vctrl's Metal2 bus runs under FM1 only; the nets beside Vctrl in the channel are fd, fm and fs (this block's own).

## Bench, schematic against extraction (`sim/fine/fine_leg_full.py`, 27 °C, 1.2 V; `sim/fine/results/fine_leg_full_layout.txt`)

| corner, vg | Kvco mid, MHz/V (bench / schematic / extraction) | range, MHz | Vctrl window |
|---|---|---|---|
| tt, 0.15 V | 41.7 / 41.7 / 41.7 | 16.3 | 0.45-0.85 V |
| ss, 0.15 V | 40.0 / 40.0 / 40.0 | 15.6 | 0.53-0.93 V |
| ff, 0.28 V | 48.0 / 48.0 / 48.0 | 18.6 | 0.34-0.74 V |

All six corner / vg rows are identical to the printed digit. AC (tt, vg 0.28 V): −3 dB at 447 MHz on the schematic,
**266 MHz on the extraction** (wiring capacitance on fd and fm): 0.2° of lag at a 1 MHz loop bandwidth instead of 0.1°.
