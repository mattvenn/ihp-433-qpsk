"""The full PLL on the extracted blocks (Claude, 2026-12-29): every block's schematic subcircuit in the lock bench
(sim/pll/lock.py) replaced by its magic C-only extraction (layout/pex/<cell>.spice), joined with ideal wires on the same
top-level nets. Used by `lock.py --pex`; checked by sim/pll/pex_check.py.

Cells (schematic sheet -> extracted cell):
    ref_buf -> ref_buf          pfd + charge_pump -> pfd_cp      loop_filter -> loop_filter   fine_leg -> fine_leg
    bias_ref_b -> bias_b        ring_vco + coarse_dac -> ring_dac quad_div4 -> quad_div4      divider -> divider
Ports are joined by name (each extraction's own .subckt order is read from the file). What the layouts leave outside
stays outside the extracted cells, taken from the schematic sheet: the charge pump's replica compensation capacitor
Cc_r, its own extracted cell cc_r (layout/pex/cc_r.spice, NMOS 360 x 10/2 um for 30 pF since the relayout of
2026-12-30, ports cz_r pb vss) by default, or the sheet's ideal 30 pF (assemble(ccr='ideal')). Since that relayout the
charge pump takes its bias from bias B (icp_ref, hv_ref: ports of both extractions) and its trim bits icp_trim0 / 1
are ports; the five ideal bias sources are gone.
Each extracted subckt is renamed pex_<cell> (no clash with the schematic names or the standard cells); every node
that only capacitors touch (magic's resistor bodies, wells) is tied to vss through 1 TOhm so the operating point is
not singular (as sim/cp/cplib.py float_ties).
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
PEXDIR = os.path.join(REPO, "layout", "pex")

# extracted cell -> the schematic sheets it covers, in the lock bench's instance names
CELLS = {
    "ref_buf": ["ref_buf"],
    "pfd_cp": ["pfd", "charge_pump"],
    "loop_filter": ["loop_filter"],
    "fine_leg": ["fine_leg"],
    "bias_b": ["bias_ref_b"],
    "ring_dac": ["ring_vco", "coarse_dac"],
    "quad_div4": ["quad_div4"],
    "divider": ["divider"],
}
SCH2PEX = {s: p for p, ss in CELLS.items() for s in ss}
INST = {"ref_buf": "xref", "pfd_cp": "xpc", "loop_filter": "xlf", "fine_leg": "xfine", "bias_b": "xbias",
        "ring_dac": "xrd", "quad_div4": "xquad", "divider": "xdiv"}
# schematic instance (lock.py) -> extracted instance, for internal node names (.ic, save)
INST_SCH2PEX = {"xref": "xref", "xpfd": "xpc", "xcp": "xpc", "xlf": "xlf", "xfine": "xfine", "xbias": "xbias",
                "xdac": "xrd", "xvco": "xrd", "xquad": "xquad", "xdiv": "xdiv"}
# ports of an extraction that are not ports of the sheet: parts left outside the layout (charge pump)
IDEAL_PREFIX = "cp_"


def subckt_ports(txt, name):
    m = re.search(rf"^\.subckt\s+{re.escape(name)}\s+(.*)$", txt, re.M | re.I)
    if not m:
        raise KeyError(f"no .subckt {name}")
    return m.group(1).split()


def float_ties(txt):
    """Tie every node that only capacitors touch to vss through 1 TOhm (magic's resistor bodies and wells)."""
    dev, cap = set(), set()
    lines = txt.splitlines()
    for ln in lines:
        t = ln.split()
        if not t or t[0][0] in "*.+":
            continue
        t = ln.split("$")[0].split()
        if t[0][0] in "Cc":
            cap.update(t[1:3])
        elif t[0][0] in "Rr":
            dev.update(t[1:3])
        else:   # X: nodes up to the model name (the first word followed by a parameter)
            k = next((i for i in range(1, len(t)) if "=" in t[i]), len(t)) - 1
            dev.update(t[1:k])
    ports = set()
    for ln in lines:
        if ln.lower().startswith(".subckt"):
            ports |= set(ln.split()[2:])
    fl = sorted(n for n in cap - dev - ports if n != "0")
    i = max(k for k, ln in enumerate(lines) if ln.lower().startswith(".ends"))
    lines[i:i] = [f"Rfloat{k} {n} vss 1e12" for k, n in enumerate(fl)]
    return "\n".join(lines) + "\n", fl


def load_cell(cell, path=None):
    """Extracted cell text renamed pex_<cell>, its port list, its device count, the floating nodes tied."""
    path = path or os.path.join(PEXDIR, f"{cell}.spice")
    txt = open(path).read()
    subs = re.findall(r"^\.subckt\s+(\S+)", txt, re.M | re.I)
    assert subs == [cell], f"{path}: expected one flat .subckt {cell}, found {subs}"
    txt = re.sub(rf"^(\.subckt\s+){cell}\b", rf"\1pex_{cell}", txt, flags=re.M | re.I)
    txt = re.sub(rf"^(\.ends)\s+{cell}\b", r"\1", txt, flags=re.M | re.I)
    ndev = sum(1 for ln in txt.splitlines() if ln[:1] in "XxMm")
    txt, fl = float_ties(txt)
    return dict(cell=cell, path=path, text=txt, ports=subckt_ports(txt, f"pex_{cell}"), ndev=ndev, floats=fl)


def sch_ideal_parts(sch_netlist, sheet="charge_pump"):
    """The schematic sheet's current sources and Cc_r (not laid out), as (name, nodes, value) in sheet node names."""
    m = re.search(rf"^\.subckt {sheet}\b.*?^\.ends", sch_netlist, re.M | re.S)
    out = []
    for ln in m.group(0).splitlines():
        t = ln.split()
        if t and (t[0].upper().startswith("I") or t[0] == "Cc_r"):
            out.append((t[0], t[1:3], t[3]))
    return out


def assemble(sch_inst, sch_netlist, keep=(), sch_subs="", ccr="pex"):
    """sch_inst: the lock bench's schematic instances [(inst, [nets], sheet)] for the sheets in SCH2PEX.
    keep: extracted cells to leave as their schematic sheets (for tests; sch_subs = the schematic subckts).
    ccr: 'pex' puts the extracted cc_r cell in place of the sheet's ideal Cc_r; 'ideal' keeps the sheet's ideal capacitor (30 pF since 2026-12-30).
    Returns (subckt text, instance + ideal-part lines, info dict)."""
    assert all(len(CELLS[k]) == 1 for k in keep), "only single-sheet cells can be kept"
    use = [c for c in CELLS if c not in keep]
    cells = {c: load_cell(c) for c in use}
    # sheet port -> top net, per extracted cell
    net = {c: {} for c in CELLS}
    for inst, nets, sheet in sch_inst:
        ports = subckt_ports(sch_netlist, sheet)
        assert len(ports) == len(nets), f"{inst}: {len(nets)} nets for {sheet}'s {len(ports)} ports"
        c = SCH2PEX[sheet]
        for p, n in zip(ports, nets):
            if p in net[c] and net[c][p] != n:
                raise ValueError(f"{c}.{p}: on {net[c][p]} in one sheet, {n} in another")
            net[c][p] = n
    lines, ideal = [], []
    for inst, nets, sheet in sch_inst:
        if SCH2PEX[sheet] in keep:
            lines.append(f"{inst} {' '.join(nets)} {sheet}")
    for c in use:
        ports = cells[c]["ports"]
        nets = []
        for p in ports:
            if p in net[c]:
                nets.append(net[c][p])
            else:   # a part left outside the cell: its own top-level net
                nets.append(IDEAL_PREFIX + p)
                ideal.append((c, p))
        # sheet ports that the extraction lacks: internal to a merged cell (pfd -> charge_pump up/upb/dn/dnb)
        missing = [p for p in net[c] if p not in ports]
        if missing and len(CELLS[c]) < 2:
            raise ValueError(f"{c}: sheet ports {missing} have no port in the extraction")
        lines.append(f"{INST[c]} {' '.join(nets)} pex_{c}")
    extra = [p for c, p in ideal]
    assert all(c == "pfd_cp" for c, p in ideal), f"unexpected extra ports {ideal}"
    ccr_cell = None
    for name, nodes, val in (sch_ideal_parts(sch_netlist) if "pfd_cp" in use else []):
        if name == "Cc_r" and ccr == "pex":
            ccr_cell = load_cell("cc_r")
            cp = dict(zip(nodes, ("cz_r", "pb")))          # sheet: Cc_r cz_r pb 30p
            assert sorted(cp.values()) == ["cz_r", "pb"], f"Cc_r nodes {nodes}"
            by = {v: k for k, v in cp.items()}
            pn = {"cz_r": IDEAL_PREFIX + by["cz_r"] if by["cz_r"] in extra else net["pfd_cp"][by["cz_r"]],
                  "pb": IDEAL_PREFIX + by["pb"] if by["pb"] in extra else net["pfd_cp"][by["pb"]],
                  "vss": net["pfd_cp"]["vss"]}
            lines.append(f"Xccr {' '.join(pn[p] for p in ccr_cell['ports'])} pex_cc_r")
            continue
        nn = []
        for n in nodes:
            if n in extra:
                nn.append(IDEAL_PREFIX + n)
            elif n in net["pfd_cp"]:
                nn.append(net["pfd_cp"][n])
            else:
                raise ValueError(f"{name}: node {n} neither a cell port nor a sheet port")
        lines.append(f"{name} {' '.join(nn)} {val}")
    used = {IDEAL_PREFIX + p for p in extra}
    tied = {n for ln in lines if ln[0] in "IC" or ln.startswith("Xccr ") for n in ln.split()[1:3]}
    assert used <= tied, f"extra ports with nothing on them: {sorted(used - tied)}"
    subs = "\n".join(cells[c]["text"] for c in use) + ("\n" + ccr_cell["text"] if ccr_cell else "") \
        + ("\n" + sch_subs if keep else "")
    if ccr_cell:
        cells = dict(cells, cc_r=ccr_cell)
    info = dict(cells=cells, ideal=ideal, net=net, ccr=ccr if ccr_cell else "ideal")
    return subs, "\n".join(lines), info


def node(name):
    """Schematic internal node (xdac.vbbf) -> the extracted one (xrd.vbbf)."""
    i, _, rest = name.partition(".")
    return INST_SCH2PEX.get(i, i) + "." + rest if rest else name


def has_node(info, name):
    """name: xrd.vbbf. True if the extracted cell behind the instance has a node of that name."""
    i, _, n = name.partition(".")
    cell = {v: k for k, v in INST.items()}.get(i)
    if cell not in info["cells"]:   # kept as its schematic sheet
        return cell is not None
    if "." in n:
        return False
    txt = info["cells"][cell]["text"]
    return any(n in ln.split()[1:] for ln in txt.splitlines() if ln[:1] not in "*.+")


def dac_start(run, bdir, subs, head, vdd, code, vctrl, vg, name="dacstart_pex"):
    """As sim/pll/dacstart.py on the extracted bias_b + fine_leg + ring_dac, vg and Vctrl held by sources: (vbf, vbbf).
    The ring's inverters sit at their DC point (vg forced); only the DAC's filtered gates are read."""
    bn = " ".join("vdd" if (code >> j) & 1 else "0" for j in range(6))
    bb = " ".join("0" if (code >> j) & 1 else "vdd" for j in range(6))
    deck = f"""* coarse DAC starting point, extracted cells
{head}
{subs}
Vdd vdd 0 {vdd}
Vc vctrl 0 {vctrl}
Vvg vg 0 {vg}
xfine vctrl vg vdd 0 pex_fine_leg
xbias vdd 0 vb vbb icp_ref hv_ref pex_bias_b
xrd vg ck ck4 vdd 0 vb vbb {bn} {bb} pex_ring_dac
.control
op
echo "DACSTART $&v(xrd.vbf) $&v(xrd.vbbf) $&i(vvg)"
.endc
.end
"""
    # port order check: the instance above assumes these extracted port lists
    assert subckt_ports(subs, "pex_ring_dac") == "vg ck ck4 vdd vss vb vbb b0 b1 b2 b3 b4 b5 bn0 bn1 bn2 bn3 bn4 bn5".split()
    assert subckt_ports(subs, "pex_bias_b") == "vdd vss vb vbb icp_ref hv_ref".split()   # charge-pump outputs since 2026-12-30
    assert subckt_ports(subs, "pex_fine_leg") == "vctrl vg vdd vss".split()
    log = run(bdir, [(name, deck)])[name]
    m = re.search(r"DACSTART\s+(\S+)\s+(\S+)\s+(\S+)", log)
    if not m:
        raise RuntimeError("dac_start: no DACSTART line in the log:\n" + log[-2000:])
    return float(m.group(1)), float(m.group(2))


def tspc_hold(info, clk):
    """The extracted divider names no TSPC 'hold' node: find it by its devices, as in layout/pex/tspc23.spice (hold:
    source / drain of 2 NMOS fingers gated by the cell's clock, gate of 5 PMOS fingers). clk: ck (x1), q1 (x2)."""
    sd, g = {}, {}
    for ln in info["cells"]["divider"]["text"].splitlines():
        t = ln.split()
        if not t or t[0][0] not in "Xx" or "mos" not in ln:
            continue
        d, gg, s, m = t[1], t[2], t[3], t[5]
        if gg == clk and "nmos" in m:
            sd[d] = sd.get(d, 0) + 1; sd[s] = sd.get(s, 0) + 1
        if "pmos" in m:
            g[gg] = g.get(gg, 0) + 1
    c = [n for n in sd if sd[n] == 2 and g.get(n, 0) == 5 and n not in ("vdd", "vss")]
    assert len(c) == 1, f"tspc_hold({clk}): candidates {c}"
    return c[0]
