"""Logic sheets: PFD, TSPC and standard-cell divide-by-2/3 cells, divider, reference buffer, divide-by-4 quadrature
(Claude, 2026-12-27). Device values and topology as the benches (see blocks.py); only the drawing is here."""
from sheet import N, P, X, noconn, finish, new, BODY_NOTE  # noqa: F401

STD_NOTE = 'Standard cells: supplies VDD = vdd, VSS = vss as instance properties (no supply pins drawn).'


def ref_buf():
    ports = ['vdd', 'vss', 'in', 'out']
    s = new(ports)
    a = X(s, 'x1', 'inv_1', 0, 0)
    b = X(s, 'x2', 'inv_4', 200, 0)
    s.net('in', (-200, 0), a.pin('A'))
    s.net('n', a.pin('Y'), b.pin('A'))
    s.net('out', b.pin('Y'), (400, 0))
    s.port((-200, 0), 'in')
    s.port((400, 0), 'out', right=True)
    s.port((-200, 120), 'vdd')
    s.port((-200, 160), 'vss')
    s.text(-160, 108, 'standard-cell supplies', 0.25)
    finish(s, 'ref_buf', 'ref_buf: 25 MHz reference buffer, PFD branch',
           ['Reference buffer, PFD branch (Matt, STATUS item 10). Source: sim/ref/ref_buf.py. Supplied from the dedicated',
            'PFD / CP / reference trunk. inv_1 then inv_4 into about 10 fF (the PFD input).',
            'PENDING: the real input edge from the Tiny Tapeout clk pad and multiplexer.', STD_NOTE],
           sym=(['in'], ['out'], ['vdd'], ['vss']), ports=ports)


def _tinv(s, xd, y, pn, nn, mp, mn, gnet, dnet):
    """Transistor inverter (2 um fingers, L 0.13), PMOS over NMOS, drain column xd, gate at xd - 40."""
    from xsch import inv
    return inv(s, xd, y, dict(w=2, l=0.13, m=mp, name=pn, body='vdd'), dict(w=2, l=0.13, m=mn, name=nn, body='vss'),
               gnet=gnet, dnet=dnet)


def _pfd_side(s, side, clk, y, below):
    """Edge-to-pulse (clk NAND clk through 5 inv_1) into a NAND SR latch, outputs q / qb, dummy AND on qb.
    below: the latch's reset NAND (xlt) under the set NAND (UP side) or above it (DN side). Returns the q point
    and the xlt A pin (rstb)."""
    s.port((40, y), clk)
    s.bus((40, y), (160, y), [(100, y)], net=clk)
    prev = clk
    for k in range(5):
        c = X(s, f'xp{side}{k}', 'inv_1', 200 + 140 * k, y)
        if k:
            s.net(prev, (200 + 140 * (k - 1) + 40, y), c.pin('A'))
        prev = f'p{side}{k}'
    ps = X(s, f'xps{side}', 'nand2_1', 960, y)
    s.net(clk, (100, y), (100, y - 80), (870, y - 80), (870, y - 20), ps.pin('A'))
    s.net(prev, (800, y), (850, y), (850, y + 20), ps.pin('B'))
    lb = X(s, f'xlb{side}', 'nand2_1', 1200, y)
    yt = y + 160 if below else y - 160
    lt = X(s, f'xlt{side}', 'nand2_1', 1200, yt)
    s.net(f'sb{side}', ps.pin('Y'), (1080, y), (1080, y - 20), lb.pin('A'))
    lq, lqb = f'lq{side}', f'lqb{side}'
    if below:
        s.net(lq, lb.pin('Y'), (1290, y), (1290, y + 70), (1100, y + 70), (1100, yt + 20), lt.pin('B'))
        s.net(lqb, lt.pin('Y'), (1310, yt), (1310, y + 100), (1120, y + 100), (1120, y + 20), lb.pin('B'))
        tq, tqb = (1310, yt), (1290, y)
    else:
        s.net(lq, lb.pin('Y'), (1290, y), (1290, y - 70), (1100, y - 70), (1100, yt + 20), lt.pin('B'))
        s.net(lqb, lt.pin('Y'), (1320, yt), (1320, y + 60), (1120, y + 60), (1120, y + 20), lb.pin('B'))
        tq, tqb = (1320, yt), (1290, y)
    oq = X(s, f'xoq{side}', 'inv_1', 1450, yt)
    oqb = X(s, f'xoqb{side}', 'inv_1', 1450, y)
    s.net(lqb, tq, oq.pin('A'))
    s.net(lq, tqb, oqb.pin('A'))
    dm = X(s, f'xdum{side}', 'and2_1', 1650, y)
    s.net(f'q{side}b', oqb.pin('Y'), (1560, y), (1560, y - 20), dm.pin('A'))
    s.label(dm.pin('B'), 'vdd')
    s.net(f'dum{side}', dm.pin('X'), (1760, y))
    return oq.pin('Y'), lt.pin('A')


