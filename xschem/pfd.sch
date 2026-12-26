v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
B 4 -20 -87 1990 458 {dash=4 fill=false}
B 4 -20 543 1990 1088 {dash=4 fill=false}
B 4 -20 1173 1310 1478 {dash=4 fill=false}
B 4 -20 1563 2020 2348 {dash=4 fill=false}
B 4 -20 2433 2020 3218 {dash=4 fill=false}
T {pfd: latch PFD + make-before-break switch drivers} 0 -260 0 0 0.8 0.8 {}
T {Phase-frequency detector (PFD), Matt's latch PFD and non-overlap driver (docs/cp_results.md Result 6).} 0 -190 0 0 0.32 0.32 {}
T {Source: sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov (the bench's two input inv_1 per clock are test conditioning, not drawn;} 0 -164 0 0 0.32 0.32 {}
T {the reference reaches ref through ref_buf.sch, the divider through mo1). Taper last stage 7 / 15 um is simulated as m = 3.5 / 7.5 fingers of 2 um.} 0 -138 0 0 0.32 0.32 {}
T {pins} -200 -72 0 0 0.35 0.35 {}
T {REF side: edge-to-pulse (ref NAND ref through 5 inv_1) into a NAND SR latch; qub drives a dummy AND} 0 -72 0 0 0.45 0.45 {}
T {DIV side: edge-to-pulse (div NAND div through 5 inv_1) into a NAND SR latch; qdb drives a dummy AND} 0 558 0 0 0.45 0.45 {}
T {Reset: R bar = NAND(rst, rst through 2 inv_1)} 0 1188 0 0 0.45 0.45 {}
T {UP (PMOS switch gates): AND delays the turn-off edge; taper 2/4 then 7/15 um; qu -> inverter / transmission gate} 0 1578 0 0 0.45 0.45 {}
T {DN (NMOS switch gates): OR delays the turn-off edge; taper 2/4 then 7/15 um; qd -> inverter / transmission gate} 0 2448 0 0 0.45 0.45 {}
N 390 1678 390 1658 {}
N 390 1738 390 1758 {}
N 390 1708 396 1708 {}
N 396 1708 396 1783 {}
N 396 1783 410 1783 {}
N 640 1678 640 1658 {}
N 640 1738 640 1758 {}
N 640 1708 646 1708 {}
N 646 1708 646 1633 {}
N 646 1633 660 1633 {}
N 1830 1678 1830 1658 {}
N 1830 1738 1830 1758 {}
N 1830 1708 1830 1678 {}
N 90 1918 90 1898 {}
N 90 1978 90 1998 {}
N 90 1948 90 1978 {}
N 390 1918 390 1898 {}
N 390 1978 390 1998 {}
N 390 1948 390 1918 {}
N 640 1918 640 1898 {}
N 640 1978 640 1998 {}
N 640 1948 640 1978 {}
N 1830 1918 1830 1898 {}
N 1830 1978 1830 1998 {}
N 1830 1948 1830 1918 {}
N 90 2158 90 2138 {}
N 90 2218 90 2238 {}
N 90 2188 90 2218 {}
N 390 2158 390 2138 {}
N 390 2218 390 2238 {}
N 390 2188 390 2158 {}
N 640 2158 640 2138 {}
N 640 2218 640 2238 {}
N 640 2188 640 2218 {}
N 390 2548 390 2528 {}
N 390 2608 390 2628 {}
N 390 2578 396 2578 {}
N 396 2578 396 2653 {}
N 396 2653 410 2653 {}
N 640 2548 640 2528 {}
N 640 2608 640 2628 {}
N 640 2578 646 2578 {}
N 646 2578 646 2503 {}
N 646 2503 660 2503 {}
N 1830 2548 1830 2528 {}
N 1830 2608 1830 2628 {}
N 1830 2578 1830 2548 {}
N 90 2788 90 2768 {}
N 90 2848 90 2868 {}
N 90 2818 90 2848 {}
N 390 2788 390 2768 {}
N 390 2848 390 2868 {}
N 390 2818 390 2788 {}
N 640 2788 640 2768 {}
N 640 2848 640 2868 {}
N 640 2818 640 2848 {}
N 1830 2788 1830 2768 {}
N 1830 2848 1830 2868 {}
N 1830 2818 1830 2788 {}
N 90 3028 90 3008 {}
N 90 3088 90 3108 {}
N 90 3058 90 3088 {}
N 390 3028 390 3008 {}
N 390 3088 390 3108 {}
N 390 3058 390 3028 {}
N 640 3028 640 3008 {}
N 640 3088 640 3108 {}
N 640 3058 640 3088 {}
C {devices/iopin.sym} -120 -32 0 1 {name=p1
lab=vdd}
C {devices/iopin.sym} -120 -2 0 1 {name=p2
lab=vss}
C {devices/iopin.sym} -120 28 0 1 {name=p3
lab=ref}
C {devices/iopin.sym} -120 58 0 1 {name=p4
lab=div}
C {devices/iopin.sym} -120 88 0 1 {name=p5
lab=up}
C {devices/iopin.sym} -120 118 0 1 {name=p6
lab=upb}
C {devices/iopin.sym} -120 148 0 1 {name=p7
lab=dn}
C {devices/iopin.sym} -120 178 0 1 {name=p8
lab=dnb}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 170 58 0 0 {name=xpu0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 130 58 0 0 {name=p9
sig_type=std_logic
lab=ref}
C {devices/lab_pin.sym} 210 58 0 1 {name=p10
sig_type=std_logic
lab=pu0}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 510 58 0 0 {name=xpu1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 470 58 0 0 {name=p11
sig_type=std_logic
lab=pu0}
C {devices/lab_pin.sym} 550 58 0 1 {name=p12
sig_type=std_logic
lab=pu1}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 850 58 0 0 {name=xpu2
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 810 58 0 0 {name=p13
sig_type=std_logic
lab=pu1}
C {devices/lab_pin.sym} 890 58 0 1 {name=p14
sig_type=std_logic
lab=pu2}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1150 58 0 0 {name=xpu3
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1110 58 0 0 {name=p15
sig_type=std_logic
lab=pu2}
C {devices/lab_pin.sym} 1190 58 0 1 {name=p16
sig_type=std_logic
lab=pu3}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1450 58 0 0 {name=xpu4
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1410 58 0 0 {name=p17
sig_type=std_logic
lab=pu3}
C {devices/lab_pin.sym} 1490 58 0 1 {name=p18
sig_type=std_logic
lab=pu4}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1790 58 0 0 {name=xpsu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1730 38 0 0 {name=p19
sig_type=std_logic
lab=ref}
C {devices/lab_pin.sym} 1730 78 0 0 {name=p20
sig_type=std_logic
lab=pu4}
C {devices/lab_pin.sym} 1850 58 0 1 {name=p21
sig_type=std_logic
lab=sbu}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 170 298 0 0 {name=xltu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 110 278 0 0 {name=p22
sig_type=std_logic
lab=rstb}
C {devices/lab_pin.sym} 110 318 0 0 {name=p23
sig_type=std_logic
lab=lqu}
C {devices/lab_pin.sym} 230 298 0 1 {name=p24
sig_type=std_logic
lab=lqbu}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 510 298 0 0 {name=xlbu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 450 278 0 0 {name=p25
sig_type=std_logic
lab=sbu}
C {devices/lab_pin.sym} 450 318 0 0 {name=p26
sig_type=std_logic
lab=lqbu}
C {devices/lab_pin.sym} 570 298 0 1 {name=p27
sig_type=std_logic
lab=lqu}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 850 298 0 0 {name=xoqu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 810 298 0 0 {name=p28
sig_type=std_logic
lab=lqbu}
C {devices/lab_pin.sym} 890 298 0 1 {name=p29
sig_type=std_logic
lab=qu}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1150 298 0 0 {name=xoqbu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1110 298 0 0 {name=p30
sig_type=std_logic
lab=lqu}
C {devices/lab_pin.sym} 1190 298 0 1 {name=p31
sig_type=std_logic
lab=qub}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 1450 298 0 0 {name=xdumu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1390 278 0 0 {name=p32
sig_type=std_logic
lab=qub}
C {devices/lab_pin.sym} 1390 318 0 0 {name=p33
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1510 298 0 1 {name=p34
sig_type=std_logic
lab=dumu}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 170 688 0 0 {name=xpd0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 130 688 0 0 {name=p35
sig_type=std_logic
lab=div}
C {devices/lab_pin.sym} 210 688 0 1 {name=p36
sig_type=std_logic
lab=pd0}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 510 688 0 0 {name=xpd1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 470 688 0 0 {name=p37
sig_type=std_logic
lab=pd0}
C {devices/lab_pin.sym} 550 688 0 1 {name=p38
sig_type=std_logic
lab=pd1}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 850 688 0 0 {name=xpd2
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 810 688 0 0 {name=p39
sig_type=std_logic
lab=pd1}
C {devices/lab_pin.sym} 890 688 0 1 {name=p40
sig_type=std_logic
lab=pd2}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1150 688 0 0 {name=xpd3
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1110 688 0 0 {name=p41
sig_type=std_logic
lab=pd2}
C {devices/lab_pin.sym} 1190 688 0 1 {name=p42
sig_type=std_logic
lab=pd3}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1450 688 0 0 {name=xpd4
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1410 688 0 0 {name=p43
sig_type=std_logic
lab=pd3}
C {devices/lab_pin.sym} 1490 688 0 1 {name=p44
sig_type=std_logic
lab=pd4}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1790 688 0 0 {name=xpsd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1730 668 0 0 {name=p45
sig_type=std_logic
lab=div}
C {devices/lab_pin.sym} 1730 708 0 0 {name=p46
sig_type=std_logic
lab=pd4}
C {devices/lab_pin.sym} 1850 688 0 1 {name=p47
sig_type=std_logic
lab=sbd}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 170 928 0 0 {name=xltd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 110 908 0 0 {name=p48
sig_type=std_logic
lab=rstb}
C {devices/lab_pin.sym} 110 948 0 0 {name=p49
sig_type=std_logic
lab=lqd}
C {devices/lab_pin.sym} 230 928 0 1 {name=p50
sig_type=std_logic
lab=lqbd}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 510 928 0 0 {name=xlbd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 450 908 0 0 {name=p51
sig_type=std_logic
lab=sbd}
C {devices/lab_pin.sym} 450 948 0 0 {name=p52
sig_type=std_logic
lab=lqbd}
C {devices/lab_pin.sym} 570 928 0 1 {name=p53
sig_type=std_logic
lab=lqd}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 850 928 0 0 {name=xoqd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 810 928 0 0 {name=p54
sig_type=std_logic
lab=lqbd}
C {devices/lab_pin.sym} 890 928 0 1 {name=p55
sig_type=std_logic
lab=qd}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1150 928 0 0 {name=xoqbd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1110 928 0 0 {name=p56
sig_type=std_logic
lab=lqd}
C {devices/lab_pin.sym} 1190 928 0 1 {name=p57
sig_type=std_logic
lab=qdb}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 1450 928 0 0 {name=xdumd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1390 908 0 0 {name=p58
sig_type=std_logic
lab=qdb}
C {devices/lab_pin.sym} 1390 948 0 0 {name=p59
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1510 928 0 1 {name=p60
sig_type=std_logic
lab=dumd}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 170 1318 0 0 {name=xand
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 110 1298 0 0 {name=p61
sig_type=std_logic
lab=qu}
C {devices/lab_pin.sym} 110 1338 0 0 {name=p62
sig_type=std_logic
lab=qd}
C {devices/lab_pin.sym} 230 1318 0 1 {name=p63
sig_type=std_logic
lab=rst}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 510 1318 0 0 {name=xrdl0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 470 1318 0 0 {name=p64
sig_type=std_logic
lab=rst}
C {devices/lab_pin.sym} 550 1318 0 1 {name=p65
sig_type=std_logic
lab=rdl0}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 810 1318 0 0 {name=xrdl1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 770 1318 0 0 {name=p66
sig_type=std_logic
lab=rdl0}
C {devices/lab_pin.sym} 850 1318 0 1 {name=p67
sig_type=std_logic
lab=rdl1}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1110 1318 0 0 {name=xrn
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1050 1298 0 0 {name=p68
sig_type=std_logic
lab=rst}
C {devices/lab_pin.sym} 1050 1338 0 0 {name=p69
sig_type=std_logic
lab=rdl1}
C {devices/lab_pin.sym} 1170 1318 0 1 {name=p70
sig_type=std_logic
lab=rstb}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 170 1708 0 0 {name=xiu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 130 1708 0 0 {name=p71
sig_type=std_logic
lab=qu}
C {devices/lab_pin.sym} 210 1708 0 1 {name=p72
sig_type=std_logic
lab=u_inv}
C {sg13g2_pr/sg13_lv_nmos.sym} 370 1708 0 0 {name=TGnu
l=0.13u
w=0.74u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 350 1708 0 0 {name=p73
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 390 1658 0 1 {name=p74
sig_type=std_logic
lab=u_tg}
C {devices/lab_pin.sym} 390 1758 0 0 {name=p75
sig_type=std_logic
lab=qu}
C {devices/lab_pin.sym} 410 1783 0 1 {name=p76
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 620 1708 0 0 {name=TGpu
l=0.13u
w=1.12u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 600 1708 0 0 {name=p77
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 640 1658 0 0 {name=p78
sig_type=std_logic
lab=qu}
C {devices/lab_pin.sym} 640 1758 0 1 {name=p79
sig_type=std_logic
lab=u_tg}
C {devices/lab_pin.sym} 660 1633 0 1 {name=p80
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 970 1708 0 0 {name=xdlup0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 930 1708 0 0 {name=p81
sig_type=std_logic
lab=u_tg}
C {devices/lab_pin.sym} 1010 1708 0 1 {name=p82
sig_type=std_logic
lab=up_d0}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1270 1708 0 0 {name=xdlup1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1230 1708 0 0 {name=p83
sig_type=std_logic
lab=up_d0}
C {devices/lab_pin.sym} 1310 1708 0 1 {name=p84
sig_type=std_logic
lab=up_d1}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 1570 1708 0 0 {name=xgup
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1510 1688 0 0 {name=p85
sig_type=std_logic
lab=u_tg}
C {devices/lab_pin.sym} 1510 1728 0 0 {name=p86
sig_type=std_logic
lab=up_d1}
C {devices/lab_pin.sym} 1630 1708 0 1 {name=p87
sig_type=std_logic
lab=up_g}
C {sg13g2_pr/sg13_lv_pmos.sym} 1810 1708 0 0 {name=T1upp
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1790 1708 0 0 {name=p88
sig_type=std_logic
lab=up_g}
C {devices/lab_pin.sym} 1830 1658 0 0 {name=p89
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1830 1758 0 1 {name=p90
sig_type=std_logic
lab=up_t1}
C {sg13g2_pr/sg13_lv_nmos.sym} 70 1948 0 0 {name=T1upn
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 1948 0 0 {name=p91
sig_type=std_logic
lab=up_g}
C {devices/lab_pin.sym} 90 1898 0 1 {name=p92
sig_type=std_logic
lab=up_t1}
C {devices/lab_pin.sym} 90 1998 0 0 {name=p93
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 370 1948 0 0 {name=Lupp
l=0.13u
w=2u
ng=1
m=7.5
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 350 1948 0 0 {name=p94
sig_type=std_logic
lab=up_t1}
C {devices/lab_pin.sym} 390 1898 0 0 {name=p95
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 390 1998 0 1 {name=p96
sig_type=std_logic
lab=up}
C {sg13g2_pr/sg13_lv_nmos.sym} 620 1948 0 0 {name=Lupn
l=0.13u
w=2u
ng=1
m=3.5
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 600 1948 0 0 {name=p97
sig_type=std_logic
lab=up_t1}
C {devices/lab_pin.sym} 640 1898 0 1 {name=p98
sig_type=std_logic
lab=up}
C {devices/lab_pin.sym} 640 1998 0 0 {name=p99
sig_type=std_logic
lab=vss}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 970 1948 0 0 {name=xdlupb0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 930 1948 0 0 {name=p100
sig_type=std_logic
lab=u_inv}
C {devices/lab_pin.sym} 1010 1948 0 1 {name=p101
sig_type=std_logic
lab=upb_d0}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1270 1948 0 0 {name=xdlupb1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1230 1948 0 0 {name=p102
sig_type=std_logic
lab=upb_d0}
C {devices/lab_pin.sym} 1310 1948 0 1 {name=p103
sig_type=std_logic
lab=upb_d1}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 1570 1948 0 0 {name=xgupb
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1510 1928 0 0 {name=p104
sig_type=std_logic
lab=u_inv}
C {devices/lab_pin.sym} 1510 1968 0 0 {name=p105
sig_type=std_logic
lab=upb_d1}
C {devices/lab_pin.sym} 1630 1948 0 1 {name=p106
sig_type=std_logic
lab=upb_g}
C {sg13g2_pr/sg13_lv_pmos.sym} 1810 1948 0 0 {name=T1upbp
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1790 1948 0 0 {name=p107
sig_type=std_logic
lab=upb_g}
C {devices/lab_pin.sym} 1830 1898 0 0 {name=p108
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1830 1998 0 1 {name=p109
sig_type=std_logic
lab=upb_t1}
C {sg13g2_pr/sg13_lv_nmos.sym} 70 2188 0 0 {name=T1upbn
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 2188 0 0 {name=p110
sig_type=std_logic
lab=upb_g}
C {devices/lab_pin.sym} 90 2138 0 1 {name=p111
sig_type=std_logic
lab=upb_t1}
C {devices/lab_pin.sym} 90 2238 0 0 {name=p112
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 370 2188 0 0 {name=Lupbp
l=0.13u
w=2u
ng=1
m=7.5
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 350 2188 0 0 {name=p113
sig_type=std_logic
lab=upb_t1}
C {devices/lab_pin.sym} 390 2138 0 0 {name=p114
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 390 2238 0 1 {name=p115
sig_type=std_logic
lab=upb}
C {sg13g2_pr/sg13_lv_nmos.sym} 620 2188 0 0 {name=Lupbn
l=0.13u
w=2u
ng=1
m=3.5
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 600 2188 0 0 {name=p116
sig_type=std_logic
lab=upb_t1}
C {devices/lab_pin.sym} 640 2138 0 1 {name=p117
sig_type=std_logic
lab=upb}
C {devices/lab_pin.sym} 640 2238 0 0 {name=p118
sig_type=std_logic
lab=vss}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 170 2578 0 0 {name=xid
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 130 2578 0 0 {name=p119
sig_type=std_logic
lab=qd}
C {devices/lab_pin.sym} 210 2578 0 1 {name=p120
sig_type=std_logic
lab=d_inv}
C {sg13g2_pr/sg13_lv_nmos.sym} 370 2578 0 0 {name=TGnd
l=0.13u
w=0.74u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 350 2578 0 0 {name=p121
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 390 2528 0 1 {name=p122
sig_type=std_logic
lab=d_tg}
C {devices/lab_pin.sym} 390 2628 0 0 {name=p123
sig_type=std_logic
lab=qd}
C {devices/lab_pin.sym} 410 2653 0 1 {name=p124
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 620 2578 0 0 {name=TGpd
l=0.13u
w=1.12u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 600 2578 0 0 {name=p125
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 640 2528 0 0 {name=p126
sig_type=std_logic
lab=qd}
C {devices/lab_pin.sym} 640 2628 0 1 {name=p127
sig_type=std_logic
lab=d_tg}
C {devices/lab_pin.sym} 660 2503 0 1 {name=p128
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 970 2578 0 0 {name=xdldn0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 930 2578 0 0 {name=p129
sig_type=std_logic
lab=d_tg}
C {devices/lab_pin.sym} 1010 2578 0 1 {name=p130
sig_type=std_logic
lab=dn_d0}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1270 2578 0 0 {name=xdldn1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1230 2578 0 0 {name=p131
sig_type=std_logic
lab=dn_d0}
C {devices/lab_pin.sym} 1310 2578 0 1 {name=p132
sig_type=std_logic
lab=dn_d1}
C {sg13g2_stdcells/sg13g2_or2_1.sym} 1570 2578 0 0 {name=xgdn
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1510 2558 0 0 {name=p133
sig_type=std_logic
lab=d_tg}
C {devices/lab_pin.sym} 1510 2598 0 0 {name=p134
sig_type=std_logic
lab=dn_d1}
C {devices/lab_pin.sym} 1630 2578 0 1 {name=p135
sig_type=std_logic
lab=dn_g}
C {sg13g2_pr/sg13_lv_pmos.sym} 1810 2578 0 0 {name=T1dnp
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1790 2578 0 0 {name=p136
sig_type=std_logic
lab=dn_g}
C {devices/lab_pin.sym} 1830 2528 0 0 {name=p137
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1830 2628 0 1 {name=p138
sig_type=std_logic
lab=dn_t1}
C {sg13g2_pr/sg13_lv_nmos.sym} 70 2818 0 0 {name=T1dnn
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 2818 0 0 {name=p139
sig_type=std_logic
lab=dn_g}
C {devices/lab_pin.sym} 90 2768 0 1 {name=p140
sig_type=std_logic
lab=dn_t1}
C {devices/lab_pin.sym} 90 2868 0 0 {name=p141
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 370 2818 0 0 {name=Ldnp
l=0.13u
w=2u
ng=1
m=7.5
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 350 2818 0 0 {name=p142
sig_type=std_logic
lab=dn_t1}
C {devices/lab_pin.sym} 390 2768 0 0 {name=p143
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 390 2868 0 1 {name=p144
sig_type=std_logic
lab=dn}
C {sg13g2_pr/sg13_lv_nmos.sym} 620 2818 0 0 {name=Ldnn
l=0.13u
w=2u
ng=1
m=3.5
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 600 2818 0 0 {name=p145
sig_type=std_logic
lab=dn_t1}
C {devices/lab_pin.sym} 640 2768 0 1 {name=p146
sig_type=std_logic
lab=dn}
C {devices/lab_pin.sym} 640 2868 0 0 {name=p147
sig_type=std_logic
lab=vss}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 970 2818 0 0 {name=xdldnb0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 930 2818 0 0 {name=p148
sig_type=std_logic
lab=d_inv}
C {devices/lab_pin.sym} 1010 2818 0 1 {name=p149
sig_type=std_logic
lab=dnb_d0}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1270 2818 0 0 {name=xdldnb1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1230 2818 0 0 {name=p150
sig_type=std_logic
lab=dnb_d0}
C {devices/lab_pin.sym} 1310 2818 0 1 {name=p151
sig_type=std_logic
lab=dnb_d1}
C {sg13g2_stdcells/sg13g2_or2_1.sym} 1570 2818 0 0 {name=xgdnb
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1510 2798 0 0 {name=p152
sig_type=std_logic
lab=d_inv}
C {devices/lab_pin.sym} 1510 2838 0 0 {name=p153
sig_type=std_logic
lab=dnb_d1}
C {devices/lab_pin.sym} 1630 2818 0 1 {name=p154
sig_type=std_logic
lab=dnb_g}
C {sg13g2_pr/sg13_lv_pmos.sym} 1810 2818 0 0 {name=T1dnbp
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 1790 2818 0 0 {name=p155
sig_type=std_logic
lab=dnb_g}
C {devices/lab_pin.sym} 1830 2768 0 0 {name=p156
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1830 2868 0 1 {name=p157
sig_type=std_logic
lab=dnb_t1}
C {sg13g2_pr/sg13_lv_nmos.sym} 70 3058 0 0 {name=T1dnbn
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 3058 0 0 {name=p158
sig_type=std_logic
lab=dnb_g}
C {devices/lab_pin.sym} 90 3008 0 1 {name=p159
sig_type=std_logic
lab=dnb_t1}
C {devices/lab_pin.sym} 90 3108 0 0 {name=p160
sig_type=std_logic
lab=vss}
C {sg13g2_pr/sg13_lv_pmos.sym} 370 3058 0 0 {name=Ldnbp
l=0.13u
w=2u
ng=1
m=7.5
model=sg13_lv_pmos
spiceprefix=X}
C {devices/lab_pin.sym} 350 3058 0 0 {name=p161
sig_type=std_logic
lab=dnb_t1}
C {devices/lab_pin.sym} 390 3008 0 0 {name=p162
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 390 3108 0 1 {name=p163
sig_type=std_logic
lab=dnb}
C {sg13g2_pr/sg13_lv_nmos.sym} 620 3058 0 0 {name=Ldnbn
l=0.13u
w=2u
ng=1
m=3.5
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 600 3058 0 0 {name=p164
sig_type=std_logic
lab=dnb_t1}
C {devices/lab_pin.sym} 640 3008 0 1 {name=p165
sig_type=std_logic
lab=dnb}
C {devices/lab_pin.sym} 640 3108 0 0 {name=p166
sig_type=std_logic
lab=vss}
