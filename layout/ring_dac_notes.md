# Ring VCO and coarse DAC: layout notes (first cut, tidied after Matt's review)

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

First cut by Claude (Anthropic's AI model, in Claude Code), 2026-12-29, for Matt to review; tidied by Claude
2026-12-30 after Matt's review (RFB inside the ring's outline, the DAC's vertical gaps closed: see "Relayout after
Matt's review" below). Three cells, all from generators (no hand-drawn GDS), Metal1-Metal4 only:

| Cell | Generator | Size | Contents |
|---|---|---|---|
| `ring_vco` | `layout/gen/ring_vco.py` | 37.12 × 9.64 µm = 358 µm² (2026-12-30; was 30.67 × 12.44 = 382 with RFB below the outline) | 5-stage ring (the `ring5.py` core, geometry unchanged) + Cc + RFB + clock tap B1-B4b |
| `coarse_dac` | `layout/gen/coarse_dac.py` | 146.72 × 146.28 µm = 21,461 µm² (2026-12-30; was 146.72 × 160.03 = 23,480) | bit array, base, MD / MDB, switches, RF / CF, RB / CBB, 28 dummies |
| `ring_dac` | `layout/gen/ring_dac.py` | 147.03 × 158.41 µm = 23,292 µm² (2026-12-30; was 147.03 × 174.97 = 25,726) | the two, wired on vg and vss (18 % of the 2 × 2 VAPWR template) |

Shared helpers: `layout/gen/rdlib.py` (cells, via arrays, pins), `rdref.py` (LVS references from the xschem
netlists), `rd_pex.sh` (magic C-only extraction), `rd_pexbody.py` (resistor-body caps, below).

## Results (first cut, 2026-12-29; the 2026-12-30 relayout's are under "Relayout after Matt's review")

| Check | ring_vco | coarse_dac | ring_dac |
|---|---|---|---|
| KLayout DRC (SG13G2 deck, no density, `--mp=2`) | 0 violations, 35-41 s | 0 violations, 54-58 s | 0 violations, 52 s |
| KLayout LVS against the xschem netlist | match, no property errors, 3.5 s | match, no property errors, 5 s | match, 6 s |
| Mutation (copy of the generator, must fail) | B4an 9.2 → 9.6 µm: FAIL (W mismatch); B4an fingers 2.3 → 2.5 µm in the reference: FAIL (W 10 vs 9.2); B1n 1.5 → 0.5 µm and RFB 12 → 24 µm in the reference: both FAIL | one bit-5 finger moved to bit 4: FAIL (MBIT4 W 130 vs 128, MBIT5 254 vs 256); switch 0's drain on the g1 spine: FAIL (g0 / g1 nets, SW0 / SN0) | (same cells) |
| magic C-only extraction | 59 devices, 75 C, no "shorted" (after the B1 fix; was 58 / 77) | 530 devices, 391 C, no "shorted" | 589 devices, 473 C, no "shorted" (after the B1 fix) |

A first net mutation, pins b0 and bn0 swapped, also fails, but only on the port names (the topology is the same
with two labels swapped), so it is not counted as a test.

## Benches: schematic (xschem sheet) against extraction

All logs clean (no error, singular, "Transient op started" or "timestep too small").

**Ring alone, ideal current feed** (`sim/vco/ring_pex.py --cell ring_vco`, the whole ring_vco sheet, ck / ck4
unloaded, 100 fF on vg, 27 °C; `sim/vco/results/ring_vco_pex.txt`, 7 min 49 s):

| Corner | I for 1.74 GHz, sch → pex | vg at 1.74 GHz, sch → pex | slowdown at equal current |
|---|---|---|---|
| ss 1.14 V | 226.1 → 228.0 µA | 0.144 → 0.143 V | 0.64 % |
| tt 1.20 V | 212.3 → 214.3 µA | 0.280 → 0.279 V | 0.70 % |
| ff 1.26 V | 198.1 → 200.0 µA | 0.416 → 0.415 V | 0.74 % |

**vg headroom at ss: 0.143 V on the extraction against the DAC's about 0.14 V, about 3 mV spare.** The layout costs
only 1 mV; the tap (Cc 9 fF on n1) already costs about 5 mV in the schematic (the 0.149 V of STATUS was the ring
without the tap). At the current supply corner (1.16 V, CLAUDE.md) there is more room; this bench still uses 1.14 V.

**sim_check** (`tools/osic-mac python3 xschem/gen/sim_check.py ringpex dacpex_rd`, 24 s): ring + tap + TSPC cell ÷2
at 200 µA, tt: **1662.07 MHz (xschem) → 1650.42 MHz (extraction), −0.70 %**, ÷2 in both. DAC, code 16, vg 0.29 V,
bias B and fine leg from their sheets: **193.693 → 193.682 µA**; vbf 0.268344 → 0.268344 V, vbbf 0.299978 →
0.299974 V. (The brief's 197.89 µA is the old bench; the xschem sheets give 193.69 µA since bias B's sheet changed
today, R1 / RC split into segments by the bias B layout: not a DAC effect.)

**DAC, ideal 24 µA references** (`sim/dac/coarse_dac.py --pex`, `sim/dac/results/coarse_dac_pex.txt`, 15 s):
schematic and extraction agree to the 4th digit at ss / tt / ff, vg 0.15 / 0.3 V: e.g. tt, vg 0.15 V: LSB 1.611
µA both, bit 5 31.987 / 31.987 LSB, base 143.52 / 143.51 µA, full scale 244.94 / 244.93 µA. (C-only: the extraction
has no wiring R, so a DC bench can only show the device side; see "IR drop" below.)

**Bias B + DAC + ring** (`sim/dac/bias_dac_ring.py --pex`, code 37, c = 12, 1.2 V; bias B inline as the bench;
`sim/dac/results/bias_dac_ring_pex.txt`, 10 min): the extraction runs 0.9-1.2 % slower than the sheets (ss 2101.7 →
2082.3, tt 2146.8 → 2122.4, ff 2160.7 → 2134.7 MHz at 20 °C) and vg is 1-2 mV higher (more current: the slower
ring sits at a slightly higher vg for the same DAC current). Drift 20 → 40 °C: ss −14.4 / −12.3, tt −10.5 / −9.3, ff
−18.0 / −16.6 MHz. **These runs carry the start-up kick of STATUS 0s** (vbbf rises 10-11 mV during the 40 ns, the
same in both to 0.1 mV), which is why both sit about 150 MHz above the inline bench (gates straight on vb, no
filters); the like-for-like comparison holds, the absolute numbers do not. The rerun with vg started at its running
value is below.

**The same with vg held during the op** (`--vgic ss=0.137,tt=0.215,ff=0.299`,
`sim/dac/results/bias_dac_ring_pex_vgic.txt`, 11 min 43 s): vbbf now moves only 0.5-0.7 mV in the 40 ns (was
10-11 mV). The ic values came from the kicked run and the real running vg is 0.18-0.34 V, so a second pass at those
values would be cleaner still.

| Corner | f 20 °C, sch → pex | f 40 °C, sch → pex | drift 20 → 40 °C, sch / pex | vg 20 °C, sch / pex |
|---|---|---|---|---|
| ss | 1853.4 → 1842.2 MHz (−0.60 %) | 1850.3 → 1840.2 | −3.1 / −2.0 MHz | 0.179 / 0.180 V |
| tt | 1866.3 → 1852.5 MHz (−0.74 %) | 1862.3 → 1849.6 | −4.0 / −2.9 MHz | 0.258 / 0.259 V |
| ff | 1860.4 → 1845.1 MHz (−0.82 %) | 1851.1 → 1837.1 | −9.2 / −8.0 MHz | 0.341 / 0.342 V |

(The inline bench gives 1939.6 / 1969.9 / 1998.4 MHz at 20 °C: its DAC has no switches or filters and its ring no
tap; the comparison that is about the layout is sch against pex.) The extraction is about 1 MHz per 20 °C less
temperature-sensitive than the sheet, inside the 3-3.4 MHz mismatch spread of the null.

## Relayout after Matt's review (2026-12-30)

Done by Claude. The schematic is unchanged; the DAC's always-on base stays at 120 fingers (Matt, 2026-12-30: the
base count is revisited at the final floorplan). Old and new renders: `build/ringdac_relayout/old_<cell>.png` (the
git HEAD GDS) and `new_<cell>.png`; the old extractions are kept in `build/ringdac_relayout/old_pex/`.