def _drv_path(s, y, x1, inp, inn, out, gate, pre):
    """Make-before-break driver path: inn -> 2 inv_1 -> gate(inn, delayed) -> T1 (2/4 um) -> L (7/15 um) -> out."""
    d0 = X(s, f'xdl{out}0', 'inv_1', x1 + 60, y)
    d1 = X(s, f'xdl{out}1', 'inv_1', x1 + 240, y)
    g = X(s, f'xg{out}', gate, x1 + 460, y)
    s.net(inn, inp, d0.pin('A'))
    s.net(f'{out}_d0', d0.pin('Y'), d1.pin('A'))
    s.net(inn, (x1 - 40, y), (x1 - 40, y - 70), (x1 + 370, y - 70), (x1 + 370, y - 20), g.pin('A'))
    s.net(f'{out}_d1', d1.pin('Y'), (x1 + 340, y), (x1 + 340, y + 20), g.pin('B'))
    p1, n1, g1, d1_ = _tinv(s, x1 + 680, y, f'T1{out}p', f'T1{out}n', 2, 1, f'{out}_g', f'{out}_t1')
    p2, n2, g2, d2 = _tinv(s, x1 + 900, y, f'L{out}p', f'L{out}n', 7.5, 3.5, f'{out}_t1', out)
    s.net(f'{out}_g', g.pin('X'), g1)
    s.net(f'{out}_t1', d1_, g2)
    s.net(out, d2, (x1 + 1020, y))
    s.port((x1 + 1020, y), out, right=True)
    s.rail(y - 160, x1 + 580, x1 + 960, [p1.pin('S'), p2.pin('S')], 'vdd')
    s.rail(y + 160, x1 + 580, x1 + 960, [n1.pin('S'), n2.pin('S')], 'vss')


def pfd():
    ports = ['vdd', 'vss', 'ref', 'div', 'up', 'upb', 'dn', 'dnb']
    s = new(ports)
    qu, rau = _pfd_side(s, 'u', 'ref', 0, True)
    qd, rad = _pfd_side(s, 'd', 'div', 800, False)
    # reset: rst = AND(qu, qd); R bar = NAND(rst, rst through 2 inv_1)
    an = X(s, 'xand', 'and2_1', 1700, 400)
    r0 = X(s, 'xrdl0', 'inv_1', 1900, 400)
    r1 = X(s, 'xrdl1', 'inv_1', 2040, 400)
    rn = X(s, 'xrn', 'nand2_1', 2240, 400)
    s.net('qu', qu, (1600, 160), (1600, 380), an.pin('A'))
    s.net('qd', qd, (1620, 640), (1620, 420), an.pin('B'))
    s.bus(an.pin('X'), r0.pin('A'), [(1780, 400)], net='rst')
    s.net('rst', (1780, 400), (1780, 330), (2140, 330), (2140, 380), rn.pin('A'))
    s.net('rdl0', r0.pin('Y'), r1.pin('A'))
    s.net('rdl1', r1.pin('Y'), (2120, 400), (2120, 420), rn.pin('B'))
    s.net('rstb', rn.pin('Y'), (2340, 400), (2340, 480), (1060, 480))
    s.bus((1060, rau[1]), (1060, rad[1]), [(1060, 480)], net='rstb')
    s.net('rstb', (1060, rau[1]), rau)
    s.net('rstb', (1060, rad[1]), rad)
    # switch drivers: q -> transmission gate (in-phase) and inverter (anti-phase), then the two paths
    import xsch
    for q, pre, a, bb, gate, yq, ya, yb in (('qu', 'u', 'up', 'upb', 'and2_1', 160, -200, 200),
                                            ('qd', 'd', 'dn', 'dnb', 'or2_1', 640, 640, 1040)):
        s.net(q, (1600 if pre == 'u' else 1620, yq), (2300, yq))
        s.bus((2300, ya), (2300, yb), [(2300, yq)], net=q)
        tn = xsch.mos(s, 'n', 2380, ya - 80, 0.74, 0.13, name=f'TGn{pre}', body='vss')     # TG: NMOS over PMOS
        tp = xsch.mos(s, 'p', 2380, ya + 80, 1.12, 0.13, name=f'TGp{pre}', body='vdd')
        s.label(tn.pin('G'), 'vdd')
        s.label(tp.pin('G'), 'vss')
        s.bus(tn.pin('S'), tp.pin('S'), [(2400, ya)], net=q)
        s.net(q, (2300, ya), (2400, ya))
        s.net(f'{pre}_tg', tn.pin('D'), (2400, ya - 130), (2500, ya - 130), (2500, ya + 130), (2400, ya + 130), tp.pin('D'))
        xi = X(s, f'xi{pre}', 'inv_1', 2420, yb)
        s.net(q, (2300, yb), xi.pin('A'))
        _drv_path(s, ya, 2600, (2500, ya), f'{pre}_tg', a, gate, pre)
        _drv_path(s, yb, 2600, xi.pin('Y'), f'{pre}_inv', bb, gate, pre)
    s.port((40, 300), 'vdd')
    s.port((40, 340), 'vss')
    s.text(60, 290, 'standard-cell supplies (VDD / VSS properties) and the labelled vdd / vss', 0.25)
    s.text(40, -170, 'REF side: edge-to-pulse (ref NAND ref through 5 inv_1) into a NAND SR latch; qub drives a dummy AND', 0.35)
    s.text(40, 970, 'DIV side: the same; qdb drives a dummy AND', 0.35)
    s.text(1650, 530, 'Reset: R bar = NAND(rst, rst through 2 inv_1)', 0.35)
    s.text(2300, -420, 'UP (PMOS switch gates): AND delays the turn-off edge; taper 2/4 then 7/15 um; qu -> transmission gate / inverter', 0.35)
    s.text(2300, 1240, 'DN (NMOS switch gates): OR delays the turn-off edge; taper 2/4 then 7/15 um; qd -> transmission gate / inverter', 0.35)
    finish(s, 'pfd', 'pfd: latch PFD + make-before-break switch drivers',
           ['Phase-frequency detector (PFD), Matt\'s latch PFD and non-overlap driver (docs/cp_results.md Result 6).',
            'Source: sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov (the bench\'s two input inv_1 per clock are test conditioning, not drawn;',
            'the reference reaches ref through ref_buf.sch, the divider through mo1). Taper last stage 7 / 15 um is simulated as m = 3.5 / 7.5 fingers of 2 um.',
            STD_NOTE + ' ' + BODY_NOTE],
           sym=(['ref', 'div'], ['up', 'upb', 'dn', 'dnb'], ['vdd'], ['vss']), ports=ports)


