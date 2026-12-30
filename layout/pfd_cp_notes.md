# PFD + charge pump (pfd_cp): layout notes (v3: charge pump with the bias from bias B)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

## v3: the charge pump with the bias from bias B (Claude, 2026-12-30)

Rebuilt by Claude (Anthropic's AI model, in Claude Code) with the charge pump v3 (`layout/charge_pump_notes.md`); the
PFD is unchanged. A first cut for Matt to review.

| | v2 | **v3** |
|---|---|---|
| Area | 290.72 × 57.84 µm = 16 815 µm² | **326.68 × 100.56 µm = 32 851 µm²** |
| Ports | ref div vctrl vdd vapwr vss nb tb tb_r sb sb_r cz_r pb | ref div vctrl vdd vapwr vss **icp_ref hv_ref icp_trim0 icp_trim1** cz_r pb |
| KLayout DRC (no density, `--mp=2`); magic DRC | 0 | 0; 0 |
| antenna (magic, flattened; KLayout) | - | 0; pass |
| KLayout LVS | match | match, 0 warnings, 0 errors |
| Mutation test | | `trim` (one MNSr2 finger's source tsr0 → tsr1): FAIL (as it should) |
| magic C-only extraction | 994 devices, 918 C | 1 027 devices, 958 C, 4.47 pF; no "shorted" |

- The PFD's axis follows the switch rows' gate rows (taken from a scratch build of the charge pump), so it sits
  where it did relative to them. Routed gate wires: up 2.9 µm Metal2 + 21.6 µm Metal3, upb 3.8 + 22.6, dn 2.4 + 23.0,
  dnb 2.4 + 19.7 µm.
- **Choices for Matt to review:** the PFD at the left of the switch rows as v2; the cell is as tall as the charge
  pump (100.56 µm) and the PFD 21.32 µm, so the 44 µm-wide strip above and below the PFD is empty (about 79 µm of
  its height).

**Bench** (`cp_pfd.py --pfd latch --pinv 5 --rinv 0 --drv nov --dts 0 --corners tt --vctrl 0.6`, real bias,
trim code 2, Cc_r 30 pF ideal):

| | schematic (`--tag realbias`) | extracted pfd_cp v3 (`--pex comb --relax`) | extracted v2 (ideal sources) |
|---|---|---|---|
| static charge | −1.13 fC | **−1.21 fC** | −0.85 fC |
| reset pulse UP / DN | 312 / 312 ps | **407 / 405 ps** | 409 / 405 ps |
| y jump at switching | 30 mV | 19.6 mV | - |
| turn-off skew | −2.3 ps | −5.7 ps | −5.6 ps |

Without `--relax` the extracted run stopped at 121.05 ns of 122 ns ("timestep too small" on the trim source
vtrim1), after the measurements; with `--relax` (chgtol 1e-16, rshunt 1e14) the log is clean and the numbers agree to
0.03 fC. The reset pulse is set by the PFD's extraction (+95 ps, as v2), not by the charge pump.

Layout by Claude (Anthropic's AI model, in Claude Code): first cut 2026-12-29; the phase-frequency detector (PFD)
re-laid out 2026-12-30 after Matt's review; v2 the same day, with the PFD's reset delay removed (Matt's schematic
change, `layout/pfd_notes.md`) and the charge pump's relayout swapped in (`layout/charge_pump_notes.md`), for Matt
to review. Generator `layout/gen/pfd_cp.py`, cell `pfd_cp`: `layout/gen/pfd.py` and `layout/gen/charge_pump.py` in
one cell, the PFD's drivers wired to the switch gates as `sim/cp/cp_pfd.py` (up → MPUD, upb → MPU, dn → MNU,
dnb → MNUD). Cc_r is its own cell (`layout/cc_r_notes.md`), outside pfd_cp.

| | v2 (2026-12-30) | PFD relayout v1 (2026-12-30) | First cut (2026-12-29) |
|---|---|---|---|
| Area | **290.72 × 57.84 µm = 16 815 µm²** (PFD 870, charge pump 14 276) | 291.20 × 80.88 µm = 23 552 µm² | 304.91 × 81.10 µm = 24 728 µm² |
| KLayout DRC (no density, `--mp=2`) | 0 violations | 0 | 0 |
| KLayout LVS | match, 0 warnings, 0 errors (reference: `layout/ref/pfd.spice` + `layout/ref/charge_pump.spice` + the top cell) | the same | match |
| Mutation test | PFD last-stage and MPUr finger counts: FAIL; DN latch NAND inputs and MI2_r gate swapped: FAIL (as they should) | the same | the same |
| magic C-only extraction | `layout/pex/pfd_cp.spice`, 994 devices, 918 C (3.25 pF incl. Cc); no "shorted"; the charge pump's 16 end-dummy notes | 998 devices, 951 C (3.29 pF) | 998 devices, 770 C (3.34 pF) |
| `cp_pfd.py --pex comb`, tt, Vctrl 0.6 V | static charge −0.85 fC (schematic −1.13); reset pulse **409 ps** (schematic 311); turn-off skew −5.6 ps (schematic −2.3) | −1.02 fC; 469 ps; −4.9 ps (with the reset delay) | +0.68 fC; 504 ps; −1.5 ps |

## v2: layout
- The charge pump v2 is 23 µm lower (57.84 µm) with the same core rows, amplifier rows, straps and ports, so the
  PFD sits where it did relative to the switch rows (mirror axis at grid row 66, charge pump at row 8). The cell is
  now as high as the charge pump: the PFD (21.32 µm) fits inside its height.
- Routed gate wires as in v1: up 24.0 µm (Metal2 2.4 + Metal3 21.6), upb 26.0, dn 25.9, dnb 22.6 µm. Extracted
  switch-gate nets: up 15.4, upb 18.1, dn 13.9, dnb 16.2 fF; up-upb couple 7.3 fF, dn-dnb 6.7 fF.
- No charge-pump device moved. vdd / vss joins, pins and the ideal current sources as in v1 (below).

## v2: bench (tt, 1.2 V, 27 °C, Vctrl 0.6 V, dt 0)
`sim/cp/cp_pfd.py --pfd latch --pinv 5 --rinv 0 --drv nov --dts 0`. Only this one condition was run (5 min each);
the 9-run corner set (about 25 min) is Matt's call.

| | Q at dt 0, fC | reset pulse t_up / t_dn, ps | R bar low, ps | set pulse, ps | skew on / off, ps | gate crossings (up/upb, dn/dnb) |
|---|---|---|---|---|---|---|
| schematic, no reset delay (`cp_pfd_rinv0.json`) | −1.13 | 311 / 313 | 211 | 124 | −14.5 / −2.3 | 0.00/0.01, 1.18/1.17 V |
| schematic, cells with their own extracted parasitics (`build/pfd_relayout/cellpex/bench_rinv0.log`) | −1.02 | 361 / 363 | 244 | 141 | −11.9 / −2.8 | 0.00/0.00, 1.19/1.18 V |
| **v2, extracted (`cp_pfd_relay2_pexcomb.txt`)** | **−0.85** | **409 / 405** | **276** | 155 | **−31.0 / −5.6** | 0.00/0.00, 1.19/1.18 V |
| v2 with the PFD's output tracks swapped (tried, not kept) | −0.74 | 409 / 405 | 276 | 155 | −32.7 / −8.3 | 0.00/0.00, 1.18/1.18 V |
| v1, with the reset delay, extracted (`cp_pfd_relay_pexcomb.txt`) | −1.02 | 469 / 469 | 296 | 155 | −30.2 / −4.9 | 0.00/0.00, 1.19/1.18 V |

- **Reset pulse** 409 ps, 60 ps shorter than v1. Of the 98 ps over the schematic, 50 ps is inside the standard
  cells (second row), 48 ps wiring and custom devices.
- **Static charge** −0.85 fC (schematic −1.13 fC), and the gates still cross at the rails.
- **Turn-off skew −5.6 ps** (schematic −2.3, cells only −2.8): the wiring adds −2.8 ps, as in v1 (−2.7 ps). Like
  current mismatch, about 178 µA × 2.8 ps ≈ 0.5 fC. **Evening out the gate capacitances did not help:** swapping the
  output tracks moved upb 18.1 → 16.8 fF and dn 13.9 → 15.3 fF, and the skew went to −8.3 ps. upb already turns off
  early; making it lighter makes it earlier. The swap is not kept. To pull the skew towards the schematic's, upb
  would need more delay, not less (for example a little extra wire or capacitance on upb), or the drivers resized:
  Matt's call; not done.
- The extracted run needs `--relax` (chgtol 1e-16, rshunt 1e14): without it, it stopped with "timestep too small"
  at 1.05 ns. The cells-only deck gives the same numbers with and without `--relax`.

## PFD relayout v1 (2026-12-30), for reference
v1's charge pump was the first cut (80.88 µm high); its PFD had the 2 × inv_1 reset delay.

### v1: layout choices
- The PFD sits left of the charge pump with its mirror axis (the reset row's centre line) level with the middle of
  the charge pump's two switch rows (charge pump at grid row 8, axis at row 66), so the UP tapers (above) and the
  DN tapers (below) reach their switch gate tracks over mirror-image distances. The PFD is now 21 µm high against
  the charge pump's 81 µm, so the cell's outline is the charge pump's plus the PFD's width; the space above and
  below the PFD is free for the floorplan.
- Routed gate wires: up 24.0 µm (Metal2 2.4 + Metal3 21.6), upb 26.0, dn 25.9, dnb 22.6 µm (first cut 30.7, 29.8,
  31.7, 28.8). Extracted switch-gate nets up 15.5, upb 18.6, dn 13.9, dnb 16.2 fF (first cut 16.0, 16.7, 14.8, 14.6).
- vdd and vss are shared by the PFD and the charge pump inside the cell (one dedicated trunk, as
  `docs/layout_constraints.md`), joined by the router. **The join between the PFD's straps and the charge pump's is a
  routed wire, not a strap**: the PFD's own supply pins (top of its custom straps) should go to the trunk directly at
  the floorplan. vapwr only reaches the charge pump's amplifiers.
- Pins: ref, div (Metal3, left); vctrl, nb, pb, cz_r, tb, sb, tb_r, sb_r (Metal4, top); vdd, vss, vapwr on the
  straps' top ends (the charge pump's and the PFD's).
- Cc_r (20 pF) and the five ideal current sources stay outside, as in the charge pump alone.

### v1: bench, schematic, first cut and relayout (tt, Vctrl 0.6 V)
`sim/cp/cp_pfd.py --pfd latch --pinv 5 --rinv 2 --drv nov --dts 0`, 1.2 V, 27 °C. Only this one condition was
run on the relayout (5 min); the 9-run corner set (about 25 min) is Matt's call.

| | Q at dt 0, fC | reset pulse t_up / t_dn, ps | R bar low, ps | set pulse, ps | skew on / off, ps | gate crossings (up/upb, dn/dnb) |
|---|---|---|---|---|---|---|
| schematic (`cp_pfd_lay_sch.txt`) | −1.01 | 357 / 357 | 224 | 124 | −14.5 / −1.8 | 0.00/0.01, 1.18/1.17 V |
| schematic, standard cells with their own extracted parasitics (`build/pfd_relayout/cellpex/`) | −0.89 | 413 / 413 | 261 | 141 | −11.9 / −2.2 | 0.01/0.00, 1.19/1.18 V |
| first cut, extracted (`cp_pfd_lay_pexcomb.txt`) | +0.68 | 504 / 500 | 326 | 151 | −51.8 / −1.5 | 0.01/0.00, 1.15/1.19 V |
| **relayout, extracted (`cp_pfd_relay_pexcomb.txt`)** | **−1.02** | **469 / 469** | **296** | 155 | **−30.2 / −4.9** | 0.00/0.00, 1.19/1.18 V |

- **Reset pulse:** 504 → 469 ps, 35 ps of the 147 ps excess back. Half of what remains (56 ps) is inside the
  standard cells, so no layout can remove it (second row; details in `layout/pfd_notes.md`); the other 56 ps is
  wiring and the custom devices (first cut: 91 ps). UP and DN now come out the same (469 / 469 ps).
- **Static charge** −1.02 fC, the schematic's value (first cut +0.68 fC). The gates still cross at the rails, so the
  make-before-break holds.
- **Turn-on skew** −30 ps (first cut −52, schematic −14.5): only moves the static phase.
- **Turn-off skew −4.9 ps** (first cut −1.5, schematic −1.8): 3.4 ps worse. It acts like current mismatch, about
  178 µA × 3.4 ps ≈ 0.6 fC, though the static charge above still matches the schematic. The two main switches
  are not mirror images of each other, even in the schematic: upb (MPU) comes from the UP side's inverter branch,
  dn (MNU) from the DN side's TG branch. In the layout upb carries 18.6 fF and dn 13.9 fF. About 0.9 fF of that is
  the PFD's track for the inverter branch (upb 7.95 against dn 7.03 fF in `pfd` alone; first cut 6.79 against 7.54).
  The rest is the routing into the charge pump and its gate wiring, about 3.8 fF (first cut 2.7). Options for Matt:
  swap the order of the two output tracks in the PFD's taper rows (moves about 1 fF from upb onto dn), and/or
  balance upb / dn in the charge pump's relayout. up and upb now couple 7.3 fF (dn / dnb 6.7; first cut 5.7 / 5.0):
  they run on adjacent tracks the length of both taper rows.

## First cut: corner set (2026-12-29, for reference)
Schematic: `sim/cp/results/cp_pfd_lay_sch.txt`; extraction (`--pex comb`): `cp_pfd_lay_pexcomb.txt` and, for ss,
`cp_pfd_lay_pexcomb_relax.txt`.

| corner, Vctrl | Q at dt 0, fC sch / pex | reset pulse t_up / t_dn, ps sch / pex | R bar low, ps sch / pex | skew on, ps sch / pex | skew off, ps sch / pex |
|---|---|---|---|---|---|
| tt 0.36 | −0.34 / +0.77 | 358/358 // 505/501 | 224 / 326 | −15.0 / −52.4 | −3.9 / −3.6 |
| tt 0.60 | −1.01 / +0.68 | 357/357 // 504/500 | 224 / 326 | −14.5 / −51.8 | −1.8 / −1.5 |
| tt 0.84 | −3.04 / −2.99 | 358/357 // 503/501 | 225 / 326 | −14.0 / −51.3 | +0.1 / +0.6 |
| ss 0.36 | −0.61 / +1.01 | 435/433 // 617/615 | 276 / 404 | −21.3 / −74.7 | −5.3 / −6.1 |
| ss 0.60 | −0.49 / +2.06 | 435/435 // 617/615 | 274 / 404 | −20.7 / −74.1 | −3.3 / −4.0 |
| ss 0.84 | −3.34 / −2.61 | 435/435 // 617/615 | 274 / 404 | −20.2 / −73.6 | −1.5 / −2.2 |
| ff 0.36 | +0.06 / +0.70 | 292/292 // 409/407 | 183 / 263 | −9.1 / −31.5 | −1.4 / −2.6 |
| ff 0.60 | −1.19 / −0.20 | 293/293 // 408/408 | 183 / 263 | −8.6 / −31.0 | +0.7 / −0.4 |
| ff 0.84 | −2.61 / −2.85 | 293/293 // 408/406 | 183 / 262 | −8.1 / −30.5 | +2.7 / +1.7 |

Skew on / off: the edge of MPU's gate (upb) minus that of MNU's gate (dn) at 0.6 V, turning on / off (+: UP later).
The two ss extraction runs at Vctrl 0.36 / 0.60 V stopped with "timestep too small" at 21 ns with the bench's
chgtol 1e-17 and were rerun with `--relax` (chgtol 1e-16, rshunt 1e14).

## Run commands (wall times on the Mac)
```
tools/osic-mac klayout -b -r layout/gen/pfd_cp.py                     # 8 s: layout/pfd_cp.gds, layout/ref/pfd_cp.spice
tools/osic-mac build/cp_layout/drc.sh layout/pfd_cp.gds pfd_cp build/pfd_relayout/v2/drc_pfd_cp    # 28 s
tools/osic-mac layout/lvs.sh layout/pfd_cp.gds layout/ref/pfd_cp.spice pfd_cp build/pfd_relayout/v2/lvs_pfd_cp   # 6 s
tools/osic-mac klayout -b -r layout/gen/pfd_cp.py -rd mut=size -rd ref=0 -rd out=build/pfd_relayout/v2/pfd_cp_mut_size.gds  # or mut=swap
tools/osic-mac layout/gen/pfdcp_pex.sh layout/pfd_cp.gds pfd_cp       # 3 s: layout/pex/pfd_cp.spice
MAXPAR=1 tools/osic-mac python3 sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov --dts 0 --corners tt --vctrl 0.6 --tag relay2 --relax --pex comb   # 5 min
tools/osic-mac python3 sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov --dts 0 --corners tt,ss,ff --tag relay2 --relax --pex comb   # 9 runs, about 25 min (not run)
```
`--rinv 0` is the default now. Layout pictures for review: `build/pfd_relayout/pfd_cp_v2.png` (v1 `pfd_cp_new.png`,
first cut `pfd_cp_old.png`).
