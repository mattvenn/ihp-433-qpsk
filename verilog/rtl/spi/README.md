# SPI peripheral (Caio Alonso da Costa, Apache-2.0)

These files are copied **unchanged** from [calonso88/tt07_alu_74181](https://github.com/calonso88/tt07_alu_74181),
`src/`, commit `629fc4fdf7346355b7efa8ddfff199fb41f33f59` (2025-02-09). The design is on the Tiny Tapeout
silicon-proven list (TT07, TTGF0P2). Licence: `LICENSE` in this folder (Apache-2.0).

- `spi_reg.sv`: the frame state machine. A frame is 16 bits, MSB first: bit 15 is read (0) / write (1), the low
  address bits are bits 8-11, then 8 data bits. A write gives a one-cycle `reg_data_o_dv` pulse with `reg_addr`.
  A read loads `reg_data_i` (combinational from `reg_addr`) into the shift register after the address byte.
- `rising_edge_detector.sv`, `falling_edge_detector.sv`, `synchronizer.sv`, `reclocking.sv`: the helpers it uses.

Not used: his `spi_wrapper.sv` (it resets every register to 0 and aliases writes to read-only addresses onto the
config registers). The register bank is ours: `../pll_regs.v` (Claude, 2026-12-26). Map: `docs/spi_registers.md`.
