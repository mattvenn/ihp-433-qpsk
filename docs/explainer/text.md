<!-- The explainer's words, one section per page in tour order. Edit here, or press e on the page (served by
     docs/explainer/edit.py) to type into it. Format and placeholders: textfile.py.
     Style: Matt's voice (first person where it is his view, plain and factual, concrete numbers), every acronym expanded
     at first use on each page, British spelling, a spaced hyphen rather than an em dash. Credit the AI for its work. -->

## intro
name: A 433.92 MHz PLL on a tiny open-source chip
short: The idea
cap: The frequency synthesiser for my next radio chip: a ring oscillator at 4 × 433.92 MHz, locked to a 25 MHz clock from the RP2350. Nothing here is made yet.

This is the start of my third radio chip. It will send quadrature phase-shift keying (QPSK) at 433.92 MHz, on IHP's open 130 nm process (CMOS5L) through Tiny Tapeout. I'm building it in stages: the phase-locked loop (PLL) first, then the transmitter, then a receiver.

The PLL makes a clean, exact carrier from a 25 MHz clock that the RP2350 on the demo board provides. A ring of five inverters runs at 1735.68 MHz, 4 × the carrier. The loop divides it by 69.4272 on average, compares it with the 25 MHz reference and nudges the ring until they agree. A divide-by-4 then gives four copies of the carrier exactly 90° apart, which the transmitter blends to set the phase of each symbol.

**The chip is not made yet**, and most blocks are not designed yet. Each block on the diagram is marked: simulated at transistor level, sized or modelled, or planned. Every number on these pages comes from a simulation or a model, at the time of writing.

This is a learning project, and I'm designing it myself: I choose the topologies, bias points and sizes, and predict the results by hand before simulating. An AI coaches me, writes and runs the simulations and reviews my reasoning. Where the AI designed part of a block, that block's page says so. The AI also built this explainer and drafted its words from the repo's notes.

## chip
name: The whole chip
short: Chip
cap: The whole PLL and transmitter as decided so far. Solid outlines are simulated, dashed are sized or modelled, dotted are planned. Click any block.

Every block of the PLL and the transmitter as decided so far. The outline and the tag say how far each one has got: solid for simulated at transistor level, dashed for sized or modelled, dotted for planned. Click a block for its page.

## chip:loop
name: Reference and loop
sub: 25 MHz in, Vctrl out
cap: The loop compares the divided ring with the 25 MHz reference and moves the control voltage until they agree.

The loop: the [[ref|reference]] and the [[div|divided ring]] meet in the [[pfd|phase-frequency detector]], which turns their timing difference into UP and DN pulses. The [[cp|charge pump]] turns those into current, and the [[lf|loop filter]] into the control voltage Vctrl.

## ref
name: Reference input
short: reference
sub: 25 MHz from the RP2350
cap: The RP2350 on the demo board provides the 25 MHz reference. Its 17th and 18th harmonics fall 8.9 and 16.1 MHz either side of the carrier.

The reference is a 25 MHz clock from the RP2350 microcontroller on the demo board. 433.92 MHz isn't a whole multiple of 25 MHz, so the PLL (phase-locked loop) has to be fractional-N. The nearest harmonics of the clock, 425 and 450 MHz, are 8.92 and 16.08 MHz away from the carrier.

Inside the loop bandwidth the reference's phase noise is copied to the output, multiplied by the division ratio: 69.43 at the ring, 17.36 at the carrier. The RP2350's 25 MHz comes from its own PLL, and **I haven't measured its phase noise yet**: the model assumes a clean clock, and this is its weakest assumption.

The input buffer on the chip is planned, not designed.

## pfd
name: Phase-frequency detector
short: PFD
sub: UP and DN pulses, 200 ps reset delay
cap: Whichever edge arrives first turns on UP or DN; when both have arrived, a reset clears them after about 200 ps.

The phase-frequency detector (PFD) compares the rising edges of the reference and the divided ring. Whichever arrives first turns on UP (the ring is late) or DN (the ring is early). When the second edge arrives, both are on, and a reset clears them about 200 ps later.

That reset delay is on purpose. With no delay, a very small phase error would make pulses too short for the charge pump to respond to, and the loop would wander inside that dead zone. With it, both pulses are always at least 200 ps long and only their difference carries the error.

