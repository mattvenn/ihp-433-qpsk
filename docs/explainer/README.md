# Interactive explainer: source

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/ihp-433-pll#how-it-was-made)

This folder builds the self-contained [`../explainer.html`](../explainer.html): one file with no network use except
Google Analytics and the newsletter sign-up (below). It is a fork of the FSK radio's explainer
(`mattvenn/gf-433-fsk-radio`, `docs/explainer/`), which came from the ook-asic-radio one. The page shell, the plots,
the editing, the newsletter, the analytics and the feedback code come from there; the pages, the diagram, the figures
and the data are this chip's.

- `template.html` holds the page.
- `gendata.py` replaces its `/*__PAYLOAD__*/` token with the data, gzipped and base64-encoded. The browser inflates it
  with `DecompressionStream('gzip')`.
- `text.md` holds every heading, page text and tour caption.

The explainer and its first-draft words were made by an AI agent from Matt's brief and the repo's notes. Every number
on it comes from a simulation or a model already in the repo: the chip has not been made yet, and most blocks are not
designed yet.

## Build
```
python3 docs/explainer/gendata.py         # a second or two: writes docs/explainer.html
```
It needs only the Python standard library and runs no simulations. It prints each source it read and marks any that
is missing; that view then shows a "no data" note and the page still builds. With Pillow installed (for example
`tools/osic-mac python3 docs/explainer/gendata.py`) the embedded figures are shrunk to JPEGs and the page gets smaller;
without it the PNGs go in as they are.

