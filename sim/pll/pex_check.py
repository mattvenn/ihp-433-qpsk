#!/usr/bin/env python3
"""Structural check of the extracted full-PLL deck (Claude, 2026-12-29): `lock.py --pex` against `lock.py`.

Both decks are written by lock.py --deck-only and parsed here from scratch (own parser; it does not reuse
sim/pll/pexnet.py's port mapping). Each instance port is labelled (cell, port name) from the .subckt line of the
cell it instantiates, read in that deck; schematic sheets get the label of the extracted cell that covers them
(pfd + charge_pump -> pfd_cp, ring_vco + coarse_dac -> ring_dac, bias_ref_b -> bias_b); other elements are labelled
(element name, pin). Checks:
  1. every top-level net joins the same set of labels in both decks (no port floating, no two nets merged, nothing
     moved), apart from the nets the extraction makes internal (the PFD-to-switch wires inside pfd_cp);
  2. the extraction's extra ports (the charge pump's Cc_r nodes; its bias sources until 2026-12-30) carry exactly the sheet's ideal parts (Cc_r
     as the extracted cc_r cell since 2026-12-30: its instance is checked, then compared as the ideal part), with
     the same names, values and pins, and those parts' other pins on the nets the sheet puts them on;
  3. device lines per extracted cell equal those in layout/pex/<cell>.spice, capacitors too;
  4. no two subckt names alike in the deck and the standard-cell library (ngspice ignores case);
  5. every internal node named in .ic / save / wrdata exists in its cell.
    tools/osic-mac python3 sim/pll/pex_check.py [--mutate] [extra lock.py arguments, e.g. --pex-keep divider]
--mutate: also run the check on mutated copies of the extracted deck; each must FAIL.
"""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
B = os.path.join(REPO, "build", "pll_pex")
STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
COVER = {"pfd": "pfd_cp", "charge_pump": "pfd_cp", "ring_vco": "ring_dac", "coarse_dac": "ring_dac",
         "bias_ref_b": "bias_b"}
ARGS = "--tstop 200e-9 --code 24 --vg0 0.2805 --hold 36e-9".split()   # --hold in both: --pex adds it by default (2026-12-29)


def lines_of(txt):
    out = []
    for ln in txt.splitlines():
        ln = ln.split("$")[0].rstrip() if not ln.startswith("*") else ""
        if ln.startswith("+") and out:
            out[-1] += " " + ln[1:]
        elif ln.strip():
            out.append(ln.strip())
    return out


def parse(txt, std=True):
    subs, top, cur = {}, [], None
    src = lines_of(txt) + (lines_of(open(STD).read()) if std and os.path.exists(STD) else [])
    names = []
    for ln in src:
        t = ln.split()
        k = t[0].lower()
        if k == ".subckt":
            cur = t[1]; names.append(t[1]); subs[t[1]] = dict(ports=[x for x in t[2:] if "=" not in x], body=[])
        elif k == ".ends":
            cur = None
        elif cur:
            subs[cur]["body"].append(ln)
        elif k == ".control":
            cur = "__control"; subs[cur] = dict(ports=[], body=[])
        elif k == ".endc":
            cur = None
        else:
            top.append(ln)
    return subs, top, names


def group(cell):
    c = cell[4:] if cell.startswith("pex_") else cell
    return COVER.get(c, c)


def netmap(subs, top):
    nets, inst = {}, {}
    for ln in top:
        t = ln.split()
        if t[0].startswith("."):
            continue
        e = t[0]
        if e[0] in "Xx":
            cell = t[-1]
            nn = t[1:-1]
            ports = subs[cell]["ports"]
            if len(nn) != len(ports):
                raise SystemExit(f"FAIL {e}: {len(nn)} nets for {cell}'s {len(ports)} ports")
            inst[e] = cell
            for p, n in zip(ports, nn):
                nets.setdefault(n, set()).add((group(cell), p))
        elif e[0] in "Aa":
            for k, grp in enumerate(re.findall(r"\[([^\]]*)\]", ln)):
                for j, n in enumerate(grp.split()):
                    nets.setdefault(n, set()).add((e, f"{k}.{j}"))
        else:
            for j, n in enumerate(t[1:3]):
                nets.setdefault(n, set()).add((e, j))
    return nets, inst


def body_nodes(body):
    ns = set()
    for ln in body:
        t = ln.split()
        if t[0][0] in "Cc":
            ns.update(t[1:3])
        else:
            k = next((i for i in range(1, len(t)) if "=" in t[i]), len(t)) - 1
            ns.update(t[1:k])
    return ns