def tspc23():
    """One row of transistor stacks between a vdd rail (top) and a vss rail (bottom); feedback through channels above
    (q, d) and below (hold) the rails; ck, p and modin (sheet pins) as labels at the gates."""
    from sheet import N, P
    ports = ['ck', 'q', 'p', 'modin', 'modout', 'vdd', 'vss']
    s = new(ports)
    L = 0.13
    YV, YS = -260, 260
    vdd, vss = [], []
    Y1, Y2, Y3 = -160, -50, 90

    def gbus(xd, net, ys):
        """Input bus at xd - 100 with stubs to the gates at the heights ys."""
        s.bus((xd - 100, min(ys)), (xd - 100, max(ys)), [(xd - 100, y) for y in ys], net=net)
        for y in ys:
            s.net(net, (xd - 100, y), (xd - 40, y))

    def pstage(pre, xd, inp, out, wp=4.0, wn=2.0):
        """PMOS-clocked stage: pi, pc (ck) over ni. Output node (xd, 20)."""
        pi = P(s, f'{pre}pi', xd, Y1, 2, L, 2 * wp / 2)
        pc = P(s, f'{pre}pc', xd, Y2, 2, L, 2 * wp / 2)
        ni = N(s, f'{pre}ni', xd, Y3, 2, L, wn / 2)
        s.net(f'{pre}m', pi.pin('D'), pc.pin('S'))
        s.bus(pc.pin('D'), ni.pin('D'), [(xd, 20)], net=out)
        s.label(pc.pin('G'), 'ck')
        gbus(xd, inp, [Y1, Y3])
        vdd.append(pi.pin('S')); vss.append(ni.pin('S'))
        return (xd, 20)

    def nstage(pre, xd, inp, out, wp=4.0, wn=2.0):
        """NMOS-clocked stage: pi over nc (ck), ni. Output node (xd, -105)."""
        pi = P(s, f'{pre}pi', xd, Y1, 2, L, wp / 2)
        nc = N(s, f'{pre}nc', xd, Y2, 2, L, 2 * wn / 2)
        ni = N(s, f'{pre}ni', xd, Y3, 2, L, 2 * wn / 2)
        s.bus(pi.pin('D'), nc.pin('D'), [(xd, -105)], net=out)
        s.net(f'{pre}m', nc.pin('S'), ni.pin('D'))
        s.label(nc.pin('G'), 'ck')
        gbus(xd, inp, [Y1, Y3])
        vdd.append(pi.pin('S')); vss.append(ni.pin('S'))
        return (xd, -105)

    def chain(o, xnext, net):
        s.net(net, o, (xnext - 100, o[1]))

    # d = NOR(q, hold): series PMOS Npq / Nph, parallel NMOS Nnq / Nnh
    xn = 200
    npq = P(s, 'Npq', xn, Y1, 2, L, 5)
    nph = P(s, 'Nph', xn, Y2, 2, L, 5)
    nnq = N(s, 'Nnq', xn, Y3, 2, L)
    nnh = N(s, 'Nnh', xn + 150, Y3, 2, L)
    s.net('nm', npq.pin('D'), nph.pin('S'))
    s.bus(nph.pin('D'), nnq.pin('D'), [(xn, 20)], net='d')
    s.net('d', nnh.pin('D'), (xn + 150, 20))
    gbus(xn, 'q', [Y1, Y3])
    s.net('hold', (xn - 70, 340), (xn - 70, Y2), nph.pin('G'))
    s.net('hold', (xn + 110, 340), nnh.pin('G'))
    vdd.append(npq.pin('S')); vss += [nnq.pin('S'), nnh.pin('S')]
    # main TSPC flip-flop
    x1 = xn + 410
    xs = [x1 + 260 * k for k in range(4)]
    s.bus((xn, 20), (xs[0] - 100, 20), [(xn + 150, 20), (xn + 230, 20)], net='d')
    o = pstage('S1', xs[0], 'd', 'a'); chain(o, xs[1], 'a')
    o = pstage('S2', xs[1], 'a', 'bb'); chain(o, xs[2], 'bb')
    o = nstage('S3', xs[2], 'bb', 'x'); chain(o, xs[3], 'x')
    oq = nstage('S4', xs[3], 'x', 'q', 8, 4)
    # hold flip-flop, first stage: clocked NAND3(q, p, modin)
    c1 = xs[3] + 300
    c2, c3 = c1 + 180, c1 + 360
    hq = P(s, 'H1pq', c1, -200, 2, L, 4)
    hp = P(s, 'H1pp', c2, -200, 2, L, 4)
    hm = P(s, 'H1pm', c3, -200, 2, L, 4)
    hk = P(s, 'H1pk', c1, -90, 2, L, 4)
    hnm = N(s, 'H1nm', c1, 10, 2, L, 3)
    hnq = N(s, 'H1nq', c1, 90, 2, L, 3)
    hnp = N(s, 'H1np', c1, 170, 2, L, 3)
    s.bus((c1, -150), (c3, -150), [(c2, -150)], net='h1m')
    for d in (hq, hp, hm):
        s.net('h1m', d.pin('D'), (d.pin('D')[0], -150))
    s.net('h1m', (c1, -150), hk.pin('S'))
    s.bus(hk.pin('D'), hnm.pin('D'), [(c1, -40)], net='ha')
    s.net('h1n', hnm.pin('S'), hnq.pin('D'))
    s.net('h1o', hnq.pin('S'), hnp.pin('D'))
    s.label(hp.pin('G'), 'p'); s.label(hm.pin('G'), 'modin'); s.label(hk.pin('G'), 'ck')
    s.label(hnm.pin('G'), 'modin'); s.label(hnp.pin('G'), 'p')
    s.net('q', oq, (c1 - 100, -105))
    gbus(c1, 'q', [-200, 90])
    vdd += [hq.pin('S'), hp.pin('S'), hm.pin('S')]; vss.append(hnp.pin('S'))
    # q: feedback to the NOR over the top channel, and the sheet pin
    s.net('q', (xs[3] + 80, -105), (xs[3] + 80, -340))
    s.bus((xn - 200, -340), (xs[3] + 80, -340), [(xn - 100, -340)], net='q')
    s.net('q', (xn - 100, -340), (xn - 100, Y1))
    s.port((xn - 200, -340), 'q')
    # hold flip-flop: H2 PMOS-clocked, H3, H4 NMOS-clocked
    h = [c3 + 260 + 260 * k for k in range(3)]
    s.net('ha', (c1, -40), (h[0] - 100, -40))
    o = pstage('H2', h[0], 'ha', 'hb'); chain(o, h[1], 'hb')
    o = nstage('H3', h[1], 'hb', 'hx'); chain(o, h[2], 'hx')
    o = nstage('H4', h[2], 'hx', 'hold')
    s.net('hold', o, (h[2] + 80, -105), (h[2] + 80, 340))
    s.bus((xn - 70, 340), (h[2] + 80, 340), [(xn + 110, 340)], net='hold')
    # mod_out = AND(d, modin): NAND (MOpd || MOpm, MOnd - MOnm) + inverter, then the mod latch
    m1 = h[2] + 300
    m2, m3 = m1 + 180, m1 + 440
    mpd = P(s, 'MOpd', m1, Y1, 1.28, L)
    mpm = P(s, 'MOpm', m2, Y1, 1.28, L)
    mnd = N(s, 'MOnd', m1, 0, 0.64, L)
    mnm = N(s, 'MOnm', m1, 110, 0.64, L)
    s.bus((m1, -90), (m3 - 40 - 60, -90), [(m2, -90)], net='mon')
    s.bus(mpd.pin('D'), mnd.pin('D'), [(m1, -90)], net='mon')
    s.net('mon', mpm.pin('D'), (m2, -90))
    s.net('mox', mnd.pin('S'), mnm.pin('D'))
    s.label(mpm.pin('G'), 'modin'); s.label(mnm.pin('G'), 'modin')
    s.net('d', (xn + 230, 20), (xn + 230, -400), (m1 - 100, -400), (m1 - 100, 0), mnd.pin('G'))
    s.net('d', (m1 - 100, Y1), mpd.pin('G'))
    mpi = P(s, 'MOpi', m3, -130, 1.28, L)
    mni = N(s, 'MOni', m3, 50, 0.64, L)
    s.bus(mpi.pin('G'), mni.pin('G'), [(m3 - 40, -90)], net='mon')
    s.net('mon', (m3 - 100, -90), (m3 - 40, -90))
    s.bus(mpi.pin('D'), mni.pin('D'), [(m3, -40)], net='moa')
    vdd += [mpd.pin('S'), mpm.pin('S'), mpi.pin('S')]; vss += [mnm.pin('S'), mni.pin('S')]
    ml = [m3 + 300, m3 + 560]
    s.net('moa', (m3, -40), (ml[0] - 100, -40))
    o = pstage('ML1', ml[0], 'moa', 'mol'); chain(o, ml[1], 'mol')
    o = pstage('ML2', ml[1], 'mol', 'modout')
    s.net('modout', o, (ml[1] + 160, 20))
    s.port((ml[1] + 160, 20), 'modout', right=True)
    s.rail(YV, xn - 200, ml[1] + 160, vdd, 'vdd', port=True)
    s.rail(YS, xn - 200, ml[1] + 160, vss, 'vss', port=True)
    for i, nm in enumerate(['ck', 'p', 'modin']):
        s.port((xn - 200, 540 + 40 * i), nm)
    s.text(xn - 170, 515, 'clock and inputs (labels at the gates)', 0.25)
    for x, txt in ((xn - 150, 'd = NOR(q, hold)'), (x1 - 150, 'Main TSPC flip-flop: S1, S2 PMOS-clocked, S3, S4 NMOS-clocked (S4 doubled)'),
                   (c1 - 150, 'Hold first stage: clocked NAND3(q, p, modin)'), (m1 - 150, 'mod_out = AND(d, modin), NAND + inverter'),
                   (ml[0] - 150, 'mod_out latch: 2 PMOS-clocked stages')):
        s.text(x, 440 if 'NAND3' in txt or 'latch' in txt else 390, txt, 0.35)
    s.text(h[0] - 150, 390, 'Hold flip-flop: H2 PMOS-clocked, H3, H4 NMOS-clocked', 0.35)
    finish(s, 'tspc23', 'tspc23: TSPC divide-by-2/3 cell',
           ['Matt\'s TSPC /2/3 cell (true single-phase clock), used as divider cells 1 to 3. Source: sim/div/tspclib.py',
            'cell(nand3=True, modout=True, modlatch=True), as in sim/div/chain6lib.py TSPC. All L = 0.13 um, 2 um fingers.',
            'Feedback: q and d over the top, hold under the bottom (crossing the rails without a junction). ' + BODY_NOTE],
           sym=(['ck', 'p', 'modin'], ['q', 'modout'], ['vdd'], ['vss']), ports=ports)


