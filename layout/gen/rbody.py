"""Tie magic's floating resistor-body node(s) in a C-only extraction: each cap on a node flagged '**FLOATING' is
split half to each terminal of the rhigh device that body belongs to (the body is distributed between them).
The body -> terminals map comes from magic's .ext file (device rsubckt rhigh "sub" "body" ... "t1" ... "t2").
In place:
    python3 layout/gen/rbody.py <pex.spice> <magic .ext>"""
import re
import sys

f, ext = sys.argv[1], sys.argv[2]
L = open(f).read().splitlines()
fl = {t for ln in L if "**FLOATING" in ln for t in ln.split()[1:3] if t.startswith("a_")}
body = {}
for ln in open(ext):
    if ln.startswith("device rsubckt rhigh"):
        q = re.findall(r'"([^"]*)"', ln)
        body[q[1]] = (q[2], q[3])
out = []
for ln in L:
    t = ln.split()
    if t and t[0].startswith("C") and (t[1] in fl or t[2] in fl):
        b, other = (t[1], t[2]) if t[1] in fl else (t[2], t[1])
        u = "f" if t[3].endswith("f") else ""
        v = float(t[3].rstrip("f")) / 2
        for k, term in enumerate(body[b]):
            if term != other:
                out.append(f"{t[0]}_{k} {term} {other} {v:.6g}{u}")
        continue
    out.append(ln)
open(f, "w").write("\n".join(out) + "\n")
print(f"{f}: floating resistor bodies split onto their terminals: " + ", ".join(f"{b} -> {body[b]}" for b in sorted(fl)))