**ring_vco.** Matt: "fine, except the resistor hanging off the bottom: bring it inside the rectangular outline
(otherwise awkward to floorplan). Re-check the tap (full swing, duty) on the extraction after." Caution passed on:
keep RFB away from the ring nodes n1-n5 or shield it.
- RFB is now 5 vertical rhigh segments of 0.5 × 2.4 µm in series (a meander, joints alternately at the top and the
  bottom), in a column between the Cc comb and B1, in the strip between the vss tap and the n-well. 2 × 6 µm
  segments do not fit vertically there (EXTBlock must stay 0.31 µm from the tap's and the PMOS's pSD: 3.99 µm of
  room against 4.22 µm for a 3 µm segment, so 4 × 3 µm does not fit either).
- g1 joins at the bottom of the first segment, straight into the comb's right spine (Metal1); o1 leaves the top of
  the last one on Metal3 to B1's output pad. The comb's g1 spine (Metal1-3, the full comb height) stands between
  the ring's n1 fingers and the resistor; the ring core (n2-n5) is at least 2.5 µm away, on the other side of
  the comb. Extracted
  coupling from the resistor to any ring node: 1.1 aF (n1 to the first joint), 4 aF of body cap; 0 to n2-n5.
- Cost: the cell is 6.45 µm wider (B1-B4a move right) and 2.80 µm lower: 30.67 × 12.44 = 382 µm² → 37.12 × 9.64 =
  358 µm², now a plain rectangle. Node caps: g1 12.10 → 12.06 fF, o1 3.27 → 2.53 fF (the long Metal3 risers to the
  old resistor are gone); n1-n5, o2, o3, ck, ck4, vg unchanged to 0.02 fF.

**coarse_dac.** Matt: "looks good; too much vertical space wasted between the 3 vertical blocks: tighten it up
(keep the common centroid; the growth room for a base row is a floorplan reservation, not empty space inside the
cell)." Caution passed on: check what the gaps carry (vss spine, vg) before tightening, and keep the IR-drop result.
- What the gaps carried: only vertical runs (the vg spine and the 2 µm Metal2 vss spine at the right edge, the
  vbbf / vbb Metal4 risers left of the base array, the g0-g5 / vb / vbf Metal3 spines at the left). The gap under
  the base array came from starting it over the resistor stack (35.7 µm tall) although it lies right of it; the gap
  over it came from the switch column (6 × 3.6 µm, over the resistor stack) pushing the bit array up.
- Now the base array starts 1.5 µm over the capacitor rows and the bit array 1.5 µm over the base array (it still
  clears the resistor stack). The switches stay over the resistor stack at the left edge, beside the bit array's
  lower rows; their g_j outputs reach the spines on Metal4 (the bit array's Metal2 gate lines start at their spines
  and run right, so a Metal2 crossing would short them). The spines, the vg spine and the vss spine are simply
  13.75 µm shorter.
- Common centroid, row structure, MD, dummies and the bit map are unchanged (the generator prints the same map).
- 146.72 × 160.03 = 23,480 µm² → 146.72 × 146.28 = 21,461 µm² (−8.6 %). ring_dac: 147.03 × 174.97 = 25,726 µm² →
  147.03 × 158.41 = 23,292 µm² (−9.5 %; 18 % of the 2 × 2 VAPWR template).

**Checks** (all on the new layouts; DRC with `MP=1`, the Mac being shared)

