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
    # supply rails: the cells take VDD / VSS from these nets (instance properties; the symbols have no supply pins)
    s.rail(-140, -200, 400, [], 'vdd', port=True)
    s.rail(140, -200, 400, [], 'vss', port=True)
    s.text(-160, 160, 'cell supplies VDD = vdd (top rail), VSS = vss (bottom rail), as instance properties', 0.25)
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


XL = 1440      # PFD latch column


def _pfd_side(s, side, clk, y, yt):
    """Edge-to-pulse (clk NAND clk through 5 inv_1) into a NAND SR latch, outputs q / qb, dummy AND on qb.
    y: the chain row (set NAND xlb on it); yt: the reset NAND xlt's row, toward the middle of the sheet (y + 160 on
    the UP side, y - 160 on the DN side). Returns the q output point (on row yt) and the xlt A pin (rstb)."""
    up = yt > y
    s.port((40, y), clk)
    prev = None
    for k in range(5):
        c = X(s, f'xp{side}{k}', 'inv_1', 200 + 180 * k, y)
        if k == 0:
            s.bus((40, y), c.pin('A'), [(100, y)], net=clk)
        else:
            s.net(prev, (200 + 180 * (k - 1) + 40, y), c.pin('A'))
        prev = f'p{side}{k}'
    ps = X(s, f'xps{side}', 'nand2_1', 1160, y)
    s.net(clk, (100, y), (100, y - 80), (1070, y - 80), (1070, y - 20), ps.pin('A'))
    s.net(prev, (960, y), (1050, y), (1050, y + 20), ps.pin('B'))
    lb = X(s, f'xlb{side}', 'nand2_1', XL, y)
    lt = X(s, f'xlt{side}', 'nand2_1', XL, yt)
    s.net(f'sb{side}', ps.pin('Y'), (1300, y), (1300, y - 20), lb.pin('A'))
    lq, lqb = f'lq{side}', f'lqb{side}'
    d = 1 if up else -1          # toward the middle
    # cross-coupled NAND latch: lq (xlb out) into xlt B, lqb (xlt out) into xlb B
    s.bus(lb.pin('Y'), (XL + 210, y), [(XL + 90, y)], net=lq)
    s.net(lq, (XL + 90, y), (XL + 90, y + 80 * d), (XL - 100, y + 80 * d), (XL - 100, yt + 20), lt.pin('B'))
    s.bus(lt.pin('Y'), (XL + 210, yt), [(XL + 110, yt)], net=lqb)
    s.net(lqb, (XL + 110, yt), (XL + 110, y + 60 * d), (XL - 80, y + 60 * d), (XL - 80, y + 20), lb.pin('B'))
    oq = X(s, f'xoq{side}', 'inv_1', XL + 250, yt)
    oqb = X(s, f'xoqb{side}', 'inv_1', XL + 250, y)
    dm = X(s, f'xdum{side}', 'and2_1', XL + 470, y)
    s.net(f'q{side}b', oqb.pin('Y'), (XL + 350, y), (XL + 350, y - 20), dm.pin('A'))
    s.label(dm.pin('B'), 'vdd')
    s.net(f'dum{side}', dm.pin('X'), (XL + 580, y))
    return oq.pin('Y'), lt.pin('A')


