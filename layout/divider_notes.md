# Divider layout notes (first cut, 2026-12-29)

**Status (2026-12-29 16:00): PASS. layout/pex/divider.spice = the divider with cell 3 as a TSPC cell (Matt's change), DRC / LVS / mutation clean, 191.90 × 19.47 um (3736 um²). div_chain6 --pex passes N 69 at ss / tt / ff and N 64 / 70 / 127 at ss.**

**Update 2026-12-29 (afternoon): the clock tap is not part of the divider any more.** The tap lives on
xschem/ring_vco.sch and in the ring agent's ring_vco / ring_dac layout (fixed there: B1 × 3, RFB 0.5 × 12 µm, Cc 9 fF;
layout/ring_dac_notes.md "Clock tap: sweep and fix"). `divider` now takes `ck` as an input pin, as on
xschem/divider.sch (which never contained the tap). **`layout/gen/clkbuf.py`, `layout/clkbuf.gds` and
`layout/pex/clkbuf.spice` are superseded**: kept for the record (the routing findings below), not used.

Layout generators, checks and extractions by Claude (AI), following `docs/handoff_layout.md`. Design (topology, sizes)
is Matt's; nothing in the schematic was changed.

## Cells and area

| Cell | Generator | Size (µm) | Contents |
|---|---|---|---|
| `tspc23` | `layout/gen/tspc23.py` | 50.54 × 9.55 (483 µm²) | Matt's TSPC ÷2/3 cell, cell(nand3, modout, modlatch), 44 devices, drawn chains of 2 µm fingers |
| `std23` | `layout/gen/std23.py` | 43.80 × 6.77 (297 µm²) | nor2_1, 2 × dfrbp_1, and3_1, and2_1, dllrq_1, abutted in one row |
| `clkbuf` (superseded) | `layout/gen/clkbuf.py` | 20.90 × 16.67 (348 µm²) | the old ring tap (B1 0.5 / 1 µm): Cc (Metal2-4 finger capacitor, 9.0 fF extracted), B1-B4a/B4b, RFB rhigh 0.5 × 24 µm as 2 × 12 µm in series |
| `divider` | `layout/gen/divider.py` | 178.25 × 19.59 (3492 µm²) | 2 tspc23 (row 1), Metal4 channel (6 tracks), 4 std23 mirrored (row 2); ck an input |

Shared code: `layout/gen/divlib.py` (two-row transistor router `TwoRow`, standard-cell row `StdRow`). Scripts:
`layout/gen/netlist.sh` (xschem netlists into `build/divider/xschem/`), `layout/gen/divcheck.sh` (DRC + LVS),
`layout/gen/pexc.sh` (magic C-only extraction + `layout/pexfix.py` + `layout/gen/rbody.py`).

