"""IR drop on the coarse DAC's vss net, from the R+C extraction (Claude, 2026-12-29). From the repo root:
    tools/osic-mac layout/gen/rd_pexrc.sh coarse_dac          # layout/pex/coarse_dac_rc.spice
    tools/osic-mac python3 sim/dac/coarse_dac_irdrop.py
The coarse_dac sheet's xschem netlist ("sch") against layout/pex/coarse_dac_rc.spice, the same deck as
coarse_dac.py --pex: tt, 27 C, ideal 24 uA into vb and vbb, vg held at 0.3 V (and 0.15 V), DC op. The RC netlist is
run three ways, because the cell has two vss pins (top of the Metal2 spine by the vg pin, and the Metal2 bus at the
bottom-left corner) and magic ties both to the one port node:
  rc     both pins on ground (as extracted)
  rctop  only the spine-top pin (the other pin's resistor left hanging)
  rcbl   only the bottom-left pin
For every unit finger the source node's voltage against the vss pin (the extraction's sub-node at the finger's source
contact, placed by magic's .res.ext), summarised per bit and per row at full scale (63) and at codes 31 / 32; then each
bit's weight in situ (I(63) - I(63 - 2^j), all other bits on) and alone (I(2^j) - I(0)), and the 31 -> 32 step, in
LSB, sch against rc. Results: sim/dac/results/coarse_dac_irdrop.txt."""
import os
import re
import sys
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
from biaslib import build_dir, header, run  # noqa: E402

IREF = 24e-6
RC = os.path.join(REPO, "layout", "pex", "coarse_dac_rc.spice")
RES = os.path.join(REPO, "build", "pex_coarse_dac", "rc", "coarse_dac.res.ext")
SCH = os.path.join(REPO, "build", "ring_dac", "xs", "coarse_dac_sub.spice")   # written by coarse_dac.py --pex
CODES = [0, 1, 2, 4, 8, 16, 31, 32, 63] + [63 - (1 << j) for j in range(6)]
DUMP = (63, 31, 32)
VGS = (0.3, 0.15)
base = lambda n: re.sub(r"\.[nt]\d+$", "", n)

# node coordinates (magic units of 5 nm) and the vss pins
xy, pins = {}, []
for ln in open(RES):
    m = re.match(r'rnode "([^"]+)" \S+ \S+ (-?\d+) (-?\d+)', ln)
    if m:
        xy[m.group(1)] = (int(m.group(2)) * 5e-3, int(m.group(3)) * 5e-3)     # um
        if m.group(1) == "vss":
            pins.append(xy["vss"])

# the netlist, flattened to the top level (ports keep their names), and the unit fingers' source nodes
body = [ln for ln in open(RC).read().splitlines() if not ln.lower().startswith((".subckt", ".ends"))]
fing = []     # (kind, source node)
for ln in body:
    t = ln.split()
    if not t or t[0][0] not in "Xx" or "sg13_lv_nmos" not in ln:
        continue
    d, g, s = t[1], base(t[2]), t[3]
    L = re.search(r"\bl=([\d.]+)u", ln).group(1)
    src = s if base(s) == "vss" else d if base(d) == "vss" else None
    if src is None:
        continue
    kind = {"vb": "MD", "vbbf": "MBASE", "vbb": "MDB"}.get(g, g if re.fullmatch(r"g\d", g) else None)
    if kind and L in ("5", "2"):
        fing.append((kind, src))
srcs = sorted({s for _, s in fing})


def pin_of(node):
    """The vss pin a resistor on the bare port node belongs to: by y only (one pin at the bottom edge, one at the
    top). 2026-12-30: by distance, the bottom bus's far end (145.7, 2.0) came out nearer the top pin once the DAC
    was 146 um tall; by y the old extraction gives the same assignment as before."""
    x, y = xy[node]
    return min(range(len(pins)), key=lambda i: abs(pins[i][1] - y))


def variant(keep):
    """Netlist with the resistors from the bare vss port node to the pins not in keep moved to a dead-end node."""
    out = []
    for ln in body:
        t = ln.split()
        if t and t[0][0] in "Rr" and "vss" in t[1:3]:
            other = t[2] if t[1] == "vss" else t[1]
            if pin_of(other) not in keep:
                t = [x if x != "vss" else "vss_off" for x in t]
                ln = " ".join(t)
        out.append(ln)
    return "\n".join(out) + "\n"


nets = {"sch": None, "rc": variant({0, 1}), "rctop": None, "rcbl": None}
top = max(range(len(pins)), key=lambda i: pins[i][1])
nets["rctop"] = variant({top})
nets["rcbl"] = variant({1 - top})
bp = build_dir("coarse_dac_irdrop")
decks = []
for var, net in nets.items():
    if net is None:
        inc, inst = f".include {SCH}\n", "Xdac vb vbb b0 b1 b2 b3 b4 b5 bn0 bn1 bn2 bn3 bn4 bn5 vg 0 coarse_dac\n"
    else:
        open(os.path.join(bp, f"{var}_net.spice"), "w").write(net)
        inc, inst = f".include {var}_net.spice\n", "Vss0 vss 0 0\n"
    ctl = "set filetype=ascii\n"
    for vg in VGS:
        for code in CODES:
            ctl += f"alter Vg dc={vg}\n" + "".join(
                f"alter Vb{j} dc={1.2 if (code >> j) & 1 else 0}\nalter Vbn{j} dc={0 if (code >> j) & 1 else 1.2}\n"
                for j in range(6))
            ctl += f'op\necho "P {vg} {code} $&i(Vg)"\n'
            if net is not None and vg == VGS[0] and code in DUMP:
                ctl += f"write {var}_{code}.raw all\n"
    src = "".join(f"Vb{j} b{j} 0 0\nVbn{j} bn{j} 0 1.2\n" for j in range(6))
    decks.append((var, f"* coarse_dac IR drop {var}\n{header('tt')}.temp 27\n{inc}"
                       f"Ir 0 vb {IREF}\nIrb 0 vbb {IREF}\nVg vg 0 0.3\n{src}{inst}.control\n{ctl}.endc\n.end\n"))