def std23():
    ports = ['ck', 'q', 'p', 'modin', 'modout', 'vdd', 'vss']
    s = new(ports)
    xn = X(s, 'XN', 'nor2_1', 200, 0)
    xq = X(s, 'XQ', 'dfrbp_1', 500, 0)
    xa = X(s, 'XA', 'and3_1', 900, 250)
    xh = X(s, 'XH', 'dfrbp_1', 1200, 250)
    xm = X(s, 'XM', 'and2_1', 900, -250)
    xl = X(s, 'XL', 'dllrq_1', 1200, -250)
    for c in (xq, xh):
        s.label(c.pin('CLK'), 'ck'); s.label(c.pin('RESET_B'), 'vdd')
    s.label(xl.pin('GATE_N'), 'ck'); s.label(xl.pin('RESET_B'), 'vdd')
    s.bus(xn.pin('Y'), xq.pin('D'), [(330, 0)], net='d')
    s.net('d', (330, 0), (330, -270), xm.pin('A'))
    s.bus(xq.pin('Q'), (760, -20), [(660, -20)], net='q')
    s.port((760, -20), 'q', right=True)
    s.net('q', (660, -20), (660, -100), (100, -100), (100, -20), xn.pin('A'))
    s.net('q', (660, -20), (660, 210), xa.pin('A'))
    s.net('qn', xq.pin('Q_N'), (645, 0))
    s.port(xa.pin('B'), 'p')
    s.port(xa.pin('C'), 'modin')
    s.label(xm.pin('B'), 'modin')
    s.net('hd', xa.pin('X'), xh.pin('D'))
    s.net('hold', xh.pin('Q'), (1380, 230), (1380, 400), (120, 400), (120, 20), xn.pin('B'))
    s.net('holdn', xh.pin('Q_N'), (1350, 250))
    s.net('moa', xm.pin('X'), xl.pin('D'))
    s.net('modout', xl.pin('Q'), (1380, -270))
    s.port((1380, -270), 'modout', right=True)
    s.port((0, 520), 'ck')
    s.port((0, 560), 'vdd')
    s.port((0, 600), 'vss')
    s.text(30, 500, 'clock (labelled at CLK / GATE_N) and supplies (cell properties, RESET_B tied high)', 0.25)
    finish(s, 'std23', 'std23: standard-cell divide-by-2/3 cell',
           ['The /2/3 cell in IHP standard cells (divider cells 4-6), the same logic as tspc23. Source: sim/div/chain6lib.py STDC.',
            'q = DFF(NOR(q, hold)); hold = DFF(AND3(q, p, modin)); mod_out = AND(d, modin) through a latch open while ck is low.',
            STD_NOTE],
           sym=(['ck', 'p', 'modin'], ['q', 'modout'], ['vdd'], ['vss']), ports=ports)