def _drv_path(s, y, x1, inp, inn, out, gate):
    """Make-before-break driver path, left to right: inn -> 2 inv_1 -> gate(inn, delayed) -> T1 (2/4 um) ->
    L (7/15 um) -> out; inn also goes straight to the gate's A over the top."""
    d0 = X(s, f'xdl{out}0', 'inv_1', x1 + 80, y)
    d1 = X(s, f'xdl{out}1', 'inv_1', x1 + 260, y)
    g = X(s, f'xg{out}', gate, x1 + 500, y)
    s.bus(inp, d0.pin('A'), [(x1, y)], net=inn)
    s.net(f'{out}_d0', d0.pin('Y'), d1.pin('A'))
    s.net(inn, (x1, y), (x1, y - 70), (x1 + 400, y - 70), (x1 + 400, y - 20), g.pin('A'))
    s.net(f'{out}_d1', d1.pin('Y'), (x1 + 380, y), (x1 + 380, y + 20), g.pin('B'))
    p1, n1, g1, d1_ = _tinv(s, x1 + 700, y, f'T1{out}p', f'T1{out}n', 2, 1, f'{out}_g', f'{out}_t1')
    p2, n2, g2, d2 = _tinv(s, x1 + 940, y, f'L{out}p', f'L{out}n', 7.5, 3.5, f'{out}_t1', out)
    s.net(f'{out}_g', g.pin('X'), g1)
    s.net(f'{out}_t1', d1_, g2)
    s.net(out, d2, (x1 + 1100, y))
    s.port((x1 + 1100, y), out, right=True)
    s.rail(y - 160, x1 + 600, x1 + 1060, [p1.pin('S'), p2.pin('S')], 'vdd')
    s.rail(y + 160, x1 + 600, x1 + 1060, [n1.pin('S'), n2.pin('S')], 'vss')