## Pages
The tour has 29 steps:
- the opening page: what the chip is, where each block is, the whole diagram;
- the whole chip;
- the four sections (reference and loop, VCO and tuning, transmitter, digital and supplies), each followed by its
  blocks' pages; the loop section ends with the whole loop at transistor level (`lock`, no box of its own on the
  diagram); the transmitter section ends with the receiver and its complex filter (`cfilt`, added 2027-01-01, no box of
  its own: it lights the receiver's box, which still opens the receiver page);
- the More page.

**Fitting the screen** (2026-12-29): on a desktop-sized window (wider than 1000 and taller than 620 CSS px) every page
fits with no scrolling, at full text size. `render()` measures each block page; text or figures that don't fit go on to
a next page of the same block ("Page 2 →", and "← Page 1" back; the same wording both ways since 2026-12-30), rather than the page shrinking. Next and Back (and the arrow keys)
step through a block's pages before going on; the URL keeps only the step.
- `PG.pages` holds where each page starts: the paragraph or bullet (`proseAtoms`) and the figure (a child of the plot
  column). A later page with figures is laid out as the first; one with text only puts it in columns across the page.
  The layout thumbnail goes on the block's last page.
- Plots shrink to 70 % of their height before figures move on, and grow (up to 2.2 ×) into room left under them.
- Per block in `B`: `side` (text column width; the opening page uses 40rem), `sticky` (the buttons above the plots are
  repeated on its later pages: replica, ΣΔ chain, bias B), `figsplit: false` (keeps all figures on the first page: the
  divider chain, whose cell readouts are drawn from its timing diagram).
- The cut depends on the window size, so a 1280 × 720 window can have a page more than 1440 × 790. Edit mode (`e`)
  shows all the text on one page, scaled down, as before.
- The chip pages put the words, the Functional / Layouts switch and the legend in a column right of the diagram.
- The opening page no longer has the small whole-chip diagram: step 2 shows it full size.

Every block page shows its status: **simulated** (transistor level, schematic), **RTL tested** (digital: Verilog
tested in simulation and with formal proofs, not placed), **sized / modelled** (values chosen and checked with a model
or ideal parts), **planned**, or **later**. The diagram shows the same with the outline
(solid, dashed, dotted) and a tag on each block.

Each block page with an xschem sheet has a **Schematic** link (the `sch` field in `B`): it opens
`xschem/<sheet>.sch` in xschem-viewer, `https://xschem-viewer.com/?file=https://github.com/mattvenn/ihp-433-qpsk/blob/main/xschem/<sheet>.sch`
(the repo's new name; `REPO` still uses the old name, which GitHub redirects).

The functional diagram (`DG` in `template.html`) is drawn by hand from `STATUS.md`, `CLAUDE.md`,
`docs/cp_results.md` and `model/README.md`.

## Layouts view
The chip pages have a **Functional / Layouts** switch above the diagram, as the FSK explainer's Functional / Floorplan
switch (the blocks slide from one view to the other, about 0.6 s; no motion with reduced motion).
- There is no floorplan yet. The Layouts view shows each block's own **layout by AI** (first cuts 2026-12-29; PFD, charge pump, bias B, fine
  leg, ring and coarse DAC relaid out after Matt's review on 2026-12-30, `layWhen()` / `RELAY` in `template.html`), top down,
  in a box of its own in the same section and order as the functional diagram (`LAYB` in `template.html`: the cell
  and the box). The blocks are not placed and not to scale; each box gives the cell's size in µm. The page says so
  above the diagram.
- A click on a block opens its GDS in 3D in the Tiny Tapeout GDS viewer, as the FSK explainer's Layout links:
  `https://gds-viewer.tinytapeout.com/?url=https://raw.githubusercontent.com/mattvenn/ihp-433-qpsk/main/layout/<cell>.gds&pdk=ihp-sg13g2`
  (`GDS()` in `template.html`). `RAW` now uses the repo's new name: raw.githubusercontent.com does not follow the
  rename (the old name gave 404). **The links work once the GDS files are pushed**; on 2026-12-29 only `ring5.gds`
  was on GitHub. The viewer also has a `pdk=ihp-sg13cmos5l` stack (SG13G2 without Metal5 and the thick top metals);
  the blocks use Metal1-Metal4 only, so both show them the same.
- Boxes: ref. buffer `ref_buf`, PFD `pfd`, charge pump `charge_pump`, loop filter `loop_filter`, divider `divider`,
  bias B `bias_b`, RC filters (inside `coarse_dac`), coarse DAC `coarse_dac`, ring VCO `ring_vco`, fine leg
  `fine_leg`, ÷ 4 `quad_div4`. The charge pump's box also draws **`cc_r`** (the replica amplifier's compensation
  capacitor, its own cell outside `pfd_cp`, 2026-12-30) under the charge pump, to the same scale (`also` in `LAYB`);
  the charge pump and replica pages link it ("Cc_r 3D"). No layout yet: interpolator, level shifter, TX driver, receiver, the board, the control
  logic (RTL, not hardened).
- Each block page with a layout (`gds` in `B`) has a thumbnail of it (a click opens 3D) and a "Layout 3D" link, plus
  links to the combined cells where there is one: `pfd_cp` (PFD + charge pump), `ring_dac` (ring + coarse DAC); the
  divider chain page links `tspc23`, `std23` and `divider`; the ring page also `ring5` (the core). `clkbuf.gds` is
  superseded and not used.

Rebuild the renders after a layout changes (KLayout, in the container, about 10 s, no simulation):
```
tools/osic-mac python3 docs/img/gen_block_layouts.py    # docs/img/layout_<cell>.png + docs/img/layout_blocks.json
```

## Sources
| View | Source |
|---|---|
| Top bar: Zero to ASIC Course brand | `brand_header.jpg`, the same header art as the FSK and OOK explainers. The logo is inline SVG; the colours and the Avenir Next font come from the same brand kit |
| Opening page: headline numbers | 433.92 MHz, 4 × 433.92 = 1735.68 MHz, 1735.68 / 25 = 69.4272, 1 MHz and 60°: `CLAUDE.md` decisions and `model/README.md` |
| Opening page: status list, and every diagram tag | the `st` field of each page in `B` and of each box in `DG.blocks` / `DG.sub` (`template.html`), set by hand from `STATUS.md`. 2026-12-26: divider, ÷2/3 chain and ΣΔ chain raised to simulated (`div_chain6_reload_m6_*.txt`, `div_chain6_cosim_*.txt`); control logic RTL tested (SPI, ΣΔ, counter; the calibration and lock detector boxes stay planned); loop filter stays sized / modelled (R not designed, lock runs use ideal parts). 2026-12-27: reference buffer (PFD branch, `sim/ref/results/ref_buf.txt`), loop filter (rppd R, MOS capacitors, run in the whole loop) and ÷4 (`sim/quad/results/tpair_shift.txt`) raised to simulated; the whole-loop page added as simulated. 2026-12-30: the whole loop also locks on the extracted layout (`pexlock_*.txt`); there is no status above simulated, so it stays simulated, and the page says extracted where it is; the debug outputs added to the control logic's parts table as planned |
| Reference | `CLAUDE.md` (harmonics at 425 / 450 MHz); the multiplication by N computed as 20 log10(69.43) and 20 log10(17.36); the buffer from `STATUS.md` item 10 and `sim/ref/results/ref_buf.txt`; its schematic `docs/img/xschem/ref_buf.png` |
| PFD | `docs/img/pfd_timing.png` (an illustration); `docs/img/xschem/pfd.png` (the schematic, no reset-delay inverters since 2026-12-30); Matt's latch PFD from `docs/cp_results.md` Result 6 and `sim/cp/results/cp_pfd_nov_pvt.txt` (Bounding conditions, with the old reset delay); the reset pulse and static charge without the delay from `sim/cp/results/cp_pfd_rinv0.json` (schematic) and `cp_pfd_relay2_pexcomb.txt` (extracted, `layout/pfd_notes.md`), typed in |
| Charge pump: UP / DN against Vctrl, with corner and supply buttons | `sim/cp/results/cp_dc_pb.json` (`sim/cp/cp_dc_pb.py`: plain mirrors and the replica loop with both amplifiers real, VDD 1.16 / 1.2 / 1.23 V, 27 °C); the mismatch readouts are computed in the page over Vctrl 0.34-0.93 V |
| Charge pump: closed-loop lock | `sim/cp/results/cp_lock_tt_1.2.json` (`cyc`: one point per reference cycle; `f_err` is the VCO frequency minus N × 25 MHz) |
| Charge pump: spur, Monte Carlo and settling readouts | `docs/cp_results.md` Table III (−72.7 dBc), `sim/cp/results/cp_mc_*.txt` (σ, typed in), `sim/cp/results/lock_pvt/*.txt` (settling ranges, parsed by `gendata.py`) |
| Replica biasing: Vctrl slider, corner buttons, UP / DN bars and pb | `sim/cp/results/cp_dc_pb.json` (tt / ss / ff / sf / fs at 1.2 V); the text's numbers from `cp_dc_pb.txt`, `cp_mc_*.txt`, `rep_cc_sweep.txt` and `docs/cp_results.md` |
| Loop filter: open-loop gain and phase | computed in the page from C1 9.28 pF, C2 0.718 pF, R 64 kΩ, I_cp 178 µA, Kvco 41.3 MHz/V, N 69.4272, with `model/pll_model.py`'s `transfer()`; it gives 1.00 MHz and 60.0° |
| Loop filter: NMOS capacitors, C against Vctrl (ss / tt / ff at 40 °C, the 0.54-0.74 V band shaded) | `sim/lf/results/lf_moscap.txt` (`MAXPAR=2 tools/osic-mac python3 sim/lf/lf_moscap.py`), both tables embedded by `gendata.py` (`lf()`); areas and fingers (810 / 63 µm², 81 / 6) from `STATUS.md` 0w; bandwidth and phase margin over the spread from `sim/lf/results/lf_cscale.txt`; the leakage spur (−67.5 dBc) from `sim/lf/results/lf_spur.txt`, typed in |
| Whole loop (`lock`) | `sim/pll/results/lock_tt.txt`, `lock_ss.txt` (readouts typed in: the means and the 0.42 ns rms over 1-3 µs as in `sim/pll/lock_plot.py`), `docs/img/pll_lock_tt_ss.png`, `docs/img/xschem/pll_top.png`; the extracted-layout lock (2026-12-30) from `sim/pll/results/pexlock_summary.txt`, `pexlock_ring_pn_*.txt` (typed in), `docs/img/pexlock_summary.png`, `docs/img/pexlock_ring_pn.png`; the bench fault and the open-loop codes from `STATUS.md` item 0s and `sim/pll/results/open_loop*.txt` |
| Divider | `model/README.md` Table III and the multi-phase section; `docs/img/model_phase_noise_ring.png`; the transistor-level chain from `STATUS.md` and `docs/verification.md` (`sim/div/results/div_chain6_ss.txt`, `div_chain6_ttff.txt`, `div_chain6_sffs.txt`, `div_chain6_powerup.txt`, `clkbuf_new_s4.txt`); the ΣΔ on mod6 from `div_chain6_reload_m6_*.txt`, the mixed-signal run from `div_chain6_cosim_{ss,tt,ff}.txt`, the old mod1 window from `div_chain6_reload_fine_{ss,ff}_*.txt` |
| Divider chain, a fixed N (`mmd`) and with ΣΔ (`mmdsd`) | the AI's ideal behavioural model in the page (`mmdRun`, `sdMod` between `/*MMD-BEGIN` and `/*MMD-END*/` in `template.html`): Vaucher's modular multi-modulus divider (C. S. Vaucher et al., IEEE JSSC vol. 35, no. 7, July 2000), cycle-accurate at the ring's edges, no gate delays; not a circuit simulation. Chain facts (6 cells, N 64-127, input from the ring) from `STATUS.md` and `CLAUDE.md`; the TSPC cell's pins from `sim/div/tspclib.py`. The ΣΔ orders are an illustration (24-bit accumulators, no dither); the RTL is MASH 1-1-1, 16 bits (`verilog/rtl/sd_mash111.v`). The model reloads the bits on mod1 rising; the chip clocks the ΣΔ on mod6 rising, which this zero-delay model can't show (the text says so; tried 2026-12-26: reloading on mod6 in the model breaks the checks). Checked by `test_divider.mjs` (below) |
| Bias B: Monte Carlo and layout matching (text) | `sim/bias/results/ref_b_mc_{tt,ss,ff}.txt`; matching decisions (also on the PFD, charge pump, fine leg and ÷4 pages) from `STATUS.md` (Matt, 2026-12-27) |
| Bias B: drift against temperature, with finger buttons | `sim/dac/results/bias_dac_ring_code16.txt` (bias B + DAC at code 16 + ring, transistor level) |
| Bias B: temperature slider, corner buttons, the animated transistor-level schematic | the drawing (`biasSchematic` in `template.html`) by hand from `circuit()` in `sim/dac/bias_dac_ring.py`, start-up devices MS1-MS6 left out; the currents from `sim/bias/results/bias_tc_sweep.json` (`MAXPAR=2 tools/osic-mac python3 sim/bias/bias_tc_sweep.py`, about 1 minute: the same circuit with an ammeter on each branch, MN1, MA and the start-up devices included, 10-50 °C in 5 °C steps, ss / tt / ff, 1.2 V); the page interpolates between steps. If the circuit's sizes change, update the drawing's labels by hand |
| Coarse DAC: current against code | `sim/dac/results/coarse_dac.txt`, vg 0.15 V: base + code × LSB from each corner's measured base and LSB; Monte Carlo readouts from the same file; the text's PVT Monte Carlo from `coarse_dac_mc_pvt.txt` and the window from `bias_dac_ring_pvt.txt`; `docs/img/vbf_settling.png` |
| Fine leg | `sim/fine/results/fine_leg_full.txt` (the table and readouts); `docs/img/fine_leg_full.png` |
| Ring: phase noise and its contributors | `sim/pn/results/ring_pn_bf.json` (`curve`, `L`) and `ring_pn_bf.txt` (power, K_I) |
| Ring: layout | `docs/img/ring5_layout.png` (the core); the 3D links open `layout/ring_vco.gds`, `ring_dac.gds` and `ring5.gds` in the Tiny Tapeout GDS viewer (pdk `ihp-sg13g2`) |
| Layouts view, the block pages' layout thumbnails and sizes | `docs/img/layout_<cell>.png` and `docs/img/layout_blocks.json` (bounding boxes in µm), from `layout/<cell>.gds` by `docs/img/gen_block_layouts.py` (KLayout, the PDK's `sg13g2.lyp` colours, 640 px, embedded as PNG); the cells and their notes `layout/*_notes.md`: first cuts by AI, 2026-12-29, five blocks relaid out and `cc_r` added on 2026-12-30 |
| ÷ 4 | the plot drawn in the page: an ideal two-flip-flop Johnson counter; the TSPC circuit and readouts from `layout/quad_div4_notes.md` and `sim/quad/results/tspc_quad_pex_rc.txt` (`sim/quad/tspc_quad.py`; the old dfrbp bench `tpair_shift.py` is kept as a record); `docs/img/xschem/quad_div4.png`, `quad_ff.png` |
| Interpolator | `model/README.md` Tables IV-VII; `docs/img/tx_spectrum.png`, `docs/img/etsi_mask.png` |
| TX driver | `CLAUDE.md` (VAPWR decision, 12 mA, 34 MHz), `model/results/pn_mask.txt` (5.5 / 13.5 dB), `model/README.md` Table III (the switch, simulated) |
| Board filter | `model/README.md` (the ETSI section) |
| Control logic: parts table, readouts and the 16-register table | `verilog/rtl/` (Caio Alonso's `spi_reg`, `pll_regs.v`, `sd_xfer.v`, `freq_cnt.v`, `pll_digital.v`), `docs/spi_registers.md` (the map, condensed), `docs/verification.md` rows of 2026-12-26 and 2026-12-30 (cocotb 14 / 14 and mutants, `verilog/test_spi/make.log`; the ΣΔ's 5 / 5 with the second-order bit, `verilog/test/results.xml`; sby proofs; yosys 1,159 cells, 23,393 µm², not rerun since), `STATUS.md` 0x (127,000 µm² for 2 × 2 tiles, what is still to write) |
| Supplies | `STATUS.md` roadmap, `CLAUDE.md` decisions |
| Complex filter (`cfilt`): presets, the I/Q arrow, gain against signed frequency, readouts | the AI's ideal model in the page (`cfResp`, `cfStep` between `/*CF-BEGIN` and `/*CF-END*/` in `template.html`), ported from its complex-filter playground in Matt's private learning repo: 3 Butterworth poles, cross-coupled integrators, RK4 steps of 0.05 µs, animated at 6 µs of signal per second (3.3 s per turn at 50 kHz); a preset or input change keeps the state and the trace. The filter's numbers (3 poles, ±35 kHz about +50 kHz, the 2-bit trim) from `CLAUDE.md` (Matt, 2027-01-01); resistors ±20 % scale the centre and bandwidth by 1 / 1.2 and 1 / 0.8. Checked by `test_cfilter.mjs` (below) |

