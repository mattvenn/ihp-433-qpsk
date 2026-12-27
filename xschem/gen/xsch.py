"""
Tiny xschem schematic writer, adapted from the mixed-signal-asic skill's sky130 version (scripts/xsch.py) to the
IHP SG13G2 / CMOS5L PDK symbols (sg13g2_pr/sg13_lv_nmos.sym, rppd.sym, rhigh.sym, sg13g2_stdcells/*.sym).

Connectivity is by net labels: every pin gets a lab_pin placed exactly on it, which xschem treats as connected.
Generated schematics are checked by netlisting them with xschem headless (xschem/gen/check.py).

Pin offsets of PDK symbols are read from the PDK's own .sym files ($PDK_ROOT/ihp-sg13g2/libs.tech/xschem), so the
generator runs inside the tools image: tools/osic-mac python3 xschem/gen/gen_all.py
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
XSCHEM_DIR = os.path.dirname(HERE)
PDK_XSCHEM = os.path.join(os.environ.get('PDK_ROOT', '/foss/pdks'), os.environ.get('PDK', 'ihp-sg13g2'),
                          'libs.tech', 'xschem')
XSCHEM_SHARE = '/foss/tools/xschem/share/xschem/xschem_library'

# pin offsets of the xschem library symbols we use (from their .sym files)
LIB_PINS = {
    'devices/vsource.sym': {'p': (0, -30), 'm': (0, 30)},
    'devices/isource.sym': {'p': (0, -30), 'm': (0, 30)},
    'devices/res.sym': {'P': (0, -30), 'M': (0, 30)},
    'devices/capa.sym': {'p': (0, -30), 'm': (0, 30)},
    'devices/gnd.sym': {'p': (0, 0)},
    'devices/lab_pin.sym': {'p': (0, 0)},
    'devices/ipin.sym': {'p': (0, 0)},
    'devices/opin.sym': {'p': (0, 0)},
    'devices/iopin.sym': {'p': (0, 0)},
    'devices/noconn.sym': {'p': (0, 0)},
    'devices/lab_wire.sym': {'p': (0, 0)},
    'devices/code.sym': {},
    'devices/code_shown.sym': {},
    'devices/title.sym': {},
}


def sym_pins(path):
    """Pin centres of a .sym file: {name: (x, y)} from its 'B 5' pin boxes."""
    pins = {}
    with open(path) as fh:
        for line in fh:
            m = re.match(r'B 5 (\S+) (\S+) (\S+) (\S+) \{.*?name=(\S+?)[\s}]', line)
            if m:
                x1, y1, x2, y2 = map(float, m.groups()[:4])
                pins[m.group(5)] = ((x1 + x2) / 2, (y1 + y2) / 2)
    return pins


def local_pins(sym):
    """Pin offsets of a symbol: this repo's xschem/ directory, else the IHP PDK library."""
    for d in (XSCHEM_DIR, PDK_XSCHEM):
        p = os.path.join(d, sym)
        if os.path.exists(p):
            return sym_pins(p)
    raise FileNotFoundError(sym)


def rotate(x, y, rot, flip):
    """xschem's ROTATION macro around the instance origin."""
    if flip:
        x = -x
    return [(x, y), (-y, x), (-x, -y), (y, -x)][rot % 4]


def fmt(v):
    v = round(v, 4)
    return str(int(v)) if v == int(v) else str(v)


class Inst:
    def __init__(self, sym, x, y, rot, flip, props):
        self.sym, self.x, self.y, self.rot, self.flip, self.props = sym, x, y, rot, flip, props
        self.pins = LIB_PINS[sym] if sym in LIB_PINS else local_pins(sym)

    def pin(self, name):
        px, py = rotate(*self.pins[name], self.rot, self.flip)
        return (self.x + px, self.y + py)

    def text(self):
        body = '\n'.join(f'{k}={v}' for k, v in self.props.items())
        return f'C {{{self.sym}}} {fmt(self.x)} {fmt(self.y)} {self.rot} {self.flip} {{{body}}}'