| Check | ring_vco | coarse_dac | ring_dac |
|---|---|---|---|
| KLayout DRC (no density) | 0 violations, 34 s | 0 violations, 43 s | 0 violations, 46 s |
| KLayout LVS | match, 0 errors (RFB extracted as one rhigh, l = 12 µm) | match, 0 errors | match, 0 errors |
| Mutation (generator copies in `build/ringdac_relayout/mut/`) | RFB segments 2.4 → 2.6 µm: FAIL (l = 13 µm); one meander joint left out: FAIL (9.6 + 2.4 µm, two resistors) | switch 0's Metal4 output on the g1 spine: FAIL (g0 off the array, g1 16 µm wide); one bit-5 finger's gate moved to bit 4: FAIL | (same cells) |
| magic C-only extraction | 62 devices, 109 C, no "shorted" | 530 devices, 412 C, no "shorted" | 592 devices, 536 C, no "shorted" |
| magic R+C extraction (`rd_pexrc.sh`) | 309 R, no "shorted" | 3426 R, no "shorted" | 1980 R, no "shorted" |

All five resistor bodies of the ring were found by `rd_pexbody.py` (vertical bodies: the generator's sidecar now
marks them, and `ring_dac.py` mirrors them by their 0.5 µm width, not their length).

**Ring, ideal current feed** (`TAG=_relayout MAXPAR=1 tools/osic-mac python3 sim/vco/ring_pex.py --cell ring_vco
--only pex --curr 190,250`, `sim/vco/results/ring_vco_pex_relayout.txt`, 2 min 55 s; only the extraction was rerun,
on 190-250 µA, the sheet's runs read from their earlier files; ck / ck4 unloaded, 27 °C):

| corner | I for 1.74 GHz, sheet / old pex / new pex | vg, sheet / old / new | ck duty, sheet / old / new | ck rise / fall, old → new |
|---|---|---|---|---|
| ss 1.14 V | 232.7 / 231.8 / 231.7 µA | 0.139 / 0.141 / 0.141 V | 48.62 / 47.95 / 48.03 % | 34.1 / 30.6 → 34.0 / 30.4 ps |
| ss 1.16 V | 233.1 / 232.3 / 232.1 µA | 0.157 / 0.159 / 0.159 V | 48.73 / 48.16 / 48.22 % | 32.9 / 29.4 → 32.8 / 29.2 ps |
| tt 1.2 V | 219.1 / 218.8 / 218.6 µA | 0.274 / 0.275 / 0.275 V | 49.05 / 48.86 / 48.87 % | 26.7 / 23.5 → 26.6 / 23.5 ps |
| ff 1.26 V | 204.7 / 204.9 / 204.7 µA | 0.410 / 0.411 / 0.411 V | 49.35 / 49.31 / 49.32 % | 21.2 / 19.0 → 21.1 / 19.0 ps |

Frequency against current is unchanged to 0.2 µA (MHz/µA at 1.74 GHz: 5.80 / 5.80 / 6.14 / 6.54, old 5.80 / 5.80 /
6.14 / 6.53); vg headroom at ss 1.14 V is the same 0.141 V.

**Tap with the real load** (`CORNERS=ss114,tt120,ff126 MAXPAR=1 tools/osic-mac python3 sim/vco/tap_sweep.py relayout
'[{"corner":"ss114","par":1.5}]'`, `sim/vco/results/tap_sweep_relayout.txt`, 4 min 19 s; ck into the divider's
TSPC ÷2, ck4 into the TSPC ÷4, as `tap_sweep_final.txt`; ss 1.16 V not rerun):

| corner | ck pp, old → new | ÷2 | ck duty, old → new | ck4 duty, old → new | ÷4 | I for 1.74 GHz, old → new |
|---|---|---|---|---|---|---|
| ss 1.14 V 40 °C | 1.257 → 1.257 V | yes | 47.54 → 47.66 % | 47.78 → 47.90 % | yes | 231.4 → 231.2 µA |
| ss 1.14 V, par 1.5 | 1.260 → 1.259 V | yes | 46.12 → 46.57 % | 46.23 → 46.73 % | yes | 231.7 → 231.6 µA |
| tt 1.2 V 27 °C | 1.280 → 1.280 V | yes | 48.68 → 48.69 % | 48.97 → 48.98 % | yes | 219.0 → 218.8 µA |
| ff 1.26 V 27 °C | 1.322 → 1.322 V | yes | 49.18 → 49.19 % | 49.47 → 49.48 % | yes | 205.0 → 204.7 µA |

Full swing and both dividers at every corner; duty the same or slightly better (0.45 % at ss with +50 % g1 / o1
parasitics, from o1's smaller wiring cap).

**DAC** (`TAG=_relayout MAXPAR=1 tools/osic-mac python3 sim/dac/coarse_dac.py --pex`, then `coarse_dac_irdrop.py`;
`sim/dac/results/coarse_dac_pex_relayout.txt`, `coarse_dac_irdrop_relayout.txt`; 62 s + 31 s, logs clean):
- Code steps, sch / pex / rc at ss / tt / ff and vg 0.15 / 0.3 V: the C-only extraction gives the same numbers as
  before to 0.001 LSB; on the R+C one every bit weight moved by at most 0.012 LSB from the old R+C result, and
  the 31 → 32 step by at most 0.0007 LSB (worst: ff, vg 0.15 V, −0.0092 LSB; was −0.0098).
- IR drop, vg 0.3 V, full scale: MD mean (min-max) 0.529 (0.038-0.951) mV, was 0.529 (0.038-0.960); bit mean − MD
  mean b0..b5 −0.031 −0.005 +0.015 +0.008 +0.006 +0.005 mV (was −0.028 −0.009 +0.014 +0.008 +0.006 +0.005);
  MBASE / MDB 1.146 / 1.152 mV (was 1.176 / 1.182: the shorter vss spine); bottom-left pin only, MD 4.83 mV (was
  4.98).
- Weights against the sheet: largest change rcbl, b5 at full scale, vg 0.15 V: −0.054 LSB (was −0.055); at vg
  0.3 V −0.021 (was −0.038); rc b5 alone +0.030 LSB at vg 0.3 V (was +0.017). All within 0.06 LSB, below the
  0.1 LSB threshold: the IR-drop result holds.
- **Bench fix:** `coarse_dac_irdrop.py` gave each resistor on the bare vss port node to the nearest vss pin; with
  the DAC now 146 µm tall the bottom bus's far end (145.7, 2.0 µm) came out nearer the top pin than the
  bottom-left one, so "rcbl" lost every resistor (48 µA, a division by zero). It now compares y only (the pins are
  at the bottom and the top), which gives the old extraction the same assignment as before.

**Not rerun** (to keep within the shared Mac's budget, about 9 min of simulation here): `bias_dac_ring.py --pex`
(10-12 min, the DAC + ring with bias B), `sim_check.py ringpex dacpex_rd`, the tap at ss 1.16 V, and the full
current sweep of the sheet. Given the node caps above, none is expected to move by more than the 0.1 % seen here.
`docs/img/layout_ring_vco.png` / `layout_coarse_dac.png` (`docs/img/gen_block_layouts.py`) still show the first cut.

## Layout choices for Matt to review (not in docs/layout_constraints.md)

Ring VCO
- Ring core: `ring5.py` copied unchanged (folded PMOS, NMOS unfolded, single cuts on its gate pads, drain vias and
  loop vias: the reused geometry keeps them; every new via has at least 2 cuts).
- **Cc (9 fF) is a Metal1-3 interdigitated comb** between n1 and g1 (15 fingers, 0.83 µm overlap, set from the
  extraction: 8.99 fF). No MIM here, and a MOS cap would put a gate on n1. LVS cannot see it (it is coupling, not a
  device), so the LVS reference leaves Cc out with Cw1-5 / Cvg; the extraction has it. The comb's own C to
  substrate adds about 1.5 fF to n1 and g1.
- Tap inverters: PMOS over NMOS rows aligned with the ring's, one poly bar per stage in the gap, gate contact left
  of the device; order B1 B2 B3 **B4b B4a** (B4a, the divider clock, last: ck leaves on Metal2 at the right edge;
  ck4 goes up on Metal4 to the top edge). B4a's input o3 runs on Metal3 under B4b.
- **B4a's 9.2 / 18.4 µm is drawn as 4 / 8 fingers of 2.3 µm.** The sheet now says the same (Matt, 2026-12-29:
  keep the layout, change the schematic; was m = 4.6 / 9.2 of 2 µm): see "B4a: sheet changed to the layout" below.
- RFB (rhigh 0.5 × 12 µm since the tap fix; was 24 µm) as **5 vertical 2.4 µm segments in series** (LVS adds them:
  l = 12) between the Cc comb and B1, inside the cell (2026-12-30; was 2 × 6 µm hanging below the vss rail).
- B1n was 0.5 µm with one contact per strip; at 1.5 µm (tap fix) it has room for more (the pcell's contacts).

Coarse DAC
- **Bit array: one diffusion per row**, strips vss | drain | vss | ..., each finger pair sharing a drain; a finger
  belongs to a bit only through its gate line, so every unit sees the same neighbours. 14 rows × (22 + 2 dummies).
- **Common centroid** (Matt's rule, kept): the 14 × 18 bit block is mirrored in x and y, so every bit is made of
  orbits of 4 mirror images and its centroid is the array centre; within a quadrant the bits are interleaved by
  distance from the centre (bit = 5 − trailing zeros of the rank). Mirror pairs also have opposite source / drain
  orientation, so each bit has as many fingers of each. Map (D = MD; rows 7-13 mirror rows 6-0):
  ```
  D D 5 5 5 5 5 4 4 3 0 0 3 4 4 5 5 5 5 5 D D
  D D 4 5 3 4 2 5 5 5 5 5 5 5 5 2 4 3 5 4 D D
  D D 3 5 1 5 5 4 5 4 1 1 4 5 4 5 5 1 5 3 D D
  D D 4 4 5 4 5 3 4 3 5 5 3 4 3 5 4 5 4 4 D D
  D D 2 5 5 4 4 5 4 5 5 5 5 4 5 4 4 5 5 2 D D
  D D 4 5 5 3 5 5 2 3 4 4 3 2 5 5 3 5 5 4 D D
  D D 5 3 5 2 5 5 4 5 5 5 5 4 5 5 2 5 3 5 D D
  ```
  Bit 0 lands at the centre of the top and bottom rows (mid-rank in the radial order); a "LSB in the middle" order
  is an easy change in `bit_rows()` if Matt prefers it.
- **MD (the diode, 56 fingers) sits in the outer pair of every row**, inside the dummies: same unit, same rows, its
  centroid also at the centre, and it buffers the bits from the array edge.
- **Dummies: one finger at each row end (28), every terminal on vss** (schematic changed, below). No dummy rows top
  and bottom (the y edges are symmetric for every bit; a dummy row each side would cost about 1,800 µm²).
- Base (MBASE 120 + MDB 18, 2/2 µm): the same row structure, 3 rows of 23 pairs, MDB in the 3 middle pairs of each
  row, no dummies (no matching need). **Base kept at 120 fingers** as the sheet (Matt's 108 is pending).
- Switches SW / SN: one 2-finger diffusion per bit (vbf | g_j | vss), in a column at the left with its own p+ tap,
  over the resistor stack and beside the bit array's lower rows; each g_j reaches its Metal3 spine on Metal4
  (2026-12-30; was Metal2 below the bit array).
- RB 462 µm as 21 × 22 µm rhigh segments and RF 31 µm as 2 × 15.5 µm, stacked bottom left (LVS adds series
  segments; the sheet keeps one resistor each). Each segment has its own two contact heads: the extraction has 21 ×
  the heads of one 462 µm resistor (a fraction of a percent of 1.5 MΩ).
- CF and CBB: one 10/10 µm multi-finger NMOS row each (11 and 10 fingers), gate bar on Metal1 + Metal2.
- **Filtered nodes vbf / vbbf in the bottom-left corner, far from the ring** (top right in ring_dac): extracted
  coupling from every ring / tap node to vbf, vbbf, vbb and g0-g4 is 0 aF; to vb 25 aF, to g5 6 aF. Long runs of vb,
  vbb, vbf and vbbf use Metal4 (vb also a Metal3 spine down to its pin).
- Pins: b0..b5, bn0..bn5 left edge (Metal2); vb (Metal3) and vbb (Metal4) bottom edge; vg (Metal3) top edge; vss
  (Metal2) bottom bus and right spine.

ring_dac
- The ring is mirrored in x and sits on top of the DAC with its core over the DAC's vg spine at the right edge: vg
  is a 3 µm Metal3 strap about 7 µm long into the ring's vg bus; the DAC's vss spine runs on into the ring's vss rail.
  The tap lies over the DAC's top rows; ck is brought to the top edge on Metal4 next to ck4.
- The cell's top-left corner beside the ring (about 110 × 12 µm since 2026-12-30; was 117 × 15 µm) is empty: room for the divider's first cell next to
  ck, or the floorplan can reshape the DAC. Area left as information (too early to optimise).
- The tap's internal nets are labelled tap_g1, tap_o1.. in ring_dac (the DAC has its own g1).

## Not done / risks
- **Fixed (2026-12-29): the drawn clock tap gave no clock at ss on the extraction.** B1 is now × 3 and RFB half
  as long; see "Clock tap: sweep and fix".
- The ring's vg headroom at ss 1.14 V is now about 1 mV (0.141 V on the extraction against the DAC's about 0.14 V; the B1 fix cost 2 mV). At the supply corner 1.16 V, vg is 0.159 V (about 19 mV spare).
- No Monte Carlo on the extraction (mismatch is the same model on both).
- Density and antenna not checked (KLayout DRC run without density).
- `layout/drc.sh`: changed `--mp=4` to `--mp=${MP:-2}` (the handoff's 2 threads); other blocks' calls are unaffected
  apart from the thread count.

## IR drop on the DAC's vss (R+C extraction, 2026-12-29)

Matt asked for real numbers for the drop on the vss spine. `layout/gen/rd_pexrc.sh <cell>` runs `layout/pex.sh`
(magic C and RC runs, `extresist tolerance 10`) on the joint-labelled copy, then `rd_rcfix.py`, pexfix and
`rd_pexbody.py`: `layout/pex/coarse_dac_rc.spice` (530 devices, 3423 R, 1061 C, 2960.3 fF, the C-only total) and
`layout/pex/ring_dac_rc.spice` (588 devices, 2162 R, 1335 C, 3011.4 fF), no "shorted", 4 s each.
(`layout/rcfix.py` looks for a substrate named "VSS" and these cells' raw netlists name it "vss", so it printed an
empty scale list and left extresist's double-counted C in place: 3953.8 fF in place of 2960.3. `rd_rcfix.py` is the
same method for "vss" and f / p units. Other blocks using `layout/pex.sh` may want to check that its scale list is
not empty.)

The cell has two vss pins, the top of the Metal2 spine (by the vg pin) and the Metal2 bus at the bottom-left
corner; magic ties both to the one port node. `sim/dac/coarse_dac_irdrop.py` runs the RC netlist with both pins on
ground ("rc"), the spine-top pin only ("rctop") and the bottom-left pin only ("rcbl"), against the sheet's netlist
("sch"): tt, 27 °C, ideal 24 µA into vb and vbb, vg 0.3 V (and 0.15 V), DC op, 55 s
(`sim/dac/results/coarse_dac_irdrop.txt`). Source voltage of each unit finger against the vss pin (the extracted
sub-node at its source contact), vg 0.3 V:

| | full scale (63) | code 31 | code 32 |
|---|---|---|---|
| rc: MD (56 fingers), mean (min-max) | 0.529 (0.038-0.960) mV | 0.437 | 0.439 |
| rc: bit fingers, mean per bit | 0.50-0.54 mV | 0.43-0.44 | 0.43-0.44 |
| rc: bit mean − MD mean, b0..b5 | −0.028 −0.009 +0.014 +0.008 +0.006 +0.005 mV | within ±0.008 | within ±0.010 |
| rc: rows, bottom → top | 0.95 0.81 0.81 0.72 0.72 0.61 0.61 0.50 0.50 0.37 0.37 0.23 0.23 0.05 mV | 0.85 … 0.03 | 0.85 … 0.03 |
| rc: MBASE / MDB mean | 1.18 / 1.18 mV | 1.08 | 1.09 |
| rctop: MD mean (min-max) | 0.66 (0.04-1.23) mV | 0.56 | 0.56 |
| rcbl: MD mean (min-max) | 4.98 (4.79-5.08) mV | 4.03 | 4.06 |
| rcbl: bit mean − MD mean | −0.048 … +0.018 mV | −0.014 … +0.007 | −0.016 … +0.007 |

The drop is a gradient from row to row (one row pair to the next: about 0.1 mV), the same in both rows of a pair:
the common centroid puts every bit in every row pair, so each bit's mean source voltage is within 0.05 mV of MD's.
With the bottom-left pin only, the whole array sits about 4-5 mV up (the 12.8 Ω bottom bus carries the full
current), but MD sits there too.

Weights in LSB (LSB = I(1) − I(0); "@63" = I(63) − I(63 − 2^j), the bit with every other bit on; step = (I(32) −
I(31)) / LSB − 1), vg 0.3 V:

| net | LSB µA | full µA | b5 alone | b4@63 | b5@63 | 31 → 32 step |
|---|---|---|---|---|---|---|
| sch | 1.7400 | 267.378 | 31.978 | 15.978 | 31.959 | −0.0023 |
| rc | 1.7420 | 267.803 | 31.995 | 15.978 | 31.963 | −0.0023 |
| rctop | 1.7420 | 267.772 | 31.991 | 15.976 | 31.960 | −0.0029 |
| rcbl | 1.7380 | 267.235 | 31.977 | 15.954 | 31.921 | −0.0029 |

Largest change from the sheet: rcbl, b5 at full scale, −0.038 LSB (vg 0.15 V: −0.055 LSB, 0.17 % of b5); the 31 →
32 step changes by at most 0.0012 LSB. Every bit alone and in situ is within 0.06 LSB of the sheet, at both vg.
**Below the 0.1 LSB threshold: the layout is left as it is.** `coarse_dac.py --pex` now also runs the RC netlist
("rc") and codes 31 / 32 (25 s): at ss / tt / ff and vg 0.15 / 0.3 V, rc against sch: bit weights within 0.02 LSB,
31 → 32 step within 0.0006 LSB, base current +0.1-0.2 % and vbf +0.5 mV, vbbf +1.2 mV (MD's and MDB's own source
drop, which their mirrors share). If the top-level vss connects only at the bottom-left corner, the array's ground
moves up 4-5 mV, a common gain change that the calibration removes; connecting at the spine top (by the ring) is
better and costs nothing.

## B4a: sheet changed to the layout (2026-12-29)

Matt: keep B4a as laid out (4 / 8 fingers of 2.3 µm) and change the sheet (`xschem/gen/analog.py` `ring_vco()`,
was m = 4.6 / 9.2 of 2 µm, the bench's `--s4 1.15` through `biaslib._fing`). `layout/ref/*.spice` regenerated
(MB4an w=2.3u m=4, MB4ap w=2.3u m=8); LVS ring_vco and ring_dac: match. Mutation: B4an 2.3 → 2.5 µm in the
reference: FAIL (W 10 against 9.2). **Limit:** the old reference (w=2u m=4.6) also passes, because the KLayout deck
compares W × m after combining fingers: LVS checks B4a's total width, not its finger width. The finger width is
held by the sheet (check.py) and the generator.

Benches, sheet before (sch0, `build/ring_dac/ring_vco_before.sch`) → after (sch), and the extraction (pex):
`sim/vco/ring_pex.py --cell ring_vco --before build/ring_dac/ring_vco_before.sch` (12 min 0 s; it now also
measures ck / ck4 at the 1.74 GHz current, unloaded, rise / fall 10-90 %, duty at VDD / 2):

| corner | I at 1.74 GHz sch0 / sch / pex | ck rise sch0 / sch / pex | ck fall | ck duty |
|---|---|---|---|---|
| ss 1.14 V | 226.1 / 226.1 / 228.0 µA | 35.2 / 35.3 / no clock ps | 30.4 / 30.1 / no clock ps | 45.08 / 45.02 % / no clock |
| tt 1.2 V | 212.3 / 212.3 / 214.3 µA | 26.8 / 26.8 / 30.7 ps | 23.6 / 23.4 / 26.4 ps | 48.29 / 48.25 / 45.22 % |
| ff 1.26 V | 198.1 / 198.1 / 200.0 µA | 21.1 / 21.2 / 23.3 ps | 18.8 / 18.7 / 20.8 ps | 49.18 / 49.15 / 48.58 % |

The change is invisible in frequency and vg (to 0.1 µA, 1 mV) and within 0.3 ps / 0.06 % on ck. `sim_check.py
ring ringpex` (41 s): bench 1662.07 MHz → xschem 1662.07 MHz (waveforms differ by up to 11 mV), extraction 1650.42
MHz. ck4 (B4b, unchanged) the same within 0.1 ps. The extraction's tt duty, 45.2 %, is 3 % lower than the sheet's,
and at ss there is no clock: see "Not done / risks".

`sim/div/clkbuf.py` (the divider's bench, `--s4 1.15`) still builds B4a as m = 4.6 of 2 µm: the same device in
total width; the sheet and layout now use 2.3 µm fingers. That file belongs to the divider work and is not changed
here.

## Clock tap: sweep and fix (2026-12-29)

**Problem.** On the extraction the drawn tap (B1 0.5 / 1 µm, Cc 9 fF, RFB 0.5 × 24 µm) gave no clock at ss 1.14
and 1.16 V. The divider agent's copy of the tap (`clkbuf`, layout/divider_notes.md) fails the same way. Matt: "Do a
sweep of all 3 and make a decision with all the info."

**Sweep.** `sim/vco/tap_sweep.py` edits the extracted ring_vco netlist per point: B1 width × 1 / 1.5 / 2 / 3 / 4
(P / N ratio kept, L already at the 0.13 µm minimum); Cc 9 / 12 / 15 / 20 fF (the comb's bottom plate scaled with
it); RFB length × 0.5 / 1 / 2; B2 width × 0.5 / 2 and P / N ratio 1.5 / 2.5 / 3 (the divider agent's trip-point
idea); B4b × 1.5 / 2. The load is the real next stage: ck drives the divider's extracted first TSPC cell
(layout/pex/tspc23.spice, ÷2) through 5 fF; ck4 drives Matt's TSPC ÷4 extraction (layout/pex/quad_div4.spice, ck pin
36.9 fF) through 5 fF. Ideal current feed at the current for 1.74 GHz (two runs per point), 100 fF on vg; ss at
40 °C, tt and ff at 27 °C; "par 1.5" = every extracted parasitic on g1 and o1 (except Cc) × 1.5, for layout
variation. MAXPAR=4: ss stage 56 points in 24 min, corner stage 20 points in 7 min, check of the final layout 4 min.
Results: `sim/vco/results/tap_sweep_ss.txt`, `tap_sweep_corners.txt`, `tap_sweep_final.txt`.

At ss 1.14 V 40 °C, one knob at a time from the drawn tap (ck peak to peak, ÷2 working, duty; ring frequency
shift at equal current; extra ring current for 1.74 GHz):

| change | par 1: ck pp / ÷2 / duty | par 1.5: ck pp / ÷2 / duty | ring df | ring dI |
|---|---|---|---|---|
| drawn tap | 0.015 V / no / - | 0.004 V / no / - | 0 | 0 |
| B1 × 1.5 | 1.03 V / yes / 27.7 % | 0.09 V / no / - | −5.5 MHz | +1.0 µA |
| B1 × 2 | 1.27 V / yes / 43.3 % | 1.06 V / yes / 29.3 % | −10.9 MHz | +1.9 µA |
| **B1 × 3** | 1.26 V / yes / 47.1 % | 1.26 V / yes / 44.9 % | −20.6 MHz | +3.6 µA |
| B1 × 4 | 1.26 V / yes / 47.9 % | 1.26 V / yes / 47.0 % | −28.4 MHz | +4.9 µA |
| Cc 12 / 15 / 20 fF | 0.07 / 0.31 / 0.78 V, no | 0.01 / 0.01 / 0.03 V, no | −15 / −29 / −51 MHz | +2.7 / +5.2 / +9.1 µA |
| RFB × 0.5 / × 2 | 0.02 / 0.01 V, no | no | +1 / −5 MHz | |
| B2 × 0.5 / × 2 | 0.10 / 0.004 V, no | no | 0 | |
| B2 P/N 1.5 / 2.5 / 3 | 0.003 / 0.77 / 0.02 V, no | no | 0 | |
| B4b × 1.5 / × 2 | 0.01 V, no | no | 0 | |

Combinations (B1 × 2 / × 3 with Cc 12 / 15 and RFB × 0.5 / 1 / 2, all in tap_sweep_ss.txt) all work at par 1; Cc
buys a little duty at 3-5 µA per 3 fF. Shorter RFB helps duty under extra parasitics: B1 × 2, Cc 12 at par 1.5:
44.5 % (RFB × 0.5), 42.1 % (× 1), 30.3 % and no ÷4 (× 2). Only B1 alone fixes the tap: Cc, RFB, B2 and B4b alone do
not. At every working point the tap draws about 1.05-1.09 mA at ss (1.18 mA tt, 1.30-1.33 mA ff), almost all of it
B3 / B4a / B4b driving the two dividers, so criterion 4 does not separate them.

Candidates at every corner (tap_sweep_corners.txt; duty of ck, the ÷2 and ÷4 work at all of them):

| candidate | ss 1.14 V | ss 1.16 V | tt 1.2 V | ff 1.26 V | ss 1.14 V par 1.5 | ring dI at ss / tt / ff |
|---|---|---|---|---|---|---|
| B1 × 3 | 47.1 % | 47.6 % | 48.7 % | 49.3 % | 44.9 % | +3.6 / +4.1 / +4.2 µA |
| **B1 × 3, RFB × 0.5** | 47.7 % | 48.0 % | 48.7 % | 49.2 % | 46.4 % | +3.9 / +4.6 / +4.9 µA |
| B1 × 4 | 47.9 % | 48.2 % | 48.8 % | 49.4 % | 47.0 % | +4.9 / +5.4 / +5.4 µA |
| drawn tap (for reference) | no clock | no clock | 44.8 % | 48.4 % | no clock | 0 |

**Decision: B1 × 3 (NMOS 1.5 µm, PMOS 2 × 1.5 µm) and RFB 0.5 × 12 µm; Cc stays 9 fF.**
- Criterion 1 (full swing and ÷2 at ss 1.14 V with +50 % g1 / o1 parasitics): all three pass; B1 × 3 alone keeps
  only 44.9 % duty there, so the RFB halving is the margin (46.4 %) for 0.3 µA.
- Criterion 2 (duty 45-55 % at every corner): 47.5-49.2 % on the final extraction.
- Criterion 3 (least ring load): B1 × 3 + RFB × 0.5 costs +3.9 µA at ss (vg −2 mV, below), against +4.9 µA for B1 × 4.
  Cc was not needed (Matt's tie-break: B1 / RFB before Cc).
- Criterion 4: the tap current is about the same for all.
- B4b (ck4 into the TSPC ÷4, 36.9 fF pin) does **not** need to grow: the ÷4 works at every corner and with +50 %
  parasitics; ck4 rise / fall 132 / 113 ps at ss 1.14 V, 101 / 88 ps tt, 78 / 73 ps ff, duty 47.8-49.5 %. Growing B4b
  would sharpen ck4 at the cost of more load on o3 (not swept in a working tap).

**Implemented.** `layout/gen/ring_vco.py` (B1 1.5 / 2 × 1.5 µm; RFB 2 × 6 µm in series), `xschem/gen/analog.py`
`ring_vco()` (B1 w 1.5 m 1 / w 1.5 m 2, RFB l = 12 µm, sheet note), `xschem/ring_vco.sch` regenerated,
`check.py` `ref_ring()` maps the bench's B1 / RFB to the new values (ring_vco MATCH, 28 devices). DRC 0 (ring_vco
29 s, ring_dac 29 s), LVS match (both), mutations B1n 1.5 → 0.5 µm and RFB 12 → 24 µm in the reference: both FAIL.
C extraction: ring_vco 59 devices, 75 C (g1 11.62 fF of which Cc 8.99, o1 2.79 fF); ring_dac 589 devices, 473 C. RC
extraction (`rd_pexrc.sh`): ring_vco 310 R, ring_dac 1985 R. No "shorted". ring_dac's size is unchanged.

Final extraction (tap_sweep_final.txt, the real load):

| corner | ck pp | ÷2 | ck rise / fall | ck duty | ck4 rise / fall | ck4 duty | ÷4 | I for 1.74 GHz | tap current |
|---|---|---|---|---|---|---|---|---|---|
| ss 1.14 V 40 °C | 1.257 V | yes | 81.6 / 71.3 ps | 47.5 % | 131.8 / 112.8 ps | 47.8 % | yes | 231.4 µA | 1.07 mA |
| ss 1.14 V, par 1.5 | 1.260 V | yes | 83.9 / 71.5 ps | 46.1 % | 135.2 / 113.4 ps | 46.2 % | yes | 231.7 µA | 1.06 mA |
| ss 1.16 V 40 °C | 1.253 V | yes | 78.8 / 69.1 ps | 47.9 % | 127.0 / 109.3 ps | 48.2 % | yes | 231.9 µA | 1.09 mA |
| ss 1.16 V, par 1.5 | 1.255 V | yes | 80.1 / 69.6 ps | 46.9 % | 128.7 / 110.0 ps | 47.2 % | yes | 232.2 µA | 1.08 mA |
| tt 1.2 V 27 °C | 1.280 V | yes | 61.9 / 53.6 ps | 48.7 % | 101.2 / 87.8 ps | 49.0 % | yes | 219.0 µA | 1.18 mA |
| ff 1.26 V 27 °C | 1.322 V | yes | 48.7 / 47.4 ps | 49.2 % | 77.8 / 73.1 ps | 49.5 % | yes | 205.0 µA | 1.32 mA |

`sim/vco/ring_pex.py --cell ring_vco --before build/ring_dac/ring_vco_before.sch` (now also ss 1.16 V; 27 °C, ck /
ck4 unloaded; 6 min 25 s with MAXPAR=3), sheet before (sch0: B1 0.5 / 1, RFB 24 µm) → sheet now (sch) → extraction:

| corner | I for 1.74 GHz sch0 / sch / pex | vg sch0 / sch / pex | ck duty sch0 / sch / pex |
|---|---|---|---|
| ss 1.14 V | 226.1 / 232.7 / 231.8 µA | 0.144 / 0.139 / 0.141 V | 45.1 / 48.6 / 48.0 % |
| ss 1.16 V | 226.5 / 233.1 / 232.3 µA | 0.163 / 0.157 / 0.159 V | 45.7 / 48.7 / 48.2 % |
| tt 1.2 V | 212.3 / 219.1 / 218.8 µA | 0.280 / 0.274 / 0.275 V | 48.3 / 49.1 / 48.9 % |
| ff 1.26 V | 198.1 / 204.7 / 204.9 µA | 0.416 / 0.410 / 0.411 V | 49.2 / 49.4 / 49.3 % |

The old extraction needed 228.0 µA at ss 1.14 V with vg 0.143 V: the fix costs +3.8 µA and 2 mV of vg there, leaving
about 1 mV over the DAC's 0.14 V at 1.14 V (19 mV at 1.16 V, the supply corner now in CLAUDE.md). The sheet is now
slightly slower than the extraction (the sheet's devices have no junction areas; B1's gate is a bigger share of g1
there). `sim_check.py ring ringpex` (tt, 200 µA, tap + TSPC ÷2): bench (old sizing) 1662.07 MHz → xschem 1621.11 MHz
(−2.5 %, the intended change; waveforms differ by up to 1.4 V on g1 / ck, as expected), extraction 1622.46 MHz
(+0.08 %); ÷2 in all three. bias_dac_ring --pex was not rerun.

## Schematic change
- `xschem/gen/analog.py` `coarse_dac()`: **MDUM, NMOS 2/5 µm m = 28, every terminal on vss** (the layout's end
  dummies), regenerated `xschem/coarse_dac.sch`. `xschem/gen/check.py` `ref_dac()` adds the same device to the bench
  reference, with a note: `check.py` still reports coarse_dac MATCH. KLayout's extraction leaves out a device with
  all terminals on one net, so `rdref.py` drops MDUM from the LVS reference (said in the reference's header).
- `xschem/gen/analog.py` `ring_vco()`: **B1 × 3 (N 1.5 µm, P 2 × 1.5 µm) and RFB 0.5 × 12 µm** (tap sweep, above).
- `xschem/gen/analog.py` `ring_vco()`: **B4a 4 / 8 fingers of 2.3 µm** (was m = 4.6 / 9.2 of 2 µm), regenerated
  `xschem/ring_vco.sch` (only the B4a lines and the note changed). `check.py` `ref_ring()` maps the bench's B4a
  (sim/div/clkbuf.py `--s4 1.15`) to the same, with a note: ring_vco MATCH (28 devices).

## Run commands
```
tools/osic-mac klayout -b -r layout/gen/ring_vco.py         # layout/ring_vco.gds (-rd ccl=<nm> sets Cc)
tools/osic-mac klayout -b -r layout/gen/coarse_dac.py       # layout/coarse_dac.gds (prints the bit map)
tools/osic-mac klayout -b -r layout/gen/ring_dac.py         # layout/ring_dac.gds
tools/osic-mac python3 layout/gen/rdref.py                  # layout/ref/{ring_vco,coarse_dac,ring_dac}.spice
tools/osic-mac layout/drc.sh layout/<cell>.gds <cell> build/ring_dac/drc_<cell>
tools/osic-mac layout/lvs.sh layout/<cell>.gds layout/ref/<cell>.spice <cell> build/ring_dac/lvs_<cell>
tools/osic-mac layout/gen/rd_pex.sh <cell>                  # layout/pex/<cell>.spice (C only)
tools/osic-mac layout/gen/rd_pexrc.sh <cell>                # layout/pex/<cell>_rc.spice (R+C)
tools/osic-mac python3 sim/dac/coarse_dac_irdrop.py         # vss IR drop, sim/dac/results/coarse_dac_irdrop.txt
# 2026-12-30 relayout: TAG=<suffix> names the results files (..._relayout.txt) so earlier ones stay
TAG=_relayout MAXPAR=1 tools/osic-mac python3 sim/vco/ring_pex.py --cell ring_vco --only pex --curr 190,250
CORNERS=ss114,tt120,ff126 MAXPAR=1 tools/osic-mac python3 sim/vco/tap_sweep.py relayout '[{"corner":"ss114","par":1.5}]'
TAG=_relayout MAXPAR=1 tools/osic-mac python3 sim/dac/coarse_dac.py --pex   # then coarse_dac_irdrop.py with the same TAG
MAXPAR=4 tools/osic-mac python3 sim/vco/tap_sweep.py ss      # tap sweep at ss 1.14 V 40 C (also: corners '<json>', final '<json>')
MAXPAR=2 tools/osic-mac python3 sim/vco/ring_pex.py --cell ring_vco [--before <old sheet copy>]
tools/osic-mac python3 sim/dac/coarse_dac.py --pex
MAXPAR=2 tools/osic-mac python3 sim/dac/bias_dac_ring.py --pex [--vgic ss=0.137,tt=0.215,ff=0.299]
tools/osic-mac python3 xschem/gen/check.py --no-mutants && tools/osic-mac python3 xschem/gen/sim_check.py ringpex dacpex_rd
```
The generators write `build/ring_dac/<cell>_bodies.json` and `<cell>_pex.gds` (the same layout with the resistor
joints labelled: KLayout LVS will not add series resistors across a named net, magic needs the names to place the
body caps); `rd_pex.sh` extracts that copy. magic reports each resistor's body as its own node: `rd_pexbody.py`
moves its caps half onto each end (a pi model), so no cap hangs on a floating node.
