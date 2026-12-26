v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
B 4 -20 -35 1515 510 {dash=4 fill=false}
B 4 -20 595 1530 1380 {dash=4 fill=false}
T {coarse_dac: 6-bit coarse current DAC, base leg and bias filters} 0 -260 0 0 0.8 0.8 {}
T {Coarse current DAC, Matt's sizing (STATUS roadmap 1b; filters 2026-12-19). Sources: sim/pn/isf.py feed() with --rbl 462 --cbbm 10} 0 -190 0 0 0.32 0.32 {}
T {(diodes, filters, bits, base) and sim/dac/vbf_settling.py (the gate switches SW / SN, NMOS 1/0.13 um).} 0 -164 0 0 0.32 0.32 {}
T {PENDING: base 120 fingers as simulated; Matt chose 108 pending the ring + tap + DAC layout (STATUS roadmap 2).} 0 -138 0 0 0.32 0.32 {}
T {Interface: b0..b5 and their complements bn0..bn5 from the digital block (the complement source is not designed yet).} 0 -112 0 0 0.32 0.32 {}
T {MOS capacitors CF / CBB: NMOS 10/10 um, gate on the filtered node, source / drain / body to ground.} 0 -86 0 0 0.32 0.32 {}
T {pins} -200 -20 0 0 0.35 0.35 {}
T {Diodes and filters: MD 14 units, R_f 100 kOhm + C_f 10 pF; MDB, base filter 1.5 MOhm + 10 pF; base 120 fingers} 0 -20 0 0 0.45 0.45 {}
T {6-bit binary DAC: unit 4 x 2/5 um (1.7 uA); gate switched to vbf (b high) or ground (bn high)} 0 610 0 0 0.45 0.45 {}
N 90 80 90 60 {}
N 90 140 90 160 {}
N 90 110 90 140 {}
N 320 80 320 60 {}
N 320 140 320 160 {}
N 590 80 590 60 {}
N 590 140 590 160 {}
N 590 110 590 140 {}
N 840 80 840 60 {}
N 840 140 840 160 {}
N 840 110 840 140 {}
N 70 320 70 300 {}
N 70 380 70 400 {}
N 340 320 340 300 {}
N 340 380 340 400 {}
N 340 350 340 380 {}
N 590 320 590 300 {}
N 590 380 590 400 {}
N 590 350 590 380 {}
N 90 710 90 690 {}
N 90 770 90 790 {}
N 90 740 96 740 {}
N 96 740 96 815 {}
N 96 815 110 815 {}
N 340 710 340 690 {}
N 340 770 340 790 {}
N 340 740 340 770 {}
N 590 710 590 690 {}
N 590 770 590 790 {}
N 590 740 590 770 {}
N 840 710 840 690 {}
N 840 770 840 790 {}
N 840 740 846 740 {}
N 846 740 846 815 {}
N 846 815 860 815 {}
N 1090 710 1090 690 {}
N 1090 770 1090 790 {}
N 1090 740 1090 770 {}
N 1340 710 1340 690 {}
N 1340 770 1340 790 {}
N 1340 740 1340 770 {}
N 90 950 90 930 {}
N 90 1010 90 1030 {}
N 90 980 96 980 {}
N 96 980 96 1055 {}
N 96 1055 110 1055 {}
N 340 950 340 930 {}
N 340 1010 340 1030 {}
N 340 980 340 1010 {}
N 590 950 590 930 {}
N 590 1010 590 1030 {}
N 590 980 590 1010 {}
N 840 950 840 930 {}
N 840 1010 840 1030 {}
N 840 980 846 980 {}
N 846 980 846 1055 {}
N 846 1055 860 1055 {}
N 1090 950 1090 930 {}
N 1090 1010 1090 1030 {}
N 1090 980 1090 1010 {}
N 1340 950 1340 930 {}
N 1340 1010 1340 1030 {}
N 1340 980 1340 1010 {}
N 90 1190 90 1170 {}
N 90 1250 90 1270 {}
N 90 1220 96 1220 {}
N 96 1220 96 1295 {}
N 96 1295 110 1295 {}
N 340 1190 340 1170 {}
N 340 1250 340 1270 {}
N 340 1220 340 1250 {}
N 590 1190 590 1170 {}
N 590 1250 590 1270 {}
N 590 1220 590 1250 {}
N 840 1190 840 1170 {}
N 840 1250 840 1270 {}
N 840 1220 846 1220 {}
N 846 1220 846 1295 {}
N 846 1295 860 1295 {}
N 1090 1190 1090 1170 {}
N 1090 1250 1090 1270 {}
N 1090 1220 1090 1250 {}
N 1340 1190 1340 1170 {}
N 1340 1250 1340 1270 {}
N 1340 1220 1340 1250 {}
C {devices/iopin.sym} -120 20 0 1 {name=p1
lab=vss}
C {devices/iopin.sym} -120 50 0 1 {name=p2
lab=vb}
C {devices/iopin.sym} -120 80 0 1 {name=p3
lab=vbb}
C {devices/iopin.sym} -120 110 0 1 {name=p4
lab=vg}
C {devices/iopin.sym} -120 140 0 1 {name=p5
lab=b0}
C {devices/iopin.sym} -120 170 0 1 {name=p6
lab=b1}
C {devices/iopin.sym} -120 200 0 1 {name=p7
lab=b2}
C {devices/iopin.sym} -120 230 0 1 {name=p8
lab=b3}
C {devices/iopin.sym} -120 260 0 1 {name=p9
lab=b4}
C {devices/iopin.sym} -120 290 0 1 {name=p10
lab=b5}
C {devices/iopin.sym} -120 320 0 1 {name=p11
lab=bn0}
C {devices/iopin.sym} -120 350 0 1 {name=p12
lab=bn1}
C {devices/iopin.sym} -120 380 0 1 {name=p13
lab=bn2}
C {devices/iopin.sym} -120 410 0 1 {name=p14
lab=bn3}
C {devices/iopin.sym} -120 440 0 1 {name=p15
lab=bn4}
C {devices/iopin.sym} -120 470 0 1 {name=p16
lab=bn5}
C {sg13g2_pr/sg13_lv_nmos.sym} 70 110 0 0 {name=MD
l=5u
w=2u
ng=1
m=56
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 110 0 0 {name=p17
sig_type=std_logic
lab=vb}
C {devices/lab_pin.sym} 90 60 0 1 {name=p18
sig_type=std_logic
lab=vb}
C {devices/lab_pin.sym} 90 160 0 0 {name=p19
sig_type=std_logic
lab=vss}
C {sg13g2_pr/rhigh.sym} 320 110 0 0 {name=RF
w=0.5e-6
l=31e-6
model=rhigh
body=vss
spiceprefix=X
b=0
m=1}
C {devices/lab_pin.sym} 320 60 0 1 {name=p20
sig_type=std_logic
lab=vb}
C {devices/lab_pin.sym} 320 160 0 1 {name=p21
sig_type=std_logic
lab=vbf}
C {sg13g2_pr/sg13_lv_nmos.sym} 570 110 0 0 {name=CF
l=10u
w=10u
ng=1
m=11
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 110 0 0 {name=p22
sig_type=std_logic
lab=vbf}
C {devices/lab_pin.sym} 590 60 0 1 {name=p23
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 590 160 0 0 {name=p24
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 820 110 0 0 {name=MDB
l=2u
w=2u
ng=1
m=18
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 110 0 0 {name=p25
sig_type=std_logic
lab=vbb}
C {devices/lab_pin.sym} 840 60 0 1 {name=p26
sig_type=std_logic
lab=vbb}
C {devices/lab_pin.sym} 840 160 0 0 {name=p27
sig_type=std_logic
lab=vss}
C {sg13g2_pr/rhigh.sym} 70 350 0 0 {name=RB
w=0.5e-6
l=462e-6
model=rhigh
body=vss
spiceprefix=X
b=0
m=1}
C {devices/lab_pin.sym} 70 300 0 1 {name=p28
sig_type=std_logic
lab=vbb}
C {devices/lab_pin.sym} 70 400 0 1 {name=p29
sig_type=std_logic
lab=vbbf}
C {sg13g2_pr/sg13_lv_nmos.sym} 320 350 0 0 {name=CBB
l=10u
w=10u
ng=1
m=10
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 350 0 0 {name=p30
sig_type=std_logic
lab=vbbf}
C {devices/lab_pin.sym} 340 300 0 1 {name=p31
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 340 400 0 0 {name=p32
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 570 350 0 0 {name=MBASE
l=2u
w=2u
ng=1
m=120
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 350 0 0 {name=p33
sig_type=std_logic
lab=vbbf}
C {devices/lab_pin.sym} 590 300 0 1 {name=p34
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 590 400 0 0 {name=p35
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 70 740 0 0 {name=SW0
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 740 0 0 {name=p36
sig_type=std_logic
lab=b0}
C {devices/lab_pin.sym} 90 690 0 1 {name=p37
sig_type=std_logic
lab=g0}
C {devices/lab_pin.sym} 90 790 0 0 {name=p38
sig_type=std_logic
lab=vbf}
C {devices/lab_pin.sym} 110 815 0 1 {name=p39
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 320 740 0 0 {name=SN0
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 740 0 0 {name=p40
sig_type=std_logic
lab=bn0}
C {devices/lab_pin.sym} 340 690 0 1 {name=p41
sig_type=std_logic
lab=g0}
C {devices/lab_pin.sym} 340 790 0 0 {name=p42
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 570 740 0 0 {name=MBIT0
l=5u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 740 0 0 {name=p43
sig_type=std_logic
lab=g0}
C {devices/lab_pin.sym} 590 690 0 1 {name=p44
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 590 790 0 0 {name=p45
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 820 740 0 0 {name=SW1
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 740 0 0 {name=p46
sig_type=std_logic
lab=b1}
C {devices/lab_pin.sym} 840 690 0 1 {name=p47
sig_type=std_logic
lab=g1}
C {devices/lab_pin.sym} 840 790 0 0 {name=p48
sig_type=std_logic
lab=vbf}
C {devices/lab_pin.sym} 860 815 0 1 {name=p49
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 1070 740 0 0 {name=SN1
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 740 0 0 {name=p50
sig_type=std_logic
lab=bn1}
C {devices/lab_pin.sym} 1090 690 0 1 {name=p51
sig_type=std_logic
lab=g1}
C {devices/lab_pin.sym} 1090 790 0 0 {name=p52
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 1320 740 0 0 {name=MBIT1
l=5u
w=2u
ng=1
m=8
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 740 0 0 {name=p53
sig_type=std_logic
lab=g1}
C {devices/lab_pin.sym} 1340 690 0 1 {name=p54
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 1340 790 0 0 {name=p55
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 70 980 0 0 {name=SW2
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 980 0 0 {name=p56
sig_type=std_logic
lab=b2}
C {devices/lab_pin.sym} 90 930 0 1 {name=p57
sig_type=std_logic
lab=g2}
C {devices/lab_pin.sym} 90 1030 0 0 {name=p58
sig_type=std_logic
lab=vbf}
C {devices/lab_pin.sym} 110 1055 0 1 {name=p59
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 320 980 0 0 {name=SN2
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 980 0 0 {name=p60
sig_type=std_logic
lab=bn2}
C {devices/lab_pin.sym} 340 930 0 1 {name=p61
sig_type=std_logic
lab=g2}
C {devices/lab_pin.sym} 340 1030 0 0 {name=p62
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 570 980 0 0 {name=MBIT2
l=5u
w=2u
ng=1
m=16
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 980 0 0 {name=p63
sig_type=std_logic
lab=g2}
C {devices/lab_pin.sym} 590 930 0 1 {name=p64
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 590 1030 0 0 {name=p65
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 820 980 0 0 {name=SW3
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 980 0 0 {name=p66
sig_type=std_logic
lab=b3}
C {devices/lab_pin.sym} 840 930 0 1 {name=p67
sig_type=std_logic
lab=g3}
C {devices/lab_pin.sym} 840 1030 0 0 {name=p68
sig_type=std_logic
lab=vbf}
C {devices/lab_pin.sym} 860 1055 0 1 {name=p69
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 1070 980 0 0 {name=SN3
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 980 0 0 {name=p70
sig_type=std_logic
lab=bn3}
C {devices/lab_pin.sym} 1090 930 0 1 {name=p71
sig_type=std_logic
lab=g3}
C {devices/lab_pin.sym} 1090 1030 0 0 {name=p72
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 1320 980 0 0 {name=MBIT3
l=5u
w=2u
ng=1
m=32
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 980 0 0 {name=p73
sig_type=std_logic
lab=g3}
C {devices/lab_pin.sym} 1340 930 0 1 {name=p74
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 1340 1030 0 0 {name=p75
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 70 1220 0 0 {name=SW4
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 1220 0 0 {name=p76
sig_type=std_logic
lab=b4}
C {devices/lab_pin.sym} 90 1170 0 1 {name=p77
sig_type=std_logic
lab=g4}
C {devices/lab_pin.sym} 90 1270 0 0 {name=p78
sig_type=std_logic
lab=vbf}
C {devices/lab_pin.sym} 110 1295 0 1 {name=p79
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 320 1220 0 0 {name=SN4
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 1220 0 0 {name=p80
sig_type=std_logic
lab=bn4}
C {devices/lab_pin.sym} 340 1170 0 1 {name=p81
sig_type=std_logic
lab=g4}
C {devices/lab_pin.sym} 340 1270 0 0 {name=p82
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 570 1220 0 0 {name=MBIT4
l=5u
w=2u
ng=1
m=64
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 1220 0 0 {name=p83
sig_type=std_logic
lab=g4}
C {devices/lab_pin.sym} 590 1170 0 1 {name=p84
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 590 1270 0 0 {name=p85
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 820 1220 0 0 {name=SW5
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 1220 0 0 {name=p86
sig_type=std_logic
lab=b5}
C {devices/lab_pin.sym} 840 1170 0 1 {name=p87
sig_type=std_logic
lab=g5}
C {devices/lab_pin.sym} 840 1270 0 0 {name=p88
sig_type=std_logic
lab=vbf}
C {devices/lab_pin.sym} 860 1295 0 1 {name=p89
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 1070 1220 0 0 {name=SN5
l=0.13u
w=1u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 1220 0 0 {name=p90
sig_type=std_logic
lab=bn5}
C {devices/lab_pin.sym} 1090 1170 0 1 {name=p91
sig_type=std_logic
lab=g5}
C {devices/lab_pin.sym} 1090 1270 0 0 {name=p92
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 1320 1220 0 0 {name=MBIT5
l=5u
w=2u
ng=1
m=128
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 1220 0 0 {name=p93
sig_type=std_logic
lab=g5}
C {devices/lab_pin.sym} 1340 1170 0 1 {name=p94
sig_type=std_logic
lab=vg}
C {devices/lab_pin.sym} 1340 1270 0 0 {name=p95
sig_type=std_logic
lab=vss}