class Sch:
    def __init__(self):
        self.items, self.boxes, self.texts, self.wires = [], [], [], []
        self._n = {}
        self.pin_order = None

    def _name(self, prefix):
        self._n[prefix] = self._n.get(prefix, 0) + 1
        return f'{prefix}{self._n[prefix]}'

    def place(self, sym, x, y, rot=0, flip=0, name=None, **props):
        prefix = {'devices/vsource.sym': 'V', 'devices/isource.sym': 'I', 'devices/res.sym': 'R',
                  'devices/capa.sym': 'C', 'devices/ind.sym': 'L', 'devices/vcvs.sym': 'E'}.get(sym, 'x')
        p = {'name': name or self._name(prefix)}
        p.update(props)
        inst = Inst(sym, x, y, rot, flip, p)
        self.items.append(inst)
        return inst

    def label(self, pt, net, right=False):
        """lab_pin exactly on a pin; right=True puts the text to the right."""
        self.items.append(Inst('devices/lab_pin.sym', pt[0], pt[1], 0, 1 if right else 0,
                               {'name': self._name('p'), 'sig_type': 'std_logic', 'lab': net}))

    def gnd(self, pt):
        self.items.append(Inst('devices/gnd.sym', pt[0], pt[1], 0, 0, {'name': self._name('l'), 'lab': 'GND'}))

    def connect(self, inst, **nets):
        """Label several pins of an instance: connect(r1, P='a', M='b'). Net
        'GND' gets a ground symbol."""
        for pin, net in nets.items():
            pt = inst.pin(pin)
            if net == 'GND':
                self.gnd(pt)
            else:
                self.label(pt, net, right=pt[0] >= inst.x)

    def wire(self, a, b, lab=''):
        self.wires.append((a, b, lab))

    def name(self, pt, net):
        """lab_wire on a drawn wire: names an internal net (the bench's node name) without being a connection."""
        self.items.append(Inst('devices/lab_wire.sym', pt[0], pt[1], 0, 0,
                               {'name': self._name('w'), 'sig_type': 'std_logic', 'lab': net}))

    def net(self, net, *pts, vfirst=False):
        """route() with the net name recorded on the wires (written as lab=, used by name_nets())."""
        self.route(*pts, vfirst=vfirst, lab=net)

    def groups(self):
        """Connected wire groups (an end of one wire on another wire joins them): list of wire-index lists."""
        def on(p, w):
            (x1, y1), (x2, y2) = w[0], w[1]
            return (min(x1, x2) <= p[0] <= max(x1, x2) and min(y1, y2) <= p[1] <= max(y1, y2)
                    and (x2 - x1) * (p[1] - y1) == (y2 - y1) * (p[0] - x1))
        n = len(self.wires)
        par = list(range(n))

        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i
        for i in range(n):
            for j in range(i + 1, n):
                a, b = self.wires[i], self.wires[j]
                if on(a[0], b) or on(a[1], b) or on(b[0], a) or on(b[1], a):
                    par[find(i)] = find(j)
        g = {}
        for i in range(n):
            g.setdefault(find(i), []).append(i)
        return list(g.values()), on

    def name_nets(self):
        """Every drawn net (wire group) without a label / port on it gets a lab_wire on its longest wire, named from
        the wires' recorded net (so the netlist keeps the bench's node names). A group whose wires record two
        different nets is a drawing error (a short)."""
        groups, on = self.groups()
        labs = [i for i in self.items if i.sym in ('devices/lab_pin.sym', 'devices/lab_wire.sym', 'devices/iopin.sym')]
        for g in groups:
            ws = [self.wires[i] for i in g]
            nets = {w[2] for w in ws if w[2]}
            assert len(nets) <= 1, f'wires of different nets touch: {sorted(nets)} near {ws[0][0]}'
            here = {l.props['lab'] for l in labs if any(on((l.x, l.y), w) for w in ws)}
            assert len(here) <= 1, f'labels of different nets on one wire group: {sorted(here)} near {ws[0][0]}'
            if nets and here:
                assert nets == here, f'wire net {nets} labelled {here} near {ws[0][0]}'
            if nets and not here:
                # on the longest wire, at a point that touches no other net's wire (crossings stay unconnected)
                others = [w for k, w in enumerate(self.wires) if k not in g]
                done = False
                for a, b, net in sorted(ws, key=lambda w: (-(abs(w[0][0] - w[1][0]) + abs(w[0][1] - w[1][1])),
                                                           w[0][1] != w[1][1])):
                    for f in (0.5, 0.4, 0.6, 0.3, 0.7, 0.25, 0.75):
                        pt = (round(a[0] + f * (b[0] - a[0])), round(a[1] + f * (b[1] - a[1])))
                        if pt not in (a, b) and not any(on(pt, w) for w in others):
                            self.name(pt, net)
                            done = True
                            break
                    if done:
                        break
                assert done, f'no free point to name net {nets}'

    # --- drawn wiring (classical schematics). Every wire end sits on a pin or
    # on another wire's end: T junctions are split so xschem dots them.
    def route(self, *pts, vfirst=False, lab=''):
        """Orthogonal wire through pts. A diagonal step gets one corner:
        horizontal first, or vertical first with vfirst=True."""
        out = [pts[0]]
        for p in pts[1:]:
            q = out[-1]
            if q[0] != p[0] and q[1] != p[1]:
                out.append((q[0], p[1]) if vfirst else (p[0], q[1]))
            out.append(p)
        for a, b in zip(out, out[1:]):
            if a != b:
                self.wire(a, b, lab)

    def bus(self, a, b, taps=(), net=''):
        """Straight wire a -> b split at the tap points on it (T junctions)."""
        pts = sorted({a, b, *taps})
        for p, q in zip(pts, pts[1:]):
            self.wire(p, q, net)

    def rail(self, y, x1, x2, taps=(), net=None, port=False, right=False):
        """Horizontal supply rail at y from x1 to x2; taps = pins below/above it
        (each gets a vertical drop to the rail). The rail is labelled net at x1,
        with an iopin there when port=True."""
        xs = []
        for t in taps:
            if t[1] != y:
                self.wire(t, (t[0], y), net or '')
            xs.append((t[0], y))
        self.bus((x1, y), (x2, y), xs, net or '')
        if net:
            (self.port if port else self.label)((x2, y) if right else (x1, y), net, right=right)

    def port(self, pt, net, right=False):
        """iopin at a wire end; text outward (left, or right with right=True)."""
        self.items.append(Inst('devices/iopin.sym', pt[0], pt[1], 0, 0 if right else 1,
                               {'name': self._name('p'), 'lab': net}))

    def code(self, x, y, name, value, only_toplevel='false', tcleval=False):
        props = {'name': name, 'only_toplevel': only_toplevel}
        if tcleval:
            props['format'] = '"tcleval( @value )"'
        props['value'] = '"' + value.replace('"', '\\"') + '"'
        props['spice_ignore'] = 'false'
        self.items.append(Inst('devices/code.sym', x, y, 0, 0, props))

    def launcher(self, x, y, descr, tcl):
        self.items.append(Inst('devices/launcher.sym', x, y, 0, 0,
                               {'name': self._name('h'), 'descr': f'"{descr}"', 'tclcommand': f'"{tcl}"'}))

    def graph(self, x1, y1, x2, y2, nodes, colors=None, x_lo=0, x_hi=1e-6, y_lo=0, y_hi=1,
              logx=0, title=''):
        colors = colors or [4, 10, 6, 15, 7, 8][:len(nodes)]
        node = '\n'.join(nodes)
        props = [f'flags=graph', f'y1={y_lo}', f'y2={y_hi}', 'ypos1=0', 'ypos2=2', 'divy=5',
                 'subdivy=1', 'unity=1', f'x1={x_lo}', f'x2={x_hi}', 'divx=5', 'subdivx=1',
                 'xlabmag=1.0', 'ylabmag=1.0', f'node="{node}"',
                 f'color="{" ".join(map(str, colors))}"', 'dataset=-1', 'unitx=1',
                 f'logx={logx}', 'logy=0']
        self.boxes.append(f'B 2 {fmt(x1)} {fmt(y1)} {fmt(x2)} {fmt(y2)} {{' + '\n'.join(props) + '\n}')
        if title:
            self.text(x1, y1 - 30, title, 0.4)

    def text(self, x, y, s, size=0.3):
        self.texts.append(f'T {{{s}}} {fmt(x)} {fmt(y)} 0 0 {size} {size} {{}}')

    def write(self, path):
        lines = ['v {xschem version=3.4.5 file_version=1.2', '}', 'G {}', 'K {}', 'V {}', 'S {}', 'E {}']
        lines += self.boxes + self.texts
        for (x1, y1), (x2, y2), lab in self.wires:
            lines.append(f'N {fmt(x1)} {fmt(y1)} {fmt(x2)} {fmt(y2)} {{' + (f'\nlab={lab}' if lab else '') + '}')
        self.name_nets()
        items = self.items
        if self.pin_order:
            # ports first, in pin_order: keeps the netlist's *.PININFO order
            # independent of where the ports are drawn
            ports_ = sorted((i for i in items if i.sym == 'devices/iopin.sym'),
                            key=lambda i: self.pin_order.index(i.props['lab']))
            items = ports_ + [i for i in items if i.sym != 'devices/iopin.sym']
        lines += [i.text() for i in items]
        with open(path, 'w') as fh:
            fh.write('\n'.join(lines) + '\n')