def check(sch_txt, pex_txt):
    errs, rep = [], []
    # Cc_r as the extracted cell cc_r (2026-12-30): check its instance, then compare it as the sheet's ideal Cc_r
    xl = [ln for ln in pex_txt.splitlines() if ln.startswith("Xccr ")]
    if xl:
        t = xl[0].split()
        ports = re.search(r"^\.subckt pex_cc_r (.*)$", pex_txt, re.M).group(1).split()
        pin = dict(zip(ports, t[1:-1]))
        if ports != ["cz_r", "pb", "vss"] or t[-1] != "pex_cc_r" or len(t) != 5:
            errs.append(f"Xccr: ports {ports}, line {t}")
        elif pin["vss"] != "0":
            errs.append(f"Xccr: vss pin on {pin['vss']}, not 0")
        val = re.search(r"^Cc_r\s+\S+\s+\S+\s+(\S+)", re.search(r"^\.subckt charge_pump\b.*?^\.ends", sch_txt, re.M | re.S).group(0), re.M).group(1)
        pex_txt = pex_txt.replace(xl[0], f"Cc_r {pin.get('cz_r')} {pin.get('pb')} {val}", 1)
        rep.append(f"Cc_r: the extracted cc_r cell ({xl[0]}), compared as Cc_r {pin.get('cz_r')} {pin.get('pb')} {val}")
    ss, st, _ = parse(sch_txt)
    ps, pt, pnames = parse(pex_txt)
    S, Si = netmap(ss, st)
    P, Pi = netmap(ps, pt)
    pex_cells = {c[4:]: c for c in ps if c.startswith("pex_")}
    # 1a. nets the extraction makes internal: in the schematic, only ports of one merged cell's sheets, port names
    #     not ports of the extraction
    internal = []
    for n, labs in list(S.items()):
        gs = {g for g, _ in labs}
        if len(gs) == 1 and (g := next(iter(gs))) in pex_cells and not any(p in ps[pex_cells[g]]["ports"] for _, p in labs):
            internal.append(n); del S[n]
    rep.append(f"internal to an extracted cell now (schematic top nets): {sorted(internal)}")
    # 2. extra ports -> ideal parts from the sheet
    sheet_ports = {}
    for sheet, g in list(COVER.items()) + [(c, c) for c in pex_cells if c not in COVER.values()]:
        if sheet in ss:
            sheet_ports.setdefault(g, set()).update(ss[sheet]["ports"])
    ideal_names = set()
    for g, pc in pex_cells.items():
        if g == "cc_r":    # stands in for the sheet's Cc_r, checked above
            continue
        for p in ps[pc]["ports"]:
            if p in sheet_ports.get(g, set()):
                continue
            # extra port: find the net and the parts on it
            n = [n for n, labs in P.items() if (g, p) in labs]
            if len(n) != 1:
                errs.append(f"{g}.{p}: on {len(n)} nets"); continue
            n = n[0]
            others = P[n] - {(g, p)}
            sheets = [s for s, gg in COVER.items() if gg == g and s in ss] or [g]
            want = []
            for s in sheets:
                for ln in ss[s]["body"]:
                    t = ln.split()
                    if t[0][0] in "IiVvCcRr" and p in t[1:3]:
                        want.append((t[0], t[1:3].index(p), t, s))
            got = {(e, j) for e, j in others}
            if not want:
                errs.append(f"{g}.{p} (net {n}): not a node of any sheet part: {sorted(map(str, others))}"); continue
            if got != {(w[0], w[1]) for w in want}:
                errs.append(f"{g}.{p} (net {n}): parts {sorted(map(str, got))}, sheet has {[(w[0], w[1]) for w in want]}")
                continue
            for e, j, t, s in want:
                ideal_names.add(e)
                tl = next(ln.split() for ln in pt if ln.split()[0] == e)
                if tl[3:] != t[3:]:
                    errs.append(f"{e}: value {tl[3:]} against the sheet's {t[3:]}")
                oj = 1 - j; on = t[1 + oj]
                if on in ss[s]["ports"]:   # the other pin: on the net the sheet's instance puts that port on
                    inst = next(i for i, c in Si.items() if c == s)
                    sline = next(ln.split() for ln in st if ln.split()[0] == inst)
                    exp = sline[1 + ss[s]["ports"].index(on)]
                    if tl[1 + oj] != exp:
                        errs.append(f"{e} pin {oj}: on {tl[1 + oj]}, the sheet puts it on {exp}")
                elif tl[1 + oj] not in [x for x in P if any(lab == (g, on) for lab in P[x])]:
                    errs.append(f"{e} pin {oj}: on {tl[1 + oj]}, expected the net of {g}.{on}")
            rep.append(f"extra port {g}.{p} -> net {n}: " + ", ".join(f"{w[0]} {' '.join(w[2][1:])}" for w in want))
    for n in list(P):
        P[n] = {lab for lab in P[n] if lab[0] not in ideal_names}
        if all(lab[1] not in sheet_ports.get(lab[0], {lab[1]}) for lab in P[n]) and P[n] and \
                all(lab[0] in pex_cells for lab in P[n]):
            del P[n]            # an extra-port net, checked above
        elif not P[n]:
            del P[n]
    # 1b. same labels on every net
    for n in sorted(set(S) | set(P)):
        a, b = S.get(n, set()), P.get(n, set())
        if a != b:
            errs.append(f"net {n}: schematic {sorted(map(str, a - b))} missing; extracted {sorted(map(str, b - a))} extra")
    byset = {}
    for n, labs in P.items():
        for lab in labs:
            byset.setdefault(lab, []).append(n)
    for lab, ns in byset.items():
        if len(ns) > 1 and lab[0] in pex_cells:
            errs.append(f"port {lab} on several nets {ns}")
    rep.append(f"top-level nets compared: {len(S)} schematic, {len(P)} extracted")
    # 3. device counts
    for g, pc in pex_cells.items():
        f = os.path.join(REPO, "layout", "pex", f"{g}.spice")
        src = lines_of(open(f).read())
        nd_src = sum(1 for ln in src if ln[0] in "XxMm")
        nc_src = sum(1 for ln in src if ln[0] in "Cc")
        nr_src = sum(1 for ln in src if ln[0] in "Rr")
        body = ps[pc]["body"]
        nd = sum(1 for ln in body if ln[0] in "XxMm")
        nc = sum(1 for ln in body if ln[0] in "Cc")
        nf = sum(1 for ln in body if ln.startswith("Rfloat") and ln.split()[3] == "1e12")
        nr = sum(1 for ln in body if ln[0] in "Rr") - nf
        ok = (nd, nc, nr) == (nd_src, nc_src, nr_src)
        rep.append(f"{g}: {nd} devices, {nc} C, {nr} R (file {nd_src} / {nc_src} / {nr_src}){'' if ok else '  MISMATCH'}"
                   f", {nf} capacitor-only nodes tied to vss by 1 TOhm")
        if not ok:
            errs.append(f"{g}: device / C / R count {nd}/{nc}/{nr} against the extraction's {nd_src}/{nc_src}/{nr_src}")
    # 4. subckt names
    low = {}
    for n in pnames:
        low.setdefault(n.lower(), []).append(n)
    dup = {k: v for k, v in low.items() if len(v) > 1}
    if dup:
        errs.append(f"subckt names defined more than once: {dup}")
    rep.append(f"subckt names: {len(pnames)} in the extracted deck + standard cells, {len(dup)} duplicates")
    # 5. internal nodes in .ic / save / wrdata
    txt = " ".join(ln for ln in pt if ln.lower().startswith(".ic")) + " " + " ".join(ps.get("__control", {}).get("body", []))
    bad = []
    for i, n in sorted(set(re.findall(r"v\((x\w+)\.([\w.#]+)\)", txt))):
        cell = Pi.get(i)
        path = n.split(".")
        while cell is not None and len(path) > 1:   # a nested instance (a cell kept as its schematic sheet)
            ln = next((ln.split() for ln in ps[cell]["body"] if ln.split()[0].lower() == path[0].lower()), None)
            cell = ln[-1] if ln else None
            path = path[1:]
        if cell is None or path[0] not in body_nodes(ps[cell]["body"]):
            bad.append(f"{i}.{n}")
    if bad:
        errs.append(f"internal nodes not in their cell: {bad}")
    rep.append("internal nodes in .ic / save / wrdata: " + ("all found" if not bad else f"MISSING {bad}"))
    return errs, rep


