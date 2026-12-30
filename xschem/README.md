# xschem schematics

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

xschem schematics of every analog block of the phase-locked loop (PLL), drawn from the SPICE netlists the benches
simulate. Matt designed the blocks (topologies, sizes, fingers). Claude (Anthropic's AI model, in Claude Code)
wrote the generator, the checks and this page, and the schematics come from that generator. They are not
hand-drawn.

- Every device is a real IHP SG13G2 / CMOS5L primitive (`sg13_lv_nmos`, `sg13_hv_pmos`, `rppd`, `rhigh`, `sg13g2_*`
  standard cells), with the same W, L, ng and m as the bench. A device wider than 2 µm is drawn as m fingers of 2 µm,
  as the benches simulate it.
- Drawing style (redrawn by Claude, 2026-12-27): drawn like a textbook circuit diagram, with the VDD rail at the top,
  VSS at the bottom and the signal left to right. Mirrors have the gate bar and the diode wire drawn, inverters are
  PMOS over NMOS, and stacks are drawn as stacks. Net labels are used only for supplies, bias lines (pb, nb, vbf, n2,
  zc), clocks (ck, mo1, mo6) and sheet pins. Internal nets keep the bench's node name as a name written on the wire.
  Where the body is the obvious rail, the MOS symbol is a 3-terminal copy of the PDK symbol (`sg13_*_*mos3.sym`, the
  body as a property), and its netlist line is the same as the PDK symbol's.
- Every sheet has a symbol (`.sym`). `pll_top.sch` connects the blocks.

## Blocks

| Block | Schematic | What it is | Drawn from (bench) | Status |
|---|---|---|---|---|
| Bias reference B | [`bias_ref_b.sch`](bias_ref_b.sch) | PTAT + CTAT sum (proportional / complementary to absolute temperature): constant-gm core, VGS/rppd core, start-up circuits, 13 + 12 finger copies into vb and vbb, 9 + 9 into icp_ref and 8 + 8 into hv_ref (charge pump, 2026-12-30) | `sim/pn/isf.py` `feed()` (= `sim/dac/bias_dac_ring.py`) | matches the bench |
| Coarse DAC | [`coarse_dac.sch`](coarse_dac.sch) | 6-bit binary current DAC (digital-to-analogue converter) into vg, diode-connected inputs, RC filters, the 120-finger base leg, NMOS gate switches | `sim/pn/isf.py --rbl 462 --cbbm 10`; switches from `sim/dac/vbf_settling.py` | matches; **base 120 fingers drawn, 108 pending the layout** |
| Fine leg | [`fine_leg.sch`](fine_leg.sch) | Vctrl to current into vg (V-to-I, PMOS 10:1, NMOS 1:1) | `sim/fine/fine_leg_full.py`, as in `sim/pn/isf.py` | matches |
| Ring VCO | [`ring_vco.sch`](ring_vco.sch) | 5-stage current-fed ring oscillator (voltage-controlled oscillator), clock tap S1-S4a to the divider, S4b to the ÷4 | `sim/div/clkbuf.py --newcell --s4 1.15` | matches; Cw / Cvg are wiring estimates |
| PFD | [`pfd.sch`](pfd.sch) | phase-frequency detector: standard-cell latch PFD + non-overlap switch drivers | `sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov` | matches |
| Charge pump | [`charge_pump.sch`](charge_pump.sch) | current-steering charge pump (CP), replica, dummy buffer, replica amplifier (3.3 V hv devices) | `sim/cp/cplib.py` `cpnet(replica="real")` + `bufnet()` | matches; bias from bias B's icp_ref / hv_ref (2026-12-30), I_cp trim icp_trim[1:0] on MNS (68 + 8 + 16) and MNSr (17 + 2 + 4), Matt's option B |
| Loop filter | [`loop_filter.sch`](loop_filter.sch) | C2 ∥ (R + C1), MOS capacitors | no bench of the whole filter: STATUS item 0w + `sim/lf/lf_moscap.py` device form | matches a hand-written reference; resistor type pending |
| TSPC ÷2/3 cell | [`tspc23.sch`](tspc23.sch) | true single-phase clock divide-by-2/3 cell, divider cells 1-2 | `sim/div/tspclib.py` `cell(nand3, modout, modlatch)` | checked inside the divider |
| Standard-cell ÷2/3 cell | [`std23.sch`](std23.sch) | the same logic in IHP standard cells, divider cells 3-6 | `sim/div/chain6lib.py` | checked inside the divider |
| Divider | [`divider.sch`](divider.sch) | 6-cell multi-modulus divider, N 64-127 | `sim/div/div_chain6.py` | matches |
| Reference buffer | [`ref_buf.sch`](ref_buf.sch) | `inv_1` + `inv_4`, 25 MHz reference into the PFD | `sim/ref/ref_buf.py` | matches |
| ÷4 quadrature | [`quad_div4.sch`](quad_div4.sch) | twisted pair + 2 copies, dummy loads, tap buffers: 0 / 90 / 180 / 270° | `sim/quad/tpair_shift.py` | matches |
| Digital block | [`pll_digital.sym`](pll_digital.sym) | symbol only: the Verilog serial peripheral interface (SPI), registers, sigma-delta modulator and counter (`verilog/rtl/`) | - | symbol only |
| PLL top level | [`pll_top.sch`](pll_top.sch) | all the blocks connected: the loop drawn with wires | block interfaces from the benches and STATUS.md | netlists; undefined interfaces are left unconnected (below) |

## Regenerate, netlist, check

All from the repo root.

```
tools/osic-mac python3 xschem/gen/blocks.py         # writes xschem/*.sch and *.sym
xschem/gen/render.sh                                 # docs/img/xschem/*.svg and *.png (xvfb + rsvg-convert)
tools/osic-mac python3 xschem/gen/check.py           # netlist + device-by-device comparison + mutation test
tools/osic-mac python3 xschem/gen/sim_check.py       # the xschem netlists simulated in the benches' own decks
```

- To netlist one sheet by hand, run `cd xschem && xschem -n -s -q -x -o ../build/xschem <block>.sch` in the image.
  `xschem/xschemrc` loads the PDK's xschemrc and adds this directory. Netlists go to `build/xschem/`.
- `check.py` reads the decks the benches wrote under `build/`, which is not tracked. If one is missing it prints the
  bench command that writes it.
- `check.py` does three things:
  1. Netlists every sheet headless. Any `IS MISSING` or error fails it.
  2. Flattens both netlists and compares them device by device: model, every terminal's net, W, L, ng and m
     (w, l, m and b for the resistors, the value for R / C / I). Device names are ignored and net names must
     match. The block's `vss` is the benches' node 0. Changes newer than a bench (Cc_r 20 pF) are applied to the
     reference explicitly, and the script prints them.
  3. Runs a mutation test: a copy of a sheet with one change must fail. The three copies are a width (coarse DAC
     MD 2 → 2.5 µm), two swapped nets (charge pump MPU gate upb ↔ up), and a finger count inside the hierarchy
     (TSPC S4nc m 4 → 3, seen through the divider).
- `sim_check.py` takes each bench's own deck and swaps in the xschem subcircuit for the bench's devices. The
  stimulus and the analysis stay the same. It then compares one key number per block. It runs at most 2 ngspice at
  once, about 10 min on the Mac.

**Table I.** Results, 2026-12-27 (after the redraw; the netlists are the same as before apart from comments and line order).

| Check | Bench | xschem |
|---|---|---|
| Netlisting, 13 sheets | - | 0 × `IS MISSING`, 0 errors |
| Device comparison, 10 blocks (307 devices) | - | all match |
| Mutation test, 3 copies | - | all 3 fail, as they should |
| Coarse DAC sink current, code 16, vg 0.29 V, tt (with bias B + fine leg) | 197.894 µA | 197.891 µA |
| CP up / down current, Vctrl 0.6 V, tt | 204.082 / 204.027 µA | 204.082 / 204.027 µA |
| Ring frequency, 200 µA, tt, with clock tap + TSPC cell | 1662.07 MHz | 1662.07 MHz (waveforms within 3 µV) |
| ÷4 quadrature phases, 1.74 GHz, tt | 89.99 / 180.00 / 270.02° | identical |
| Divider, N = 69, tt: output periods in ring cycles | 69 69 69 | 69 69 69 (waveforms within 1 µV) |

The DAC current differs by 3 nA. Most likely this is the op deck's code-16 gate tie being swapped for the real
switches: the on-switch drops a little.

## Pending and undefined interfaces

- **Coarse DAC base leg:** drawn and checked with 120 fingers, as simulated. Matt chose 108, pending the ring + tap +
  DAC layout (STATUS roadmap 2).
- **DAC complements bn0-bn5:** the digital block has no source for them yet. They are unconnected (noconn) on the top level.
- **Bias currents of the charge pump** (I_nref, I_tref, I_sref and the replica's): ideal current sources. Their
  bias circuit is not designed.
- **Loop filter resistor:** an ideal 64 kΩ. The type and geometry are not chosen yet. No bench simulates the whole filter.
- **Ideal capacitors:** C_dum, Cc and Cc_r in the charge pump are still ideal. They become MOS capacitors later.
- **Wiring estimates:** Cw1-5 and Cvg in the ring are the benches' wiring estimates, not devices. Delete them for
  layout-versus-schematic (LVS).
- **Fractional m:** B4a (m 4.6 / 9.2), MNUr (2.5) and the PFD last stage (3.5 / 7.5) have a fractional m. That is
  how they are simulated, and the layout needs whole fingers.
- **Divider:** q6 is unconnected on the top level. A buffer between mo1 and the PFD wire is pending (STATUS roadmap 8).
- **Counter input `cnt_in_b`:** unconnected; Matt to decide.
- **÷4 taps** i_p, q_p, i_n, q_n: these go to the transmitter's phase interpolator, which is not designed. Here
  they are top-level pins.
- **Supplies:** the PFD, the charge pump and the reference buffer share a dedicated VDPWR trunk with its own ground
  (STATUS item 10). That trunk is drawn as vdd / vss here.
- **Digital block:** the symbol shows a subset of its ports. ctrl, dbg_sel, cnt_ctrl and the debug outputs are not
  drawn. The Tiny Tapeout tile wrapper and its pins are not drawn either.

## Figures

**Fig. 1.** PLL top level: the loop drawn with wires. Supplies, the coarse code bus and the divided clocks into the digital block are labels. Unconnected pins are marked NC.
![PLL top level](../docs/img/xschem/pll_top.png)

**Fig. 2.** Bias reference B: 20 devices, matching the bench.
![bias_ref_b](../docs/img/xschem/bias_ref_b.png)

**Fig. 3.** Coarse DAC: 25 devices, matching the bench. Sink current at code 16 is 197.89 µA.
![coarse_dac](../docs/img/xschem/coarse_dac.png)

**Fig. 4.** Fine tuning leg: 6 devices.
![fine_leg](../docs/img/xschem/fine_leg.png)

**Fig. 5.** Ring VCO and clock tap: 28 devices. 1662.07 MHz at 200 µA, tt, as in the bench.
![ring_vco](../docs/img/xschem/ring_vco.png)

**Fig. 6.** PFD: 60 devices (standard cells and switch-driver MOS).
![pfd](../docs/img/xschem/pfd.png)

**Fig. 7.** Charge pump: 47 devices. 196.70 µA up and 196.67 µA down current at Vctrl 0.6 V, trim code 2, as in the bench.
![charge_pump](../docs/img/xschem/charge_pump.png)

**Fig. 8.** Loop filter: 3 devices.
![loop_filter](../docs/img/xschem/loop_filter.png)

**Fig. 9.** TSPC ÷2/3 cell: 44 devices.
![tspc23](../docs/img/xschem/tspc23.png)

**Fig. 10.** Standard-cell ÷2/3 cell: 6 cells.
![std23](../docs/img/xschem/std23.png)

**Fig. 11.** Divider: 6 cells, 112 devices flattened.
![divider](../docs/img/xschem/divider.png)

**Fig. 12.** Reference buffer: 2 cells.
![ref_buf](../docs/img/xschem/ref_buf.png)

**Fig. 13.** ÷4 quadrature: 12 cells. Taps 89.99 / 180.00 / 270.02° at 1.74 GHz, tt.
![quad_div4](../docs/img/xschem/quad_div4.png)

## Files

- `gen/xsch.py`: the schematic writer, adapted to IHP from the mixed-signal ASIC skill's script. It also writes the
  3-terminal MOS symbols and names each internal net on its wire.
- `gen/blocks.py`: runs the generators. `gen/analog.py`, `gen/logic.py` and `gen/top.py` draw the sheets, one
  function per block, with the device values transcribed from the bench netlists. `gen/sheet.py` holds the common
  drawing helpers.
- `gen/check.py`, `gen/sim_check.py`: the checks above.
- `gen/render.py`, `gen/render.sh`, `gen/export.tcl`: the SVG and PNG export.
- `xschemrc`: the PDK setup plus this directory.
