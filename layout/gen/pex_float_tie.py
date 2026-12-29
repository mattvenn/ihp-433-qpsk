#!/usr/bin/env python3
"""Tie the floating nodes of a magic extraction to VSS through 1 GOhm (Claude, 2026-12-29).

    python3 layout/gen/pex_float_tie.py <in.spice> <out.spice> [vss]

The standard-cell fill cells (sg13g2_fill_*) carry a piece of dummy poly that touches no device; magic extracts it
as a node with only capacitors on it, which makes ngspice's DC operating point singular. A node that is not joined
(directly or through extracted resistors) to a device terminal or a port gets 'Rfloat<k> <node> vss 1G' (harmless: it only fixes its DC level).
"""
import sys


def main(src, dst, vss="vss"):
    lines, cur = [], None
    for ln in open(src).read().splitlines():
        if ln.startswith("+") and lines:
            lines[-1] += " " + ln[1:].strip()
        else:
            lines.append(ln)
    ports, dev, other, par = set(), set(), set(), {}

    def find(a):
        while par.setdefault(a, a) != a:
            a = par[a]
        return a
    for ln in lines:
        t = ln.split()
        if not t or t[0].startswith("*"):
            continue
        if t[0].lower() == ".subckt":
            ports |= set(t[2:])
        elif t[0][0] in "XxMm":
            dev |= set(x for x in t[1:5] if "=" not in x)
        elif t[0][0] in "CcRr":
            other |= set(t[1:3])
            if t[0][0] in "Rr":
                par[find(t[1])] = find(t[2])
    good = {find(n) for n in dev | ports | {"0", vss}}
    fl = sorted(n for n in other if find(n) not in good)
    out = []
    for ln in lines:
        if ln.lower().startswith(".ends"):
            out += [f"Rfloat{k} {n} {vss} 1G" for k, n in enumerate(fl)]
        out.append(ln)
    open(dst, "w").write("\n".join(out) + "\n")
    print(f"{dst}: {len(fl)} floating node(s) tied to {vss} through 1 GOhm: {' '.join(fl)}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
