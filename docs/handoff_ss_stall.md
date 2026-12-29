# Handoff: the ss "timestep too small" stall in the extracted full PLL

**Answered 2026-12-29:** a simulator timing coincidence, not the circuit; fixed in `sim/pll/lock.py`. See
`layout/pll_pex_notes.md`, "The timestep stall".

Written by Claude (AI) for a cloud agent, 2026-12-29. Matt (the designer) wants the cause found off his laptop. Read
`CLAUDE.md`, `docs/agent_start.md` and `layout/pll_pex_notes.md` first. Matt designs the circuits: **find and explain
the cause; don't change a circuit or a layout without asking him.** Bench or extraction fixes are fine if you say so.

## The problem
`sim/pll/lock.py --pex` builds the full PLL from every block's magic C-only extraction (`layout/pex/*.spice`, joined
by ideal wires; `sim/pll/pexnet.py`). At **ss 1.16 V 40 °C, code 35**, ngspice stops at **t = 21.8966 ns**:

```
doAnalyses: TRAN:  Timestep too small; time = 2.18966e-08, timestep = 2.5e-24: trouble with node "vref#branch"
```

This is before the first reference edge (37 ns), on an ordinary falling edge of the ring's clock tap output `ck`;
mo1 dips to about -20 mV there. tt and ff with the same deck run (an earlier tt run, before the changes below,
stopped the same way at 512.2 ns, ff at 511.6 ns: so it is not ss-only, ss just hits it first).

**Update 2026-12-29 23:00:** the fully extracted tt run (code 30, with rshunt) stalled the same way at 591.7 ns
("vref#branch"), after locking. So every corner hits it eventually; the night's runs use `--pex-keep divider`.

## Reproduce (about 6-10 min, one ngspice)
```
MAXPAR=1 NG_LIVE=10e-12 tools/osic-mac python3 sim/pll/lock.py --pex --corner ss --vdd 1.16 --temp 40 \
    --code 35 --vg0 0.1598 --tstop 45e-9 --tag ssstall --out build/ssstall.txt
grep -a "Timestep too small" build/pll_pex/ssstall/lock_ssstall.log
```
`--deck-only <file>` writes the deck without running it. The deck now contains `.options rshunt=1e12` and a Vctrl
hold switch (`--hold`, 36 ns by default with `--pex`); both were added during this hunt and do not change the stall.
`tools/osic-mac` runs the pinned `hpretl/iic-osic-tools:2026.05` image (PDK ihp-sg13g2); in a cloud box without
Docker use the same image or an equivalent ngspice + PDK install (record the versions).

## What has been tried (all on this deck, all to 45 ns)
| Change | Result |
|---|---|
| KLU solver instead of Sparse (`--klu`) | stalls at 21.8966 ns |
| Gear integration; max step 1.5 ps instead of 2 ps | stalls at 21.8966 / 21.8986 ns |
| `.options rshunt=1e12`; `abstol=1e-10` | stalls |
| 50 ohm in series with the reference source | stalls; blame moves to "vap#branch" (VAPWR source) |
| Clock-tap feedback resistor (rhigh, 2 x 19.17 k) replaced by ideal resistors | stalls at 21.8946 ns |
| Start state of divider cell 3's TSPC hold node 0 or VDD (`--x3hold`); Vctrl hold switch | stalls |
| `--pex-keep divider` (divider as its schematic, the rest extracted) | **passes 45 ns** |
| `--pex-keep quad_div4` (divide-by-4 as its schematic) | **passes 45 ns** |
| Same deck saving 2 more nodes (v(mo6) v(q6)), or with the sigma-delta XSPICE replaced by fixed p-bit sources, tstop 23 or 45 ns | passed (not understood: these were made from an older copy of the deck, KLU, no rshunt) |

So: deterministic for a given deck, insensitive to solver options, and it needs **both the extracted divider and the
extracted divide-by-4** on `ck`. The reported node is only the unknown with the largest error when Newton gave up.

