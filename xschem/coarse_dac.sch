v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {Diodes and filters: MD 14 units, R_f 100 kOhm + C_f 10 pF; MDB, base filter 1.5 MOhm + 10 pF; base 120 fingers} -60 290 0 0 0.35 0.35 {}
T {6-bit binary DAC: unit 4 x 2/5 um (1.7 uA); bit j: MBIT 4 x 2^j fingers, gate g_j switched to vbf (b_j high, SW) or ground (bn_j high, SN)} 1300 325 0 0 0.35 0.35 {}
T {coarse_dac: 6-bit coarse current DAC, base leg and bias filters} -120 -492 0 0 0.7 0.7 {}
T {Coarse current DAC, Matt's sizing (STATUS roadmap 1b; filters 2026-12-19). Sources: sim/pn/isf.py feed() with --rbl 462 --cbbm 10} -120 -412 0 0 0.3 0.3 {}
T {(diodes, filters, bits, base) and sim/dac/vbf_settling.py (the gate switches SW / SN, NMOS 1/0.13 um).} -120 -386 0 0 0.3 0.3 {}
T {PENDING: base 120 fingers as simulated; Matt chose 108 pending the ring + tap + DAC layout (STATUS roadmap 2).} -120 -360 0 0 0.3 0.3 {}
T {Interface: b0..b5 and their complements bn0..bn5 from the digital block (the complement source is not designed yet).} -120 -334 0 0 0.3 0.3 {}
T {MOS capacitors CF / CBB: NMOS 10/10 um, gate on the filtered node, source / drain / body to ground. vbf (the filtered} -120 -308 0 0 0.3 0.3 {}
T {unit-gate bias) reaches the six SW sources as a labelled bias line. MDUM: the layout's 28 end dummies (2/5 um, all on vss).} -120 -282 0 0 0.3 0.3 {}
T {Bodies: NMOS to vss, PMOS to vdd unless drawn (3-terminal symbols carry the body as a property).} -120 -256 0 0 0.3 0.3 {}
N 100 -150 100 -100 {
lab=vb}
N 100 -100 100 -60 {
lab=vb}
N 100 -60 100 -30 {
lab=vb}
N 100 -60 40 -60 {
lab=vb}
N 40 -60 40 0 {
lab=vb}
N 40 0 60 0 {
lab=vb}
N 100 -100 170 -100 {
lab=vb}
N 360 -30 360 -50 {
lab=vss}
N 360 -50 490 -50 {
lab=vss}
N 490 -50 490 260 {
lab=vss}
N 360 30 360 260 {
lab=vss}
N 230 -100 320 -100 {
lab=vbf}
N 320 -100 320 0 {
lab=vbf}
N 320 -100 320 -150 {
lab=vbf}
N 650 -150 650 -100 {
lab=vbb}
N 650 -100 650 -60 {
lab=vbb}
N 650 -60 650 -30 {
lab=vbb}
N 650 -60 590 -60 {
lab=vbb}
N 590 -60 590 0 {
lab=vbb}
N 590 0 610 0 {
lab=vbb}
N 650 -100 720 -100 {
lab=vbb}
N 910 -30 910 -50 {
lab=vss}
N 910 -50 1040 -50 {
lab=vss}
N 1040 -50 1040 260 {
lab=vss}
N 910 30 910 260 {
lab=vss}
N 780 -100 870 -100 {
lab=vbbf}
N 870 -100 870 0 {
lab=vbbf}
N 870 -100 1110 -100 {
lab=vbbf}
N 1110 -100 1110 0 {
lab=vbbf}
N 1150 -30 1150 -170 {
lab=vg}
N 1360 -20 1580 -20 {
lab=g0}
N 1580 -20 1720 -20 {
lab=g0}
N 1360 30 1360 -20 {
lab=g0}
N 1580 30 1580 -20 {
lab=g0}
N 1360 90 1360 130 {
lab=vbf}
N 1760 -50 1760 -170 {
lab=vg}
N 1960 -20 2180 -20 {
lab=g1}
N 2180 -20 2320 -20 {
lab=g1}
N 1960 30 1960 -20 {
lab=g1}
N 2180 30 2180 -20 {
lab=g1}
N 1960 90 1960 130 {
lab=vbf}
N 2360 -50 2360 -170 {
lab=vg}
N 2560 -20 2780 -20 {
lab=g2}
N 2780 -20 2920 -20 {
lab=g2}
N 2560 30 2560 -20 {
lab=g2}
N 2780 30 2780 -20 {
lab=g2}
N 2560 90 2560 130 {
lab=vbf}
N 2960 -50 2960 -170 {
lab=vg}
N 3160 -20 3380 -20 {
lab=g3}
N 3380 -20 3520 -20 {
lab=g3}
N 3160 30 3160 -20 {
lab=g3}
N 3380 30 3380 -20 {
lab=g3}
N 3160 90 3160 130 {
lab=vbf}
N 3560 -50 3560 -170 {
lab=vg}
N 3760 -20 3980 -20 {
lab=g4}
N 3980 -20 4120 -20 {
lab=g4}
N 3760 30 3760 -20 {
lab=g4}
N 3980 30 3980 -20 {
lab=g4}
N 3760 90 3760 130 {
lab=vbf}
N 4160 -50 4160 -170 {
lab=vg}
N 4360 -20 4580 -20 {
lab=g5}
N 4580 -20 4720 -20 {
lab=g5}
N 4360 30 4360 -20 {
lab=g5}
N 4580 30 4580 -20 {
lab=g5}
N 4360 90 4360 130 {
lab=vbf}
N 4760 -50 4760 -170 {
lab=vg}
N 1150 -170 1760 -170 {
lab=vg}
N 1760 -170 2360 -170 {
lab=vg}
N 2360 -170 2960 -170 {
lab=vg}
N 2960 -170 3560 -170 {
lab=vg}
N 3560 -170 4160 -170 {
lab=vg}
N 4160 -170 4760 -170 {
lab=vg}
N 4760 -170 4900 -170 {
lab=vg}
N 5200 -30 5200 -50 {
lab=vss}
N 5200 -50 5330 -50 {
lab=vss}
N 5330 -50 5330 260 {
lab=vss}
N 5200 30 5200 260 {
lab=vss}
N 5160 0 5160 260 {
lab=vss}
N 100 30 100 260 {
lab=vss}
N 650 30 650 260 {
lab=vss}
N 1150 30 1150 260 {
lab=vss}
N 1580 90 1580 260 {
lab=vss}
N 1760 10 1760 260 {
lab=vss}
N 2180 90 2180 260 {
lab=vss}
N 2360 10 2360 260 {
lab=vss}
N 2780 90 2780 260 {
lab=vss}
N 2960 10 2960 260 {
lab=vss}
N 3380 90 3380 260 {
lab=vss}
N 3560 10 3560 260 {
lab=vss}
N 3980 90 3980 260 {
lab=vss}
N 4160 10 4160 260 {
lab=vss}
N 4580 90 4580 260 {
lab=vss}
N 4760 10 4760 260 {
lab=vss}
N -60 260 100 260 {
lab=vss}
N 100 260 360 260 {
lab=vss}
N 360 260 490 260 {
lab=vss}
N 490 260 650 260 {
lab=vss}
N 650 260 910 260 {
lab=vss}
N 910 260 1040 260 {
lab=vss}
N 1040 260 1150 260 {
lab=vss}
N 1150 260 1580 260 {
lab=vss}
N 1580 260 1760 260 {
lab=vss}
N 1760 260 2180 260 {
lab=vss}
N 2180 260 2360 260 {
lab=vss}
N 2360 260 2780 260 {
lab=vss}
N 2780 260 2960 260 {
lab=vss}
N 2960 260 3380 260 {
lab=vss}
N 3380 260 3560 260 {
lab=vss}
N 3560 260 3980 260 {
lab=vss}
N 3980 260 4160 260 {
lab=vss}
N 4160 260 4580 260 {
lab=vss}
N 4580 260 4760 260 {
lab=vss}
N 4760 260 5160 260 {
lab=vss}
N 5160 260 5200 260 {
lab=vss}
N 5200 260 5330 260 {
lab=vss}
C {devices/iopin.sym} -60 260 0 1 {name=p23
lab=vss}
C {devices/iopin.sym} 100 -150 0 1 {name=p1
lab=vb}
C {devices/iopin.sym} 650 -150 0 1 {name=p3
lab=vbb}
C {devices/iopin.sym} 4900 -170 0 0 {name=p22
lab=vg}
C {devices/iopin.sym} 1320 60 0 1 {name=p4
lab=b0}
C {devices/iopin.sym} 1920 60 0 1 {name=p7
lab=b1}
C {devices/iopin.sym} 2520 60 0 1 {name=p10
lab=b2}
C {devices/iopin.sym} 3120 60 0 1 {name=p13
lab=b3}
C {devices/iopin.sym} 3720 60 0 1 {name=p16
lab=b4}
C {devices/iopin.sym} 4320 60 0 1 {name=p19
lab=b5}
C {devices/iopin.sym} 1540 60 0 1 {name=p5
lab=bn0}
C {devices/iopin.sym} 2140 60 0 1 {name=p8
lab=bn1}
C {devices/iopin.sym} 2740 60 0 1 {name=p11
lab=bn2}
C {devices/iopin.sym} 3340 60 0 1 {name=p14
lab=bn3}
C {devices/iopin.sym} 3940 60 0 1 {name=p17
lab=bn4}
C {devices/iopin.sym} 4540 60 0 1 {name=p20
lab=bn5}
C {sg13_lv_nmos3.sym} 80 0 0 0 {name=MD
l=5u
w=2u
ng=1
m=56
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13g2_pr/rhigh.sym} 200 -100 3 0 {name=RF
w=0.5e-6
l=31e-6
model=rhigh
body=vss
spiceprefix=X
b=0
m=1}
C {sg13_lv_nmos3.sym} 340 0 0 0 {name=CF
l=10u
w=10u
ng=1
m=11
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 320 -150 0 1 {name=p2
sig_type=std_logic
lab=vbf}
C {sg13_lv_nmos3.sym} 630 0 0 0 {name=MDB
l=2u
w=2u
ng=1
m=18
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13g2_pr/rhigh.sym} 750 -100 3 0 {name=RB
w=0.5e-6
l=462e-6
model=rhigh
body=vss
spiceprefix=X
b=0
m=1}
C {sg13_lv_nmos3.sym} 890 0 0 0 {name=CBB
l=10u
w=10u
ng=1
m=10
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 1130 0 0 0 {name=MBASE
l=2u
w=2u
ng=1
m=120
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 1340 60 0 0 {name=SW0
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 1560 60 0 0 {name=SN0
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 1740 -20 0 0 {name=MBIT0
l=5u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 1360 130 0 1 {name=p6
sig_type=std_logic
lab=vbf}
C {sg13_lv_nmos3.sym} 1940 60 0 0 {name=SW1
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 2160 60 0 0 {name=SN1
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 2340 -20 0 0 {name=MBIT1
l=5u
w=2u
ng=1
m=8
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 1960 130 0 1 {name=p9
sig_type=std_logic
lab=vbf}
C {sg13_lv_nmos3.sym} 2540 60 0 0 {name=SW2
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 2760 60 0 0 {name=SN2
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 2940 -20 0 0 {name=MBIT2
l=5u
w=2u
ng=1
m=16
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 2560 130 0 1 {name=p12
sig_type=std_logic
lab=vbf}
C {sg13_lv_nmos3.sym} 3140 60 0 0 {name=SW3
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 3360 60 0 0 {name=SN3
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 3540 -20 0 0 {name=MBIT3
l=5u
w=2u
ng=1
m=32
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3160 130 0 1 {name=p15
sig_type=std_logic
lab=vbf}
C {sg13_lv_nmos3.sym} 3740 60 0 0 {name=SW4
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 3960 60 0 0 {name=SN4
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 4140 -20 0 0 {name=MBIT4
l=5u
w=2u
ng=1
m=64
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3760 130 0 1 {name=p18
sig_type=std_logic
lab=vbf}
C {sg13_lv_nmos3.sym} 4340 60 0 0 {name=SW5
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 4560 60 0 0 {name=SN5
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 4740 -20 0 0 {name=MBIT5
l=5u
w=2u
ng=1
m=128
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 4360 130 0 1 {name=p21
sig_type=std_logic
lab=vbf}
C {sg13_lv_nmos3.sym} 5180 0 0 0 {name=MDUM
l=5u
w=2u
ng=1
m=28
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_wire.sym} 990 -100 0 0 {name=w1
sig_type=std_logic
lab=vbbf}
C {devices/lab_wire.sym} 1470 -20 0 0 {name=w2
sig_type=std_logic
lab=g0}
C {devices/lab_wire.sym} 2070 -20 0 0 {name=w3
sig_type=std_logic
lab=g1}
C {devices/lab_wire.sym} 2670 -20 0 0 {name=w4
sig_type=std_logic
lab=g2}
C {devices/lab_wire.sym} 3270 -20 0 0 {name=w5
sig_type=std_logic
lab=g3}
C {devices/lab_wire.sym} 3870 -20 0 0 {name=w6
sig_type=std_logic
lab=g4}
C {devices/lab_wire.sym} 4470 -20 0 0 {name=w7
sig_type=std_logic
lab=g5}