So far the PFD only exists as a behavioural model in the simulations: two flip-flops and an AND gate. The real one is planned.

## cp
name: Charge pump
short: charge pump
sub: 178 µA, current steering with a replica-bias loop
cap: Plain current mirrors mismatched UP and DN by up to 25 %. A replica-bias loop brings it to 0.1 %, and the closed loop locks in simulation.

The charge pump pushes 178 µA into the loop filter while UP is on and pulls it out while DN is on. Any difference between the two currents puts a little charge on the control voltage every cycle, which shows up as a spur 25 MHz either side of the carrier.

I chose a current-steering topology: the UP and DN current sources stay on, and a pair of switches on each side steers their current either into the loop filter or into a dummy node. A unity-gain buffer holds the dummy node at the same voltage as the control voltage Vctrl, so the sources never see a jump when the current switches over. I sized the steering switches so the NMOS and PMOS inject the same channel charge and cancel.

The AI sized the current sources, and the first results were bad: with plain mirrors, UP and DN disagreed by up to 25 % over Vctrl 0.34-0.93 V. The low-voltage NMOS has little output resistance, even when long, and there's no headroom for a cascode. **The AI added a replica-bias loop**: a quarter-size copy of one UP and one DN path, always on, with an amplifier that moves the UP source's gate (pb) until the copy's middle node equals Vctrl. It also did a first cut of both amplifiers, for me to review. Both run on the 3.3 V VAPWR supply with high-voltage (hv) input pairs, with their output stages hung from 1.2 V.

With the real amplifiers the mismatch is at most 0.13 % over the whole Vctrl range, and the worst reference spur over 45 corner, supply and Vctrl runs is −74.7 dBc. In a closed-loop simulation with a behavioural PFD (phase-frequency detector) and VCO (voltage-controlled oscillator), the loop settles to within 100 kHz in 1.6-1.8 µs after each step. Pick a corner and a supply to compare the two biasing schemes.

Still open: a real PFD driving the switches, Monte Carlo, temperature, and bias currents from the real reference rather than ideal sources.

## lf
name: Loop filter
short: loop filter
sub: third-order passive, 1 MHz bandwidth, 60°
cap: Three parts turn the charge pump's current into the control voltage. With this filter the loop crosses 0 dB at 1 MHz with 60° of phase margin.

The loop filter turns the charge pump's current pulses into the control voltage Vctrl. It is third order and passive: C1 9.28 pF in series with R 64 kΩ, C2 0.72 pF across them.

The values come from the loop model, for a 1 MHz bandwidth and 60° of phase margin. The bandwidth is a balance: wide enough to clean up the ring's noise near the carrier, narrow enough to filter the sigma-delta's noise further out.

I chose the smallest capacitance that stays well above the parasitics, 10 pF in all. At a fixed bandwidth the charge-pump current scales with the capacitance, so the leakage and mismatch spurs don't depend on it; 10 pF needs 178 µA.

CMOS5L has no MIM (metal-insulator-metal) capacitors, so these will be MOS capacitors, about 1,100 µm². Their gate leakage sets the spur floor: −56 dBc at the ff corner, 40 °C and Vctrl 0.93 V. The plots are computed in the page from the values.

## div
name: Feedback divider and ΣΔ
short: divider
sub: ÷ 69.4272 on average
cap: The divider can only count whole cycles, so a third-order sigma-delta modulator changes N every cycle to average 69.4272.

The divider brings the 1735.68 MHz ring down to 25 MHz so the PFD (phase-frequency detector) can compare it with the reference. 1735.68 / 25 = 69.4272, which isn't a whole number. The plan is a prescaler at 1.74 GHz, then a multi-modulus divider whose count a sigma-delta (ΣΔ) modulator changes every reference cycle, so the average comes out at 69.4272.

The ΣΔ, a third-order MASH (multi-stage noise shaping) in Verilog, pushes its quantisation noise up in frequency, where the loop filter removes most of it. In the model, at 1 MHz bandwidth, the phase error at the carrier is 4.03° rms over 1 kHz - 12.5 MHz: 54 % from the ring, 44 % from the ΣΔ.

An option, not decided: use the ring's ten phases and divide in tenths of a cycle. That makes the ΣΔ noise 20 dB lower, lets the bandwidth roughly double, and halves the phase error to 2.04° in the model. The cost is glitch-free phase switching at 1.74 GHz.