def um(v):
    """2 -> '2u', 0.15 -> '0.15u' (the benches' own spelling)."""
    return f'{v:g}u'


def mos(sch, kind, x, y, w, l, m=1, ng=1, name=None, rot=0, flip=0, hv=False, body=None):
    """IHP sg13_lv_nmos / sg13_lv_pmos (hv=True: sg13_hv_*). w = finger width in um, m = number of fingers
    (may be fractional where a bench used a fractional m), as the benches write them (biaslib.nm / pm).
    body=<net>: the 3-terminal copy of the PDK symbol (xschem/<model>3.sym, written by write_mos3()), with the body
    as a property; its netlist line is the same as the PDK symbol's with B on that net."""
    model = f"sg13_{'hv' if hv else 'lv'}_{kind}mos"
    sym = f'sg13g2_pr/{model}.sym' if body is None else f'{model}3.sym'
    extra = {} if body is None else {'body': body}
    return sch.place(sym, x, y, rot=rot, flip=flip, name=name or sch._name('M'),
                     l=um(l), w=um(w), ng=str(ng), m=f'{m:g}', model=model, spiceprefix='X', **extra)


def write_mos3():
    """xschem/sg13_{lv,hv}_{n,p}mos3.sym: the PDK MOS symbols without the B pin; the body net is the instance
    property 'body', placed in the netlist line where the B pin was (D G S body), so the line is unchanged."""
    for v in ('lv', 'hv'):
        for k in 'np':
            model = f'sg13_{v}_{k}mos'
            src = open(os.path.join(PDK_XSCHEM, 'sg13g2_pr', model + '.sym')).read()
            out = []
            for line in src.splitlines():
                if line.startswith('B 5') and 'name=B ' in line:
                    continue
                if line.startswith('T {B}'):
                    continue
                line = line.replace('@pinlist @model', '@pinlist @body @model').replace('( @pinlist )', '( @pinlist @body )')
                if line.startswith('model='):
                    line += '\nbody=vss' if k == 'n' else '\nbody=vdd'
                out.append(line)
            # comment the origin under the licence header
            out.insert(1, f'* 3-terminal copy of the IHP PDK {model}.sym (body = the "body" property), by xschem/gen/xsch.py')
            with open(os.path.join(XSCHEM_DIR, model + '3.sym'), 'w') as fh:
                fh.write('\n'.join(out) + '\n')