## What was seen at the stall (all nodes saved from 21.0 ns: `save all`, `tran 2p 21.9e-9 21.0e-9 2p`)
- Nothing runs away in the last steps; the biggest movers are `ck` (0.93 -> 0.77 V), divider cell 1's internal node
  `xdiv.a_4416_1200#` and `xquad.quad_ff_1.s2m`: a normal clock edge.
- **TSPC dynamic nodes are driven well outside the rails by coupling** on the clock edges: divider cell 1's hold node
  `xdiv.a_3233_1018#` down to -0.53 V; `xdiv.a_4416_1200#` up to +1.45 V (VDD 1.16 V); quad_div4 nodes
  (`quad_ff_2.bb`, `quad_ff_4.x`, `s3m`) to -0.17 ... -0.20 V and +1.29 V. A standard-cell stack node
  `xdiv.a_15995_3391#` sits at -0.245 V all along.
- Working hypothesis (unproven): forward-biased junctions on over-driven dynamic nodes during a fast `ck` edge give
  Newton a step it cannot take, and it takes both blocks' loads on `ck` to make the edge do it. **Physically**, nodes
  0.3-0.5 V beyond the rails also mean junction conduction and charge loss on the hold nodes: worth knowing for the
  design whatever the solver does.

## Suggested plan
1. Reproduce; confirm the stall time on your tool versions (record the ngspice and image versions).
2. Narrow it: extracted divider + extracted quad_div4 + the schematic for everything else (ring as schematic, an ideal
   or schematic clock tap driving `ck`). `pexnet.assemble(..., keep=[...])` takes a list; combined cells (pfd_cp,
   ring_dac) can't be kept as schematics (an assertion), so add an option if you need to split them.
3. Find which device/node fails: run to just before 21.89 ns with `save all`, and/or `.options` that print
   non-convergence detail (ngspice `set ngdebug` / the "trouble with node" over several runs with small perturbations);
   check the node voltages and device currents of the TSPC cells right at the edge; check for model warnings
   (`OSDI vmax`) in the log.
4. Quantify the out-of-rail swings on the blocks' own extracted benches (`sim/div/div_chain6.py --pex`,
   `sim/quad/tspc_quad.py` on `layout/pex/quad_div4*.spice`): which coupling capacitance (from the extraction) kicks
   each node, and how much charge the hold nodes lose per cycle. Compare with the schematic.
5. Report: the cause, the evidence, and the options (bench / extraction fix vs. a design or layout change for Matt).
   If a bench fix makes the full ss run pass 3 µs, say so but don't start runs longer than about 30 min of CPU
   without asking.

## Files
- Bench: `sim/pll/lock.py` (`--pex`, `--pex-keep`, `--klu`, `--deck-only`, `--hold`, `--x3hold`, `--tref0`),
  `sim/pll/pexnet.py` (assembly, `tspc_hold`), `sim/pll/pex_check.py --mutate` (structural check, about 10 s),
  `sim/pll/lock_peek.py --pex <tag>` (live progress), `layout/pll_pex_notes.md`.
- Diagnosis helpers (raw-file readers): `sim/pll/diag/early.py` (key nodes 0-40 ns), `tail.py` (last points),
  `runaway.py` (largest movers and out-of-rail nodes in a `save all` raw), `win.py <raw> <from ns> <to ns> <step ns>`,
  `mo1edges.py <raw> <vdd>`.
- Extractions: `layout/pex/divider.spice` (cell 3 TSPC since 2026-12-29), `layout/pex/quad_div4.spice`,
  `layout/pex/ring_dac.spice`; notes `layout/divider_notes.md`, `layout/quad_div4_notes.md`, `layout/ring_dac_notes.md`.
- Tonight's runs on Matt's laptop (results arrive in `sim/pll/results/pexlock_{tt,ff,ss}.txt`): tt and ff fully
  extracted, ss with `--pex-keep divider` as a workaround Matt approved.

## Rules
- Credit work to the AI in anything written; figures blue / orange / black only (Matt is red-green colourblind).
- Work on a branch, push it, and open a pull request with the findings in `docs/` (e.g. a section in
  `layout/pll_pex_notes.md`); never merge. Never stage files in `build/`.
- Expand acronyms at first use; plain, factual, British spelling.
