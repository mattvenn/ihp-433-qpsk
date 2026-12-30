# Fine tuning leg: layout notes

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

Layout by Claude (Anthropic's AI model, in Claude Code): first cut 2026-12-29, compact relayout 2026-12-30 after
Matt's review, both for Matt to review. Generator `layout/gen/fine_leg.py` (helpers `layout/gen/biaslay.py`, the
same scheme as bias B, not changed), cell `fine_leg`. No schematic change.

## Matt's review (2026-12-29) and what was done
Matt: "very empty; no reason found in the notes (no matching rule, no dummies): squeeze it together."

There was no reason for the space. The first cut kept a channel of Metal4 signal columns at the left, a vertical
resistor standing beside the devices, the three MOS bands stacked on top of each other and the supply straps in a
second channel at the right; the small NMOS bands (1 and 2 fingers) left most of each row empty. The relayout
(Claude, 2026-12-30):
- **Two rows.** Top: the PMOS row, then FM1 (N0), then FND + FNO (N1), all on one baseline. Bottom: the resistor
  lying horizontal (the PyCell offers only a vertical body, so its instance is rotated 90°). The block's width is
  now set by the resistor: 14 µm of body plus its heads, 15.2 µm.
- **Metal4 columns over the devices**, not in channels beside them (this block has no matching rule and no
  "no metal over the gates" rule). Each column only has via3 where its own net's Metal3 track crosses it.
- **Metal3 track heights shared between bands** so that one net keeps one height across the row: fd joins the PMOS
  row and FM1's drain on one track, fm joins FPC's drain and FND's drain on one track. fd, fm and fs columns are now
  short stubs.
- Kept: the pins where they were (vctrl bottom left, vg bottom right, vdd and vss at the top) and two cuts on every
  via drawn here.

Spacings kept for a reason: the NWell edge around the PMOS row (0.4 µm past its n+ tap rail) and 0.7 µm from the
NWell edge to FM1's activ (NWell to n+ activ and to the p+ tap); 1.7 µm between the resistor and the device row,
for FM1's gate head (0.7 µm under the activ) and the vctrl Metal2 bus under it. The first DRC run found one
violation (Metal1 space 0.17 µm between FM1's drain strip and FND's drain pad, M1.b 0.18 µm), fixed by moving N1
0.1 µm to the right.

| | first cut (2026-12-29) | compact (2026-12-30) |
|---|---|---|
| Outline | 26.98 × 18.56 µm = 501 µm² | **16.81 × 5.60 µm = 94 µm²** (−81 %) |
| KLayout DRC (no density) | 0 violations | 0 violations |
| KLayout LVS | match, no property errors | match, no property errors (rotated rppd extracts as w 0.5 µm, l 14 µm) |
| Mutation test | FPC drain on vg: FAIL; FM1 L 0.6 µm: FAIL | FM1's drain on fm instead of fd: FAIL; FM1 L 0.5 → 0.6 µm: FAIL |
| magic C-only extraction | 15 devices, 27 C (31.4 fF); no "shorted" | 15 devices, 26 C (20.2 fF); no "shorted" |
| Mirror pole (tt, vg 0.28 V) | 266 MHz (schematic 447 MHz) | 316 MHz |

The net mutant changed for the relayout: FPC's drain on vg no longer routes (vg's track height is fs's in N0), so
the mutant moves FM1's drain from fd to fm instead, a real topology change.

