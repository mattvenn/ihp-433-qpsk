# PFD + charge pump (pfd_cp): layout notes (first cut)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

First cut by Claude (Anthropic's AI model, in Claude Code), 2026-12-29, for Matt to review. Generator
`layout/gen/pfd_cp.py`, cell `pfd_cp`: `layout/gen/pfd.py` and `layout/gen/charge_pump.py` in one cell, the PFD's
drivers wired to the switch gates as `sim/cp/cp_pfd.py` (up → MPUD, upb → MPU, dn → MNU, dnb → MNUD). The parts:
`layout/pfd_notes.md`, `layout/charge_pump_notes.md`.

| | Result |
|---|---|
| Area | 304.91 × 81.10 µm = 24 728 µm² (PFD 3 180, charge pump 19 963, the rest the gap between them) |
| KLayout DRC (no density, `--mp=2`) | 0 violations (49 s) |
| KLayout LVS | match (reference: `layout/ref/pfd.spice` + `layout/ref/charge_pump.spice` + the top cell) |
| Mutation test | PFD last-stage and MPUr finger counts: FAIL; DN latch NAND inputs and MI2_r gate swapped: FAIL (as they should) |
| magic C-only extraction | `layout/pex/pfd_cp.spice`, 998 devices, 770 C (3.34 pF incl. Cc); no "shorted"; the 16 end-dummy notes as the charge pump |
| `cp_pfd.py --pex comb` | static charge −3.0 to +2.1 fC (schematic −3.3 to +0.1); turn-off skew −6.1 to +1.7 ps (schematic −5.3 to +2.7); **reset pulse 40-42 % longer** (tt 357 → 504 ps) |

## Layout choices for Matt to review
- The PFD sits left of the charge pump with its reset row level with the middle of the two switch rows, so the
  UP tapers (above) and DN tapers (below) reach their switch gate tracks over mirror-image distances. Routed gate
  wires: up 30.7 µm (Metal3 16.8 + Metal4 13.9), upb 29.8, dn 31.7, dnb 28.8 µm; extracted switch-gate nets up 16.0,
  upb 16.7, dn 14.8, dnb 14.6 fF (each 5-6 fF of it to its complement).
- vdd and vss are shared by the PFD and the charge pump inside the cell (one dedicated trunk, as
  `docs/layout_constraints.md`), joined by the router. **The join between the PFD's straps and the charge pump's is a
  routed wire, not a strap**: the PFD's own supply pins (top of its straps) should go to the trunk directly at the
  floorplan. vapwr only reaches the charge pump's amplifiers.
- Pins: ref, div (Metal3, left); vctrl, nb, pb, cz_r, tb, sb, tb_r, sb_r (Metal4, top); vdd, vss, vapwr on the
  straps' top ends (the charge pump's and the PFD's).
- Cc_r (20 pF) and the five ideal current sources stay outside, as in the charge pump alone.

## Bench, schematic against extraction (`sim/cp/cp_pfd.py --pfd latch --pinv 5 --rinv 2 --drv nov --dts 0`, 1.2 V, 27 °C)
Schematic: `sim/cp/results/cp_pfd_lay_sch.txt`; extraction (`--pex comb`, the extracted pfd_cp with the ideal
sources and Cc_r 20 pF): `cp_pfd_lay_pexcomb.txt` and, for ss, `cp_pfd_lay_pexcomb_relax.txt`.

| corner, Vctrl | Q at dt 0, fC sch / pex | reset pulse t_up / t_dn, ps sch / pex | R bar low, ps sch / pex | skew on, ps sch / pex | skew off, ps sch / pex | gate crossings pex (up/upb, dn/dnb) |
|---|---|---|---|---|---|---|
| tt 0.36 | −0.34 / +0.77 | 358/358 // 505/501 | 224 / 326 | −15.0 / −52.4 | −3.9 / −3.6 | 0.00/0.00, 1.14/1.18 V |
| tt 0.60 | −1.01 / +0.68 | 357/357 // 504/500 | 224 / 326 | −14.5 / −51.8 | −1.8 / −1.5 | 0.01/0.00, 1.15/1.19 V |
| tt 0.84 | −3.04 / −2.99 | 358/357 // 503/501 | 225 / 326 | −14.0 / −51.3 | +0.1 / +0.6 | 0.01/0.00, 1.15/1.18 V |
| ss 0.36 | −0.61 / +1.01 | 435/433 // 617/615 | 276 / 404 | −21.3 / −74.7 | −5.3 / −6.1 | 0.00/0.00, 1.14/1.19 V |
| ss 0.60 | −0.49 / +2.06 | 435/435 // 617/615 | 274 / 404 | −20.7 / −74.1 | −3.3 / −4.0 | 0.00/0.00, 1.15/1.19 V |
| ss 0.84 | −3.34 / −2.61 | 435/435 // 617/615 | 274 / 404 | −20.2 / −73.6 | −1.5 / −2.2 | 0.00/0.00, 1.15/1.18 V |
| ff 0.36 | +0.06 / +0.70 | 292/292 // 409/407 | 183 / 263 | −9.1 / −31.5 | −1.4 / −2.6 | 0.01/0.00, 1.15/1.18 V |
| ff 0.60 | −1.19 / −0.20 | 293/293 // 408/408 | 183 / 263 | −8.6 / −31.0 | +0.7 / −0.4 | 0.01/0.00, 1.16/1.17 V |
| ff 0.84 | −2.61 / −2.85 | 293/293 // 408/406 | 183 / 262 | −8.1 / −30.5 | +2.7 / +1.7 | 0.01/0.00, 1.16/1.18 V |

Skew on / off: the edge of MPU's gate (upb) minus that of MNU's gate (dn) at 0.6 V, turning on / off (+: UP later;
new columns in `cp_pfd.py`). The gates still cross at the rails (schematic: 0.00-0.02 V and 1.15-1.19 V), so the
make-before-break holds. The turn-off skew, which acts like current mismatch, moves by at most 1.2 ps (about
0.2 fC); the turn-on skew grows from −8…−21 to −31…−75 ps (UP turns on earlier), which only moves the static phase.
The two cells extracted separately (`--pex sep`, tt, Vctrl 0.6 V, `cp_pfd_lay_pexsep.txt`) give the same: Q +0.67 fC,
505 / 501 ps, skew −51.8 / −1.3 ps.

The two ss extraction runs at Vctrl 0.36 / 0.60 V stopped with "timestep too small" at 21 ns (the first falling
reference edge, trouble on the Vctrl source's current) with the bench's chgtol 1e-17; they were rerun with
`--relax` (chgtol 1e-16, rshunt 1e14), which also reruns Vctrl 0.84 V as a check against the run that worked.

## The reset pulse
The reset pulse (how long Q stays high at dt = 0) is 504 ps at tt on the extraction against 357 ps on the schematic;
R bar is low for 326 against 224 ps, the set pulse 150 against 123 ps. Every gate in the reset loop (AND, 2
inverters, the reset NAND, the latch NAND, the output inverter) is a minimum standard cell, and the layout adds
1.4-2.4 fF of wire to each of their nets and 11.7-14.5 fF to Q (Q reaches the TG and stage 1 in the custom rows and
the reset AND in the middle row), plus the cells' own junction and wiring capacitance that the schematic's cell
netlists do not include. The turn-off skew and the static charge do not change: both sides slow down together.
Options (Matt to choose; none done): a stronger Q inverter (inv_2 / inv_4) and AND (and2_2), the reset AND
nearer the two Q outputs, or accept it (the reset target was 200 ps at ff; the schematic was already at 292 ps).

## Run commands (wall times on the Mac)
```
tools/osic-mac klayout -b -r layout/gen/pfd_cp.py                     # 8 s: layout/pfd_cp.gds, layout/ref/pfd_cp.spice
tools/osic-mac build/cp_layout/drc.sh layout/pfd_cp.gds pfd_cp build/cp_layout/drc_pfd_cp       # 49 s
tools/osic-mac layout/lvs.sh layout/pfd_cp.gds layout/ref/pfd_cp.spice pfd_cp build/cp_layout/lvs_pfd_cp   # 6 s
tools/osic-mac klayout -b -r layout/gen/pfd_cp.py -rd mut=size -rd ref=0 -rd out=build/cp_layout/mut_pfd_cp_size.gds  # or mut=swap
tools/osic-mac layout/gen/pfdcp_pex.sh layout/pfd_cp.gds pfd_cp       # 3 s: layout/pex/pfd_cp.spice
tools/osic-mac python3 sim/cp/cp_pfd.py --pfd latch --pinv 5 --rinv 2 --drv nov --dts 0 --corners tt,ss,ff --tag lay              # schematic, 9 runs, about 10 min
tools/osic-mac python3 sim/cp/cp_pfd.py --pfd latch --pinv 5 --rinv 2 --drv nov --dts 0 --corners tt,ss,ff --tag lay --pex comb   # 9 runs, about 25 min
```
