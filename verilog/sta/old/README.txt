Superseded NOR(q5, q6) gated-clock version of the sigma-delta clock (Claude, 2026-12-25), kept for history only.
Replaced the same day by mod6 rising through a buffer (Matt): model/div_reload_model.py showed NOR(q5, q6) fires twice
per division at N 96-127. These files are copies as they were and are not part of the build; their paths point at the
old names (verilog/rtl/sd_clkgen.v etc. as NOR versions), so they will not run unchanged.