logs = run(bp, decks)


def raw(path):
    lines = open(path).read().splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith("Variables:"))
    j = next(k for k, ln in enumerate(lines) if ln.startswith("Values:"))
    names = [ln.split()[1] for ln in lines[i + 1:j]]
    vals = []
    for ln in lines[j + 1:]:
        vals += [float(x) for x in ln.split()[-1:]]
    return {re.sub(r"^v\((.*)\)$", r"\1", n): v for n, v in zip(names, vals)}


cur = {}
for var, log in logs.items():
    for ln in log.splitlines():
        p = ln.split()
        if p and p[0] == "P":
            cur[(var, float(p[1]), int(p[2]))] = -float(p[3])

# rows of the bit array: y of the source contacts, clustered
ys = sorted({round(xy[s][1], 1) for k, s in fing if k[0] in "gM" and k != "MBASE" and k != "MDB"})
rowy = []
for y in ys:
    if not rowy or y - rowy[-1][-1] > 3:
        rowy.append([y])
    else:
        rowy[-1].append(y)
rowc = [sum(r) / len(r) for r in rowy]
row_of = lambda s: min(range(len(rowc)), key=lambda i: abs(rowc[i] - xy[s][1]))

out = ["Coarse DAC IR drop on vss, tt 27 C, ideal 24 uA into vb and vbb (DC op). sch = xschem netlist, rc = "
       "layout/pex/coarse_dac_rc.spice with both vss pins on ground, rctop = spine-top pin only, rcbl = bottom-left "
       f"pin only. vss pins (um): " + ", ".join(f"({x:.1f}, {y:.1f})" for x, y in pins), ""]
kinds = ["MD"] + [f"g{j}" for j in range(6)] + ["MBASE", "MDB"]
for var in ("rc", "rctop", "rcbl"):
    for code in DUMP:
        V = raw(os.path.join(bp, f"{var}_{code}.raw"))
        out.append(f"{var}, vg 0.3 V, code {code}: finger source voltage against the vss pin, mV (mean / min / max; n)")
        for k in kinds:
            v = [V[s] * 1e3 for kk, s in fing if kk == k]
            out.append(f"  {k:>6}: {sum(v) / len(v):7.3f} {min(v):7.3f} {max(v):7.3f}  ({len(v)})")
        per = defaultdict(list)
        for kk, s in fing:
            if kk not in ("MBASE", "MDB"):
                per[row_of(s)].append(V[s] * 1e3)
        out.append("  bit-array rows (bottom to top), mean mV: "
                   + " ".join(f"{sum(per[r]) / len(per[r]):.3f}" for r in sorted(per)))
        md = [V[s] for kk, s in fing if kk == "MD"]
        mdm = sum(md) / len(md)
        out.append("  bit mean minus MD mean, mV: " + " ".join(
            f"b{j} {(sum(V[s] for kk, s in fing if kk == f'g{j}') / sum(1 for kk, s in fing if kk == f'g{j}') - mdm) * 1e3:+.3f}"
            for j in range(6)))
        out.append("")
for vg in VGS:
    out.append(f"vg {vg} V: weights in LSB (LSB = I(1) - I(0); 'avg' = (I(63) - I(0)) / 63)")
    out.append(f"{'net':>6} {'LSB uA':>7} {'full uA':>8} " + " ".join(f"{'b' + str(j):>7}" for j in range(6))
               + " " + " ".join(f"{'b' + str(j) + '@63':>7}" for j in range(6)) + f" {'31>32-1':>8} {'avg':>8}")
    ref = None
    for var in nets:
        I = lambda c: cur[(var, vg, c)]
        lsb = I(1) - I(0)
        avg = (I(63) - I(0)) / 63
        row = ([(I(1 << j) - I(0)) / lsb for j in range(6)] + [(I(63) - I(63 - (1 << j))) / lsb for j in range(6)]
               + [(I(32) - I(31)) / lsb - 1, (I(32) - I(31)) / avg - 1])
        out.append(f"{var:>6} {lsb * 1e6:7.4f} {I(63) * 1e6:8.3f} " + " ".join(f"{x:7.3f}" for x in row[:12])
                   + f" {row[12]:+8.4f} {row[13]:+8.4f}")
        if var == "sch":
            ref = row
        else:
            out.append(f"{var + '-sch':>6} {'':>7} {'':>8} " + " ".join(f"{x - r:+7.3f}" for x, r in zip(row[:12], ref))
                       + f" {row[12] - ref[12]:+8.4f} {row[13] - ref[13]:+8.4f}")
    out.append("")
bad = [k for k, v in logs.items() for w in ("singular", "rror", "too small") if w in v]
out.append("ngspice logs: " + ("clean" if not bad else "PROBLEMS in " + ", ".join(bad)))
txt = "\n".join(out) + "\n"
print(txt)
# TAG=<suffix> keeps earlier results: sim/dac/results/coarse_dac_irdrop<suffix>.txt
open(os.path.join(REPO, "sim", "dac", "results", f"coarse_dac_irdrop{os.environ.get('TAG', '')}.txt"), "w").write(txt)