def inv(sch, x, y, pkw, nkw, h=75, gnet='', dnet=''):
    """CMOS inverter drawn as a textbook stack: PMOS (mos() kwargs pkw) over NMOS (nkw), drain column at x, gates
    joined at x - 40. pkw / nkw: w, l, m, name, body, hv. Returns (p, n, gate junction, drain junction); the
    sources (p.pin('S') at the top, n.pin('S') at the bottom) are left for the caller's rails."""
    p = mos(sch, 'p', x - 20, y - h, **pkw)
    n = mos(sch, 'n', x - 20, y + h, **nkw)
    g, d = (x - 40, y), (x, y)
    sch.bus(p.pin('G'), n.pin('G'), [g], net=gnet)
    sch.bus(p.pin('D'), n.pin('D'), [d], net=dnet)
    return p, n, g, d


def poly_res(sch, x, y, kind, w, l, body='vss', name=None, rot=0, flip=0):
    """IHP rppd / rhigh poly resistor, w and l in um; body = the substrate net written on the netlist line."""
    return sch.place(f'sg13g2_pr/{kind}.sym', x, y, rot=rot, flip=flip, name=name or sch._name('R'),
                     w=f'{w:g}e-6', l=f'{l:g}e-6', model=kind, body=body, spiceprefix='X', b='0', m='1')


def cap(sch, x, y, value, name=None, rot=0, flip=0):
    return sch.place('devices/capa.sym', x, y, rot=rot, flip=flip, name=name or sch._name('C'), value=value, m='1')