Pins (the ports of xschem/divider.sch: ck p0..p5 mo1 mo6 q6 vdd vss): `ck` (Metal4 0.6 µm, left edge, straight into
cell 1's clock spine), `p0` / `p1` (Metal3, bottom), `mo1`, `p2`, `p3` (Metal4, left end of the channel), `p4`, `p5`, `mo6`, `q6` (Metal4, right end), `vdd` / `vss` (Metal3 straps at the right end, Metal2 rails).

## Checks (commands from the repo root)

| Check | Command | Result | Wall time |
|---|---|---|---|
| DRC, all four cells | `tools/osic-mac bash layout/gen/divcheck.sh layout/<cell>.gds <cell> layout/ref/<cell>.spice` | 0 violations (`--no_density --mp=2`) | 0.5-1.3 min each |
| LVS, all four cells | same | match, no W/L/m/ng mismatch | < 1 min |
| Mutation `tspc23` | `klayout -b -r layout/gen/tspc23.py -rd mut=size` (ML2 3 fingers) and `mut=swap` (S1 N gate on a) | both FAIL LVS, as they should | |
| Mutation `std23` | `-rd mut=swap` (XM.A on q) | FAIL LVS | |
| Mutation `clkbuf` | `-rd mut=size` (B3 N 3 fingers) | FAIL LVS | |
| Mutation `divider` | `-rd mut=swap` (p4 / p5 swapped) | FAIL LVS | |
| PEX | `tools/osic-mac bash layout/gen/pexc.sh layout/<cell>.gds <cell> layout/ref/<cell>.spice layout/pex/<cell>.spice` | no "shorted" in any magic log | < 1 min |

Extracted totals: tspc23 110 fF (ck 23.3, q 17.4, modin 10.8, d 11.1, hold 8.5 fF); std23 83 fF; divider 669 fF
(660 devices; ck pin 23.4 fF). Divider without the tap (2026-12-29 afternoon): DRC 0 (26 s), LVS match against the
xschem sheet's own netlist (ports and cells), mutation p4 / p5 swap FAILS, no "shorted".

mod_out -> mod_in wires in the divider extraction (net total, largest coupling): mo1 3.7 fF (no tap now), mo2 14.0 fF, mo3 33.2 fF
(q4 8.9), mo4 43.1 fF (p3 10.1, q3 8.2), mo5 40.5 fF (q2 15.3), mo6 21.6 fF. The channel's Metal4 tracks put clock
nets (q2-q5) next to mod nets: q2-mo5 15.3 fF is the worst pair.

## Benches, schematic against extraction

| Bench | Schematic | Extraction |
|---|---|---|
| `sim/div/div23_tspc.py --nand3 --modout --latch [--pex layout/pex/tspc23.spice]`, ss 1.16 V 40 °C | ÷2 / ÷3 up to 2.8 / 2.8 GHz (1.61 × 1.74 GHz) | 2.4 / 2.5 GHz (1.38 ×) |
| `sim/div/div23_chain2.py --latch [--pex layout/pex/tspc23.spice]`, N 4-7 at 1.74 GHz | PASS ss / tt / ff | PASS ss / tt / ff; mod2 delay ss 611 / 682 ps (schematic 575 / 647) |
| same, ss, highest clock | 2.3 GHz PASS, 2.5 FAIL | 2.0 GHz PASS, 2.1 FAIL (1.15 × 1.74 GHz) |
| `sim/div/clkbuf.py --newcell --s4 1.15 [--pex layout/pex/clkbuf.spice,layout/pex/tspc23.spice]` | divides at ss / tt / ff; g1 swing 0.71 of n1 | **FAIL at ss / tt / ff**: g1 swing 0.45-0.51 of n1, B1 no longer squares the clock up |
| `sim/div/div_chain6.py [--pex layout/pex/divider.spice]` (old, divider with its own tap, pulse on n1) | 13 N PASS ss / tt / ff | N 69 at ss FAILED (the old tap) |
| `sim/div/div_chain6.py --pex layout/pex/divider.spice --ns 69` (ck an ideal pulse with the extracted ring tap's edges) | PASS ss / tt / ff (ss rerun 2026-12-29: 69 69 69 69) | tt 1.2 V 27 °C PASS 69 69 69 69; ff 1.23 V 20 °C PASS 69 69 69 69; **ss 1.16 V 40 °C FAIL 68 68 68 68** (about 15 min per run, 3 in parallel) |
| `sim/div/clkbuf.py --newcell --s4 1.15 --tag _new_s4` with the new tap (now the default; `--oldtap` for the old one) | divides at ss / tt / ff, duty 48.6-49.3 %, ck rise / fall 68 / 61 ps at ss 1.14 V (`sim/div/results/clkbuf_tap_x3.txt`) | (the ring agent's extraction) |
| `xschem/gen/sim_check.py div` | not rerun (no schematic change) | - |

Run times on the extraction: div23_tspc about 2 min per frequency; chain2 about 1 min per N; clkbuf about 13 min per
corner; div_chain6 about 11 min per N (39 runs for the full set: about 3.6 h with 2 threads, big-machine work).

## Cell 3 as a TSPC cell (Matt, 2026-12-29): the fix

**Change.** Matt chose to make cell 3 a TSPC cell (tspc23: nand3, modout, modlatch, as cells 1-2); cells 4-6 stay
std23.
- Code: `xschem/gen/logic.py` divider(), and `sim/div/chain6lib.py` (`NTSPC = 3`, chain() and the default .ic).
- Regenerated: xschem/divider.sch, tspc23.sch and std23.sch (sheet notes only).
- check.py ALL PASS, divider MATCH (150 devices).
- Cell 3 loses its flip-flops' reset: RESET_B was tied high in std23 anyway.

**Layout.**
- Row 1 holds cells 1 | 2 | 3. Row 2 holds cells 6, 5, 4 from left to right. Cell 4 sits centred under cell 3's
  q3 / mo4 risers.
- std23's instance order is now c (XN, XQ, XM, XL, XA, XH), so the mod path sits next to the clock pin. Both q3 and
  mo4 run about 8 um.
- Cell 6's q6, mo6, p5 and p4 come out on Metal3 at the top edge, in the free space left of cell 6.
- **Area:** 191.90 × 19.47 um = 3736 um². That is +7 % against 3492 um² for the 2-TSPC divider without the tap.
- Checks: DRC 0; LVS match; mutation p4 / p5 FAILS LVS, as it should. std23 alone: DRC 0, LVS match, mutation FAILS.
- C-only extraction: 672 devices, 629 fF, no "shorted".
- Net C: q1 41.1, q2 41.0, q3 29.0, q4 41.4, q5 30.9, q6 21.2; mo1 3.3, mo2 14.1, mo3 14.1, mo4 13.3, mo5 18.3,
  mo6 28.9 fF.

**Margins at ss on the extraction** (N 69, 1.16 V 40 °C):
- New std → TSPC interface (cell 4 → cell 3): mo4 rises 619 ps after q2 rises, which is about 530 ps before q2 falls
  (q2 high 1150 ps). The TSPC cell needs it by about 120 ps after its clock falls (from the earlier cell 3 → 2
  failure), so the margin is **about 650 ps**.
- Cell 3 → cell 2 (now TSPC → TSPC): mo3 rises 265 ps after q1 rises, about 310 ps before q1 falls. Margin about
  430 ps; it was −20 ps before the change.

**Results** (`sim/div/results/div_chain6_c3tspc.txt`, `div_chain6_c3tspc_pex.txt`; extraction with ck an ideal pulse
carrying the extracted tap's edges):

| Bench | ss 1.16 V 40 °C | tt 1.2 V 27 °C | ff 1.23 V 20 °C |
|---|---|---|---|
| Schematic, N 64 / 69 / 70 / 106 / 127 | PASS (each N exact) | N 69 PASS | N 69 PASS |
| Schematic power-up, 4 random states, N 69 | PASS: settles within 1 period (first periods 69 / 61 / 69 / 68) | - | - |
| Extraction, N 69 | PASS 69 69 69 69 69 | PASS | PASS |
| Extraction, N 64 / 70 / 127 | PASS | - | - |

- Not run: the other 8 N values at ss, and tt / ff beyond N 69.
- Wall time: about 6 min per schematic run and about 13 min per extraction run (3 in parallel).

## div_chain6 on the extraction: the ss failure (diagnosed: needs a circuit change; fixed by cell 3 = TSPC)

**Symptom.** ss 1.16 V 40 °C, N 69 runs as 68 in every period: cell 1 never swallows its p0 cycle. tt and ff pass.

**What it is not.**
- Not the ck edges: it fails the same way with 80 ps edges, and with a 1.6 GHz clock.
- Not a start-up lock-up: the hybrid runs below start from the schematic's cleared state, run one correct 69
  period, then drop to 68 for good. That is a timing failure.

**Hybrid runs** (`sim/div/div_chain6.py --hyb ...`, ss, N 69, 6 periods, schematic .ic). The extracted cells are put
in one at a time, with no channel wiring unless marked:

| Cells extracted | Result | mo3 rise after q1 fall |
|---|---|---|
| none (schematic) | PASS | before it (445 ps after q1 rise) |
| tspc23 only | PASS | +34 ps |
| std23 only | PASS | +56 ps |
| tspc23 + std23 | FAIL (69 68 68 ...) | +141 ps |
| tspc23 + std23 + lumped channel C | FAIL | |
| + std23 order b / c (`-rd sorder=b/c`) | FAIL | +163 / +141 ps |
| + tspc23 modin wiring C × 0.5 | **PASS** | +116 ps |
| + tspc23 q wiring C × 0.5 | FAIL | +128 ps |

**Mechanism.**
- The critical path is cell 3 (standard cells) into cell 2 (TSPC): q1 rises, then cell 2's q2 falls, then cell 3's
  dllrq_1 latch opens and drives mo3 into cell 2's modin.
- mo3 has to arrive by about 120 ps after q1 falls for cell 2 to make mo2 in time for cell 1.
- The schematic has about 55 ps to spare before q1 falls. The extraction adds about 86 ps through the TSPC cell's
  wiring and about 110 ps through the PDK standard cells' own internal wiring. The IHP std-cell spice models have
  junctions but no wiring C, so the schematic cannot see the second part.
- The pass / fail threshold sits between +116 and +128 ps.

**What the layout can still do.** Cut mo3's load, which is the dllrq_1 output into cell 2's modin.
- Channel: the reordered floorplan below already cut it from 33 to 22 fF.
- The tspc23 modin net is 10.8 fF of wiring, and it has to come down to about 5 fF to pass. Even then the margin
  would be about 10 ps.
- **So this needs a circuit change (Matt).** Options:
  - a stronger latch (sg13g2_dllrq_2, or a buffer after it);
  - mo3 taken earlier (latch timing);
  - cell 3 as a TSPC cell too.
  I stopped here, as the brief asks.

**Layout change kept (reorder, 2026-12-29).**
- Row 2 now runs cells 3-6 from right to left, and row 1 sits so that cell 2's q2 riser drops straight onto cell
  3's clock pin.
- Net C: q2 64 -> 28 fF, mo3 33 -> 22 fF, mo4 43 -> 20 fF, mo5 40 -> 18 fF. mo6 rises to 32 fF (an output pin,
  15 fF of it to the static p4).
- Pins: mo1, p4, p5, mo6, q6 now on the left edge; p2, p3 on the right.
- DRC 0, LVS match, mutation p4 / p5 FAILS, extraction 628 fF, no "shorted". ss N 69 is still 68 68 68 68 68.
- `-rd order=fwd` gives the old floorplan.

## Clock buffer (superseded copy): what was found

- First cut: g1-o1 3.2 fF (adjacent Metal2 tracks of g1 and o1) and a 24 µm o1 lead back from the far end of RFB
  (5.3 fF on o1). Fixes in the layout: tracks pinned so o1 never sits next to g1 or o2 (`fixed_tracks`), RFB folded
  into 2 × 12 µm segments so both ends are next to B1. Now g1-o1 0.9 fF, o1 7.6 fF in total. Still fails.
- What is left is the capacitive divider at g1: the schematic has the ideal 9 fF and nothing else on g1; the layout
  adds about 5 fF (vss 2.2 including half the resistor body, o2 1.7, o1 0.9), so g1 swing drops from 0.71 to about
  0.47 of the ring swing.
- Experiment: 11 capacitor fingers (22 fF extracted, `-rd nf=11`) brings the g1 swing back to 0.68, but it still
  fails: ck stops toggling. At ss 230 µA: o1 0.28-0.90 V (schematic 0.14-1.04), o2 0.07-0.75 V, o3 0.6-1.18 V, ck
  stuck low. B1 (0.5 / 1 µm) drives B2 (2 / 4 µm) plus about 7.6 fF of wiring and resistor body, so o1 no longer
  swings rail to rail; B2's trip point sits below o1's mean (B1 sets o1 at B1's own trip point through RFB), so o2
  and o3 are lopsided and the duty cycle collapses. The schematic hides this because o1 swings almost rail to rail
  there. This looks like a sizing question for Matt (for example a wider B1, or a B2 matched to B1's trip point),
  not something the layout alone can fix; the 22 fF Cc also slows the ring 6 % at equal current.
- Note: the schematic bench's devices have no junction areas (ad/as); the extraction has them.

## Layout choices for Matt

- Long nets in `tspc23` (hold, modin, ck, q) on Metal4 clusters (C 140 -> 110 fF; it raised ss ÷2 from 2.2 to 2.4 GHz).
- Single via cuts on signal nets (not 2 cuts).
- RESET_B of the std cells tied straight to the VDD rail (no tie cell).
- Experiment, not adopted: leaving the series-stack nodes uncontacted (shared diffusion) brought tspc23 to 88 fF and
  ÷2 / ÷3 2.5 / 2.5 GHz at ss; it needs each finger's stack as its own series pair in the schematic for LVS.
- B4a drawn as 4 / 8 fingers × 2.3 µm; xschem says m = 4.6 / 9.2 × 2 µm. LVS matches (same total W).
- The clock tap is the ring agent's (ring_vco); this repo's `clkbuf` copy is superseded.
