#!/usr/bin/env python3
"""verilog/harden copy of sim/supply/lib_nodefault.py (the supply-estimate agent's, 2026-12-30; same logic, own output
file, so the two folders stay independent). Copy of the IHP sg13g2 typical liberty with each pin's unconditional internal_power group removed where the same
pin also has state-dependent ("when") groups. Written by Claude (2026-12-30).

Why: OpenSTA 3.1.0 adds the unconditional group on top of the matching "when" group. Found on an idle register
flip-flop (sg13g2_dfrbpq_1, D = Q = 0, clock only): OpenSTA gave 53.6 fJ per clock cycle, the liberty's matching
state gives 20.9 fJ (rise 10.45 + fall 10.43 fJ) and the unconditional group 31.4 fJ; 53.6 = their sum. In these
libraries the unconditional group repeats one of the states, so dropping it leaves the per-state values.
    tools/osic-mac python3 verilog/harden/lib_nodefault.py      -> build/harden/sg13g2_typ_nodef.lib
"""
import os
import re

src = os.path.join(os.environ["PDK_ROOT"], "ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "harden", "sg13g2_typ_nodef.lib")
s = open(src).read()


def block_end(s, i):
    """index just after the } closing the block whose { is at or after i"""
    j = s.index("{", i)
    d = 0
    for k in range(j, len(s)):
        if s[k] == "{":
            d += 1
        elif s[k] == "}":
            d -= 1
            if d == 0:
                return k + 1
    raise ValueError


res, pos, removed = [], 0, 0
for m in re.finditer(r"\n(\s*)pin \(", s):
    if m.start() < pos:
        continue
    e = block_end(s, m.start())
    pin = s[m.start():e]
    groups = [(g.start(), block_end(pin, g.start())) for g in re.finditer(r"internal_power \(\)", pin)]
    conds = ["when :" in pin[a:b] for a, b in groups]
    if any(conds) and not all(conds):
        for (a, b), c in reversed(list(zip(groups, conds))):
            if not c:
                pin = pin[:a] + pin[b:]
                removed += 1
    res.append(s[pos:m.start()] + pin)
    pos = e
res.append(s[pos:])
open(out, "w").write("".join(res))
print(f"removed {removed} unconditional internal_power groups -> {out}")
