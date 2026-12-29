# ref_buf layout notes (first cut)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

First cut of the reference buffer, PFD branch (`xschem/ref_buf.sch`, STATUS item 10: `sg13g2_inv_1` then
`sg13g2_inv_4`), made by Claude (Anthropic's AI model, in Claude Code) on 2026-12-29 for Matt to review. Generator
`layout/gen/ref_buf.py` (helpers in `layout/gen/stdcell_rows.py`), output `layout/ref_buf.gds`, top cell `ref_buf`.

## Result in one look
- Area 7.44 × 4.39 µm = 33 µm² (bounding box with the n-well overhang), one standard-cell row, Metal1-Metal3.
- KLayout DRC (no density): 0 violations. KLayout LVS (deep mode): match. Mutations fail LVS as they should.
- Output 20-80 % edge into 10 fF, 0.1 ns input edge: tt 30.2 ps, ss 36.8 ps on the extraction (schematic 24.0 / 29.3).

## Layout
- Row: `fill_2 | inv_1 | inv_4 | fill_2`.
- in: Metal2 pin on the left edge, one via1 into inv_1 A (the pin shape takes one cut only).
- n: one Metal1 bar, 0.9 µm, from inv_1 Y to inv_4 A, between inv_4's VSS and VDD strips (0.35 µm clear of each).
- out: 2 via1 on inv_4 Y, Metal2 straight to a pin on the right edge. Input and output on opposite edges; nothing
  else crosses or runs beside the output (it is timing-sensitive: STATUS item 10).
- Supplies: the cells' Metal1 rails with full-width Metal3 straps over them, via1 + via2 pairs (2 cuts each), 3 per
  rail; pins vdd / vss on Metal3 at the left edge. This block is meant for the dedicated PFD / CP / reference VDPWR
  trunk with its own ground, so its pins stay separate from the other blocks'.
- No decaps (devices not in the schematic). **For Matt:** a `decap_4` / `decap_8` next to it on the dedicated trunk?

## Checks (run from the repo root)
| Check | Command | Result | Wall time |
|---|---|---|---|
| Netlist the sheet | `tools/osic-mac bash -c 'cd xschem && xschem -n -s -q -x -o ../build/quad_div4/xschem ref_buf.sch'` | | 2 s |
| Generate | `tools/osic-mac klayout -b -r layout/gen/ref_buf.py` | GDS + `layout/ref/ref_buf.spice` | 2 s |
| DRC | `layout/drc.sh` with `--mp=2` (`build/quad_div4/drc2.sh layout/ref_buf.gds ref_buf build/ref_buf/drc`) | 0 violations | 25 s |
| LVS | `build/quad_div4/lvs2.sh layout/ref_buf.gds layout/ref/ref_buf.spice ref_buf build/ref_buf/lvsd --run_mode=deep` | match | 15 s |
| Mutation 1 | `-rd mutate=1` (in / out pins swapped) | LVS FAIL, as it should | 15 s |
| Mutation 2 | reference copy with inv_4 NMOS W 2.96 → 3.20 µm | LVS FAIL, as it should | 15 s |
| PEX | `tools/osic-mac layout/pex.sh layout/ref_buf.gds ref_buf build/ref_buf/ports.spice layout/pex/ref_buf_rc.spice`, copy `build/pex_ref_buf/c/ref_buf_c.spice` to `layout/pex/ref_buf.spice`, then `python3 layout/gen/pex_float_tie.py <f> <f>` on both | 10 devices, 19 C, 4.9 fF; no "shorted" warnings | 30 s |

- Deep-mode LVS and the one-line port reference for `pex.sh`: as in `layout/quad_div4_notes.md`.
- KLayout's LVS does not compare ng: a reference with inv_4 NMOS ng = 4 → 2 (same total W) still matches. W and L
  are compared (mutation 2). The extraction gives inv_4 as 4 fingers of 0.74 / 1.12 µm, the same total as the cell
  netlist's ng = 4.
- Extracted C on the ports: in 0.6, out 1.9 fF (C only).

## Bench, schematic against extraction
`sim/ref/ref_buf.py` got a `--pex [netlist]` option (the inv2 buffer becomes the extraction; buf1 stays the schematic
cell). Results `sim/ref/results/ref_buf.txt` (schematic, rerun today, identical), `ref_buf_pex.txt` (C only),
`ref_buf_pex_rc.txt` (R + C). Wall time about 2 min each.

- **R + C redone 2026-12-29.** `layout/rcfix.py` (run by `pex.sh`'s rc mode) only matches a substrate node named
  "VSS"; here it is "vss", so it did nothing and the first R + C netlist kept magic's double-counted C to the
  substrate (out 1.5 fF of C to vss counted about 3 ×). Redone with `layout/gen/rd_rcfix.py` (the ring agent's version,
  for "vss" and f / p units): `python3 layout/gen/rd_rcfix.py build/pex_ref_buf/rc/ref_buf_raw.spice
  build/pex_ref_buf/c/ref_buf_raw.spice <out>`, then `layout/pexfix.py <out> build/ref_buf/ports.spice
  layout/pex/ref_buf_rc.spice` and `pex_float_tie.py`. Total C now 4.9 fF, equal to the C-only run. The R + C
  column below is the corrected one; the change is small (tt edge 31.5 → 30.4 ps).

| corner | input edge | delay (ps) sch / C / RC | out 20-80 % (ps) sch / C / RC | GND sensitivity (ps/mV) sch / C / RC |
|---|---|---|---|---|
| ss | 0.1 ns | 102.8 / 123.5 / 124.0 | 29.3 / 36.8 / 37.1 | 0.17 / 0.21 / 0.21 |
| ss | 2.0 ns | 383.6 / 443.8 / 444.5 | 77.1 / 87.2 / 87.4 | 1.56 / 1.60 / 1.60 |
| tt | 0.1 ns | 86.8 / 102.6 / 103.2 | 24.0 / 30.2 / 30.4 | 0.13 / 0.16 / 0.16 |
| tt | 2.0 ns | 317.8 / 366.8 / 367.5 | 69.4 / 79.6 / 79.8 | 1.33 / 1.38 / 1.39 |
| ff | 0.1 ns | 74.8 / 87.3 / 87.8 | 20.1 / 25.2 / 25.4 | 0.11 / 0.12 / 0.13 |

- The output edge is 25 % slower on the extraction (tt 24.0 → 30.2 ps). The routing adds little (out 1.9 fF against
  the bench's 10 fF); most of it is the cells' internal parasitics, which the PDK's cell netlist leaves out (the
  same effect as in the ÷4, `layout/quad_div4_notes.md`). Supply sensitivity is almost unchanged, and the VDD
  sensitivity stays near zero. The extra delay is only a static phase offset (layout_constraints.md, reference vs
  divider path).

## Not done
- magic DRC and antenna check.
- The real input edge from the clk pad and multiplexer (still pending, STATUS item 10).
