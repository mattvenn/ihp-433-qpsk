#!/usr/bin/env python3
"""xschem schematics of every analog block of the PLL, generated from Matt's designs as the benches simulate them
(generator by Claude, 2026-12-26; redrawn the classical way 2026-12-27). Sizes and topologies are copied from the
bench netlists named in each sheet's notes; nothing is re-sized here. check.py netlists every sheet and compares it
device by device with the bench.

    tools/osic-mac python3 xschem/gen/blocks.py          # writes xschem/*.sch, *.sym and the 3-terminal MOS symbols

Drawing style (sheet.py): VDD rail at the top, VSS at the bottom, signal left to right, devices joined by drawn
wires, textbook topologies (mirrors with the gate bar and diode wire, PMOS over NMOS, stacks). Labels only for
supplies, bias lines, clocks and sheet pins; internal nets keep the bench's node names through lab_wire names.
    analog.py   bias_ref_b, coarse_dac, fine_leg, ring_vco, charge_pump, loop_filter
    logic.py    pfd, tspc23, std23, divider, ref_buf, quad_ff, quad_div4
    top.py      pll_top
Net 'vss' is the block's ground pin (the benches' node 0).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xsch  # noqa: E402
from xsch import write_symbol  # noqa: E402
import analog  # noqa: E402
import logic  # noqa: E402
import top  # noqa: E402

XDIR = xsch.XSCHEM_DIR
BLOCKS = [analog.bias_ref_b, analog.coarse_dac, analog.fine_leg, analog.ring_vco, logic.pfd, analog.charge_pump,
          analog.loop_filter, logic.tspc23, logic.std23, logic.divider, logic.ref_buf, logic.quad_ff, logic.quad_div4]


def digital_symbol():
    """The Verilog digital block (verilog/rtl/pll_digital.v) as a symbol only: no schematic (netlists as an instance
    of an undefined subcircuit)."""
    left = ['clk', 'rst_n', 'spi_cs_n', 'spi_sck', 'spi_mosi', 'mod1', 'mod6', 'cnt_in_b']
    right = ['spi_miso'] + [f'p{k}' for k in range(6)] + [f'coarse{k}' for k in range(6)]
    path = os.path.join(XDIR, 'pll_digital.sym')
    write_symbol(path, left, right, [], [], width=260)
    txt = open(path).read().replace('K {type=subcircuit', 'K {type=primitive')
    txt = txt.replace('format="@name @pinlist @symname"', 'format="@name @pinlist pll_digital"')
    open(path, 'w').write(txt)


def main():
    xsch.write_mos3()
    for f in BLOCKS:
        f()
    digital_symbol()
    top.pll_top()
    print('wrote', ', '.join(f.__name__ for f in BLOCKS) + ', pll_digital.sym, pll_top, sg13_*_*mos3.sym')


if __name__ == '__main__':
    main()
