v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
B 4 -20 -61 1530 724 {dash=4 fill=false}
B 4 -20 809 1530 1354 {dash=4 fill=false}
T {ring_vco: current-fed ring oscillator + clock tap} 0 -260 0 0 0.8 0.8 {}
T {Ring VCO and clock buffer, Matt's sizing. Sources: sim/div/clkbuf.py --newcell --s4 1.15 (ring as sim/bias/biaslib.py RING).} 0 -190 0 0 0.32 0.32 {}
T {Cw1-5 (2 fF per node) and Cvg (100 fF) are the benches' wiring estimates, not devices: delete them for LVS.} 0 -164 0 0 0.32 0.32 {}
T {B4a is the 15 % wider last inverter (Matt, 2026-12-25): 9.2 / 18.4 um, simulated as m = 4.6 / 9.2 fingers of 2 um.} 0 -138 0 0 0.32 0.32 {}
T {Ring layout: layout/gen/ring5.py (PMOS folded into 2 fingers there).} 0 -112 0 0 0.32 0.32 {}
T {pins} -200 -46 0 0 0.35 0.35 {}
T {5-stage ring, NMOS 2.5/0.13, PMOS 5/0.13 um, sources on vg (current fed); Cw / Cvg: wiring estimates} 0 -46 0 0 0.45 0.45 {}
T {Clock tap: 9 fF + self-biased S1 (rhigh 0.5 x 24 um), S2, S3, S4a (x1.15) to the divider, S4b to the /4} 0 824 0 0 0.45 0.45 {}
N 90 54 90 34 {}
N 90 114 90 134 {}
N 90 84 90 54 {}
N 340 54 340 34 {}
N 340 114 340 134 {}
N 340 84 346 84 {}
N 346 84 346 159 {}
N 346 159 360 159 {}
N 570 54 570 34 {}
N 570 114 570 134 {}
N 840 54 840 34 {}
N 840 114 840 134 {}
N 840 84 840 54 {}
N 1090 54 1090 34 {}
N 1090 114 1090 134 {}
N 1090 84 1096 84 {}
N 1096 84 1096 159 {}
N 1096 159 1110 159 {}
N 1320 54 1320 34 {}
N 1320 114 1320 134 {}
N 90 294 90 274 {}
N 90 354 90 374 {}
N 90 324 90 294 {}
N 340 294 340 274 {}
N 340 354 340 374 {}
N 340 324 346 324 {}
N 346 324 346 399 {}
N 346 399 360 399 {}
N 570 294 570 274 {}
N 570 354 570 374 {}
N 840 294 840 274 {}
N 840 354 840 374 {}
N 840 324 840 294 {}
N 1090 294 1090 274 {}
N 1090 354 1090 374 {}
N 1090 324 1096 324 {}
N 1096 324 1096 399 {}
N 1096 399 1110 399 {}
N 1320 294 1320 274 {}
N 1320 354 1320 374 {}
N 90 534 90 514 {}
N 90 594 90 614 {}
N 90 564 90 534 {}
N 340 534 340 514 {}
N 340 594 340 614 {}
N 340 564 346 564 {}
N 346 564 346 639 {}
N 346 639 360 639 {}
N 570 534 570 514 {}
N 570 594 570 614 {}
N 820 534 820 514 {}
N 820 594 820 614 {}
N 70 924 70 904 {}
N 70 984 70 1004 {}
N 320 924 320 904 {}
N 320 984 320 1004 {}
N 590 924 590 904 {}
N 590 984 590 1004 {}
N 590 954 590 924 {}
N 840 924 840 904 {}
N 840 984 840 1004 {}
N 840 954 840 984 {}
N 1090 924 1090 904 {}
N 1090 984 1090 1004 {}
N 1090 954 1090 924 {}
N 1340 924 1340 904 {}
N 1340 984 1340 1004 {}
N 1340 954 1340 984 {}
N 90 1164 90 1144 {}
N 90 1224 90 1244 {}
N 90 1194 90 1164 {}
N 340 1164 340 1144 {}
N 340 1224 340 1244 {}
N 340 1194 340 1224 {}
N 590 1164 590 1144 {}
N 590 1224 590 1244 {}
N 590 1194 590 1164 {}
N 840 1164 840 1144 {}
N 840 1224 840 1244 {}
N 840 1194 840 1224 {}
N 1090 1164 1090 1144 {}
N 1090 1224 1090 1244 {}
N 1090 1194 1090 1164 {}
N 1340 1164 1340 1144 {}
N 1340 1224 1340 1244 {}
N 1340 1194 1340 1224 {}
C {devices/iopin.sym} -120 -6 0 1 {name=p1
lab=vdd}
C {devices/iopin.sym} -120 24 0 1 {name=p2
lab=vss}
C {devices/iopin.sym} -120 54 0 1 {name=p3
lab=vg}
C {devices/iopin.sym} -120 84 0 1 {name=p4
lab=ck}
C {devices/iopin.sym} -120 114 0 1 {name=p5
lab=ck4}
C {sg13g2_pr/sg13_lv_pmos.sym} 70 84 0 0 {name=MP1
l=0.13u
w=5u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 84 0 0 {name=p6
sig_type=std_logic
lab=n1}
C {devices/lab_pin.sym} 90 34 0 0 {name=p7
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 90 134 0 1 {name=p8
sig_type=std_logic
lab=n2}
C {sg13g2_pr/sg13_lv_nmos.sym} 320 84 0 0 {name=MN1
l=0.13u
w=2.5u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 84 0 0 {name=p9
sig_type=std_logic
lab=n1}
C {devices/lab_pin.sym} 340 34 0 1 {name=p10
sig_type=std_logic
lab=n2}
C {devices/lab_pin.sym} 340 134 0 0 {name=p11
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 360 159 0 1 {name=p12
sig_type=std_logic
lab=vss}
C {devices/capa.sym} 570 84 0 0 {name=Cw1
value=2f
m=1}
C {devices/lab_pin.sym} 570 34 0 1 {name=p13
sig_type=std_logic
lab=n2}
C {devices/lab_pin.sym} 570 134 0 1 {name=p14
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 820 84 0 0 {name=MP2
l=0.13u
w=5u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 84 0 0 {name=p15
sig_type=std_logic
lab=n2}
C {devices/lab_pin.sym} 840 34 0 0 {name=p16
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 840 134 0 1 {name=p17
sig_type=std_logic
lab=n3}
C {sg13g2_pr/sg13_lv_nmos.sym} 1070 84 0 0 {name=MN2
l=0.13u
w=2.5u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 84 0 0 {name=p18
sig_type=std_logic
lab=n2}
C {devices/lab_pin.sym} 1090 34 0 1 {name=p19
sig_type=std_logic
lab=n3}
C {devices/lab_pin.sym} 1090 134 0 0 {name=p20
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 1110 159 0 1 {name=p21
sig_type=std_logic
lab=vss}
C {devices/capa.sym} 1320 84 0 0 {name=Cw2
value=2f
m=1}
C {devices/lab_pin.sym} 1320 34 0 1 {name=p22
sig_type=std_logic
lab=n3}
C {devices/lab_pin.sym} 1320 134 0 1 {name=p23
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 70 324 0 0 {name=MP3
l=0.13u
w=5u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 324 0 0 {name=p24
sig_type=std_logic
lab=n3}
C {devices/lab_pin.sym} 90 274 0 0 {name=p25
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 90 374 0 1 {name=p26
sig_type=std_logic
lab=n4}
C {sg13g2_pr/sg13_lv_nmos.sym} 320 324 0 0 {name=MN3
l=0.13u
w=2.5u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 324 0 0 {name=p27
sig_type=std_logic
lab=n3}
C {devices/lab_pin.sym} 340 274 0 1 {name=p28
sig_type=std_logic
lab=n4}
C {devices/lab_pin.sym} 340 374 0 0 {name=p29
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 360 399 0 1 {name=p30
sig_type=std_logic
lab=vss}
C {devices/capa.sym} 570 324 0 0 {name=Cw3
value=2f
m=1}
C {devices/lab_pin.sym} 570 274 0 1 {name=p31
sig_type=std_logic
lab=n4}
C {devices/lab_pin.sym} 570 374 0 1 {name=p32
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 820 324 0 0 {name=MP4
l=0.13u
w=5u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 324 0 0 {name=p33
sig_type=std_logic
lab=n4}
C {devices/lab_pin.sym} 840 274 0 0 {name=p34
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 840 374 0 1 {name=p35
sig_type=std_logic
lab=n5}
C {sg13g2_pr/sg13_lv_nmos.sym} 1070 324 0 0 {name=MN4
l=0.13u
w=2.5u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 324 0 0 {name=p36
sig_type=std_logic
lab=n4}
C {devices/lab_pin.sym} 1090 274 0 1 {name=p37
sig_type=std_logic
lab=n5}
C {devices/lab_pin.sym} 1090 374 0 0 {name=p38
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 1110 399 0 1 {name=p39
sig_type=std_logic
lab=vss}
C {devices/capa.sym} 1320 324 0 0 {name=Cw4
value=2f
m=1}
C {devices/lab_pin.sym} 1320 274 0 1 {name=p40
sig_type=std_logic
lab=n5}
C {devices/lab_pin.sym} 1320 374 0 1 {name=p41
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 70 564 0 0 {name=MP5
l=0.13u
w=5u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 564 0 0 {name=p42
sig_type=std_logic
lab=n5}
C {devices/lab_pin.sym} 90 514 0 0 {name=p43
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 90 614 0 1 {name=p44
sig_type=std_logic
lab=n1}
C {sg13g2_pr/sg13_lv_nmos.sym} 320 564 0 0 {name=MN5
l=0.13u
w=2.5u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 564 0 0 {name=p45
sig_type=std_logic
lab=n5}
C {devices/lab_pin.sym} 340 514 0 1 {name=p46
sig_type=std_logic
lab=n1}
C {devices/lab_pin.sym} 340 614 0 0 {name=p47
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 360 639 0 1 {name=p48
sig_type=std_logic
lab=vss}
C {devices/capa.sym} 570 564 0 0 {name=Cw5
value=2f
m=1}
C {devices/lab_pin.sym} 570 514 0 1 {name=p49
sig_type=std_logic
lab=n1}
C {devices/lab_pin.sym} 570 614 0 1 {name=p50
sig_type=std_logic
lab=vss}
C {devices/capa.sym} 820 564 0 0 {name=Cvg
value=100f
m=1}
C {devices/lab_pin.sym} 820 514 0 1 {name=p51
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 820 614 0 1 {name=p52
sig_type=std_logic
lab=vss}
C {devices/capa.sym} 70 954 0 0 {name=Cc
value=9f
m=1}
C {devices/lab_pin.sym} 70 904 0 1 {name=p53
sig_type=std_logic
lab=n1}
C {devices/lab_pin.sym} 70 1004 0 1 {name=p54
sig_type=std_logic
lab=g1}
C {sg13g2_pr/rhigh.sym} 320 954 0 0 {name=RFB
w=0.5e-6
l=24e-6
model=rhigh
body=vss
spiceprefix=X
b=0
m=1}
C {devices/lab_pin.sym} 320 904 0 1 {name=p55
sig_type=std_logic
lab=g1}
C {devices/lab_pin.sym} 320 1004 0 1 {name=p56
sig_type=std_logic
lab=o1}
C {sg13g2_pr/sg13_lv_pmos.sym} 570 954 0 0 {name=B1p
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 954 0 0 {name=p57
sig_type=std_logic
lab=g1}
C {devices/lab_pin.sym} 590 904 0 0 {name=p58
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 590 1004 0 1 {name=p59
sig_type=std_logic
lab=o1}
C {sg13g2_pr/sg13_lv_nmos.sym} 820 954 0 0 {name=B1n
l=0.13u
w=0.5u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 954 0 0 {name=p60
sig_type=std_logic
lab=g1}
C {devices/lab_pin.sym} 840 904 0 1 {name=p61
sig_type=std_logic
lab=o1}
C {devices/lab_pin.sym} 840 1004 0 0 {name=p62
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 1070 954 0 0 {name=B2p
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 954 0 0 {name=p63
sig_type=std_logic
lab=o1}
C {devices/lab_pin.sym} 1090 904 0 0 {name=p64
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1090 1004 0 1 {name=p65
sig_type=std_logic
lab=o2}
C {sg13g2_pr/sg13_lv_nmos.sym} 1320 954 0 0 {name=B2n
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 954 0 0 {name=p66
sig_type=std_logic
lab=o1}
C {devices/lab_pin.sym} 1340 904 0 1 {name=p67
sig_type=std_logic
lab=o2}
C {devices/lab_pin.sym} 1340 1004 0 0 {name=p68
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 70 1194 0 0 {name=B3p
l=0.13u
w=2u
ng=1
m=8
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 1194 0 0 {name=p69
sig_type=std_logic
lab=o2}
C {devices/lab_pin.sym} 90 1144 0 0 {name=p70
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 90 1244 0 1 {name=p71
sig_type=std_logic
lab=o3}
C {sg13g2_pr/sg13_lv_nmos.sym} 320 1194 0 0 {name=B3n
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 1194 0 0 {name=p72
sig_type=std_logic
lab=o2}
C {devices/lab_pin.sym} 340 1144 0 1 {name=p73
sig_type=std_logic
lab=o3}
C {devices/lab_pin.sym} 340 1244 0 0 {name=p74
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 570 1194 0 0 {name=B4ap
l=0.13u
w=2u
ng=1
m=9.2
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 1194 0 0 {name=p75
sig_type=std_logic
lab=o3}
C {devices/lab_pin.sym} 590 1144 0 0 {name=p76
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 590 1244 0 1 {name=p77
sig_type=std_logic
lab=ck}
C {sg13g2_pr/sg13_lv_nmos.sym} 820 1194 0 0 {name=B4an
l=0.13u
w=2u
ng=1
m=4.6
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 1194 0 0 {name=p78
sig_type=std_logic
lab=o3}
C {devices/lab_pin.sym} 840 1144 0 1 {name=p79
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 840 1244 0 0 {name=p80
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 1070 1194 0 0 {name=B4bp
l=0.13u
w=2u
ng=1
m=8
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 1194 0 0 {name=p81
sig_type=std_logic
lab=o3}
C {devices/lab_pin.sym} 1090 1144 0 0 {name=p82
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1090 1244 0 1 {name=p83
sig_type=std_logic
lab=ck4}
C {sg13g2_pr/sg13_lv_nmos.sym} 1320 1194 0 0 {name=B4bn
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 1194 0 0 {name=p84
sig_type=std_logic
lab=o3}
C {devices/lab_pin.sym} 1340 1144 0 1 {name=p85
sig_type=std_logic
lab=ck4}
C {devices/lab_pin.sym} 1340 1244 0 0 {name=p86
sig_type=std_logic
lab=vss}