def pfd():
    """UP half above, DN half mirrored below (as the layout), reset in the middle; signal left to right:
    ref / div -> edge-to-pulse -> NAND SR latch -> q -> transmission gate / inverter -> two driver paths -> pins."""
    import xsch
    ports = ['vdd', 'vss', 'ref', 'div', 'up', 'upb', 'dn', 'dnb']
    s = new(ports)
    YC, YQ, YA = 560, 400, 760        # chain row, latch-q row (= the inverter path), transmission-gate path
    qu, rau = _pfd_side(s, 'u', 'ref', -YC, -YQ)
    qd, rad = _pfd_side(s, 'd', 'div', YC, YQ)
    # reset in the middle: rst = AND(qu, qd); rstb = NAND(rst, rst through 2 inv_1), back to both latches
    XT = XL + 360                     # tap of qu / qd into the reset AND
    an = X(s, 'xand', 'and2_1', XT + 120, 0)
    r0 = X(s, 'xrdl0', 'inv_1', XT + 320, 0)
    r1 = X(s, 'xrdl1', 'inv_1', XT + 500, 0)
    rn = X(s, 'xrn', 'nand2_1', XT + 720, 0)
    s.net('qu', (XT, -YQ), (XT, -20), an.pin('A'))
    s.net('qd', (XT, YQ), (XT, 20), an.pin('B'))
    s.bus(an.pin('X'), r0.pin('A'), [(XT + 200, 0)], net='rst')
    s.net('rst', (XT + 200, 0), (XT + 200, -70), (XT + 620, -70), (XT + 620, -20), rn.pin('A'))
    s.net('rdl0', r0.pin('Y'), r1.pin('A'))
    s.net('rdl1', r1.pin('Y'), (XT + 600, 0), (XT + 600, 20), rn.pin('B'))
    xb = XL - 140
    s.net('rstb', rn.pin('Y'), (XT + 820, 0), (XT + 820, 100), (xb, 100))
    s.bus((xb, rau[1]), (xb, rad[1]), [(xb, 100)], net='rstb')
    s.net('rstb', (xb, rau[1]), rau)
    s.net('rstb', (xb, rad[1]), rad)
    # switch drivers: q -> transmission gate (in-phase path, outer row) and inverter (anti-phase path, q's row)
    XQ = XT + 980
    for q, pre, a, bb, gate, ya, yb, qpt in (('qu', 'u', 'up', 'upb', 'and2_1', -YA, -YQ, qu),
                                             ('qd', 'd', 'dn', 'dnb', 'or2_1', YA, YQ, qd)):
        s.bus(qpt, (XQ, yb), [(XT, yb)], net=q)
        s.net(q, (XQ, yb), (XQ, ya), (XQ + 90, ya))
        xg = XQ + 120
        tn = xsch.mos(s, 'n', xg, ya - 120, 0.74, 0.13, name=f'TGn{pre}', body='vss', rot=1)   # NMOS over PMOS
        tp = xsch.mos(s, 'p', xg, ya + 120, 1.12, 0.13, name=f'TGp{pre}', body='vdd', rot=3)
        s.label(tn.pin('G'), 'vdd')
        s.label(tp.pin('G'), 'vss')
        s.bus(tn.pin('S'), tp.pin('S'), [(xg - 30, ya)], net=q)
        s.bus(tn.pin('D'), tp.pin('D'), [(xg + 30, ya)], net=f'{pre}_tg')
        xi = X(s, f'xi{pre}', 'inv_1', xg, yb)
        s.net(q, (XQ, yb), xi.pin('A'))
        _drv_path(s, ya, XQ + 260, (xg + 30, ya), f'{pre}_tg', a, gate)
        _drv_path(s, yb, XQ + 260, xi.pin('Y'), f'{pre}_inv', bb, gate)
    s.port((40, -40), 'vdd')
    s.port((40, 0), 'vss')
    s.text(60, -50, 'standard-cell supplies (VDD / VSS properties) and the labelled vdd / vss', 0.25)
    s.text(40, -YC - 200, 'UP side: ref edge-to-pulse (ref NAND ref through 5 inv_1) into a NAND SR latch; qub drives a dummy AND', 0.35)
    s.text(40, YC + 120, 'DN side (mirrored): the same from div; qdb drives a dummy AND', 0.35)
    s.text(XT + 80, 150, 'Reset: rstb = NAND(rst, rst through 2 inv_1), back to both latches', 0.35)
    s.text(XQ, -YA - 260, 'UP drivers (PMOS switch gates): qu -> transmission gate / inverter; AND delays the turn-off edge; taper 2/4 then 7/15 um', 0.35)
    s.text(XQ, YA + 220, 'DN drivers (NMOS switch gates): qd -> transmission gate / inverter; OR delays the turn-off edge; taper 2/4 then 7/15 um', 0.35)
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
    xi, xt = xs[3] + 300, xs[3] + 560
    ip, inn, gi, di = _tinv_w(s, xi, 0, 'Ip', 'In', 2, 2, 2, 1, 'q', 'qn')
    tp, tn, gt, dt = _tinv_w(s, xt, 0, 'Tp', 'Tn', 1.12, 1, 0.74, 1, 'q', 't')
    # q: down from S4's output to one bus under the inverters, up into both gates, out to the q pin
    yq = 300
    s.net('q', oq, (xs[3] + 80, -105), (xs[3] + 80, yq))
    s.bus((xs[3] + 80, yq), (xt + 200, yq), [(xi - 40, yq), (xt - 40, yq)], net='q')
    s.net('q', inn.pin('G'), (xi - 40, yq))
    s.net('q', tn.pin('G'), (xt - 40, yq))
    s.port((xt + 200, yq), 'q', right=True)
    s.net('qn', di, (xi + 150, 0), (xi + 150, -200), (xt + 200, -200))
    s.port((xt + 200, -200), 'qn', right=True)
    s.net('t', dt, (xt + 200, 0))
    s.port((xt + 200, 0), 't', right=True)
    vdd += [ip.pin('S'), tp.pin('S')]; vss += [inn.pin('S'), tn.pin('S')]
    s.rail(-260, -60, xt + 120, vdd, 'vdd', port=True)
    s.rail(460, -60, xt + 120, vss, 'vss', port=True)
    s.port((0, 540), 'ck')
    s.text(30, 530, 'clock (labelled at the clocked gates)', 0.25)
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
    now 5 x quad_ff (Matt's TSPC flip-flop), sim/quad/tspcq.py quad_top. Drawn as a Johnson counter: the flip-flops
    in a row, q -> next d straight across, the twisted feedback B.qn -> A.d as a wire over the top, the ring clock as
    a bus underneath, the taps on lanes to the right-hand pins; supplies labelled at the blocks (as divider)."""
    ports = ['vdd', 'vss', 'ck', 'ta', 'tb', 'tc', 'td']
    s = new(ports)
    conn = [('XA', 'qbn', 'ck', 'qa', 'qan', 'ta'), ('XB', 'qa', 'ck', 'qb', 'qbn', 'tb'),
            ('XC', 'qb', 'ck', 'qc', 'qcn', 'tc'), ('XDD', 'qc', 'ck', 'qd', 'qdn', 'td'),
            ('XD1', 'qd', 'vss', 'dq1', 'dqn1', 'dt1')]
    xs = [300 + 450 * k for k in range(5)]
    ff = []
    for (nm_, *_), x in zip(conn, xs):
        b = s.place('quad_ff.sym', x, 0, name=nm_)
        s.label(b.pin('vdd'), 'vdd')
        s.label(b.pin('vss'), 'vss')
        ff.append(b)
    A, B, Cc, D, D1 = ff
    # q -> next d, straight across (qa, qb, qc; qd into the dummy D1)
    for k, q in enumerate(['qa', 'qb', 'qc', 'qd']):
        s.net(q, ff[k].pin('q'), ff[k + 1].pin('d'))
    # twisted feedback: B.qn over the top back to A.d
    yt = -200
    s.net('qbn', B.pin('qn'), (xs[1] + 130, 0), (xs[1] + 130, yt), (xs[0] - 170, yt), (xs[0] - 170, -40), A.pin('d'))
    s.text(xs[0] + 60, yt - 40, 'qbn: the twist (A.d = not B.q)', 0.3)
    # unused q / qn outputs: short named stubs (load copies, as in the layout)
    for b, net in ((A, 'qan'), (Cc, 'qcn'), (D, 'qdn'), (D1, 'dqn1')):
        s.net(net, b.pin('qn'), (b.pin('qn')[0] + 60, 0))
    s.net('dq1', D1.pin('q'), (xs[4] + 160, -40))
    s.net('dt1', D1.pin('t'), (xs[4] + 160, 40))
    # ring clock bus under the row; D1's clock tied low
    yc = 200
    drops = [(x - 140, yc) for x in xs[:4]]
    s.bus((0, yc), drops[-1], drops[:-1], net='ck')
    for x, b in zip(xs[:4], ff[:4]):
        s.net('ck', (x - 140, yc), (x - 140, 0), b.pin('ck'))
    s.port((0, yc), 'ck')
    s.label(D1.pin('ck'), 'vss')
    # taps on lanes to the right-hand pins
    xr = xs[4] + 260
    for k, (b, t) in enumerate(zip(ff[:4], ['ta', 'tb', 'tc', 'td'])):
        x0 = b.pin('t')[0] + 50
        y = 300 + 40 * k
        s.net(t, b.pin('t'), (x0, 40), (x0, y), (xr, y))
        s.port((xr, y), t, right=True)
    s.port((0, 500), 'vdd')
    s.port((0, 540), 'vss')
    s.text(30, 480, 'supplies (labelled at the blocks)', 0.25)
    s.text(xs[4] - 10, 110, 'D1: dummy next d for qd (clock low)', 0.3)
    s.text(xs[1] + 100, 440, '0 / 90 / 180 / 270 degree taps (tap inverter inside each quad_ff)', 0.3)
    finish(s, 'quad_div4', 'quad_div4: divide-by-4 quadrature generator (TSPC)',
           ['/4 quadrature divider (STATUS item 0u). Matt, 2026-12-29: sg13g2_dfrbp_1 replaced by his TSPC flip-flop (quad_ff), because the',
            'extracted dfrbp_1 version failed at ss 1.16 V 40 C at 1.74 GHz. Source: sim/quad/tspcq.py, bench sim/quad/tspc_quad.py.',
            'Every flip-flop is the same quad_ff, so every q sees the same load (next D, side inverter, tap inverter). No reset: a 2-bit',
            'twisted ring has no illegal state (qa qb 00 -> 10 -> 11 -> 01).',
            'PENDING: the real ring clock and its driver (about 110 um of clock gate); the tap inverters\' real load (the phase interpolator).'],
           sym=(['ck'], ['ta', 'tb', 'tc', 'td'], ['vdd'], ['vss']), ports=ports)