def resistor(sch, x, y, value, name=None, rot=0, flip=0):
    return sch.place('devices/res.sym', x, y, rot=rot, flip=flip, name=name or sch._name('R'), value=value, m='1')


def isrc(sch, x, y, value, name=None, rot=0, flip=0):
    return sch.place('devices/isource.sym', x, y, rot=rot, flip=flip, name=name or sch._name('I'), value=value)


def write_symbol(path, left=(), right=(), top=(), bottom=(), width=160, params=None):
    """Box symbol for a subcircuit: pins listed per side, 40 units apart.
    Pin order in the netlist = order given (left, right, top, bottom).
    params = {name: default}: passed per instance; xschem puts the defaults on
    the .subckt line, so the schematic can use them as 'name'."""
    nl, nr = len(left), len(right)
    h = max(nl, nr, 1) * 40 + 20
    w2, h2 = width // 2, h // 2
    params = params or {}
    fmt_p = ''.join(f' {k}=@{k}' for k in params)
    tmpl_p = ''.join(f' {k}={v}' for k, v in params.items())
    out = ['v {xschem version=3.4.5 file_version=1.2', '}', 'G {}',
           'K {type=subcircuit', f'format="@name @pinlist @symname{fmt_p}"', f'template="name=x1{tmpl_p}"', '}',
           'V {}', 'S {}', 'E {}',
           f'L 4 -{w2} -{h2} {w2} -{h2} {{}}', f'L 4 -{w2} {h2} {w2} {h2} {{}}',
           f'L 4 -{w2} -{h2} -{w2} {h2} {{}}', f'L 4 {w2} -{h2} {w2} {h2} {{}}']
    n = 0
    def pin(name, x, y, tx, ty, flip):
        nonlocal n
        n += 1
        out.append(f'B 5 {x-2.5} {y-2.5} {x+2.5} {y+2.5} {{name={name} dir=inout sim_pinnumber={n}}}')
        out.append(f'T {{{name}}} {tx} {ty} 0 {flip} 0.2 0.2 {{}}')
    for i, nm in enumerate(left):
        y = -h2 + 30 + i * 40
        out.append(f'L 7 -{w2+20} {y} -{w2} {y} {{}}'); pin(nm, -w2 - 20, y, -w2 + 5, y - 6, 0)
    for i, nm in enumerate(right):
        y = -h2 + 30 + i * 40
        out.append(f'L 7 {w2} {y} {w2+20} {y} {{}}'); pin(nm, w2 + 20, y, w2 - 5, y - 6, 1)
    for i, nm in enumerate(top):
        x = -w2 + 30 + i * 40
        out.append(f'L 7 {x} -{h2+20} {x} -{h2} {{}}'); pin(nm, x, -h2 - 20, x - 6, -h2 + 5, 0)
    for i, nm in enumerate(bottom):
        x = -w2 + 30 + i * 40
        out.append(f'L 7 {x} {h2} {x} {h2+20} {{}}'); pin(nm, x, h2 + 20, x - 6, h2 - 20, 0)
    out.append('T {@symname} -40 -6 0 0 0.3 0.3 {}')
    out.append(f'T {{@name}} {w2-30} -{h2+20} 0 0 0.2 0.2 {{}}')
    with open(path, 'w') as fh:
        fh.write('\n'.join(out) + '\n')


def stdcell(sch, cell, x, y, vdd='vdd', vss='vss', name=None, flip=0, rot=0):
    """Place an IHP sg13g2 standard cell (inv_1, nand2_1, dfrbp_1, ...); supplies are instance properties."""
    return sch.place(f'sg13g2_stdcells/sg13g2_{cell}.sym', x, y, rot=rot, flip=flip, name=name or sch._name('x'),
                     VDD=vdd, VSS=vss, prefix='sg13g2_')


def ports(sch, x0, y0, names, kind='iopin'):
    """Port symbols for a subcircuit schematic, stacked at (x0, y0)."""
    for i, nm in enumerate(names):
        sch.items.append(Inst(f'devices/{kind}.sym', x0, y0 + i * 30, 0, 0,
                              {'name': sch._name('p'), 'lab': nm}))


MODELS = """
.lib cornerMOSlv.lib mos_tt
.lib cornerMOShv.lib mos_tt
.lib cornerRES.lib res_typ
.include $PDK_ROOT/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice
"""