## chip:vco
name: VCO and tuning
sub: 1.74 GHz, set by current
cap: The ring's speed is set by the current drawn from its bottom rail: a calibrated coarse current, plus a small fine current from the loop.

The ring runs at 4 × the carrier and its speed is set by the current drawn from its bottom rail, vg. A [[bias|bias reference]] and a [[cdac|coarse DAC]] set most of it once, by calibration; the [[fine|fine leg]] adds a small current that follows the loop's control voltage.

## bias
name: Bias reference B and its filters
short: bias B
sub: PTAT + CTAT, so the ring doesn't drift
cap: Two currents with opposite temperature coefficients add up so that the ring, not just the current, stays put from 20 to 40 °C.

The ring speeds up as it warms, so a plain current would let its frequency drift. Bias reference B adds a current that rises with temperature (PTAT, proportional to absolute temperature) to one that falls (CTAT, complementary to absolute temperature), in the ratio that cancels the ring's own drift. It also cancels most of the spread between process corners.

The AI studied two candidate references, and I chose B for that corner cancellation. I sized its PTAT and CTAT branches myself, with the AI's sizes as a check. The null has to be for the ring, not for the current: with bias B, the coarse DAC at code 16 and the ring all at transistor level, 13 PTAT and 12 CTAT fingers keep the ring within +1.0 / +0.6 / −4.0 MHz over 20-40 °C at ss / tt / ff. Try 11 or 13 CTAT fingers to see the null move.

Two RC filters keep the reference's noise off the ring: about 100 kΩ and a 10 pF MOS capacitor on the bits' bias line vbf (about 100 kHz), and 1.5 MΩ with 10 pF on the base's line. I sized the second one up after the phase-noise simulation showed the first-cut filter dominating at 1 MHz offset.

Still to do: the schematic in xschem, and the resistor corner (rppd ±10 % moves the ring about ±15 %, which the calibration removes).

## cdac
name: Coarse DAC
short: coarse DAC
sub: 6 bits of about 1.7 µA, plus a base of about 146 µA
cap: A fixed base current plus 6 binary bits, drawn from the ring's bottom rail. Calibration picks the code once.

The coarse DAC (digital-to-analog converter) sets most of the ring's current: a base of about 146 µA, always on, plus 6 binary-weighted bits of about 1.7 µA each. The calibration picks the code once, to cover the resistor corner that bias B can't cancel, about ±20 % around 1.74 GHz.