## Divider chain test
```
node docs/explainer/test_divider.mjs      # about 2 s
```
It runs the page's own model code (the text between `/*MMD-BEGIN` and `/*MMD-END*/` in `template.html`) and checks:
for every N of the 6-cell chain (64-127, and 4-7 and 8-15 for 2 and 3 cells) each output period is exactly N ring
cycles, each cell swallows exactly p_k times (at most once) per period, sees one mod window, and each swallow adds
2^k ring cycles; with N changing every period (random, and each ΣΔ order) every period equals the N loaded for it;
the ΣΔ average is 69.4272 to 4 decimals. Then two mutation runs (mod_out not gated by mod_in; the bits reloaded at
the output edge) that must fail. It prints PASS or FAIL for each and exits non-zero on a failure. Rerun it after any
change to the model.

## Complex filter test
```
node docs/explainer/test_cfilter.mjs      # well under a second
```
It runs the page's own model code (between `/*CF-BEGIN` and `/*CF-END*/` in `template.html`) and checks: centred at 0 Hz
the wanted signal and the image both lose 9.8 dB; at +50 kHz, ±35 kHz: 0 dB at the centre, −3 dB at ±35 kHz, 27.4 dB of
image rejection; resistors 20 % high / low 29.8 / 24.6 dB (the 75 kHz edge 5.1 dB down when high); a 5 % cross-coupling
mismatch costs 0.4 dB; the time-domain run settles to the same gains. It prints PASS or FAIL for each and exits non-zero
on a failure.