def divider():
    ports = ['vdd', 'vss', 'ck', 'p0', 'p1', 'p2', 'p3', 'p4', 'p5', 'mo1', 'mo6', 'q6']
    s = new(ports)
    xs = [300 + 420 * k for k in range(6)]
    cells = []
    for k, x in enumerate(xs):
        c = s.place('tspc23.sym' if k < 3 else 'std23.sym', x, 0, name=f'x{k + 1}')   # cells 1-3 TSPC (Matt, 2026-12-29)
        cells.append(c)
        s.label(c.pin('vdd'), 'vdd')
        s.label(c.pin('vss'), 'vss')
        s.port(c.pin('p'), f'p{k}')
    s.port(cells[0].pin('ck'), 'ck')
    for k in range(5):           # q(k) clocks cell k+1, straight across
        s.net(f'q{k + 1}', cells[k].pin('q'), cells[k + 1].pin('ck'))
    for k in range(5):           # mod_out(k+2) back to modin(k+1), under the cells
        a, b = cells[k + 1].pin('modout'), cells[k].pin('modin')
        y = 170 + 40 * (4 - k)
        s.net(f'mo{k + 2}', a, (a[0] + 20, a[1]), (a[0] + 20, y), (b[0] - 20, y), (b[0] - 20, b[1]), b)
    s.label(cells[5].pin('modin'), 'vdd')
    s.port(cells[0].pin('modout'), 'mo1', right=True)
    s.port(cells[5].pin('modout'), 'mo6', right=True)
    s.port(cells[5].pin('q'), 'q6', right=True)
    s.port((0, 500), 'vdd')
    s.port((0, 540), 'vss')
    s.text(30, 480, 'supplies (labelled at the cells)', 0.25)
    finish(s, 'divider', 'divider: 6-cell multi-modulus divider (64-127)',
           ['Multi-modulus feedback divider, Matt\'s architecture (STATUS roadmap 8). Source: sim/div/chain6lib.py chain() (sim/div/div_chain6.py).',
            'Six /2/3 cells: N = 64 + p (64-127); cell k clocked by q(k-1), modin = mod_out(k+1) (drawn under the cells), cell 6 modin high.',
            'Cells 1-3 TSPC (tspc23), 4-6 standard cells (std23). Cell 3 was std23 until 2026-12-29 (Matt): on the extraction its latch',
            'delivered mo3 to cell 2 too late at ss (N 69 ran as 68, layout/divider_notes.md).',
            'mo1 goes to the PFD (Matt, 2026-12-25); mo6 clocks the sigma-delta through a kept sg13g2_buf_8 (verilog/rtl/sd_clkgen.v, in the',
            'digital block). The sigma-delta is Verilog (verilog/rtl/sd_mash111.v): shown only as a block in pll_top.sch.',
            'PENDING: a buffer between mo1 and the PFD wire (so it does not load cell 1\'s mod latch), STATUS roadmap 8.'],
           sym=(['ck', 'p0', 'p1', 'p2', 'p3', 'p4', 'p5'], ['mo1', 'mo6', 'q6'], ['vdd'], ['vss']), ports=ports)