## Run commands
```
tools/osic-mac klayout -b -r layout/gen/fine_leg.py          # layout/fine_leg.gds + layout/ref/fine_leg.spice
tools/osic-mac layout/drc.sh layout/fine_leg.gds fine_leg build/fine_relayout/drc
tools/osic-mac layout/gen/bias_lvs.sh layout/fine_leg.gds layout/ref/fine_leg.spice fine_leg build/fine_relayout/lvs
tools/osic-mac klayout -b -r layout/gen/fine_leg.py -rd mutant=net -rd out=build/fine_relayout/mut_net.gds   # or size
tools/osic-mac layout/gen/bias_lvs.sh build/fine_relayout/mut_net.gds layout/ref/fine_leg.spice fine_leg build/fine_relayout/lvs_mut_net
tools/osic-mac layout/pex.sh layout/fine_leg.gds fine_leg layout/ref/fine_leg.spice build/fine_relayout/pex_rc.spice
cp build/pex_fine_leg/c/fine_leg_c.spice layout/pex/fine_leg.spice
tools/osic-mac python3 layout/gen/biaspex.py layout/pex/fine_leg.spice build/fine_leg/fine_leg_bodies.json
tools/osic-mac python3 sim/fine/fine_leg_full.py 14 --block sch      # and --block pex, --block bench
tools/osic-mac klayout -zz -rd gds=layout/fine_leg.gds -rd png=build/fine_relayout/fine_leg_new.png -rd w=1400 -r tools/render_gds.py
```
All of these run in seconds (DRC about 30 s). The mutant runs no longer overwrite the resistor-body sidecar
(`build/fine_leg/fine_leg_bodies.json`): the size mutant moves the resistor by 0.1 µm, and biaspex.py then found
no body to fold.

## Layout choices for Matt to review
- Top row, left to right: PMOS band = FPD (10 fingers) and FPC (1 finger) in one 11-finger row sharing
  diffusions, FPC at the right end next to the NMOS; N0 = FM1 (gate Vctrl from below); N1 = FND + FNO sharing their
  vss diffusion (gates fm). N0 and N1 share one p+ tap rail. No dummies (no matching rule for this block).
- Bottom row: FR (rppd 0.5 × 14 µm) horizontal, fs head at the left, vss head at the right under the vss strap.
- Metal3 track heights: Y1 vdd (PMOS) and vss (N1); Y2 fd (PMOS + FM1); Y3 fm (FPC + FND); Y4 fs (FM1) and vg
  (FNO). fs runs on Metal3 over the resistor body to a short column at the PMOS row's right end.
- **Vctrl enters on a Metal4 column at the left edge, vg leaves on one at the right edge**, pins at the bottom edge;
  vdd as a 2 µm Metal4 strap over the PMOS row and vss as a 1.6 µm strap over N1, pins at the top. Vctrl's Metal2 bus
  runs 0.5 µm under the PMOS row's activ for about 12 µm to reach the left edge: vctrl's extracted C rises from 1.8 to
  2.6 fF (0.7 fF of it to vdd, 0.4 fF to fd), nothing against the loop filter's 10 pF. Moving the vctrl pin next to
  FM1 (bottom, about 3 µm from vg) would shorten it; left as it was so the pins stay where the first cut had them.

## Bench, schematic against extraction (`sim/fine/fine_leg_full.py`, 27 °C, 1.2 V)
Results: compact layout `sim/fine/results/fine_leg_full_layout_compact.txt`; first cut
`sim/fine/results/fine_leg_full_layout.txt`.

| corner, vg | Kvco mid, MHz/V (schematic / first cut / compact) | range, MHz | Vctrl window |
|---|---|---|---|
| tt, 0.15 V | 41.7 / 41.7 / 41.7 | 16.3 | 0.45-0.85 V |
| ss, 0.15 V | 40.0 / 40.0 / 40.0 | 15.6 | 0.53-0.93 V |
| ff, 0.28 V | 48.0 / 48.0 / 48.0 | 18.6 | 0.34-0.74 V |

All six corner / vg rows (Vctrl window, I_out, Kvco, range, M1 VDS) are identical to the printed digit on the
schematic and both extractions. AC (tt, vg 0.28 V): −3 dB at 447 MHz on the schematic, 266 MHz on the first cut's
extraction and **316 MHz on the compact one** (less wiring on fd and fm: total extracted C 31.4 → 20.2 fF); about
0.2° of lag at a 1 MHz loop bandwidth either way.

Pictures: `build/fine_relayout/fine_leg_old.png` (first cut, from git HEAD), `build/fine_relayout/fine_leg_new.png`,
and `build/fine_relayout/fine_leg_new_same_scale.png` (the compact cell at the old picture's scale).
