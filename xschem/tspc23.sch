v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
B 4 -20 -113 1530 432 {dash=4 fill=false}
B 4 1540 -113 2590 192 {dash=4 fill=false}
B 4 -20 517 1780 822 {dash=4 fill=false}
B 4 -20 907 2280 1212 {dash=4 fill=false}
B 4 -20 1297 1530 1602 {dash=4 fill=false}
B 4 -20 1687 1530 1992 {dash=4 fill=false}
T {tspc23: TSPC divide-by-2/3 cell} 0 -260 0 0 0.8 0.8 {}
T {Matt's TSPC /2/3 cell (true single-phase clock), used as divider cells 1 and 2. Source: sim/div/tspclib.py} 0 -190 0 0 0.32 0.32 {}
T {cell(nand3=True, modout=True, modlatch=True), as in sim/div/chain6lib.py TSPC. All L = 0.13 um, 2 um fingers.} 0 -164 0 0 0.32 0.32 {}
T {pins} -200 -98 0 0 0.35 0.35 {}
T {Main TSPC flip-flop: S1, S2 PMOS-clocked, S3, S4 NMOS-clocked (S4 doubled)} 0 -98 0 0 0.45 0.45 {}
T {d = NOR(q, hold): series PMOS 10 um} 1560 -98 0 0 0.45 0.45 {}
T {Hold flip-flop, first stage: clocked NAND(q, p, modin)} 0 532 0 0 0.45 0.45 {}
T {Hold flip-flop: H2 PMOS-clocked, H3, H4 NMOS-clocked} 0 922 0 0 0.45 0.45 {}
T {mod_out = AND(d, modin): NAND + inverter (NMOS 0.64, PMOS 1.28 um)} 0 1312 0 0 0.45 0.45 {}
T {mod_out latch: two PMOS-clocked stages (transparent while ck is low)} 0 1702 0 0 0.45 0.45 {}
N 90 2 90 -18 {}
N 90 62 90 82 {}
N 90 32 90 2 {}
N 340 2 340 -18 {}
N 340 62 340 82 {}
N 340 32 346 32 {}
N 346 32 346 -43 {}
N 346 -43 360 -43 {}
N 590 2 590 -18 {}
N 590 62 590 82 {}
N 590 32 590 62 {}
N 840 2 840 -18 {}
N 840 62 840 82 {}
N 840 32 840 2 {}
N 1090 2 1090 -18 {}
N 1090 62 1090 82 {}
N 1090 32 1096 32 {}
N 1096 32 1096 -43 {}
N 1096 -43 1110 -43 {}
N 1340 2 1340 -18 {}
N 1340 62 1340 82 {}
N 1340 32 1340 62 {}
N 90 242 90 222 {}
N 90 302 90 322 {}
N 90 272 90 242 {}
N 340 242 340 222 {}
N 340 302 340 322 {}
N 340 272 346 272 {}
N 346 272 346 347 {}
N 346 347 360 347 {}
N 590 242 590 222 {}
N 590 302 590 322 {}
N 590 272 590 302 {}
N 840 242 840 222 {}
N 840 302 840 322 {}
N 840 272 840 242 {}
N 1090 242 1090 222 {}
N 1090 302 1090 322 {}
N 1090 272 1096 272 {}
N 1096 272 1096 347 {}
N 1096 347 1110 347 {}
N 1340 242 1340 222 {}
N 1340 302 1340 322 {}
N 1340 272 1340 302 {}
N 1650 2 1650 -18 {}
N 1650 62 1650 82 {}
N 1650 32 1650 2 {}
N 1900 2 1900 -18 {}
N 1900 62 1900 82 {}
N 1900 32 1906 32 {}
N 1906 32 1906 -43 {}
N 1906 -43 1920 -43 {}
N 2150 2 2150 -18 {}
N 2150 62 2150 82 {}
N 2150 32 2150 62 {}
N 2400 2 2400 -18 {}
N 2400 62 2400 82 {}
N 2400 32 2400 62 {}
N 90 632 90 612 {}
N 90 692 90 712 {}
N 90 662 90 632 {}
N 340 632 340 612 {}
N 340 692 340 712 {}
N 340 662 340 632 {}
N 590 632 590 612 {}
N 590 692 590 712 {}
N 590 662 590 632 {}
N 840 632 840 612 {}
N 840 692 840 712 {}
N 840 662 846 662 {}
N 846 662 846 587 {}
N 846 587 860 587 {}
N 1090 632 1090 612 {}
N 1090 692 1090 712 {}
N 1090 662 1096 662 {}
N 1096 662 1096 737 {}
N 1096 737 1110 737 {}
N 1340 632 1340 612 {}
N 1340 692 1340 712 {}
N 1340 662 1346 662 {}
N 1346 662 1346 737 {}
N 1346 737 1360 737 {}
N 1590 632 1590 612 {}
N 1590 692 1590 712 {}
N 1590 662 1590 692 {}
N 90 1022 90 1002 {}
N 90 1082 90 1102 {}
N 90 1052 90 1022 {}
N 340 1022 340 1002 {}
N 340 1082 340 1102 {}
N 340 1052 346 1052 {}
N 346 1052 346 977 {}
N 346 977 360 977 {}
N 590 1022 590 1002 {}
N 590 1082 590 1102 {}
N 590 1052 590 1082 {}
N 840 1022 840 1002 {}
N 840 1082 840 1102 {}
N 840 1052 840 1022 {}
N 1090 1022 1090 1002 {}
N 1090 1082 1090 1102 {}
N 1090 1052 1096 1052 {}
N 1096 1052 1096 1127 {}
N 1096 1127 1110 1127 {}
N 1340 1022 1340 1002 {}
N 1340 1082 1340 1102 {}
N 1340 1052 1340 1082 {}
N 1590 1022 1590 1002 {}
N 1590 1082 1590 1102 {}
N 1590 1052 1590 1022 {}
N 1840 1022 1840 1002 {}
N 1840 1082 1840 1102 {}
N 1840 1052 1846 1052 {}
N 1846 1052 1846 1127 {}
N 1846 1127 1860 1127 {}
N 2090 1022 2090 1002 {}
N 2090 1082 2090 1102 {}
N 2090 1052 2090 1082 {}
N 90 1412 90 1392 {}
N 90 1472 90 1492 {}
N 90 1442 90 1412 {}
N 340 1412 340 1392 {}
N 340 1472 340 1492 {}
N 340 1442 340 1412 {}
N 590 1412 590 1392 {}
N 590 1472 590 1492 {}
N 590 1442 596 1442 {}
N 596 1442 596 1517 {}
N 596 1517 610 1517 {}
N 840 1412 840 1392 {}
N 840 1472 840 1492 {}
N 840 1442 840 1472 {}
N 1090 1412 1090 1392 {}
N 1090 1472 1090 1492 {}
N 1090 1442 1090 1412 {}
N 1340 1412 1340 1392 {}
N 1340 1472 1340 1492 {}
N 1340 1442 1340 1472 {}
N 90 1802 90 1782 {}
N 90 1862 90 1882 {}
N 90 1832 90 1802 {}
N 340 1802 340 1782 {}
N 340 1862 340 1882 {}
N 340 1832 346 1832 {}
N 346 1832 346 1757 {}
N 346 1757 360 1757 {}
N 590 1802 590 1782 {}
N 590 1862 590 1882 {}
N 590 1832 590 1862 {}
N 840 1802 840 1782 {}
N 840 1862 840 1882 {}
N 840 1832 840 1802 {}
N 1090 1802 1090 1782 {}
N 1090 1862 1090 1882 {}
N 1090 1832 1096 1832 {}
N 1096 1832 1096 1757 {}
N 1096 1757 1110 1757 {}
N 1340 1802 1340 1782 {}
N 1340 1862 1340 1882 {}
N 1340 1832 1340 1862 {}
C {devices/iopin.sym} -120 -58 0 1 {name=p1
lab=ck}
C {devices/iopin.sym} -120 -28 0 1 {name=p2
lab=q}
C {devices/iopin.sym} -120 2 0 1 {name=p3
lab=p}
C {devices/iopin.sym} -120 32 0 1 {name=p4
lab=modin}
C {devices/iopin.sym} -120 62 0 1 {name=p5
lab=modout}
C {devices/iopin.sym} -120 92 0 1 {name=p6
lab=vdd}
C {devices/iopin.sym} -120 122 0 1 {name=p7
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 70 32 0 0 {name=S1pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 32 0 0 {name=p8
sig_type=std_logic
lab=d}
C {devices/lab_pin.sym} 90 -18 0 0 {name=p9
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 90 82 0 1 {name=p10
sig_type=std_logic
lab=S1m}
C {sg13g2_pr/sg13_lv_pmos.sym} 320 32 0 0 {name=S1pc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 32 0 0 {name=p11
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 340 -18 0 0 {name=p12
sig_type=std_logic
lab=S1m}
C {devices/lab_pin.sym} 340 82 0 1 {name=p13
sig_type=std_logic
lab=a}
C {devices/lab_pin.sym} 360 -43 0 1 {name=p14
sig_type=std_logic
lab=vdd}
C {sg13g2_pr/sg13_lv_nmos.sym} 570 32 0 0 {name=S1ni
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 32 0 0 {name=p15
sig_type=std_logic
lab=d}
C {devices/lab_pin.sym} 590 -18 0 1 {name=p16
sig_type=std_logic
lab=a}
C {devices/lab_pin.sym} 590 82 0 0 {name=p17
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 820 32 0 0 {name=S2pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 32 0 0 {name=p18
sig_type=std_logic
lab=a}
C {devices/lab_pin.sym} 840 -18 0 0 {name=p19
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 840 82 0 1 {name=p20
sig_type=std_logic
lab=S2m}
C {sg13g2_pr/sg13_lv_pmos.sym} 1070 32 0 0 {name=S2pc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 32 0 0 {name=p21
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 1090 -18 0 0 {name=p22
sig_type=std_logic
lab=S2m}
C {devices/lab_pin.sym} 1090 82 0 1 {name=p23
sig_type=std_logic
lab=bb}
C {devices/lab_pin.sym} 1110 -43 0 1 {name=p24
sig_type=std_logic
lab=vdd}
C {sg13g2_pr/sg13_lv_nmos.sym} 1320 32 0 0 {name=S2ni
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 32 0 0 {name=p25
sig_type=std_logic
lab=a}
C {devices/lab_pin.sym} 1340 -18 0 1 {name=p26
sig_type=std_logic
lab=bb}
C {devices/lab_pin.sym} 1340 82 0 0 {name=p27
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 70 272 0 0 {name=S3pi
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 272 0 0 {name=p28
sig_type=std_logic
lab=bb}
C {devices/lab_pin.sym} 90 222 0 0 {name=p29
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 90 322 0 1 {name=p30
sig_type=std_logic
lab=x}
C {sg13g2_pr/sg13_lv_nmos.sym} 320 272 0 0 {name=S3nc
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 272 0 0 {name=p31
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 340 222 0 1 {name=p32
sig_type=std_logic
lab=x}
C {devices/lab_pin.sym} 340 322 0 0 {name=p33
sig_type=std_logic
lab=S3m}
C {devices/lab_pin.sym} 360 347 0 1 {name=p34
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 570 272 0 0 {name=S3ni
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 272 0 0 {name=p35
sig_type=std_logic
lab=bb}
C {devices/lab_pin.sym} 590 222 0 1 {name=p36
sig_type=std_logic
lab=S3m}
C {devices/lab_pin.sym} 590 322 0 0 {name=p37
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 820 272 0 0 {name=S4pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 272 0 0 {name=p38
sig_type=std_logic
lab=x}
C {devices/lab_pin.sym} 840 222 0 0 {name=p39
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 840 322 0 1 {name=p40
sig_type=std_logic
lab=q}
C {sg13g2_pr/sg13_lv_nmos.sym} 1070 272 0 0 {name=S4nc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 272 0 0 {name=p41
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 1090 222 0 1 {name=p42
sig_type=std_logic
lab=q}
C {devices/lab_pin.sym} 1090 322 0 0 {name=p43
sig_type=std_logic
lab=S4m}
C {devices/lab_pin.sym} 1110 347 0 1 {name=p44
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 1320 272 0 0 {name=S4ni
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 272 0 0 {name=p45
sig_type=std_logic
lab=x}
C {devices/lab_pin.sym} 1340 222 0 1 {name=p46
sig_type=std_logic
lab=S4m}
C {devices/lab_pin.sym} 1340 322 0 0 {name=p47
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 1630 32 0 0 {name=Npq
l=0.13u
w=2u
ng=1
m=5
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1610 32 0 0 {name=p48
sig_type=std_logic
lab=q}
C {devices/lab_pin.sym} 1650 -18 0 0 {name=p49
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1650 82 0 1 {name=p50
sig_type=std_logic
lab=nm}
C {sg13g2_pr/sg13_lv_pmos.sym} 1880 32 0 0 {name=Nph
l=0.13u
w=2u
ng=1
m=5
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1860 32 0 0 {name=p51
sig_type=std_logic
lab=hold}
C {devices/lab_pin.sym} 1900 -18 0 0 {name=p52
sig_type=std_logic
lab=nm}
C {devices/lab_pin.sym} 1900 82 0 1 {name=p53
sig_type=std_logic
lab=d}
C {devices/lab_pin.sym} 1920 -43 0 1 {name=p54
sig_type=std_logic
lab=vdd}
C {sg13g2_pr/sg13_lv_nmos.sym} 2130 32 0 0 {name=Nnq
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 2110 32 0 0 {name=p55
sig_type=std_logic
lab=q}
C {devices/lab_pin.sym} 2150 -18 0 1 {name=p56
sig_type=std_logic
lab=d}
C {devices/lab_pin.sym} 2150 82 0 0 {name=p57
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 2380 32 0 0 {name=Nnh
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 2360 32 0 0 {name=p58
sig_type=std_logic
lab=hold}
C {devices/lab_pin.sym} 2400 -18 0 1 {name=p59
sig_type=std_logic
lab=d}
C {devices/lab_pin.sym} 2400 82 0 0 {name=p60
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 70 662 0 0 {name=H1pq
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 662 0 0 {name=p61
sig_type=std_logic
lab=q}
C {devices/lab_pin.sym} 90 612 0 0 {name=p62
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 90 712 0 1 {name=p63
sig_type=std_logic
lab=h1m}
C {sg13g2_pr/sg13_lv_pmos.sym} 320 662 0 0 {name=H1pp
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 662 0 0 {name=p64
sig_type=std_logic
lab=p}
C {devices/lab_pin.sym} 340 612 0 0 {name=p65
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 340 712 0 1 {name=p66
sig_type=std_logic
lab=h1m}
C {sg13g2_pr/sg13_lv_pmos.sym} 570 662 0 0 {name=H1pm
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 662 0 0 {name=p67
sig_type=std_logic
lab=modin}
C {devices/lab_pin.sym} 590 612 0 0 {name=p68
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 590 712 0 1 {name=p69
sig_type=std_logic
lab=h1m}
C {sg13g2_pr/sg13_lv_pmos.sym} 820 662 0 0 {name=H1pk
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 662 0 0 {name=p70
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 840 612 0 0 {name=p71
sig_type=std_logic
lab=h1m}
C {devices/lab_pin.sym} 840 712 0 1 {name=p72
sig_type=std_logic
lab=ha}
C {devices/lab_pin.sym} 860 587 0 1 {name=p73
sig_type=std_logic
lab=vdd}
C {sg13g2_pr/sg13_lv_nmos.sym} 1070 662 0 0 {name=H1nm
l=0.13u
w=2u
ng=1
m=3
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 662 0 0 {name=p74
sig_type=std_logic
lab=modin}
C {devices/lab_pin.sym} 1090 612 0 1 {name=p75
sig_type=std_logic
lab=ha}
C {devices/lab_pin.sym} 1090 712 0 0 {name=p76
sig_type=std_logic
lab=h1n}
C {devices/lab_pin.sym} 1110 737 0 1 {name=p77
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 1320 662 0 0 {name=H1nq
l=0.13u
w=2u
ng=1
m=3
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 662 0 0 {name=p78
sig_type=std_logic
lab=q}
C {devices/lab_pin.sym} 1340 612 0 1 {name=p79
sig_type=std_logic
lab=h1n}
C {devices/lab_pin.sym} 1340 712 0 0 {name=p80
sig_type=std_logic
lab=h1o}
C {devices/lab_pin.sym} 1360 737 0 1 {name=p81
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 1570 662 0 0 {name=H1np
l=0.13u
w=2u
ng=1
m=3
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1550 662 0 0 {name=p82
sig_type=std_logic
lab=p}
C {devices/lab_pin.sym} 1590 612 0 1 {name=p83
sig_type=std_logic
lab=h1o}
C {devices/lab_pin.sym} 1590 712 0 0 {name=p84
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 70 1052 0 0 {name=H2pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 1052 0 0 {name=p85
sig_type=std_logic
lab=ha}
C {devices/lab_pin.sym} 90 1002 0 0 {name=p86
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 90 1102 0 1 {name=p87
sig_type=std_logic
lab=H2m}
C {sg13g2_pr/sg13_lv_pmos.sym} 320 1052 0 0 {name=H2pc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 1052 0 0 {name=p88
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 340 1002 0 0 {name=p89
sig_type=std_logic
lab=H2m}
C {devices/lab_pin.sym} 340 1102 0 1 {name=p90
sig_type=std_logic
lab=hb}
C {devices/lab_pin.sym} 360 977 0 1 {name=p91
sig_type=std_logic
lab=vdd}
C {sg13g2_pr/sg13_lv_nmos.sym} 570 1052 0 0 {name=H2ni
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 1052 0 0 {name=p92
sig_type=std_logic
lab=ha}
C {devices/lab_pin.sym} 590 1002 0 1 {name=p93
sig_type=std_logic
lab=hb}
C {devices/lab_pin.sym} 590 1102 0 0 {name=p94
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 820 1052 0 0 {name=H3pi
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 1052 0 0 {name=p95
sig_type=std_logic
lab=hb}
C {devices/lab_pin.sym} 840 1002 0 0 {name=p96
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 840 1102 0 1 {name=p97
sig_type=std_logic
lab=hx}
C {sg13g2_pr/sg13_lv_nmos.sym} 1070 1052 0 0 {name=H3nc
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 1052 0 0 {name=p98
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 1090 1002 0 1 {name=p99
sig_type=std_logic
lab=hx}
C {devices/lab_pin.sym} 1090 1102 0 0 {name=p100
sig_type=std_logic
lab=H3m}
C {devices/lab_pin.sym} 1110 1127 0 1 {name=p101
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 1320 1052 0 0 {name=H3ni
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 1052 0 0 {name=p102
sig_type=std_logic
lab=hb}
C {devices/lab_pin.sym} 1340 1002 0 1 {name=p103
sig_type=std_logic
lab=H3m}
C {devices/lab_pin.sym} 1340 1102 0 0 {name=p104
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 1570 1052 0 0 {name=H4pi
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1550 1052 0 0 {name=p105
sig_type=std_logic
lab=hx}
C {devices/lab_pin.sym} 1590 1002 0 0 {name=p106
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1590 1102 0 1 {name=p107
sig_type=std_logic
lab=hold}
C {sg13g2_pr/sg13_lv_nmos.sym} 1820 1052 0 0 {name=H4nc
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1800 1052 0 0 {name=p108
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 1840 1002 0 1 {name=p109
sig_type=std_logic
lab=hold}
C {devices/lab_pin.sym} 1840 1102 0 0 {name=p110
sig_type=std_logic
lab=H4m}
C {devices/lab_pin.sym} 1860 1127 0 1 {name=p111
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 2070 1052 0 0 {name=H4ni
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 2050 1052 0 0 {name=p112
sig_type=std_logic
lab=hx}
C {devices/lab_pin.sym} 2090 1002 0 1 {name=p113
sig_type=std_logic
lab=H4m}
C {devices/lab_pin.sym} 2090 1102 0 0 {name=p114
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 70 1442 0 0 {name=MOpd
l=0.13u
w=1.28u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 1442 0 0 {name=p115
sig_type=std_logic
lab=d}
C {devices/lab_pin.sym} 90 1392 0 0 {name=p116
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 90 1492 0 1 {name=p117
sig_type=std_logic
lab=mon}
C {sg13g2_pr/sg13_lv_pmos.sym} 320 1442 0 0 {name=MOpm
l=0.13u
w=1.28u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 1442 0 0 {name=p118
sig_type=std_logic
lab=modin}
C {devices/lab_pin.sym} 340 1392 0 0 {name=p119
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 340 1492 0 1 {name=p120
sig_type=std_logic
lab=mon}
C {sg13g2_pr/sg13_lv_nmos.sym} 570 1442 0 0 {name=MOnd
l=0.13u
w=0.64u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 1442 0 0 {name=p121
sig_type=std_logic
lab=d}
C {devices/lab_pin.sym} 590 1392 0 1 {name=p122
sig_type=std_logic
lab=mon}
C {devices/lab_pin.sym} 590 1492 0 0 {name=p123
sig_type=std_logic
lab=mox}
C {devices/lab_pin.sym} 610 1517 0 1 {name=p124
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 820 1442 0 0 {name=MOnm
l=0.13u
w=0.64u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 1442 0 0 {name=p125
sig_type=std_logic
lab=modin}
C {devices/lab_pin.sym} 840 1392 0 1 {name=p126
sig_type=std_logic
lab=mox}
C {devices/lab_pin.sym} 840 1492 0 0 {name=p127
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 1070 1442 0 0 {name=MOpi
l=0.13u
w=1.28u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 1442 0 0 {name=p128
sig_type=std_logic
lab=mon}
C {devices/lab_pin.sym} 1090 1392 0 0 {name=p129
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1090 1492 0 1 {name=p130
sig_type=std_logic
lab=moa}
C {sg13g2_pr/sg13_lv_nmos.sym} 1320 1442 0 0 {name=MOni
l=0.13u
w=0.64u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 1442 0 0 {name=p131
sig_type=std_logic
lab=mon}
C {devices/lab_pin.sym} 1340 1392 0 1 {name=p132
sig_type=std_logic
lab=moa}
C {devices/lab_pin.sym} 1340 1492 0 0 {name=p133
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 70 1832 0 0 {name=ML1pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 1832 0 0 {name=p134
sig_type=std_logic
lab=moa}
C {devices/lab_pin.sym} 90 1782 0 0 {name=p135
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 90 1882 0 1 {name=p136
sig_type=std_logic
lab=ML1m}
C {sg13g2_pr/sg13_lv_pmos.sym} 320 1832 0 0 {name=ML1pc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 1832 0 0 {name=p137
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 340 1782 0 0 {name=p138
sig_type=std_logic
lab=ML1m}
C {devices/lab_pin.sym} 340 1882 0 1 {name=p139
sig_type=std_logic
lab=mol}
C {devices/lab_pin.sym} 360 1757 0 1 {name=p140
sig_type=std_logic
lab=vdd}
C {sg13g2_pr/sg13_lv_nmos.sym} 570 1832 0 0 {name=ML1ni
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 1832 0 0 {name=p141
sig_type=std_logic
lab=moa}
C {devices/lab_pin.sym} 590 1782 0 1 {name=p142
sig_type=std_logic
lab=mol}
C {devices/lab_pin.sym} 590 1882 0 0 {name=p143
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 820 1832 0 0 {name=ML2pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 1832 0 0 {name=p144
sig_type=std_logic
lab=mol}
C {devices/lab_pin.sym} 840 1782 0 0 {name=p145
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 840 1882 0 1 {name=p146
sig_type=std_logic
lab=ML2m}
C {sg13g2_pr/sg13_lv_pmos.sym} 1070 1832 0 0 {name=ML2pc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 1832 0 0 {name=p147
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 1090 1782 0 0 {name=p148
sig_type=std_logic
lab=ML2m}
C {devices/lab_pin.sym} 1090 1882 0 1 {name=p149
sig_type=std_logic
lab=modout}
C {devices/lab_pin.sym} 1110 1757 0 1 {name=p150
sig_type=std_logic
lab=vdd}
C {sg13g2_pr/sg13_lv_nmos.sym} 1320 1832 0 0 {name=ML2ni
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 1832 0 0 {name=p151
sig_type=std_logic
lab=mol}
C {devices/lab_pin.sym} 1340 1782 0 1 {name=p152
sig_type=std_logic
lab=modout}
C {devices/lab_pin.sym} 1340 1882 0 0 {name=p153
sig_type=std_logic
lab=vss}