def quad_ff():
    """One flip-flop of the TSPC quadrature divider (sim/quad/tspcq.py quad_ff, Matt 2026-12-29): the main TSPC
    flip-flop of tspc23 as a plain D flip-flop, a side inverter qn and the tap inverter t."""
    ports = ['d', 'ck', 'q', 'qn', 't', 'vdd', 'vss']
    s = new(ports)
    L = 0.13
    Y1, Y2, Y3 = -160, -50, 90
    vdd, vss = [], []

    def gbus(xd, net, ys):
        s.bus((xd - 100, min(ys)), (xd - 100, max(ys)), [(xd - 100, y) for y in ys], net=net)
        for y in ys:
            s.net(net, (xd - 100, y), (xd - 40, y))

    def pstage(pre, xd, inp, out, wp=4.0, wn=2.0):
        pi = P(s, f'{pre}pi', xd, Y1, 2, L, 2 * wp / 2)
        pc = P(s, f'{pre}pc', xd, Y2, 2, L, 2 * wp / 2)
        ni = N(s, f'{pre}ni', xd, Y3, 2, L, wn / 2)
        s.net(f'{pre}m', pi.pin('D'), pc.pin('S'))
        s.bus(pc.pin('D'), ni.pin('D'), [(xd, 20)], net=out)
        s.label(pc.pin('G'), 'ck')
        gbus(xd, inp, [Y1, Y3])
        vdd.append(pi.pin('S')); vss.append(ni.pin('S'))
        return (xd, 20)

    def nstage(pre, xd, inp, out, wp=4.0, wn=2.0):
        pi = P(s, f'{pre}pi', xd, Y1, 2, L, wp / 2)
        nc = N(s, f'{pre}nc', xd, Y2, 2, L, 2 * wn / 2)
        ni = N(s, f'{pre}ni', xd, Y3, 2, L, 2 * wn / 2)
        s.bus(pi.pin('D'), nc.pin('D'), [(xd, -105)], net=out)
        s.net(f'{pre}m', nc.pin('S'), ni.pin('D'))
        s.label(nc.pin('G'), 'ck')
        gbus(xd, inp, [Y1, Y3])
        vdd.append(pi.pin('S')); vss.append(ni.pin('S'))
        return (xd, -105)

    xs = [200 + 260 * k for k in range(4)]
    s.net('d', (0, 20), (xs[0] - 100, 20))
    s.port((0, 20), 'd')
    o = pstage('S1', xs[0], 'd', 'a'); s.net('a', o, (xs[1] - 100, o[1]))
    o = pstage('S2', xs[1], 'a', 'bb'); s.net('bb', o, (xs[2] - 100, o[1]))
    o = nstage('S3', xs[2], 'bb', 'x'); s.net('x', o, (xs[3] - 100, o[1]))
    oq = nstage('S4', xs[3], 'x', 'q', 8, 4)
    # side inverter and tap inverter on q
    xi, xt = xs[3] + 300, xs[3] + 520
    ip, inn, gi, di = _tinv_w(s, xi, 0, 'Ip', 'In', 2, 2, 2, 1, 'q', 'qn')
    tp, tn, gt, dt = _tinv_w(s, xt, 0, 'Tp', 'Tn', 1.12, 1, 0.74, 1, 'q', 't')
    s.net('q', oq, (xs[3] + 80, -105), (xs[3] + 80, 0), gi)
    s.net('q', (xi - 40, 0), (xi - 40, 220), (xt - 40, 220), gt)
    s.net('q', (xs[3] + 80, 0), (xs[3] + 80, 300), (xt + 200, 300))
    s.port((xt + 200, 300), 'q', right=True)
    s.net('qn', di, (xi + 60, 0), (xi + 60, 380), (xt + 200, 380))
    s.port((xt + 200, 380), 'qn', right=True)
    s.net('t', dt, (xt + 200, 0))
    s.port((xt + 200, 0), 't', right=True)
    vdd += [ip.pin('S'), tp.pin('S')]; vss += [inn.pin('S'), tn.pin('S')]
    s.rail(-260, -60, xt + 120, vdd, 'vdd', port=True)
    s.rail(460, -60, xt + 120, vss, 'vss', port=True)
    s.port((0, 120), 'ck')
    s.text(30, 110, 'clock (labelled at the clocked gates)', 0.25)
    finish(s, 'quad_ff', 'quad_ff: TSPC D flip-flop + side and tap inverters',
           ['One flip-flop of the /4 quadrature divider (Matt, 2026-12-29; sim/quad/tspcq.py quad_ff): Matt\'s TSPC flip-flop from',
            'tspc23 (S1, S2 PMOS-clocked, S3, S4 NMOS-clocked; NMOS 2 / PMOS 4 um, stacks doubled, S4 doubled again) as a plain D',
            'flip-flop; side inverter qn = not q (NMOS 2 / PMOS 4 um; in B it makes A.D, elsewhere a load copy); tap inverter t at the',
            'sg13g2_inv_1 sizes (NMOS 0.74 / PMOS 1.12 um). 2 um fingers. ' + BODY_NOTE],
           sym=(['d', 'ck'], ['q', 'qn', 't'], ['vdd'], ['vss']), ports=ports)