## Editing
- **Words** (headings, page text, tour captions) are in [`text.md`](text.md), one section per page in tour order.
  A paragraph whose lines start with `- ` shows as a bullet list. Text added or changed by the AI on 2026-12-23 is in
  short factual bullets for Matt to rewrite in his own words.
  The format and the `{placeholders}` for simulated numbers are described in `textfile.py`. There are two ways to
  change them:
  - edit `text.md` and rebuild with `gendata.py`;
  - or run `python3 docs/explainer/edit.py`, open <http://localhost:8000/> and press `e`. Each edit saves to
    `text.md` and rebuilds `explainer.html` in the background.
- **Everything else** is in `template.html`:
  - `B`: each page's status, figures and links;
  - `TOUR`: the order;
  - `DG`, `TIP`, `B2DG`: the diagram, its hover descriptions and which page each box opens;
  - the `fig*` functions.

## Analytics and newsletter
These are as in the FSK explainer: the same Google Analytics 4 stream (`G-2HQ02ESFZB`, only on a real web host) and
the same newsletter box. Its events are `explainer_step`, `explainer_cp` (the charge pump's corner and supply
buttons), `explainer_bias` (the finger and corner buttons, play), `explainer_rep` (the replica page's corner buttons),
`explainer_mmd` (the divider chain's cells, N, bits, zoom and play), `explainer_sd` (the ΣΔ order), `explainer_cf` (the complex filter's preset, input and pause),
`explainer_view` (the Functional / Layouts switch),
`explainer_feedback` and `newsletter_*`. Links carry
`utm_source=pll_explainer`.

## Publishing
Not published yet. When it is, add the social-preview tags (`canonical`, `og:url`, `og:image`) to the head of
`template.html`, as in the FSK explainer, with an `og-image.png` beside the page.

## To do
- **Floorplan view:** when the blocks are placed, replace the Layouts view's boxes with their real positions on the
  2 × 2 tile (as the FSK explainer's `FP` and `floorplan.py`).
- **Rewrite the 2026-12-23 bullets in Matt's words** (PFD, charge pump, replica, divider, divider chain, ΣΔ chain, bias B, coarse DAC, supplies), and the
  2027-01-01 ones on the complex filter page.
- **Supply corners.** Several views still use data from the earlier ±5 % corners (1.14 / 1.26 V): the charge pump's
  spur, Monte Carlo and lock numbers, the PFD's full-corner run, the divider's corners, the fine leg table and the coarse
  DAC window. Each says so; replace them as the reruns at 1.16 / 1.23 V arrive.
- **Temperature and corner sliders on other blocks** (Matt, 2026-12-20): done on the bias B page (2026-12-23); next,
  any block with corner and temperature data.
- **Divider chain pages** (`mmd`, `mmdsd`): an ideal behavioural model. The transistor-level chain and the RTL ΣΔ
  are now simulated (2026-12-26); the model still reloads on mod1 and uses 24-bit accumulators. A view of the real
  timing (each cell's read time after mod1, the mod6 edge in the quiet window, from `model/div_reload_model.py`)
  would show what the chip does.
- **Spur numbers on the PFD, charge pump and replica pages:** the bullets now compare with the redone leakage spur
  (−67.5 dBc in the Vctrl band, `sim/lf/results/lf_spur.txt`) and say the UP / DN mismatch spur (about −61 dBc) is
  the larger (2026-12-27). Matt to reword them in his own words.
- **Replica page, an animated loop:** the page shows the DC result; a drawing of the loop settling (pb against time
  at start-up, from `sim/cp/results/cp_lock_tt_1.2.json`) would show the loop itself.
