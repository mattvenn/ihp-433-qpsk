v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {standard-cell supplies (VDD / VSS properties) and the labelled vdd / vss} 60 290 0 0 0.25 0.25 {}
T {REF side: edge-to-pulse (ref NAND ref through 5 inv_1) into a NAND SR latch; qub drives a dummy AND} 40 -170 0 0 0.35 0.35 {}
T {DIV side: the same; qdb drives a dummy AND} 40 970 0 0 0.35 0.35 {}
T {Reset: R bar = NAND(rst, rst through 2 inv_1)} 1650 530 0 0 0.35 0.35 {}
T {UP (PMOS switch gates): AND delays the turn-off edge; taper 2/4 then 7/15 um; qu -> transmission gate / inverter} 2300 -420 0 0 0.35 0.35 {}
T {DN (NMOS switch gates): OR delays the turn-off edge; taper 2/4 then 7/15 um; qd -> transmission gate / inverter} 2300 1240 0 0 0.35 0.35 {}
T {pfd: latch PFD + make-before-break switch drivers} -20 -664 0 0 0.7 0.7 {}
T {Phase-frequency detector (PFD), Matt's latch PFD and non-overlap driver (docs/cp_results.md Result 6).} -20 -584 0 0 0.3 0.3 {}
T {Source: sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov (the bench's two input inv_1 per clock are test conditioning, not drawn;} -20 -558 0 0 0.3 0.3 {}
T {the reference reaches ref through ref_buf.sch, the divider through mo1). Taper last stage 7 / 15 um is simulated as m = 3.5 / 7.5 fingers of 2 um.} -20 -532 0 0 0.3 0.3 {}
T {Standard cells: supplies VDD = vdd, VSS = vss as instance properties (no supply pins drawn). Bodies: NMOS to vss, PMOS to vdd unless drawn (3-terminal symbols carry the body as a property).} -20 -506 0 0 0.3 0.3 {}
N 40 0 100 0 {
lab=ref}
N 100 0 160 0 {
lab=ref}
N 240 0 300 0 {
lab=pu0}
N 380 0 440 0 {
lab=pu1}
N 520 0 580 0 {
lab=pu2}
N 660 0 720 0 {
lab=pu3}
N 100 0 100 -80 {
lab=ref}
N 100 -80 870 -80 {
lab=ref}
N 870 -80 870 -20 {
lab=ref}
N 870 -20 900 -20 {
lab=ref}
N 800 0 850 0 {
lab=pu4}
N 850 0 850 20 {
lab=pu4}
N 850 20 900 20 {
lab=pu4}
N 1020 0 1080 0 {
lab=sbu}
N 1080 0 1080 -20 {
lab=sbu}
N 1080 -20 1140 -20 {
lab=sbu}
N 1260 0 1290 0 {
lab=lqu}
N 1290 0 1290 70 {
lab=lqu}
N 1290 70 1100 70 {
lab=lqu}
N 1100 70 1100 180 {
lab=lqu}
N 1100 180 1140 180 {
lab=lqu}
N 1260 160 1310 160 {
lab=lqbu}
N 1310 160 1310 100 {
lab=lqbu}
N 1310 100 1120 100 {
lab=lqbu}
N 1120 100 1120 20 {
lab=lqbu}
N 1120 20 1140 20 {
lab=lqbu}
N 1310 160 1410 160 {
lab=lqbu}
N 1290 0 1410 0 {
lab=lqu}
N 1490 0 1560 0 {
lab=qub}
N 1560 0 1560 -20 {
lab=qub}
N 1560 -20 1590 -20 {
lab=qub}
N 1710 0 1760 0 {
lab=dumu}
N 40 800 100 800 {
lab=div}
N 100 800 160 800 {
lab=div}
N 240 800 300 800 {
lab=pd0}
N 380 800 440 800 {
lab=pd1}
N 520 800 580 800 {
lab=pd2}
N 660 800 720 800 {
lab=pd3}
N 100 800 100 720 {
lab=div}
N 100 720 870 720 {
lab=div}
N 870 720 870 780 {
lab=div}
N 870 780 900 780 {
lab=div}
N 800 800 850 800 {
lab=pd4}
N 850 800 850 820 {
lab=pd4}
N 850 820 900 820 {
lab=pd4}
N 1020 800 1080 800 {
lab=sbd}
N 1080 800 1080 780 {
lab=sbd}
N 1080 780 1140 780 {
lab=sbd}
N 1260 800 1290 800 {
lab=lqd}
N 1290 800 1290 730 {
lab=lqd}
N 1290 730 1100 730 {
lab=lqd}
N 1100 730 1100 660 {
lab=lqd}
N 1100 660 1140 660 {
lab=lqd}
N 1260 640 1320 640 {
lab=lqbd}
N 1320 640 1320 860 {
lab=lqbd}
N 1320 860 1120 860 {
lab=lqbd}
N 1120 860 1120 820 {
lab=lqbd}
N 1120 820 1140 820 {
lab=lqbd}
N 1320 640 1410 640 {
lab=lqbd}
N 1290 800 1410 800 {
lab=lqd}
N 1490 800 1560 800 {
lab=qdb}
N 1560 800 1560 780 {
lab=qdb}
N 1560 780 1590 780 {
lab=qdb}
N 1710 800 1760 800 {
lab=dumd}
N 1490 160 1600 160 {
lab=qu}
N 1600 160 1600 380 {
lab=qu}
N 1600 380 1640 380 {
lab=qu}
N 1490 640 1620 640 {
lab=qd}
N 1620 640 1620 420 {
lab=qd}
N 1620 420 1640 420 {
lab=qd}
N 1760 400 1780 400 {
lab=rst}
N 1780 400 1860 400 {
lab=rst}
N 1780 400 1780 330 {
lab=rst}
N 1780 330 2140 330 {
lab=rst}
N 2140 330 2140 380 {
lab=rst}
N 2140 380 2180 380 {
lab=rst}
N 1940 400 2000 400 {
lab=rdl0}
N 2080 400 2120 400 {
lab=rdl1}
N 2120 400 2120 420 {
lab=rdl1}
N 2120 420 2180 420 {
lab=rdl1}
N 2300 400 2340 400 {
lab=rstb}
N 2340 400 2340 480 {
lab=rstb}
N 2340 480 1060 480 {
lab=rstb}
N 1060 140 1060 480 {
lab=rstb}
N 1060 480 1060 620 {
lab=rstb}
N 1060 140 1140 140 {
lab=rstb}
N 1060 620 1140 620 {
lab=rstb}
N 1600 160 2300 160 {
lab=qu}
N 2300 -200 2300 160 {
lab=qu}
N 2300 160 2300 200 {
lab=qu}
N 2400 -250 2400 -200 {
lab=qu}
N 2400 -200 2400 -150 {
lab=qu}
N 2300 -200 2400 -200 {
lab=qu}
N 2400 -310 2400 -330 {
lab=u_tg}
N 2400 -330 2500 -330 {
lab=u_tg}
N 2500 -330 2500 -70 {
lab=u_tg}
N 2500 -70 2400 -70 {
lab=u_tg}
N 2400 -70 2400 -90 {
lab=u_tg}
N 2300 200 2380 200 {
lab=qu}
N 2500 -200 2620 -200 {
lab=u_tg}
N 2700 -200 2800 -200 {
lab=up_d0}
N 2560 -200 2560 -270 {
lab=u_tg}
N 2560 -270 2970 -270 {
lab=u_tg}
N 2970 -270 2970 -220 {
lab=u_tg}
N 2970 -220 3000 -220 {
lab=u_tg}
N 2880 -200 2940 -200 {
lab=up_d1}
N 2940 -200 2940 -180 {
lab=up_d1}
N 2940 -180 3000 -180 {
lab=up_d1}
N 3240 -275 3240 -200 {
lab=up_g}
N 3240 -200 3240 -125 {
lab=up_g}
N 3280 -245 3280 -200 {
lab=up_t1}
N 3280 -200 3280 -155 {
lab=up_t1}
N 3460 -275 3460 -200 {
lab=up_t1}
N 3460 -200 3460 -125 {
lab=up_t1}
N 3500 -245 3500 -200 {
lab=up}
N 3500 -200 3500 -155 {
lab=up}
N 3120 -200 3240 -200 {
lab=up_g}
N 3280 -200 3460 -200 {
lab=up_t1}
N 3500 -200 3620 -200 {
lab=up}
N 3280 -305 3280 -360 {
lab=vdd}
N 3500 -305 3500 -360 {
lab=vdd}
N 3180 -360 3280 -360 {
lab=vdd}
N 3280 -360 3500 -360 {
lab=vdd}
N 3500 -360 3560 -360 {
lab=vdd}
N 3280 -95 3280 -40 {
lab=vss}
N 3500 -95 3500 -40 {
lab=vss}
N 3180 -40 3280 -40 {
lab=vss}
N 3280 -40 3500 -40 {
lab=vss}
N 3500 -40 3560 -40 {
lab=vss}
N 2460 200 2620 200 {
lab=u_inv}
N 2700 200 2800 200 {
lab=upb_d0}
N 2560 200 2560 130 {
lab=u_inv}
N 2560 130 2970 130 {
lab=u_inv}
N 2970 130 2970 180 {
lab=u_inv}
N 2970 180 3000 180 {
lab=u_inv}
N 2880 200 2940 200 {
lab=upb_d1}
N 2940 200 2940 220 {
lab=upb_d1}
N 2940 220 3000 220 {
lab=upb_d1}
N 3240 125 3240 200 {
lab=upb_g}
N 3240 200 3240 275 {
lab=upb_g}
N 3280 155 3280 200 {
lab=upb_t1}
N 3280 200 3280 245 {
lab=upb_t1}
N 3460 125 3460 200 {
lab=upb_t1}
N 3460 200 3460 275 {
lab=upb_t1}
N 3500 155 3500 200 {
lab=upb}
N 3500 200 3500 245 {
lab=upb}
N 3120 200 3240 200 {
lab=upb_g}
N 3280 200 3460 200 {
lab=upb_t1}
N 3500 200 3620 200 {
lab=upb}
N 3280 95 3280 40 {
lab=vdd}
N 3500 95 3500 40 {
lab=vdd}
N 3180 40 3280 40 {
lab=vdd}
N 3280 40 3500 40 {
lab=vdd}
N 3500 40 3560 40 {
lab=vdd}
N 3280 305 3280 360 {
lab=vss}
N 3500 305 3500 360 {
lab=vss}
N 3180 360 3280 360 {
lab=vss}
N 3280 360 3500 360 {
lab=vss}
N 3500 360 3560 360 {
lab=vss}
N 1620 640 2300 640 {
lab=qd}
N 2300 640 2300 1040 {
lab=qd}
N 2400 590 2400 640 {
lab=qd}
N 2400 640 2400 690 {
lab=qd}
N 2300 640 2400 640 {
lab=qd}
N 2400 530 2400 510 {
lab=d_tg}
N 2400 510 2500 510 {
lab=d_tg}
N 2500 510 2500 770 {
lab=d_tg}
N 2500 770 2400 770 {
lab=d_tg}
N 2400 770 2400 750 {
lab=d_tg}
N 2300 1040 2380 1040 {
lab=qd}
N 2500 640 2620 640 {
lab=d_tg}
N 2700 640 2800 640 {
lab=dn_d0}
N 2560 640 2560 570 {
lab=d_tg}
N 2560 570 2970 570 {
lab=d_tg}
N 2970 570 2970 620 {
lab=d_tg}
N 2970 620 3000 620 {
lab=d_tg}
N 2880 640 2940 640 {
lab=dn_d1}
N 2940 640 2940 660 {
lab=dn_d1}
N 2940 660 3000 660 {
lab=dn_d1}
N 3240 565 3240 640 {
lab=dn_g}
N 3240 640 3240 715 {
lab=dn_g}
N 3280 595 3280 640 {
lab=dn_t1}
N 3280 640 3280 685 {
lab=dn_t1}
N 3460 565 3460 640 {
lab=dn_t1}
N 3460 640 3460 715 {
lab=dn_t1}
N 3500 595 3500 640 {
lab=dn}
N 3500 640 3500 685 {
lab=dn}
N 3120 640 3240 640 {
lab=dn_g}
N 3280 640 3460 640 {
lab=dn_t1}
N 3500 640 3620 640 {
lab=dn}
N 3280 535 3280 480 {
lab=vdd}
N 3500 535 3500 480 {
lab=vdd}
N 3180 480 3280 480 {
lab=vdd}
N 3280 480 3500 480 {
lab=vdd}
N 3500 480 3560 480 {
lab=vdd}
N 3280 745 3280 800 {
lab=vss}
N 3500 745 3500 800 {
lab=vss}
N 3180 800 3280 800 {
lab=vss}
N 3280 800 3500 800 {
lab=vss}
N 3500 800 3560 800 {
lab=vss}
N 2460 1040 2620 1040 {
lab=d_inv}
N 2700 1040 2800 1040 {
lab=dnb_d0}
N 2560 1040 2560 970 {
lab=d_inv}
N 2560 970 2970 970 {
lab=d_inv}
N 2970 970 2970 1020 {
lab=d_inv}
N 2970 1020 3000 1020 {
lab=d_inv}
N 2880 1040 2940 1040 {
lab=dnb_d1}
N 2940 1040 2940 1060 {
lab=dnb_d1}
N 2940 1060 3000 1060 {
lab=dnb_d1}
N 3240 965 3240 1040 {
lab=dnb_g}
N 3240 1040 3240 1115 {
lab=dnb_g}
N 3280 995 3280 1040 {
lab=dnb_t1}
N 3280 1040 3280 1085 {
lab=dnb_t1}
N 3460 965 3460 1040 {
lab=dnb_t1}
N 3460 1040 3460 1115 {
lab=dnb_t1}
N 3500 995 3500 1040 {
lab=dnb}
N 3500 1040 3500 1085 {
lab=dnb}
N 3120 1040 3240 1040 {
lab=dnb_g}
N 3280 1040 3460 1040 {
lab=dnb_t1}
N 3500 1040 3620 1040 {
lab=dnb}
N 3280 935 3280 880 {
lab=vdd}
N 3500 935 3500 880 {
lab=vdd}
N 3180 880 3280 880 {
lab=vdd}
N 3280 880 3500 880 {
lab=vdd}
N 3500 880 3560 880 {
lab=vdd}
N 3280 1145 3280 1200 {
lab=vss}
N 3500 1145 3500 1200 {
lab=vss}
N 3180 1200 3280 1200 {
lab=vss}
N 3280 1200 3500 1200 {
lab=vss}
N 3500 1200 3560 1200 {
lab=vss}
C {devices/iopin.sym} 40 300 0 1 {name=p21
lab=vdd}
C {devices/iopin.sym} 40 340 0 1 {name=p22
lab=vss}
C {devices/iopin.sym} 40 0 0 1 {name=p1
lab=ref}
C {devices/iopin.sym} 40 800 0 1 {name=p3
lab=div}
C {devices/iopin.sym} 3620 -200 0 0 {name=p7
lab=up}
C {devices/iopin.sym} 3620 200 0 0 {name=p10
lab=upb}
C {devices/iopin.sym} 3620 640 0 0 {name=p15
lab=dn}
C {devices/iopin.sym} 3620 1040 0 0 {name=p18
lab=dnb}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 200 0 0 0 {name=xpu0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 340 0 0 0 {name=xpu1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 480 0 0 0 {name=xpu2
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 620 0 0 0 {name=xpu3
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 760 0 0 0 {name=xpu4
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 960 0 0 0 {name=xpsu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1200 0 0 0 {name=xlbu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1200 160 0 0 {name=xltu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1450 160 0 0 {name=xoqu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1450 0 0 0 {name=xoqbu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 1650 0 0 0 {name=xdumu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1590 20 0 0 {name=p2
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 200 800 0 0 {name=xpd0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 340 800 0 0 {name=xpd1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 480 800 0 0 {name=xpd2
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 620 800 0 0 {name=xpd3
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 760 800 0 0 {name=xpd4
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 960 800 0 0 {name=xpsd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1200 800 0 0 {name=xlbd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1200 640 0 0 {name=xltd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1450 640 0 0 {name=xoqd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1450 800 0 0 {name=xoqbd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 1650 800 0 0 {name=xdumd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1590 820 0 0 {name=p4
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 1700 400 0 0 {name=xand
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1900 400 0 0 {name=xrdl0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2040 400 0 0 {name=xrdl1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 2240 400 0 0 {name=xrn
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13_lv_nmos3.sym} 2380 -280 0 0 {name=TGnu
l=0.13u
w=0.74u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 2380 -120 0 0 {name=TGpu
l=0.13u
w=1.12u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {devices/lab_pin.sym} 2360 -280 0 0 {name=p5
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 2360 -120 0 0 {name=p6
sig_type=std_logic
lab=vss}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2420 200 0 0 {name=xiu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2660 -200 0 0 {name=xdlup0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2840 -200 0 0 {name=xdlup1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 3060 -200 0 0 {name=xgup
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13_lv_pmos3.sym} 3260 -275 0 0 {name=T1upp
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3260 -125 0 0 {name=T1upn
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 3480 -275 0 0 {name=Lupp
l=0.13u
w=2u
ng=1
m=7.5
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3480 -125 0 0 {name=Lupn
l=0.13u
w=2u
ng=1
m=3.5
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3180 -360 0 0 {name=p8
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 3180 -40 0 0 {name=p9
sig_type=std_logic
lab=vss}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2660 200 0 0 {name=xdlupb0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2840 200 0 0 {name=xdlupb1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 3060 200 0 0 {name=xgupb
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13_lv_pmos3.sym} 3260 125 0 0 {name=T1upbp
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3260 275 0 0 {name=T1upbn
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 3480 125 0 0 {name=Lupbp
l=0.13u
w=2u
ng=1
m=7.5
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3480 275 0 0 {name=Lupbn
l=0.13u
w=2u
ng=1
m=3.5
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3180 40 0 0 {name=p11
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 3180 360 0 0 {name=p12
sig_type=std_logic
lab=vss}
C {sg13_lv_nmos3.sym} 2380 560 0 0 {name=TGnd
l=0.13u
w=0.74u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 2380 720 0 0 {name=TGpd
l=0.13u
w=1.12u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {devices/lab_pin.sym} 2360 560 0 0 {name=p13
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 2360 720 0 0 {name=p14
sig_type=std_logic
lab=vss}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2420 1040 0 0 {name=xid
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2660 640 0 0 {name=xdldn0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2840 640 0 0 {name=xdldn1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_or2_1.sym} 3060 640 0 0 {name=xgdn
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13_lv_pmos3.sym} 3260 565 0 0 {name=T1dnp
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3260 715 0 0 {name=T1dnn
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 3480 565 0 0 {name=Ldnp
l=0.13u
w=2u
ng=1
m=7.5
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3480 715 0 0 {name=Ldnn
l=0.13u
w=2u
ng=1
m=3.5
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3180 480 0 0 {name=p16
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 3180 800 0 0 {name=p17
sig_type=std_logic
lab=vss}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2660 1040 0 0 {name=xdldnb0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2840 1040 0 0 {name=xdldnb1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_or2_1.sym} 3060 1040 0 0 {name=xgdnb
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13_lv_pmos3.sym} 3260 965 0 0 {name=T1dnbp
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3260 1115 0 0 {name=T1dnbn
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 3480 965 0 0 {name=Ldnbp
l=0.13u
w=2u
ng=1
m=7.5
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3480 1115 0 0 {name=Ldnbn
l=0.13u
w=2u
ng=1
m=3.5
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3180 880 0 0 {name=p19
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 3180 1200 0 0 {name=p20
sig_type=std_logic
lab=vss}
C {devices/lab_wire.sym} 270 0 0 0 {name=w1
sig_type=std_logic
lab=pu0}
C {devices/lab_wire.sym} 410 0 0 0 {name=w2
sig_type=std_logic
lab=pu1}
C {devices/lab_wire.sym} 550 0 0 0 {name=w3
sig_type=std_logic
lab=pu2}
C {devices/lab_wire.sym} 690 0 0 0 {name=w4
sig_type=std_logic
lab=pu3}
C {devices/lab_wire.sym} 825 0 0 0 {name=w5
sig_type=std_logic
lab=pu4}
C {devices/lab_wire.sym} 1050 0 0 0 {name=w6
sig_type=std_logic
lab=sbu}
C {devices/lab_wire.sym} 1195 70 0 0 {name=w7
sig_type=std_logic
lab=lqu}
C {devices/lab_wire.sym} 1215 100 0 0 {name=w8
sig_type=std_logic
lab=lqbu}
C {devices/lab_wire.sym} 1525 0 0 0 {name=w9
sig_type=std_logic
lab=qub}
C {devices/lab_wire.sym} 1735 0 0 0 {name=w10
sig_type=std_logic
lab=dumu}
C {devices/lab_wire.sym} 270 800 0 0 {name=w11
sig_type=std_logic
lab=pd0}
C {devices/lab_wire.sym} 410 800 0 0 {name=w12
sig_type=std_logic
lab=pd1}
C {devices/lab_wire.sym} 550 800 0 0 {name=w13
sig_type=std_logic
lab=pd2}
C {devices/lab_wire.sym} 690 800 0 0 {name=w14
sig_type=std_logic
lab=pd3}
C {devices/lab_wire.sym} 825 800 0 0 {name=w15
sig_type=std_logic
lab=pd4}
C {devices/lab_wire.sym} 1050 800 0 0 {name=w16
sig_type=std_logic
lab=sbd}
C {devices/lab_wire.sym} 1195 730 0 0 {name=w17
sig_type=std_logic
lab=lqd}
C {devices/lab_wire.sym} 1320 750 0 0 {name=w18
sig_type=std_logic
lab=lqbd}
C {devices/lab_wire.sym} 1525 800 0 0 {name=w19
sig_type=std_logic
lab=qdb}
C {devices/lab_wire.sym} 1735 800 0 0 {name=w20
sig_type=std_logic
lab=dumd}
C {devices/lab_wire.sym} 1950 160 0 0 {name=w21
sig_type=std_logic
lab=qu}
C {devices/lab_wire.sym} 1960 640 0 0 {name=w22
sig_type=std_logic
lab=qd}
C {devices/lab_wire.sym} 1960 330 0 0 {name=w23
sig_type=std_logic
lab=rst}
C {devices/lab_wire.sym} 1970 400 0 0 {name=w24
sig_type=std_logic
lab=rdl0}
C {devices/lab_wire.sym} 2150 420 0 0 {name=w25
sig_type=std_logic
lab=rdl1}
C {devices/lab_wire.sym} 1700 480 0 0 {name=w26
sig_type=std_logic
lab=rstb}
C {devices/lab_wire.sym} 2765 -270 0 0 {name=w27
sig_type=std_logic
lab=u_tg}
C {devices/lab_wire.sym} 2750 -200 0 0 {name=w28
sig_type=std_logic
lab=up_d0}
C {devices/lab_wire.sym} 2910 -200 0 0 {name=w29
sig_type=std_logic
lab=up_d1}
C {devices/lab_wire.sym} 3180 -200 0 0 {name=w30
sig_type=std_logic
lab=up_g}
C {devices/lab_wire.sym} 3370 -200 0 0 {name=w31
sig_type=std_logic
lab=up_t1}
C {devices/lab_wire.sym} 2765 130 0 0 {name=w32
sig_type=std_logic
lab=u_inv}
C {devices/lab_wire.sym} 2750 200 0 0 {name=w33
sig_type=std_logic
lab=upb_d0}
C {devices/lab_wire.sym} 2910 200 0 0 {name=w34
sig_type=std_logic
lab=upb_d1}
C {devices/lab_wire.sym} 3180 200 0 0 {name=w35
sig_type=std_logic
lab=upb_g}
C {devices/lab_wire.sym} 3370 200 0 0 {name=w36
sig_type=std_logic
lab=upb_t1}
C {devices/lab_wire.sym} 2765 570 0 0 {name=w37
sig_type=std_logic
lab=d_tg}
C {devices/lab_wire.sym} 2750 640 0 0 {name=w38
sig_type=std_logic
lab=dn_d0}
C {devices/lab_wire.sym} 2910 640 0 0 {name=w39
sig_type=std_logic
lab=dn_d1}
C {devices/lab_wire.sym} 3180 640 0 0 {name=w40
sig_type=std_logic
lab=dn_g}
C {devices/lab_wire.sym} 3370 640 0 0 {name=w41
sig_type=std_logic
lab=dn_t1}
C {devices/lab_wire.sym} 2765 970 0 0 {name=w42
sig_type=std_logic
lab=d_inv}
C {devices/lab_wire.sym} 2750 1040 0 0 {name=w43
sig_type=std_logic
lab=dnb_d0}
C {devices/lab_wire.sym} 2910 1040 0 0 {name=w44
sig_type=std_logic
lab=dnb_d1}
C {devices/lab_wire.sym} 3180 1040 0 0 {name=w45
sig_type=std_logic
lab=dnb_g}
C {devices/lab_wire.sym} 3370 1040 0 0 {name=w46
sig_type=std_logic
lab=dnb_t1}