def mutants(pex_txt):
    """(name, mutated deck): each must fail."""
    out = []
    L = pex_txt.splitlines()
    def sub(pred, f):
        M = list(L)
        i = max(k for k, ln in enumerate(M) if pred(ln))   # the last: top-level lines come after the subckts
        M[i] = f(M[i])
        return "\n".join(M)
    def swap(ln, a, b):
        t = ln.split(); i, j = t.index(a), t.index(b); t[i], t[j] = t[j], t[i]; return " ".join(t)
    out.append(("ring_dac: ck and ck4 swapped", sub(lambda s: s.startswith("xrd "), lambda s: swap(s, "ck", "ck4"))))
    out.append(("pfd_cp: ref and div swapped", sub(lambda s: s.startswith("xpc "), lambda s: swap(s, "ref", "mo1buf"))))
    out.append(("bias_b: vb and vbb swapped", sub(lambda s: s.startswith("xbias "), lambda s: swap(s, "vb", "vbb"))))
    # since the relayout of 2026-12-30 the charge pump's bias comes from bias B (icp_ref, hv_ref) and its trim bits are
    # ports (tied to code 2 at the top: icp_trim0 on 0, icp_trim1 on vdd)
    out.append(("pfd_cp: icp_ref and hv_ref swapped", sub(lambda s: s.startswith("xpc "), lambda s: swap(s, "icp_ref", "hv_ref"))))
    out.append(("bias_b: icp_ref and hv_ref swapped", sub(lambda s: s.startswith("xbias "), lambda s: swap(s, "icp_ref", "hv_ref"))))
    pc = re.search(r"^\.subckt pex_pfd_cp (.*)$", pex_txt, re.M).group(1).split()
    def swap_ports(ln, a, b_):
        t = ln.split(); i, j = 1 + pc.index(a), 1 + pc.index(b_); t[i], t[j] = t[j], t[i]; return " ".join(t)
    out.append(("pfd_cp: icp_trim0 and icp_trim1 swapped (trim code 2 -> 1)",
                sub(lambda s: s.startswith("xpc "), lambda s: swap_ports(s, "icp_trim0", "icp_trim1"))))
    out.append(("loop_filter: vctrl on its own net (floating)", sub(lambda s: s.startswith("xlf "), lambda s: s.replace(" vctrl ", " vctrl_x ", 1))))
    out.append(("fine_leg: vg merged into vctrl", sub(lambda s: s.startswith("xfine "), lambda s: s.replace(" vg ", " vctrl ", 1))))
    out.append(("ring_dac: port order of the subckt line (vb, vbb) swapped",
                sub(lambda s: s.startswith(".subckt pex_ring_dac"), lambda s: swap(s, "vb", "vbb"))))
    out.append(("divider: p4 and p5 swapped", sub(lambda s: s.startswith("xdiv "), lambda s: swap(s, "p4", "p5"))))
    if any(ln.startswith("Xccr ") for ln in L):
        out.append(("cc_r: pb pin moved to vss", sub(lambda s: s.startswith("Xccr "), lambda s: s.replace(" cp_pb ", " 0 "))))
        out.append(("cc_r: cz_r and pb swapped", sub(lambda s: s.startswith("Xccr "), lambda s: swap(s, "cp_cz_r", "cp_pb"))))
        out.append(("cc_r: vss pin on cp_pb", sub(lambda s: s.startswith("Xccr "), lambda s: s.replace(" 0 pex_cc_r", " cp_pb pex_cc_r"))))
        out.append(("cc_r: one device line removed", sub(lambda s: s.startswith("X1 cz_r pb cz_r vss"), lambda s: "* " + s)))
    else:
        out.append(("Cc_r moved to cz_r-vss", sub(lambda s: s.startswith("Cc_r "), lambda s: s.replace(" cp_pb ", " 0 "))))
    out.append(("ring_dac: one device line removed", sub(lambda s: re.match(r"X\d+ vg vbbf vss vss sg13_lv_nmos", s) is not None, lambda s: "* " + s)))
    return out


def main():
    mut = "--mutate" in sys.argv
    extra = [a for a in sys.argv[1:] if a != "--mutate"]
    os.makedirs(B, exist_ok=True)
    fs, fp = os.path.join(B, "check_sch.spice"), os.path.join(B, "check_pex.spice")
    for f, ex in ((fs, []), (fp, ["--pex"] + extra)):
        subprocess.run([sys.executable, os.path.join(HERE, "lock.py")] + ARGS + ex + ["--tag", "check", "--deck-only", f], check=True)
    sch, pex = open(fs).read(), open(fp).read()
    errs, rep = check(sch, pex)
    print("\n".join(rep))
    print("RESULT: " + ("PASS" if not errs else "FAIL\n  " + "\n  ".join(errs)))
    ok = not errs
    if mut:
        for name, m in mutants(pex):
            try:
                e, _ = check(sch, m)
            except SystemExit as x:
                e = [str(x)]
            e = [x for x in e if x not in errs]   # new errors only
            print(f"mutant '{name}': " + (f"FAILS as it should ({e[0][:160]})" if e else "PASSES: THE CHECK MISSED IT"))
            ok &= bool(e)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