def _tinv_w(s, xd, y, pn, nn, wp, mp, wn, mn, gnet, dnet):
    """Transistor inverter with given finger widths (L 0.13), PMOS over NMOS, drain column xd."""
    from xsch import inv
    return inv(s, xd, y, dict(w=wp, l=0.13, m=mp, name=pn, body='vdd'), dict(w=wn, l=0.13, m=mn, name=nn, body='vss'),
               gnet=gnet, dnet=dnet)


def quad_div4():
    """Matt, 2026-12-29: the sg13g2_dfrbp_1 version failed at ss on the extraction (layout/quad_div4_notes.md);
    now 5 x quad_ff (Matt's TSPC flip-flop), sim/quad/tspcq.py quad_top."""
    ports = ['vdd', 'vss', 'ck', 'ta', 'tb', 'tc', 'td']
    s = new(ports)
    conn = [('XA', 'qbn', 'ck', 'qa', 'qan', 'ta'), ('XB', 'qa', 'ck', 'qb', 'qbn', 'tb'),
            ('XC', 'qb', 'ck', 'qc', 'qcn', 'tc'), ('XDD', 'qc', 'ck', 'qd', 'qdn', 'td'),
            ('XD1', 'qd', 'vss', 'dq1', 'dqn1', 'dt1')]
    for k, (nm_, d, ck, q, qn, t) in enumerate(conn):
        b = s.place('quad_ff.sym', 300 + 450 * k, 0, name=nm_)
        s.connect(b, d=d, ck=ck, q=q, qn=qn, t=t, vdd='vdd', vss='vss')
    for k, p in enumerate(['ck', 'ta', 'tb', 'tc', 'td', 'vdd', 'vss']):
        s.port((0, 300 + 40 * k), p)
        s.wire((0, 300 + 40 * k), (60, 300 + 40 * k))
        s.label((60, 300 + 40 * k), p, right=True)
    s.text(300, -200, 'Twisted pair A, B (A.D = B.qn, B.D = A.q) + copies C (D = B.q), D (D = C.q), all on the ring clock; D1: dummy next D for qd (clock low)', 0.35)
    finish(s, 'quad_div4', 'quad_div4: divide-by-4 quadrature generator (TSPC)',
           ['/4 quadrature divider (STATUS item 0u). Matt, 2026-12-29: sg13g2_dfrbp_1 replaced by his TSPC flip-flop (quad_ff), because the',
            'extracted dfrbp_1 version failed at ss 1.16 V 40 C at 1.74 GHz. Source: sim/quad/tspcq.py, bench sim/quad/tspc_quad.py.',
            'Every flip-flop is the same quad_ff, so every q sees the same load (next D, side inverter, tap inverter). No reset: a 2-bit',
            'twisted ring has no illegal state (qa qb 00 -> 10 -> 11 -> 01).',
            'PENDING: the real ring clock and its driver (about 110 um of clock gate); the tap inverters\' real load (the phase interpolator).'],
           sym=(['ck'], ['ta', 'tb', 'tc', 'td'], ['vdd'], ['vss']), ports=ports)
