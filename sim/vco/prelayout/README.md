# Pre-layout capacitance check (2026-12-09)

**The question:** does the IHP lv MOS model's `pre_layout` switch double-count capacitance once a layout is extracted?

**The answer:** keep the default `pre_layout = 1` with both extractors, magic and kpex.
- `pre_layout = 0` drops about 5.9 fF of gate overlap per ring node.
- Neither extractor adds that back: magic adds 0.7 fF per node and kpex 2.5D 1.55 fF.

The summary is in `prelayout_findings.txt`.

These are the files from the original run, moved out of `build/prelayout/` so they're kept. They were run on the first,
unfolded ring layout (`ring5_v1.gds`), not today's `layout/ring5.gds`.

| File | What |
|---|---|
| `prelayout_findings.txt` | summary: ring frequency for each netlist, grounded-C per node, per-device capacitances |
| `ringcheck/run.py`, `results.txt` | ring frequency at tt, 1.2 V, 27 °C, with an ideal 206 µA feed: schematic (`pre_layout` 1/0, extra C per node), magic and kpex netlists. Run `tools/osic-mac python3 sim/vco/prelayout/ringcheck/run.py` (add any argument for the kpex cases) |
| `capcheck/cap.cir`, `cap2.cir` | op-point capacitances of NMOS 2.5/0.13 and PMOS 5/0.13, `pre_layout` 1 against 0 |
| `ring5_v1.gds`, `ring5_v1_ref.spice`, `ring5_v1_pex.spice` | the v1 layout, its reference netlist and its magic extraction |
| `kpex_25d/ring5_v1__ring5/` | the kpex 2.5D netlist and report (`kpex_breakdown.py`, `kpex_items.py` read the report: `python3 kpex_breakdown.py <report.rdb> <net>`) |
| `ring_pex_v1.txt` | `sim/vco/ring_pex.py`'s results for v1 (2.9 % slower than the schematic; the folded v2 is 1 % faster) |
