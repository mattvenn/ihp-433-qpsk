#!/usr/bin/env python3
"""PFD + charge pump in one cell (pfd_cp), IHP SG13G2 decks / CMOS5L. First cut by Claude (Anthropic's AI model),
2026-12-29; Matt reviews.

    tools/osic-mac klayout -b -r layout/gen/pfd_cp.py
writes layout/pfd_cp.gds (top cell pfd_cp) and layout/ref/pfd_cp.spice (LVS reference: the pfd and charge_pump
references with the switch gates wired as cp_pfd.py: up -> MPUD gate, upb -> MPU, dn -> MNU, dnb -> MNUD).

The PFD (layout/gen/pfd.py, mirrored about its reset row) sits left of the charge pump with its reset row level
with the middle of the charge pump's two switch rows, so the UP tapers (above) and the DN tapers (below) reach
their switch gate tracks over mirror-image distances. The charge pump is the layout/gen/charge_pump.py block
without its up / upb / dn / dnb edge ports. Supplies: vdd and vss are shared by the PFD and the charge pump (the
dedicated trunk, layout_constraints.md); vapwr only reaches the charge pump's amplifiers.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pfdcp_lib import Block, G   # noqa: E402
import pfd as P                   # noqa: E402
import charge_pump as CP          # noqa: E402

REF_PORTS = ['ref', 'div', 'vctrl', 'vdd', 'vapwr', 'vss', 'icp_ref', 'hv_ref', 'icp_trim0', 'icp_trim1', 'cz_r', 'pb']


def build(b):
    # charge pump: its switch rows' middle (between the dn and up gate rows) level with the PFD's reset row; the rows'
    # heights do not depend on x, so a dry run of the charge pump in a scratch block gives them (2026-12-30: the
    # switch rows moved up above the lv mirror array)
    j0 = 8
    Rs = CP.build_cp(Block('scratch'), i0=4, j0=j0, ports=False)
    jc = (Rs['nsw']['gj']['dn'] + Rs['psw']['gj']['up']) // 2
    info = P.build_pfd(b, i0=4, jaxis=jc, ports=False)
    icp = info['box'][2] + 12
    R = CP.build_cp(b, i0=icp, j0=j0, ports='noswitch')
    return info, R


def write_ref(path):
    """pfd and charge_pump references side by side, the top cell joining them."""
    pf = open('layout/ref/pfd.spice').read()
    cp = open('layout/ref/charge_pump.spice').read()
    top = (f".subckt pfd_cp {' '.join(REF_PORTS)}\n"
           "Xpfd ref div up upb dn dnb vdd vss pfd\n"
           "Xcp up upb dn dnb vctrl vdd vapwr vss icp_ref hv_ref icp_trim0 icp_trim1 cz_r pb charge_pump\n.ends\n")
    hdr = "* pfd_cp: LVS reference = layout/ref/pfd.spice + layout/ref/charge_pump.spice + this top cell\n"
    open(path, 'w').write(hdr + re.sub(r"(?m)^\.end\s*$", "", pf) + "\n" + re.sub(r"(?m)^\.end\s*$", "", cp)
                          + "\n" + top + ".end\n")
    print('wrote', path)


if __name__ == '__main__':
    g = globals()
    P.MUT = CP.MUT = g.get('mut', '')      # LVS mutation test: as pfd.py / charge_pump.py
    b = Block(g.get('name', 'pfd_cp'))
    info, R = build(b)
    fails = P.route_pfd(b, info, extra_skip=CP.ORDER)            # PFD-only nets first
    fails += b.route_all(order=CP.ORDER)                          # up / upb / dn / dnb first, then the CP's nets
    b.fix_min_area()
    b.write(g.get('out', 'layout/pfd_cp.gds'))
    print('route failures:', fails or 'none')
    for n in ('up', 'upb', 'dn', 'dnb'):
        segs = b.paths.get(n, [])
        ln = {}
        for p in segs:
            for u, v in zip(p, p[1:]):
                if u[0] == v[0]:
                    ln[u[0]] = ln.get(u[0], 0) + G / 1000
                else:
                    ln['via'] = ln.get('via', 0) + 1
        print(f"  {n}: routed " + ", ".join(f"M{k} {v:.1f} um" if k != 'via' else f"{v} vias"
                                            for k, v in sorted(ln.items(), key=str)))
    if g.get('ref', '1') != '0':
        write_ref('layout/ref/pfd_cp.spice')
