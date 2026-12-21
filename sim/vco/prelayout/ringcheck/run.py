"""Ring frequency at tt 1.2 V, 27 C, ideal 206 uA feed on vg (100 fF on vg):
schematic with pre_layout=1/0 and extra C per node; magic and kpex netlists with pre_layout=1/0.
Run from build/prelayout in the image: python3 ringcheck/run.py"""
import re, subprocess, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
I = 206e-6

def subckt_sch(pl, c):
    s = open('../ring5_v1_ref.spice').read().replace('ng=1 m=1', f'ng=1 m=1 pre_layout={pl}')
    s = re.sub(r'(?m)^M', 'XM', s)
    s = s.replace('.ends', ''.join(f'C{k} a{k} VSS {c}f\n' for k in range(1, 6)) + '.ends')
    return s

def subckt_pex(path, pl, vsubs=False):
    out = []
    for ln in open(path):
        if ln.startswith('.SUBCKT'): ln = ln.replace('.SUBCKT', '.subckt')
        if ln.startswith('.ENDS'): ln = '.ends\n'
        if vsubs: ln = re.sub(r'\bVSUBS\b', 'VSS', ln)
        if re.match(r'^[XM]', ln) and ('sg13_lv' in ln):
            ln = ln.rstrip('\n') + f' pre_layout={pl}\n'
        if ln.startswith('M$'): ln = 'X' + ln[2:]
        out.append(ln)
    # kpex continuation lines: append pre_layout at the device's last line instead
    return ''.join(out)

def run(tag, sub):
    deck = f"""* {tag}
.lib cornerMOSlv.lib mos_tt
{sub}
Vdd vdd 0 1.2
Vss vss 0 0
Ifeed vg 0 {I}
Cvg vg 0 100f
Xr a1 a2 a3 a4 a5 vg vdd vss ring5
.ic v(a1)=0 v(a2)=1.2 v(a3)=0 v(a4)=1.2 v(a5)=0.6
.tran 2p 40n 0 2p
.meas tran t1 when v(a1)=0.6 rise=20
.meas tran t2 when v(a1)=0.6 rise=40
.control
run
let f=20/(t2-t1)
echo "FREQ $&f"
.endc
.end
"""
    fn = f'{tag}.cir'; open(fn, 'w').write(deck)
    r = subprocess.run(['ngspice', '-b', fn], capture_output=True, text=True)
    t = dict(re.findall(r'^(t[12])\s*=\s*([0-9.eE+-]+)', r.stdout, re.M))
    f = 20 / (float(t['t2']) - float(t['t1'])) if len(t) == 2 else float('nan')
    print(f'{tag:28s} {f/1e9:7.4f} GHz', flush=True)
    return f

def kpex(pl):
    s = subckt_pex('../kpex_25d/ring5_v1__ring5/ring5_k25d_pex_netlist.spice', pl, vsubs=True)
    s = s.replace('.subckt ring5 ', '.subckt ring5k ')
    return s + '.subckt ring5 a1 a2 a3 a4 a5 vg VDD VSS\nXk VSS vg a5 a2 a3 a4 a1 VDD ring5k\n.ends\n'

import sys
if len(sys.argv) > 1:
    run('kpex_pl1', kpex(1)); run('kpex_pl0', kpex(0)); sys.exit()
res = {}
res['sch_pl1'] = run('sch_pl1', subckt_sch(1, 2))
for x in [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]:
    res[f'sch_pl0_{x}'] = run(f'sch_pl0_c{2+x:.1f}', subckt_sch(0, 2 + x))
for x in [0.5, 1.0]:
    run(f'sch_pl1_c{2+x:.1f}', subckt_sch(1, 2 + x))
run('magic_pl1', subckt_pex('../ring5_v1_pex.spice', 1))
run('magic_pl0', subckt_pex('../ring5_v1_pex.spice', 0))