I sized it from 2 µm-wide fingers (wide single fingers don't scale in these models): each unit is 4 × 2/5 µm, about 40 µm² for 1.25 % matching. The bits are switched at the gate, between the filtered bias vbf and ground, so no switch sits in the current path. The base is 120 × 2/2 µm.

In a 200-chip Monte Carlo the worst step anywhere is 1.30 codes and the smallest 0.61: under 1.4, so the fine leg can always fill the gap, and above 0, so the DAC never goes backwards.

One thing to keep an eye on: at vg 0.15 V every leg is about 8 % below its current at 0.3 V, which makes the ring about 1 MHz per mV of supply.

## fine
name: Fine tuning leg
short: fine leg
sub: Vctrl → current, 40-48 MHz/V
cap: The loop's control voltage drives a small extra current into vg: about 16-19 MHz of range, enough for 1.4 coarse steps.

The fine leg is how the loop steers the ring. It turns the control voltage Vctrl into a small current with a transistor and a resistor (M1 2/0.5 µm and rppd 0.5 × 14 µm, about 7.2 kΩ), mirrors it 10 : 1 in PMOS and 1 : 1 in NMOS, and draws it from the ring's bottom rail vg.

I kept its gain low on purpose: 40-48 MHz/V at the ring. With bias B and the calibration taking care of the corners and temperature, the loop only needs one coarse step plus a little drift. A low gain keeps the control line's noise and ripple from moving the ring.

Over a 0.4 V window it covers 15.6-18.6 MHz at ss / tt / ff, at least 1.4 coarse steps. The mirror's pole is at 447 MHz, about 0.1° of lag at a 1 MHz loop. Schematic only.

## ring
name: Ring VCO
short: ring VCO
sub: five inverters at 1.74 GHz, fed from the bottom
cap: Five inverters in a loop. The current drawn from their bottom rail sets the speed: about 5.8 MHz per µA.

The VCO (voltage-controlled oscillator) is a ring of five inverters on 1.2 V low-voltage devices, NMOS 2.5/0.13 µm and PMOS 5/0.13 µm. Tiny Tapeout reserves the top metals, so there's no room for a good inductor, and a ring at 4 × the carrier gives exact 90° I and Q after a divide-by-4.

The inverters' sources sit on a shared bottom rail, vg, and the DAC and the fine leg draw current out of it: more current, faster ring. Tuning by current holds the corners within about ±5 %; tuning one transistor's gate voltage spread them more than 3 ×, so I rejected that.

The ring core has a first layout, 8.5 × 9.6 µm, with each PMOS folded into two fingers. Extracted, it runs 1 % faster than the schematic.

Rings are noisy. With bias B, the filters, the DAC and the fine leg attached, the phase noise is {pn1} at 1 MHz offset and {pn10} at 10 MHz, by the ISF (impulse sensitivity function) method on the schematic. Its figure of merit is ordinary; it is noisy because it runs on about a quarter of a milliwatt. The loop has to clean up the noise near the carrier, which is why the bandwidth is as wide as 1 MHz.

## chip:tx
name: Transmitter
sub: offset QPSK, about +5 dBm
cap: The divide-by-4 makes four carrier phases; the interpolator blends them for each symbol; the driver sends it off chip.

The transmitter turns the ring into a 433.92 MHz carrier whose phase carries the data. The [[quad|divide-by-4]] makes four phases, the [[pi|interpolator]] blends neighbouring ones for each symbol, and a [[ls|level shifter]] and the [[drv|driver]] on 3.3 V send it to the [[board|board]]. The [[rx|receiver]] comes later.

## quad
name: Divide by 4 for I and Q
short: ÷ 4
sub: four phases of 433.92 MHz, 90° apart
cap: Two flip-flops count the ring's cycles. Each output is high for two cycles in four, and one is a ring cycle behind the other: exactly 90°.

Two flip-flops in a ring (a Johnson counter) divide the 1735.68 MHz ring by 4. Their outputs, I and Q, are square waves at 433.92 MHz, and Q is always one ring cycle behind I: a quarter of the carrier's period, 90°, whatever the ring's duty cycle. With the inverses, that's four phases.

My FSK radio took its I and Q straight from a 5-stage ring's taps, which are 72° apart. Dividing a faster ring by 4 fixes that. Planned, not designed: the plot is an ideal illustration.

## pi
name: Phase interpolator
short: interpolator
sub: offset QPSK, tap weights smoothed by an RC
cap: Blending two neighbouring phases sets the carrier's phase. Smoothing the blend with an RC of about 4 µs keeps the spectrum narrow.

QPSK (quadrature phase-shift keying) sends two bits per symbol as one of four carrier phases, at 25 k symbols/s. Switching between the taps abruptly would splatter power across the band, so the plan is a phase interpolator: a current-steering pair for each tap, with its tail current as the tap's weight. Blending two neighbouring taps gives any phase between them.

In the model, each weight is smoothed by an RC of about 4 µs on its tail transistor's gate. With offset QPSK, where Q changes half a symbol after I, the move is always between neighbouring taps and never through the middle, so the RC alone does all the smoothing. The 99 % bandwidth is 122 kHz, which needs a 200 kHz channel; against the ETSI EN 300 220-1 masks it has 26.6 dB to spare at +10 dBm.

Sized and modelled in Python, not designed at transistor level yet.

## ls
name: Level shifter
short: level shifter
sub: 1.2 V to 3.3 V
cap: The interpolator runs on 1.2 V and the driver on 3.3 V, so the 433.92 MHz signal has to be lifted in between.

The interpolator runs on the 1.2 V core and the driver on the 3.3 V VAPWR supply, so the 433.92 MHz signal needs a level shifter in between. Planned.

The level shifter is a known weak spot. On my OOK (on-off keying) radio it cost 1.5 dB of output power until it was resized.

## drv
name: TX driver and pads
short: TX driver
sub: 3.3 V VAPWR, hv devices, about +5 dBm
cap: The driver gets its own 3.3 V supply, so its 12 mA doesn't move the ring. About +5 dBm, estimated from my earlier radios.

The transmit (TX) driver is planned on the 3.3 V VAPWR supply with high-voltage (hv) devices. About +5 dBm is an estimate, scaled from my earlier radios at 3.3 V: the FSK radio on GF180 simulated +6.3 dBm, the OOK radio on sky130 about +3.2 to +4 dBm.

Why not the 1.2 V core: the driver's 12 mA through about 5 Ω of supply grid would drop 60 mV, which moves the ring about 34 MHz, more than the fine leg's whole range. And because that current changes with the data, it would frequency-modulate the ring. On VAPWR it is off the ring's supply, and the output gains about 8 dB.

The output leaves through Tiny Tapeout's analog switch and pad. The switch is 12.6 Ω (simulated), so the pad path is flat to 0.004 dB across the band. At +5 dBm the PLL's phase noise has 5.5 dB of margin to the ETSI mask in a 200 kHz channel.

## board
name: Board filter and antenna
short: board
sub: low-pass filter, then the antenna
cap: The driver's square wave carries strong harmonics, so the demo board needs a low-pass filter before the antenna.

The driver's output is a square wave, so its 3rd harmonic reaches the load at about −11.7 dBc. Above 1 GHz the limit is −30 dBm, so the demo board needs a low-pass filter with about 20-30 dB of loss at the 3rd harmonic.

My FSK radio's board filter (fifth order, 550 MHz corner) gives −55 to −60 dBc at the 3rd harmonic in simulation, with ideal parts. That filter is a paper design: not built or measured yet.

## rx
name: Receiver
short: receiver
sub: a later stage
cap: The receiver comes after the transmitter, from the same I and Q clocks.

The receiver comes later: first the PLL, then the transmitter, then the receiver. It will use the same I and Q clocks from the divide-by-4 to drive its mixers. A later decoder on the RP2350 limits the symbol rate: its ADC (analog-to-digital converter) at 500 kS/s, shared by I and Q with 4 samples per symbol, allows about 62 k symbols/s.

## chip:dig
name: Digital and supplies
sub: control logic, and the two supply rails
cap: The control logic calibrates, watches the lock and sets the divider each cycle. Two supplies: 1.2 V for the core, 3.3 V for the amplifiers and the driver.

The [[ctl|control logic]], planned in Verilog, calibrates the ring, watches the lock and sets the divider's count every cycle. The chip has [[supply|two supplies]]: 1.2 V for the core, 3.3 V for the analog amplifiers and the TX driver.

## ctl
name: Calibration and control logic
short: control logic
sub: Verilog, planned
cap: The logic finds the coarse code once, checks the lock and talks to the RP2350 over SPI.

The control logic is planned in Verilog. At power-up the coarse-code search counts the ring against the 25 MHz reference and picks the coarse DAC (digital-to-analog converter) code nearest 1735.68 MHz; then the loop takes over. A lock detector checks that the divided ring stays in step. The RP2350 sets the codes and reads the status through SPI (Serial Peripheral Interface) registers.

The sigma-delta modulator for the divider sits here too. How the data symbols reach the interpolator's weights isn't decided yet.

## supply
name: Supplies
short: supplies
sub: VDPWR 1.2 V and VAPWR 3.3 V
cap: The core runs on 1.2 V. A separate 3.3 V supply feeds the amplifiers and the TX driver, away from the ring.

Tiny Tapeout on CMOS5L gives a 1.2 V core supply (VDPWR) and, on tiles two high, a 3.3 V supply (VAPWR) that only our project and the analog multiplexers use. The core runs on VDPWR at 1.2 V ± 5 %.

VAPWR powers the charge pump's two amplifiers, whose hv input pairs need it to reach the whole Vctrl range, and the TX driver. It costs 15.36 µm of the 2 × 2-tile width. Still open: an RC filter on the amplifiers' VAPWR, against the driver's ripple, and maybe a regulator from 3.3 V for a quieter ring supply.

## more
name: More
short: More
cap: The repo has every simulation, its run command and the reasoning behind each decision.

Everything here comes from the repo: the simulation scripts, their results files and the notes on why each choice was made. The status file is the best place to see what's next.

Thanks for reading. I'll update this explainer as the blocks move from planned to simulated, and then to layout.
