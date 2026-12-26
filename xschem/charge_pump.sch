v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
B 4 -20 -35 2280 270 {dash=4 fill=false}
B 4 -20 355 1083 660 {dash=4 fill=false}
B 4 -20 745 1780 1290 {dash=4 fill=false}
B 4 -20 1375 1780 1920 {dash=4 fill=false}
T {charge_pump: current-steering charge pump, replica bias, dummy buffer} 0 -260 0 0 0.8 0.8 {}
T {Charge pump (CP), Matt's topology and switches; sources, replica and amplifiers first cut by the AI, re-sized by Matt} 0 -190 0 0 0.32 0.32 {}
T {(docs/cp_results.md). Source: sim/cp/cplib.py cpnet(replica="real") + bufnet() as run by sim/cp/cp_pfd.py.} 0 -164 0 0 0.32 0.32 {}
T {Replica amplifier Cc = 20 pF, Rz = 1 kOhm: Matt's choice (STATUS roadmap 6, 2026-12-23); cplib.py still holds 10 pF.} 0 -138 0 0 0.32 0.32 {}
T {PENDING: I_nref, I_tref, I_sref (and _r) are ideal current sources in the benches: their bias source is not designed.} 0 -112 0 0 0.32 0.32 {}
T {C_dum, Cc and Cc_r are ideal capacitors (to become MOS capacitors); Rz, Rz_r ideal resistors. Fractional m as simulated.} 0 -86 0 0 0.32 0.32 {}
T {pins} -200 -20 0 0 0.35 0.35 {}
T {Current-steering pump: sources MPS 320/0.5, MNS 160/1; switches 24/0.13, 20/0.13; C_dum 2 pF} 0 -20 0 0 0.45 0.45 {}
T {Replica (1/4 size, always on): the amplifier below sets pb so that rep = Vctrl} 0 370 0 0 0.45 0.45 {}
T {Dummy buffer (3.3 V hv, output stage from 1.2 V): holds dummy at Vctrl} 0 760 0 0 0.45 0.45 {}
T {Replica amplifier (3.3 V hv): slow first stage (2 uA), 200 uA output stage; Cc 20 pF, Rz 1 kOhm} 0 1390 0 0 0.45 0.45 {}
N 70 80 70 60 {}
N 70 140 70 160 {}
N 340 80 340 60 {}
N 340 140 340 160 {}
N 340 110 340 140 {}
N 590 80 590 60 {}
N 590 140 590 160 {}
N 590 110 590 80 {}
N 840 80 840 60 {}
N 840 140 840 160 {}
N 840 110 846 110 {}
N 846 110 846 35 {}
N 846 35 860 35 {}
N 1090 80 1090 60 {}
N 1090 140 1090 160 {}
N 1090 110 1096 110 {}
N 1096 110 1096 35 {}
N 1096 35 1110 35 {}
N 1340 80 1340 60 {}
N 1340 140 1340 160 {}
N 1340 110 1340 140 {}
N 1590 80 1590 60 {}
N 1590 140 1590 160 {}
N 1590 110 1596 110 {}
N 1596 110 1596 185 {}
N 1596 185 1610 185 {}
N 1840 80 1840 60 {}
N 1840 140 1840 160 {}
N 1840 110 1846 110 {}
N 1846 110 1846 185 {}
N 1846 185 1860 185 {}
N 2070 80 2070 60 {}
N 2070 140 2070 160 {}
N 90 470 90 450 {}
N 90 530 90 550 {}
N 90 500 90 470 {}
N 340 470 340 450 {}
N 340 530 340 550 {}
N 340 500 346 500 {}
N 346 500 346 425 {}
N 346 425 360 425 {}
N 590 470 590 450 {}
N 590 530 590 550 {}
N 590 500 596 500 {}
N 596 500 596 575 {}
N 596 575 610 575 {}
N 840 470 840 450 {}
N 840 530 840 550 {}
N 840 500 840 530 {}
N 70 860 70 840 {}
N 70 920 70 940 {}
N 320 860 320 840 {}
N 320 920 320 940 {}
N 590 860 590 840 {}
N 590 920 590 940 {}
N 590 890 590 860 {}
N 840 860 840 840 {}
N 840 920 840 940 {}
N 840 890 840 860 {}
N 1090 860 1090 840 {}
N 1090 920 1090 940 {}
N 1090 890 1090 860 {}
N 1340 860 1340 840 {}
N 1340 920 1340 940 {}
N 1340 890 1340 860 {}
N 1590 860 1590 840 {}
N 1590 920 1590 940 {}
N 1590 890 1590 920 {}
N 90 1100 90 1080 {}
N 90 1160 90 1180 {}
N 90 1130 90 1160 {}
N 340 1100 340 1080 {}
N 340 1160 340 1180 {}
N 340 1130 340 1100 {}
N 590 1100 590 1080 {}
N 590 1160 590 1180 {}
N 590 1130 590 1160 {}
N 840 1100 840 1080 {}
N 840 1160 840 1180 {}
N 840 1130 840 1160 {}
N 1070 1100 1070 1080 {}
N 1070 1160 1070 1180 {}
N 1320 1100 1320 1080 {}
N 1320 1160 1320 1180 {}
N 70 1490 70 1470 {}
N 70 1550 70 1570 {}
N 320 1490 320 1470 {}
N 320 1550 320 1570 {}
N 590 1490 590 1470 {}
N 590 1550 590 1570 {}
N 590 1520 590 1490 {}
N 840 1490 840 1470 {}
N 840 1550 840 1570 {}
N 840 1520 840 1490 {}
N 1090 1490 1090 1470 {}
N 1090 1550 1090 1570 {}
N 1090 1520 1090 1490 {}
N 1340 1490 1340 1470 {}
N 1340 1550 1340 1570 {}
N 1340 1520 1340 1490 {}
N 1590 1490 1590 1470 {}
N 1590 1550 1590 1570 {}
N 1590 1520 1590 1550 {}
N 90 1730 90 1710 {}
N 90 1790 90 1810 {}
N 90 1760 90 1790 {}
N 340 1730 340 1710 {}
N 340 1790 340 1810 {}
N 340 1760 340 1730 {}
N 590 1730 590 1710 {}
N 590 1790 590 1810 {}
N 590 1760 590 1790 {}
N 840 1730 840 1710 {}
N 840 1790 840 1810 {}
N 840 1760 840 1790 {}
N 1070 1730 1070 1710 {}
N 1070 1790 1070 1810 {}
N 1320 1730 1320 1710 {}
N 1320 1790 1320 1810 {}
C {devices/iopin.sym} -120 20 0 1 {name=p1
lab=vdd}
C {devices/iopin.sym} -120 50 0 1 {name=p2
lab=vapwr}
C {devices/iopin.sym} -120 80 0 1 {name=p3
lab=vss}
C {devices/iopin.sym} -120 110 0 1 {name=p4
lab=vctrl}
C {devices/iopin.sym} -120 140 0 1 {name=p5
lab=up}
C {devices/iopin.sym} -120 170 0 1 {name=p6
lab=upb}
C {devices/iopin.sym} -120 200 0 1 {name=p7
lab=dn}
C {devices/iopin.sym} -120 230 0 1 {name=p8
lab=dnb}
C {devices/isource.sym} 70 110 0 0 {name=I_nref
value=178u}
C {devices/lab_pin.sym} 70 60 0 1 {name=p9
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 70 160 0 1 {name=p10
sig_type=std_logic
lab=nb}
C {sg13g2_pr/sg13_lv_nmos.sym} 320 110 0 0 {name=MNR
l=1u
w=2u
ng=1
m=80
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 110 0 0 {name=p11
sig_type=std_logic
lab=nb}
C {devices/lab_pin.sym} 340 60 0 1 {name=p12
sig_type=std_logic
lab=nb}
C {devices/lab_pin.sym} 340 160 0 0 {name=p13
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 570 110 0 0 {name=MPS
l=0.5u
w=2u
ng=1
m=160
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 110 0 0 {name=p14
sig_type=std_logic
lab=pb}
C {devices/lab_pin.sym} 590 60 0 0 {name=p15
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 590 160 0 1 {name=p16
sig_type=std_logic
lab=x}
C {sg13g2_pr/sg13_lv_pmos.sym} 820 110 0 0 {name=MPU
l=0.13u
w=2u
ng=1
m=12
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 110 0 0 {name=p17
sig_type=std_logic
lab=upb}
C {devices/lab_pin.sym} 840 60 0 0 {name=p18
sig_type=std_logic
lab=x}
C {devices/lab_pin.sym} 840 160 0 1 {name=p19
sig_type=std_logic
lab=vctrl}
C {devices/lab_pin.sym} 860 35 0 1 {name=p20
sig_type=std_logic
lab=vdd}
C {sg13g2_pr/sg13_lv_pmos.sym} 1070 110 0 0 {name=MPUD
l=0.13u
w=2u
ng=1
m=12
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 110 0 0 {name=p21
sig_type=std_logic
lab=up}
C {devices/lab_pin.sym} 1090 60 0 0 {name=p22
sig_type=std_logic
lab=x}
C {devices/lab_pin.sym} 1090 160 0 1 {name=p23
sig_type=std_logic
lab=dummy}
C {devices/lab_pin.sym} 1110 35 0 1 {name=p24
sig_type=std_logic
lab=vdd}
C {sg13g2_pr/sg13_lv_nmos.sym} 1320 110 0 0 {name=MNS
l=1u
w=2u
ng=1
m=80
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 110 0 0 {name=p25
sig_type=std_logic
lab=nb}
C {devices/lab_pin.sym} 1340 60 0 1 {name=p26
sig_type=std_logic
lab=y}
C {devices/lab_pin.sym} 1340 160 0 0 {name=p27
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 1570 110 0 0 {name=MNU
l=0.13u
w=2u
ng=1
m=10
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1550 110 0 0 {name=p28
sig_type=std_logic
lab=dn}
C {devices/lab_pin.sym} 1590 60 0 1 {name=p29
sig_type=std_logic
lab=vctrl}
C {devices/lab_pin.sym} 1590 160 0 0 {name=p30
sig_type=std_logic
lab=y}
C {devices/lab_pin.sym} 1610 185 0 1 {name=p31
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 1820 110 0 0 {name=MNUD
l=0.13u
w=2u
ng=1
m=10
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1800 110 0 0 {name=p32
sig_type=std_logic
lab=dnb}
C {devices/lab_pin.sym} 1840 60 0 1 {name=p33
sig_type=std_logic
lab=dummy}
C {devices/lab_pin.sym} 1840 160 0 0 {name=p34
sig_type=std_logic
lab=y}
C {devices/lab_pin.sym} 1860 185 0 1 {name=p35
sig_type=std_logic
lab=vss}
C {devices/capa.sym} 2070 110 0 0 {name=Cdum
value=2p
m=1}
C {devices/lab_pin.sym} 2070 60 0 1 {name=p36
sig_type=std_logic
lab=dummy}
C {devices/lab_pin.sym} 2070 160 0 1 {name=p37
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 70 500 0 0 {name=MPSr
l=0.5u
w=2u
ng=1
m=40
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 500 0 0 {name=p38
sig_type=std_logic
lab=pb}
C {devices/lab_pin.sym} 90 450 0 0 {name=p39
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 90 550 0 1 {name=p40
sig_type=std_logic
lab=xr}
C {sg13g2_pr/sg13_lv_pmos.sym} 320 500 0 0 {name=MPUr
l=0.13u
w=2u
ng=1
m=3
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 500 0 0 {name=p41
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 340 450 0 0 {name=p42
sig_type=std_logic
lab=xr}
C {devices/lab_pin.sym} 340 550 0 1 {name=p43
sig_type=std_logic
lab=rep}
C {devices/lab_pin.sym} 360 425 0 1 {name=p44
sig_type=std_logic
lab=vdd}
C {sg13g2_pr/sg13_lv_nmos.sym} 570 500 0 0 {name=MNUr
l=0.13u
w=2u
ng=1
m=2.5
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 500 0 0 {name=p45
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 590 450 0 1 {name=p46
sig_type=std_logic
lab=rep}
C {devices/lab_pin.sym} 590 550 0 0 {name=p47
sig_type=std_logic
lab=yr}
C {devices/lab_pin.sym} 610 575 0 1 {name=p48
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 820 500 0 0 {name=MNSr
l=1u
w=2u
ng=1
m=20
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 500 0 0 {name=p49
sig_type=std_logic
lab=nb}
C {devices/lab_pin.sym} 840 450 0 1 {name=p50
sig_type=std_logic
lab=yr}
C {devices/lab_pin.sym} 840 550 0 0 {name=p51
sig_type=std_logic
lab=vss}
C {devices/isource.sym} 70 890 0 0 {name=I_tref
value=40u}
C {devices/lab_pin.sym} 70 840 0 1 {name=p52
sig_type=std_logic
lab=tb}
C {devices/lab_pin.sym} 70 940 0 1 {name=p53
sig_type=std_logic
lab=vss}
C {devices/isource.sym} 320 890 0 0 {name=I_sref
value=50u}
C {devices/lab_pin.sym} 320 840 0 1 {name=p54
sig_type=std_logic
lab=vapwr}
C {devices/lab_pin.sym} 320 940 0 1 {name=p55
sig_type=std_logic
lab=sb}
C {sg13g2_pr/sg13_hv_pmos.sym} 570 890 0 0 {name=MTR
l=1u
w=2u
ng=1
m=20
model=sg13_hv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 890 0 0 {name=p56
sig_type=std_logic
lab=tb}
C {devices/lab_pin.sym} 590 840 0 0 {name=p57
sig_type=std_logic
lab=vapwr}
C {devices/lab_pin.sym} 590 940 0 1 {name=p58
sig_type=std_logic
lab=tb}
C {sg13g2_pr/sg13_hv_pmos.sym} 820 890 0 0 {name=MT
l=1u
w=2u
ng=1
m=20
model=sg13_hv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 890 0 0 {name=p59
sig_type=std_logic
lab=tb}
C {devices/lab_pin.sym} 840 840 0 0 {name=p60
sig_type=std_logic
lab=vapwr}
C {devices/lab_pin.sym} 840 940 0 1 {name=p61
sig_type=std_logic
lab=t}
C {sg13g2_pr/sg13_hv_pmos.sym} 1070 890 0 0 {name=MI1
l=0.45u
w=2u
ng=1
m=20
model=sg13_hv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 890 0 0 {name=p62
sig_type=std_logic
lab=dummy}
C {devices/lab_pin.sym} 1090 840 0 0 {name=p63
sig_type=std_logic
lab=t}
C {devices/lab_pin.sym} 1090 940 0 1 {name=p64
sig_type=std_logic
lab=o1a}
C {sg13g2_pr/sg13_hv_pmos.sym} 1320 890 0 0 {name=MI2
l=0.45u
w=2u
ng=1
m=20
model=sg13_hv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 890 0 0 {name=p65
sig_type=std_logic
lab=vctrl}
C {devices/lab_pin.sym} 1340 840 0 0 {name=p66
sig_type=std_logic
lab=t}
C {devices/lab_pin.sym} 1340 940 0 1 {name=p67
sig_type=std_logic
lab=o1}
C {sg13g2_pr/sg13_hv_nmos.sym} 1570 890 0 0 {name=ML1
l=2u
w=2u
ng=1
m=10
model=sg13_hv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1550 890 0 0 {name=p68
sig_type=std_logic
lab=o1a}
C {devices/lab_pin.sym} 1590 840 0 1 {name=p69
sig_type=std_logic
lab=o1a}
C {devices/lab_pin.sym} 1590 940 0 0 {name=p70
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_hv_nmos.sym} 70 1130 0 0 {name=ML2
l=2u
w=2u
ng=1
m=10
model=sg13_hv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 1130 0 0 {name=p71
sig_type=std_logic
lab=o1a}
C {devices/lab_pin.sym} 90 1080 0 1 {name=p72
sig_type=std_logic
lab=o1}
C {devices/lab_pin.sym} 90 1180 0 0 {name=p73
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_hv_pmos.sym} 320 1130 0 0 {name=MO
l=0.45u
w=2u
ng=1
m=25
model=sg13_hv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 1130 0 0 {name=p74
sig_type=std_logic
lab=o1}
C {devices/lab_pin.sym} 340 1080 0 0 {name=p75
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 340 1180 0 1 {name=p76
sig_type=std_logic
lab=dummy}
C {sg13g2_pr/sg13_hv_nmos.sym} 570 1130 0 0 {name=MSR
l=1u
w=2u
ng=1
m=10
model=sg13_hv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 1130 0 0 {name=p77
sig_type=std_logic
lab=sb}
C {devices/lab_pin.sym} 590 1080 0 1 {name=p78
sig_type=std_logic
lab=sb}
C {devices/lab_pin.sym} 590 1180 0 0 {name=p79
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_hv_nmos.sym} 820 1130 0 0 {name=MS
l=1u
w=2u
ng=1
m=10
model=sg13_hv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 1130 0 0 {name=p80
sig_type=std_logic
lab=sb}
C {devices/lab_pin.sym} 840 1080 0 1 {name=p81
sig_type=std_logic
lab=dummy}
C {devices/lab_pin.sym} 840 1180 0 0 {name=p82
sig_type=std_logic
lab=vss}
C {devices/res.sym} 1070 1130 0 0 {name=Rz
value=2k
m=1}
C {devices/lab_pin.sym} 1070 1080 0 1 {name=p83
sig_type=std_logic
lab=o1}
C {devices/lab_pin.sym} 1070 1180 0 1 {name=p84
sig_type=std_logic
lab=cz}
C {devices/capa.sym} 1320 1130 0 0 {name=Cc
value=2p
m=1}
C {devices/lab_pin.sym} 1320 1080 0 1 {name=p85
sig_type=std_logic
lab=cz}
C {devices/lab_pin.sym} 1320 1180 0 1 {name=p86
sig_type=std_logic
lab=dummy}
C {devices/isource.sym} 70 1520 0 0 {name=I_tref_r
value=2u}
C {devices/lab_pin.sym} 70 1470 0 1 {name=p87
sig_type=std_logic
lab=tb_r}
C {devices/lab_pin.sym} 70 1570 0 1 {name=p88
sig_type=std_logic
lab=vss}
C {devices/isource.sym} 320 1520 0 0 {name=I_sref_r
value=200u}
C {devices/lab_pin.sym} 320 1470 0 1 {name=p89
sig_type=std_logic
lab=vapwr}
C {devices/lab_pin.sym} 320 1570 0 1 {name=p90
sig_type=std_logic
lab=sb_r}
C {sg13g2_pr/sg13_hv_pmos.sym} 570 1520 0 0 {name=MTR_r
l=1u
w=2u
ng=1
m=10
model=sg13_hv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 1520 0 0 {name=p91
sig_type=std_logic
lab=tb_r}
C {devices/lab_pin.sym} 590 1470 0 0 {name=p92
sig_type=std_logic
lab=vapwr}
C {devices/lab_pin.sym} 590 1570 0 1 {name=p93
sig_type=std_logic
lab=tb_r}
C {sg13g2_pr/sg13_hv_pmos.sym} 820 1520 0 0 {name=MT_r
l=1u
w=2u
ng=1
m=10
model=sg13_hv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 1520 0 0 {name=p94
sig_type=std_logic
lab=tb_r}
C {devices/lab_pin.sym} 840 1470 0 0 {name=p95
sig_type=std_logic
lab=vapwr}
C {devices/lab_pin.sym} 840 1570 0 1 {name=p96
sig_type=std_logic
lab=t_r}
C {sg13g2_pr/sg13_hv_pmos.sym} 1070 1520 0 0 {name=MI1_r
l=1u
w=2u
ng=1
m=10
model=sg13_hv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1050 1520 0 0 {name=p97
sig_type=std_logic
lab=vctrl}
C {devices/lab_pin.sym} 1090 1470 0 0 {name=p98
sig_type=std_logic
lab=t_r}
C {devices/lab_pin.sym} 1090 1570 0 1 {name=p99
sig_type=std_logic
lab=o1a_r}
C {sg13g2_pr/sg13_hv_pmos.sym} 1320 1520 0 0 {name=MI2_r
l=1u
w=2u
ng=1
m=10
model=sg13_hv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1300 1520 0 0 {name=p100
sig_type=std_logic
lab=rep}
C {devices/lab_pin.sym} 1340 1470 0 0 {name=p101
sig_type=std_logic
lab=t_r}
C {devices/lab_pin.sym} 1340 1570 0 1 {name=p102
sig_type=std_logic
lab=o1_r}
C {sg13g2_pr/sg13_hv_nmos.sym} 1570 1520 0 0 {name=ML1_r
l=2u
w=2u
ng=1
m=10
model=sg13_hv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 1550 1520 0 0 {name=p103
sig_type=std_logic
lab=o1a_r}
C {devices/lab_pin.sym} 1590 1470 0 1 {name=p104
sig_type=std_logic
lab=o1a_r}
C {devices/lab_pin.sym} 1590 1570 0 0 {name=p105
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_hv_nmos.sym} 70 1760 0 0 {name=ML2_r
l=2u
w=2u
ng=1
m=10
model=sg13_hv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 1760 0 0 {name=p106
sig_type=std_logic
lab=o1a_r}
C {devices/lab_pin.sym} 90 1710 0 1 {name=p107
sig_type=std_logic
lab=o1_r}
C {devices/lab_pin.sym} 90 1810 0 0 {name=p108
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_hv_pmos.sym} 320 1760 0 0 {name=MO_r
l=0.45u
w=2u
ng=1
m=100
model=sg13_hv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 300 1760 0 0 {name=p109
sig_type=std_logic
lab=o1_r}
C {devices/lab_pin.sym} 340 1710 0 0 {name=p110
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 340 1810 0 1 {name=p111
sig_type=std_logic
lab=pb}
C {sg13g2_pr/sg13_hv_nmos.sym} 570 1760 0 0 {name=MSR_r
l=1u
w=2u
ng=1
m=40
model=sg13_hv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 1760 0 0 {name=p112
sig_type=std_logic
lab=sb_r}
C {devices/lab_pin.sym} 590 1710 0 1 {name=p113
sig_type=std_logic
lab=sb_r}
C {devices/lab_pin.sym} 590 1810 0 0 {name=p114
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_hv_nmos.sym} 820 1760 0 0 {name=MS_r
l=1u
w=2u
ng=1
m=40
model=sg13_hv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 800 1760 0 0 {name=p115
sig_type=std_logic
lab=sb_r}
C {devices/lab_pin.sym} 840 1710 0 1 {name=p116
sig_type=std_logic
lab=pb}
C {devices/lab_pin.sym} 840 1810 0 0 {name=p117
sig_type=std_logic
lab=vss}
C {devices/res.sym} 1070 1760 0 0 {name=Rz_r
value=1k
m=1}
C {devices/lab_pin.sym} 1070 1710 0 1 {name=p118
sig_type=std_logic
lab=o1_r}
C {devices/lab_pin.sym} 1070 1810 0 1 {name=p119
sig_type=std_logic
lab=cz_r}
C {devices/capa.sym} 1320 1760 0 0 {name=Cc_r
value=20p
m=1}
C {devices/lab_pin.sym} 1320 1710 0 1 {name=p120
sig_type=std_logic
lab=cz_r}
C {devices/lab_pin.sym} 1320 1810 0 1 {name=p121
sig_type=std_logic
lab=pb}
