v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {clock and inputs (labels at the gates)} 30 515 0 0 0.25 0.25 {}
T {d = NOR(q, hold)} 50 390 0 0 0.35 0.35 {}
T {Main TSPC flip-flop: S1, S2 PMOS-clocked, S3, S4 NMOS-clocked (S4 doubled)} 460 390 0 0 0.35 0.35 {}
T {Hold first stage: clocked NAND3(q, p, modin)} 1540 440 0 0 0.35 0.35 {}
T {mod_out = AND(d, modin), NAND + inverter} 2980 390 0 0 0.35 0.35 {}
T {mod_out latch: 2 PMOS-clocked stages} 3720 440 0 0 0.35 0.35 {}
T {Hold flip-flop: H2 PMOS-clocked, H3, H4 NMOS-clocked} 2160 390 0 0 0.35 0.35 {}
T {tspc23: TSPC divide-by-2/3 cell} -60 -618 0 0 0.7 0.7 {}
T {Matt's TSPC /2/3 cell (true single-phase clock), used as divider cells 1 and 2. Source: sim/div/tspclib.py} -60 -538 0 0 0.3 0.3 {}
T {cell(nand3=True, modout=True, modlatch=True), as in sim/div/chain6lib.py TSPC. All L = 0.13 um, 2 um fingers.} -60 -512 0 0 0.3 0.3 {}
T {Feedback: q and d over the top, hold under the bottom (crossing the rails without a junction). Bodies: NMOS to vss, PMOS to vdd unless drawn (3-terminal symbols carry the body as a property).} -60 -486 0 0 0.3 0.3 {}
N 200 -130 200 -80 {
lab=nm}
N 200 -20 200 20 {
lab=d}
N 200 20 200 60 {
lab=d}
N 350 60 350 20 {
lab=d}
N 100 -160 100 90 {
lab=q}
N 100 -160 160 -160 {
lab=q}
N 100 90 160 90 {
lab=q}
N 130 340 130 -50 {
lab=hold}
N 130 -50 160 -50 {
lab=hold}
N 310 340 310 90 {
lab=hold}
N 200 20 350 20 {
lab=d}
N 350 20 430 20 {
lab=d}
N 430 20 510 20 {
lab=d}
N 610 -130 610 -80 {
lab=S1m}
N 610 -20 610 20 {
lab=a}
N 610 20 610 60 {
lab=a}
N 510 -160 510 90 {
lab=d}
N 510 -160 570 -160 {
lab=d}
N 510 90 570 90 {
lab=d}
N 610 20 770 20 {
lab=a}
N 870 -130 870 -80 {
lab=S2m}
N 870 -20 870 20 {
lab=bb}
N 870 20 870 60 {
lab=bb}
N 770 -160 770 90 {
lab=a}
N 770 -160 830 -160 {
lab=a}
N 770 90 830 90 {
lab=a}
N 870 20 1030 20 {
lab=bb}
N 1130 -130 1130 -105 {
lab=x}
N 1130 -105 1130 -80 {
lab=x}
N 1130 -20 1130 60 {
lab=S3m}
N 1030 -160 1030 90 {
lab=bb}
N 1030 -160 1090 -160 {
lab=bb}
N 1030 90 1090 90 {
lab=bb}
N 1130 -105 1290 -105 {
lab=x}
N 1390 -130 1390 -105 {
lab=q}
N 1390 -105 1390 -80 {
lab=q}
N 1390 -20 1390 60 {
lab=S4m}
N 1290 -160 1290 90 {
lab=x}
N 1290 -160 1350 -160 {
lab=x}
N 1290 90 1350 90 {
lab=x}
N 1690 -150 1870 -150 {
lab=h1m}
N 1870 -150 2050 -150 {
lab=h1m}
N 1690 -170 1690 -150 {
lab=h1m}
N 1870 -170 1870 -150 {
lab=h1m}
N 2050 -170 2050 -150 {
lab=h1m}
N 1690 -150 1690 -120 {
lab=h1m}
N 1690 -60 1690 -40 {
lab=ha}
N 1690 -40 1690 -20 {
lab=ha}
N 1690 40 1690 60 {
lab=h1n}
N 1690 120 1690 140 {
lab=h1o}
N 1390 -105 1590 -105 {
lab=q}
N 1590 -200 1590 90 {
lab=q}
N 1590 -200 1650 -200 {
lab=q}
N 1590 90 1650 90 {
lab=q}
N 1470 -105 1470 -340 {
lab=q}
N 0 -340 100 -340 {
lab=q}
N 100 -340 1470 -340 {
lab=q}
N 100 -340 100 -160 {
lab=q}
N 1690 -40 2210 -40 {
lab=ha}
N 2310 -130 2310 -80 {
lab=H2m}
N 2310 -20 2310 20 {
lab=hb}
N 2310 20 2310 60 {
lab=hb}
N 2210 -160 2210 90 {
lab=ha}
N 2210 -160 2270 -160 {
lab=ha}
N 2210 90 2270 90 {
lab=ha}
N 2310 20 2470 20 {
lab=hb}
N 2570 -130 2570 -105 {
lab=hx}
N 2570 -105 2570 -80 {
lab=hx}
N 2570 -20 2570 60 {
lab=H3m}
N 2470 -160 2470 90 {
lab=hb}
N 2470 -160 2530 -160 {
lab=hb}
N 2470 90 2530 90 {
lab=hb}
N 2570 -105 2730 -105 {
lab=hx}
N 2830 -130 2830 -105 {
lab=hold}
N 2830 -105 2830 -80 {
lab=hold}
N 2830 -20 2830 60 {
lab=H4m}
N 2730 -160 2730 90 {
lab=hx}
N 2730 -160 2790 -160 {
lab=hx}
N 2730 90 2790 90 {
lab=hx}
N 2830 -105 2910 -105 {
lab=hold}
N 2910 -105 2910 340 {
lab=hold}
N 130 340 310 340 {
lab=hold}
N 310 340 2910 340 {
lab=hold}
N 3130 -90 3310 -90 {
lab=mon}
N 3310 -90 3470 -90 {
lab=mon}
N 3130 -130 3130 -90 {
lab=mon}
N 3130 -90 3130 -30 {
lab=mon}
N 3310 -130 3310 -90 {
lab=mon}
N 3130 30 3130 80 {
lab=mox}
N 430 20 430 -400 {
lab=d}
N 430 -400 3030 -400 {
lab=d}
N 3030 -400 3030 0 {
lab=d}
N 3030 0 3090 0 {
lab=d}
N 3030 -160 3090 -160 {
lab=d}
N 3530 -130 3530 -90 {
lab=mon}
N 3530 -90 3530 50 {
lab=mon}
N 3470 -90 3530 -90 {
lab=mon}
N 3570 -100 3570 -40 {
lab=moa}
N 3570 -40 3570 20 {
lab=moa}
N 3570 -40 3770 -40 {
lab=moa}
N 3870 -130 3870 -80 {
lab=ML1m}
N 3870 -20 3870 20 {
lab=mol}
N 3870 20 3870 60 {
lab=mol}
N 3770 -160 3770 90 {
lab=moa}
N 3770 -160 3830 -160 {
lab=moa}
N 3770 90 3830 90 {
lab=moa}
N 3870 20 4030 20 {
lab=mol}
N 4130 -130 4130 -80 {
lab=ML2m}
N 4130 -20 4130 20 {
lab=modout}
N 4130 20 4130 60 {
lab=modout}
N 4030 -160 4030 90 {
lab=mol}
N 4030 -160 4090 -160 {
lab=mol}
N 4030 90 4090 90 {
lab=mol}
N 4130 20 4290 20 {
lab=modout}
N 200 -190 200 -260 {
lab=vdd}
N 610 -190 610 -260 {
lab=vdd}
N 870 -190 870 -260 {
lab=vdd}
N 1130 -190 1130 -260 {
lab=vdd}
N 1390 -190 1390 -260 {
lab=vdd}
N 1690 -230 1690 -260 {
lab=vdd}
N 1870 -230 1870 -260 {
lab=vdd}
N 2050 -230 2050 -260 {
lab=vdd}
N 2310 -190 2310 -260 {
lab=vdd}
N 2570 -190 2570 -260 {
lab=vdd}
N 2830 -190 2830 -260 {
lab=vdd}
N 3130 -190 3130 -260 {
lab=vdd}
N 3310 -190 3310 -260 {
lab=vdd}
N 3570 -160 3570 -260 {
lab=vdd}
N 3870 -190 3870 -260 {
lab=vdd}
N 4130 -190 4130 -260 {
lab=vdd}
N 0 -260 200 -260 {
lab=vdd}
N 200 -260 610 -260 {
lab=vdd}
N 610 -260 870 -260 {
lab=vdd}
N 870 -260 1130 -260 {
lab=vdd}
N 1130 -260 1390 -260 {
lab=vdd}
N 1390 -260 1690 -260 {
lab=vdd}
N 1690 -260 1870 -260 {
lab=vdd}
N 1870 -260 2050 -260 {
lab=vdd}
N 2050 -260 2310 -260 {
lab=vdd}
N 2310 -260 2570 -260 {
lab=vdd}
N 2570 -260 2830 -260 {
lab=vdd}
N 2830 -260 3130 -260 {
lab=vdd}
N 3130 -260 3310 -260 {
lab=vdd}
N 3310 -260 3570 -260 {
lab=vdd}
N 3570 -260 3870 -260 {
lab=vdd}
N 3870 -260 4130 -260 {
lab=vdd}
N 4130 -260 4290 -260 {
lab=vdd}
N 200 120 200 260 {
lab=vss}
N 350 120 350 260 {
lab=vss}
N 610 120 610 260 {
lab=vss}
N 870 120 870 260 {
lab=vss}
N 1130 120 1130 260 {
lab=vss}
N 1390 120 1390 260 {
lab=vss}
N 1690 200 1690 260 {
lab=vss}
N 2310 120 2310 260 {
lab=vss}
N 2570 120 2570 260 {
lab=vss}
N 2830 120 2830 260 {
lab=vss}
N 3130 140 3130 260 {
lab=vss}
N 3570 80 3570 260 {
lab=vss}
N 3870 120 3870 260 {
lab=vss}
N 4130 120 4130 260 {
lab=vss}
N 0 260 200 260 {
lab=vss}
N 200 260 350 260 {
lab=vss}
N 350 260 610 260 {
lab=vss}
N 610 260 870 260 {
lab=vss}
N 870 260 1130 260 {
lab=vss}
N 1130 260 1390 260 {
lab=vss}
N 1390 260 1690 260 {
lab=vss}
N 1690 260 2310 260 {
lab=vss}
N 2310 260 2570 260 {
lab=vss}
N 2570 260 2830 260 {
lab=vss}
N 2830 260 3130 260 {
lab=vss}
N 3130 260 3570 260 {
lab=vss}
N 3570 260 3870 260 {
lab=vss}
N 3870 260 4130 260 {
lab=vss}
N 4130 260 4290 260 {
lab=vss}
C {devices/iopin.sym} 0 540 0 1 {name=p21
lab=ck}
C {devices/iopin.sym} 0 -340 0 1 {name=p10
lab=q}
C {devices/iopin.sym} 0 580 0 1 {name=p22
lab=p}
C {devices/iopin.sym} 0 620 0 1 {name=p23
lab=modin}
C {devices/iopin.sym} 4290 20 0 0 {name=p18
lab=modout}
C {devices/iopin.sym} 0 -260 0 1 {name=p19
lab=vdd}
C {devices/iopin.sym} 0 260 0 1 {name=p20
lab=vss}
C {sg13_lv_pmos3.sym} 180 -160 0 0 {name=Npq
l=0.13u
w=2u
ng=1
m=5
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 180 -50 0 0 {name=Nph
l=0.13u
w=2u
ng=1
m=5
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 180 90 0 0 {name=Nnq
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 330 90 0 0 {name=Nnh
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 590 -160 0 0 {name=S1pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 590 -50 0 0 {name=S1pc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 590 90 0 0 {name=S1ni
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 570 -50 0 0 {name=p1
sig_type=std_logic
lab=ck}
C {sg13_lv_pmos3.sym} 850 -160 0 0 {name=S2pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 850 -50 0 0 {name=S2pc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 850 90 0 0 {name=S2ni
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 830 -50 0 0 {name=p2
sig_type=std_logic
lab=ck}
C {sg13_lv_pmos3.sym} 1110 -160 0 0 {name=S3pi
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 1110 -50 0 0 {name=S3nc
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 1110 90 0 0 {name=S3ni
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 1090 -50 0 0 {name=p3
sig_type=std_logic
lab=ck}
C {sg13_lv_pmos3.sym} 1370 -160 0 0 {name=S4pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 1370 -50 0 0 {name=S4nc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 1370 90 0 0 {name=S4ni
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 1350 -50 0 0 {name=p4
sig_type=std_logic
lab=ck}
C {sg13_lv_pmos3.sym} 1670 -200 0 0 {name=H1pq
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 1850 -200 0 0 {name=H1pp
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 2030 -200 0 0 {name=H1pm
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 1670 -90 0 0 {name=H1pk
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 1670 10 0 0 {name=H1nm
l=0.13u
w=2u
ng=1
m=3
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 1670 90 0 0 {name=H1nq
l=0.13u
w=2u
ng=1
m=3
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 1670 170 0 0 {name=H1np
l=0.13u
w=2u
ng=1
m=3
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 1830 -200 0 0 {name=p5
sig_type=std_logic
lab=p}
C {devices/lab_pin.sym} 2010 -200 0 0 {name=p6
sig_type=std_logic
lab=modin}
C {devices/lab_pin.sym} 1650 -90 0 0 {name=p7
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 1650 10 0 0 {name=p8
sig_type=std_logic
lab=modin}
C {devices/lab_pin.sym} 1650 170 0 0 {name=p9
sig_type=std_logic
lab=p}
C {sg13_lv_pmos3.sym} 2290 -160 0 0 {name=H2pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 2290 -50 0 0 {name=H2pc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 2290 90 0 0 {name=H2ni
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 2270 -50 0 0 {name=p11
sig_type=std_logic
lab=ck}
C {sg13_lv_pmos3.sym} 2550 -160 0 0 {name=H3pi
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 2550 -50 0 0 {name=H3nc
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 2550 90 0 0 {name=H3ni
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 2530 -50 0 0 {name=p12
sig_type=std_logic
lab=ck}
C {sg13_lv_pmos3.sym} 2810 -160 0 0 {name=H4pi
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 2810 -50 0 0 {name=H4nc
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 2810 90 0 0 {name=H4ni
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 2790 -50 0 0 {name=p13
sig_type=std_logic
lab=ck}
C {sg13_lv_pmos3.sym} 3110 -160 0 0 {name=MOpd
l=0.13u
w=1.28u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 3290 -160 0 0 {name=MOpm
l=0.13u
w=1.28u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3110 0 0 0 {name=MOnd
l=0.13u
w=0.64u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 3110 110 0 0 {name=MOnm
l=0.13u
w=0.64u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3270 -160 0 0 {name=p14
sig_type=std_logic
lab=modin}
C {devices/lab_pin.sym} 3090 110 0 0 {name=p15
sig_type=std_logic
lab=modin}
C {sg13_lv_pmos3.sym} 3550 -130 0 0 {name=MOpi
l=0.13u
w=1.28u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3550 50 0 0 {name=MOni
l=0.13u
w=0.64u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 3850 -160 0 0 {name=ML1pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 3850 -50 0 0 {name=ML1pc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3850 90 0 0 {name=ML1ni
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3830 -50 0 0 {name=p16
sig_type=std_logic
lab=ck}
C {sg13_lv_pmos3.sym} 4110 -160 0 0 {name=ML2pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 4110 -50 0 0 {name=ML2pc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 4110 90 0 0 {name=ML2ni
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 4090 -50 0 0 {name=p17
sig_type=std_logic
lab=ck}
C {devices/lab_wire.sym} 200 -105 0 0 {name=w1
sig_type=std_logic
lab=nm}
C {devices/lab_wire.sym} 1730 -400 0 0 {name=w2
sig_type=std_logic
lab=d}
C {devices/lab_wire.sym} 1610 340 0 0 {name=w3
sig_type=std_logic
lab=hold}
C {devices/lab_wire.sym} 610 -105 0 0 {name=w4
sig_type=std_logic
lab=S1m}
C {devices/lab_wire.sym} 770 -35 0 0 {name=w5
sig_type=std_logic
lab=a}
C {devices/lab_wire.sym} 870 -105 0 0 {name=w6
sig_type=std_logic
lab=S2m}
C {devices/lab_wire.sym} 1030 -35 0 0 {name=w7
sig_type=std_logic
lab=bb}
C {devices/lab_wire.sym} 1290 -35 0 0 {name=w8
sig_type=std_logic
lab=x}
C {devices/lab_wire.sym} 1130 20 0 0 {name=w9
sig_type=std_logic
lab=S3m}
C {devices/lab_wire.sym} 1390 20 0 0 {name=w10
sig_type=std_logic
lab=S4m}
C {devices/lab_wire.sym} 1780 -150 0 0 {name=w11
sig_type=std_logic
lab=h1m}
C {devices/lab_wire.sym} 1950 -40 0 0 {name=w12
sig_type=std_logic
lab=ha}
C {devices/lab_wire.sym} 1690 50 0 0 {name=w13
sig_type=std_logic
lab=h1n}
C {devices/lab_wire.sym} 1690 130 0 0 {name=w14
sig_type=std_logic
lab=h1o}
C {devices/lab_wire.sym} 2310 -105 0 0 {name=w15
sig_type=std_logic
lab=H2m}
C {devices/lab_wire.sym} 2470 -35 0 0 {name=w16
sig_type=std_logic
lab=hb}
C {devices/lab_wire.sym} 2730 -35 0 0 {name=w17
sig_type=std_logic
lab=hx}
C {devices/lab_wire.sym} 2570 20 0 0 {name=w18
sig_type=std_logic
lab=H3m}
C {devices/lab_wire.sym} 2830 20 0 0 {name=w19
sig_type=std_logic
lab=H4m}
C {devices/lab_wire.sym} 3220 -90 0 0 {name=w20
sig_type=std_logic
lab=mon}
C {devices/lab_wire.sym} 3130 55 0 0 {name=w21
sig_type=std_logic
lab=mox}
C {devices/lab_wire.sym} 3770 -35 0 0 {name=w22
sig_type=std_logic
lab=moa}
C {devices/lab_wire.sym} 3870 -105 0 0 {name=w23
sig_type=std_logic
lab=ML1m}
C {devices/lab_wire.sym} 4030 -35 0 0 {name=w24
sig_type=std_logic
lab=mol}
C {devices/lab_wire.sym} 4130 -105 0 0 {name=w25
sig_type=std_logic
lab=ML2m}
