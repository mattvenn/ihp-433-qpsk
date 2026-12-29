v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {standard-cell supplies (VDD / VSS properties) and the labelled vdd / vss} 60 -50 0 0 0.25 0.25 {}
T {UP side: ref edge-to-pulse (ref NAND ref through 5 inv_1) into a NAND SR latch; qub drives a dummy AND} 40 -760 0 0 0.35 0.35 {}
T {DN side (mirrored): the same from div; qdb drives a dummy AND} 40 680 0 0 0.35 0.35 {}
T {Reset: rstb = NAND(rst, rst through 2 inv_1), back to both latches} 1880 150 0 0 0.35 0.35 {}
T {UP drivers (PMOS switch gates): qu -> transmission gate / inverter; AND delays the turn-off edge; taper 2/4 then 7/15 um} 2780 -1020 0 0 0.35 0.35 {}
T {DN drivers (NMOS switch gates): qd -> transmission gate / inverter; OR delays the turn-off edge; taper 2/4 then 7/15 um} 2780 980 0 0 0.35 0.35 {}
T {pfd: latch PFD + make-before-break switch drivers} -20 -1264 0 0 0.7 0.7 {}
T {Phase-frequency detector (PFD), Matt's latch PFD and non-overlap driver (docs/cp_results.md Result 6).} -20 -1184 0 0 0.3 0.3 {}
T {Source: sim/cp/cp_pfd.py --pfd latch --pinv 5 --drv nov (the bench's two input inv_1 per clock are test conditioning, not drawn;} -20 -1158 0 0 0.3 0.3 {}
T {the reference reaches ref through ref_buf.sch, the divider through mo1). Taper last stage 7 / 15 um is simulated as m = 3.5 / 7.5 fingers of 2 um.} -20 -1132 0 0 0.3 0.3 {}
T {Standard cells: supplies VDD = vdd, VSS = vss as instance properties (no supply pins drawn). Bodies: NMOS to vss, PMOS to vdd unless drawn (3-terminal symbols carry the body as a property).} -20 -1106 0 0 0.3 0.3 {}
N 40 -560 100 -560 {
lab=ref}
N 100 -560 160 -560 {
lab=ref}
N 240 -560 340 -560 {
lab=pu0}
N 420 -560 520 -560 {
lab=pu1}
N 600 -560 700 -560 {
lab=pu2}
N 780 -560 880 -560 {
lab=pu3}
N 100 -560 100 -640 {
lab=ref}
N 100 -640 1070 -640 {
lab=ref}
N 1070 -640 1070 -580 {
lab=ref}
N 1070 -580 1100 -580 {
lab=ref}
N 960 -560 1050 -560 {
lab=pu4}
N 1050 -560 1050 -540 {
lab=pu4}
N 1050 -540 1100 -540 {
lab=pu4}
N 1220 -560 1300 -560 {
lab=sbu}
N 1300 -560 1300 -580 {
lab=sbu}
N 1300 -580 1380 -580 {
lab=sbu}
N 1500 -560 1530 -560 {
lab=lqu}
N 1530 -560 1650 -560 {
lab=lqu}
N 1530 -560 1530 -480 {
lab=lqu}
N 1530 -480 1340 -480 {
lab=lqu}
N 1340 -480 1340 -380 {
lab=lqu}
N 1340 -380 1380 -380 {
lab=lqu}
N 1500 -400 1550 -400 {
lab=lqbu}
N 1550 -400 1650 -400 {
lab=lqbu}
N 1550 -400 1550 -500 {
lab=lqbu}
N 1550 -500 1360 -500 {
lab=lqbu}
N 1360 -500 1360 -540 {
lab=lqbu}
N 1360 -540 1380 -540 {
lab=lqbu}
N 1730 -560 1790 -560 {
lab=qub}
N 1790 -560 1790 -580 {
lab=qub}
N 1790 -580 1850 -580 {
lab=qub}
N 1970 -560 2020 -560 {
lab=dumu}
N 40 560 100 560 {
lab=div}
N 100 560 160 560 {
lab=div}
N 240 560 340 560 {
lab=pd0}
N 420 560 520 560 {
lab=pd1}
N 600 560 700 560 {
lab=pd2}
N 780 560 880 560 {
lab=pd3}
N 100 560 100 480 {
lab=div}
N 100 480 1070 480 {
lab=div}
N 1070 480 1070 540 {
lab=div}
N 1070 540 1100 540 {
lab=div}
N 960 560 1050 560 {
lab=pd4}
N 1050 560 1050 580 {
lab=pd4}
N 1050 580 1100 580 {
lab=pd4}
N 1220 560 1300 560 {
lab=sbd}
N 1300 560 1300 540 {
lab=sbd}
N 1300 540 1380 540 {
lab=sbd}
N 1500 560 1530 560 {
lab=lqd}
N 1530 560 1650 560 {
lab=lqd}
N 1530 560 1530 480 {
lab=lqd}
N 1530 480 1340 480 {
lab=lqd}
N 1340 480 1340 420 {
lab=lqd}
N 1340 420 1380 420 {
lab=lqd}
N 1500 400 1550 400 {
lab=lqbd}
N 1550 400 1650 400 {
lab=lqbd}
N 1550 400 1550 500 {
lab=lqbd}
N 1550 500 1360 500 {
lab=lqbd}
N 1360 500 1360 580 {
lab=lqbd}
N 1360 580 1380 580 {
lab=lqbd}
N 1730 560 1790 560 {
lab=qdb}
N 1790 560 1790 540 {
lab=qdb}
N 1790 540 1850 540 {
lab=qdb}
N 1970 560 2020 560 {
lab=dumd}
N 1800 -400 1800 -20 {
lab=qu}
N 1800 -20 1860 -20 {
lab=qu}
N 1800 400 1800 20 {
lab=qd}
N 1800 20 1860 20 {
lab=qd}
N 1980 0 2000 0 {
lab=rst}
N 2000 0 2080 0 {
lab=rst}
N 2000 0 2000 -70 {
lab=rst}
N 2000 -70 2420 -70 {
lab=rst}
N 2420 -70 2420 -20 {
lab=rst}
N 2420 -20 2460 -20 {
lab=rst}
N 2160 0 2260 0 {
lab=rdl0}
N 2340 0 2400 0 {
lab=rdl1}
N 2400 0 2400 20 {
lab=rdl1}
N 2400 20 2460 20 {
lab=rdl1}
N 2580 0 2620 0 {
lab=rstb}
N 2620 0 2620 100 {
lab=rstb}
N 2620 100 1300 100 {
lab=rstb}
N 1300 -420 1300 100 {
lab=rstb}
N 1300 100 1300 380 {
lab=rstb}
N 1300 -420 1380 -420 {
lab=rstb}
N 1300 380 1380 380 {
lab=rstb}
N 1730 -400 1800 -400 {
lab=qu}
N 1800 -400 2780 -400 {
lab=qu}
N 2780 -400 2780 -760 {
lab=qu}
N 2780 -760 2870 -760 {
lab=qu}
N 2870 -860 2870 -760 {
lab=qu}
N 2870 -760 2870 -660 {
lab=qu}
N 2930 -860 2930 -760 {
lab=u_tg}
N 2930 -760 2930 -660 {
lab=u_tg}
N 2780 -400 2860 -400 {
lab=qu}
N 2930 -760 3040 -760 {
lab=u_tg}
N 3040 -760 3080 -760 {
lab=u_tg}
N 3160 -760 3260 -760 {
lab=up_d0}
N 3040 -760 3040 -830 {
lab=u_tg}
N 3040 -830 3440 -830 {
lab=u_tg}
N 3440 -830 3440 -780 {
lab=u_tg}
N 3440 -780 3480 -780 {
lab=u_tg}
N 3340 -760 3420 -760 {
lab=up_d1}
N 3420 -760 3420 -740 {
lab=up_d1}
N 3420 -740 3480 -740 {
lab=up_d1}
N 3700 -835 3700 -760 {
lab=up_g}
N 3700 -760 3700 -685 {
lab=up_g}
N 3740 -805 3740 -760 {
lab=up_t1}
N 3740 -760 3740 -715 {
lab=up_t1}
N 3940 -835 3940 -760 {
lab=up_t1}
N 3940 -760 3940 -685 {
lab=up_t1}
N 3980 -805 3980 -760 {
lab=up}
N 3980 -760 3980 -715 {
lab=up}
N 3600 -760 3700 -760 {
lab=up_g}
N 3740 -760 3940 -760 {
lab=up_t1}
N 3980 -760 4140 -760 {
lab=up}
N 3740 -865 3740 -920 {
lab=vdd}
N 3980 -865 3980 -920 {
lab=vdd}
N 3640 -920 3740 -920 {
lab=vdd}
N 3740 -920 3980 -920 {
lab=vdd}
N 3980 -920 4100 -920 {
lab=vdd}
N 3740 -655 3740 -600 {
lab=vss}
N 3980 -655 3980 -600 {
lab=vss}
N 3640 -600 3740 -600 {
lab=vss}
N 3740 -600 3980 -600 {
lab=vss}
N 3980 -600 4100 -600 {
lab=vss}
N 2940 -400 3040 -400 {
lab=u_inv}
N 3040 -400 3080 -400 {
lab=u_inv}
N 3160 -400 3260 -400 {
lab=upb_d0}
N 3040 -400 3040 -470 {
lab=u_inv}
N 3040 -470 3440 -470 {
lab=u_inv}
N 3440 -470 3440 -420 {
lab=u_inv}
N 3440 -420 3480 -420 {
lab=u_inv}
N 3340 -400 3420 -400 {
lab=upb_d1}
N 3420 -400 3420 -380 {
lab=upb_d1}
N 3420 -380 3480 -380 {
lab=upb_d1}
N 3700 -475 3700 -400 {
lab=upb_g}
N 3700 -400 3700 -325 {
lab=upb_g}
N 3740 -445 3740 -400 {
lab=upb_t1}
N 3740 -400 3740 -355 {
lab=upb_t1}
N 3940 -475 3940 -400 {
lab=upb_t1}
N 3940 -400 3940 -325 {
lab=upb_t1}
N 3980 -445 3980 -400 {
lab=upb}
N 3980 -400 3980 -355 {
lab=upb}
N 3600 -400 3700 -400 {
lab=upb_g}
N 3740 -400 3940 -400 {
lab=upb_t1}
N 3980 -400 4140 -400 {
lab=upb}
N 3740 -505 3740 -560 {
lab=vdd}
N 3980 -505 3980 -560 {
lab=vdd}
N 3640 -560 3740 -560 {
lab=vdd}
N 3740 -560 3980 -560 {
lab=vdd}
N 3980 -560 4100 -560 {
lab=vdd}
N 3740 -295 3740 -240 {
lab=vss}
N 3980 -295 3980 -240 {
lab=vss}
N 3640 -240 3740 -240 {
lab=vss}
N 3740 -240 3980 -240 {
lab=vss}
N 3980 -240 4100 -240 {
lab=vss}
N 1730 400 1800 400 {
lab=qd}
N 1800 400 2780 400 {
lab=qd}
N 2780 400 2780 760 {
lab=qd}
N 2780 760 2870 760 {
lab=qd}
N 2870 660 2870 760 {
lab=qd}
N 2870 760 2870 860 {
lab=qd}
N 2930 660 2930 760 {
lab=d_tg}
N 2930 760 2930 860 {
lab=d_tg}
N 2780 400 2860 400 {
lab=qd}
N 2930 760 3040 760 {
lab=d_tg}
N 3040 760 3080 760 {
lab=d_tg}
N 3160 760 3260 760 {
lab=dn_d0}
N 3040 760 3040 690 {
lab=d_tg}
N 3040 690 3440 690 {
lab=d_tg}
N 3440 690 3440 740 {
lab=d_tg}
N 3440 740 3480 740 {
lab=d_tg}
N 3340 760 3420 760 {
lab=dn_d1}
N 3420 760 3420 780 {
lab=dn_d1}
N 3420 780 3480 780 {
lab=dn_d1}
N 3700 685 3700 760 {
lab=dn_g}
N 3700 760 3700 835 {
lab=dn_g}
N 3740 715 3740 760 {
lab=dn_t1}
N 3740 760 3740 805 {
lab=dn_t1}
N 3940 685 3940 760 {
lab=dn_t1}
N 3940 760 3940 835 {
lab=dn_t1}
N 3980 715 3980 760 {
lab=dn}
N 3980 760 3980 805 {
lab=dn}
N 3600 760 3700 760 {
lab=dn_g}
N 3740 760 3940 760 {
lab=dn_t1}
N 3980 760 4140 760 {
lab=dn}
N 3740 655 3740 600 {
lab=vdd}
N 3980 655 3980 600 {
lab=vdd}
N 3640 600 3740 600 {
lab=vdd}
N 3740 600 3980 600 {
lab=vdd}
N 3980 600 4100 600 {
lab=vdd}
N 3740 865 3740 920 {
lab=vss}
N 3980 865 3980 920 {
lab=vss}
N 3640 920 3740 920 {
lab=vss}
N 3740 920 3980 920 {
lab=vss}
N 3980 920 4100 920 {
lab=vss}
N 2940 400 3040 400 {
lab=d_inv}
N 3040 400 3080 400 {
lab=d_inv}
N 3160 400 3260 400 {
lab=dnb_d0}
N 3040 400 3040 330 {
lab=d_inv}
N 3040 330 3440 330 {
lab=d_inv}
N 3440 330 3440 380 {
lab=d_inv}
N 3440 380 3480 380 {
lab=d_inv}
N 3340 400 3420 400 {
lab=dnb_d1}
N 3420 400 3420 420 {
lab=dnb_d1}
N 3420 420 3480 420 {
lab=dnb_d1}
N 3700 325 3700 400 {
lab=dnb_g}
N 3700 400 3700 475 {
lab=dnb_g}
N 3740 355 3740 400 {
lab=dnb_t1}
N 3740 400 3740 445 {
lab=dnb_t1}
N 3940 325 3940 400 {
lab=dnb_t1}
N 3940 400 3940 475 {
lab=dnb_t1}
N 3980 355 3980 400 {
lab=dnb}
N 3980 400 3980 445 {
lab=dnb}
N 3600 400 3700 400 {
lab=dnb_g}
N 3740 400 3940 400 {
lab=dnb_t1}
N 3980 400 4140 400 {
lab=dnb}
N 3740 295 3740 240 {
lab=vdd}
N 3980 295 3980 240 {
lab=vdd}
N 3640 240 3740 240 {
lab=vdd}
N 3740 240 3980 240 {
lab=vdd}
N 3980 240 4100 240 {
lab=vdd}
N 3740 505 3740 560 {
lab=vss}
N 3980 505 3980 560 {
lab=vss}
N 3640 560 3740 560 {
lab=vss}
N 3740 560 3980 560 {
lab=vss}
N 3980 560 4100 560 {
lab=vss}
C {devices/iopin.sym} 40 -40 0 1 {name=p21
lab=vdd}
C {devices/iopin.sym} 40 0 0 1 {name=p22
lab=vss}
C {devices/iopin.sym} 40 -560 0 1 {name=p1
lab=ref}
C {devices/iopin.sym} 40 560 0 1 {name=p3
lab=div}
C {devices/iopin.sym} 4140 -760 0 0 {name=p7
lab=up}
C {devices/iopin.sym} 4140 -400 0 0 {name=p10
lab=upb}
C {devices/iopin.sym} 4140 760 0 0 {name=p15
lab=dn}
C {devices/iopin.sym} 4140 400 0 0 {name=p18
lab=dnb}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 200 -560 0 0 {name=xpu0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 380 -560 0 0 {name=xpu1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 560 -560 0 0 {name=xpu2
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 740 -560 0 0 {name=xpu3
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 920 -560 0 0 {name=xpu4
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1160 -560 0 0 {name=xpsu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1440 -560 0 0 {name=xlbu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1440 -400 0 0 {name=xltu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1690 -400 0 0 {name=xoqu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1690 -560 0 0 {name=xoqbu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 1910 -560 0 0 {name=xdumu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1850 -540 0 0 {name=p2
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 200 560 0 0 {name=xpd0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 380 560 0 0 {name=xpd1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 560 560 0 0 {name=xpd2
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 740 560 0 0 {name=xpd3
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 920 560 0 0 {name=xpd4
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1160 560 0 0 {name=xpsd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1440 560 0 0 {name=xlbd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 1440 400 0 0 {name=xltd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1690 400 0 0 {name=xoqd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1690 560 0 0 {name=xoqbd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 1910 560 0 0 {name=xdumd
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1850 580 0 0 {name=p4
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 1920 0 0 0 {name=xand
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2120 0 0 0 {name=xrdl0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2300 0 0 0 {name=xrdl1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_nand2_1.sym} 2520 0 0 0 {name=xrn
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13_lv_nmos3.sym} 2900 -880 1 0 {name=TGnu
l=0.13u
w=0.74u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 2900 -640 3 0 {name=TGpu
l=0.13u
w=1.12u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {devices/lab_pin.sym} 2900 -900 0 0 {name=p5
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 2900 -620 0 0 {name=p6
sig_type=std_logic
lab=vss}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2900 -400 0 0 {name=xiu
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 3120 -760 0 0 {name=xdlup0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 3300 -760 0 0 {name=xdlup1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 3540 -760 0 0 {name=xgup
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13_lv_pmos3.sym} 3720 -835 0 0 {name=T1upp
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3720 -685 0 0 {name=T1upn
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 3960 -835 0 0 {name=Lupp
l=0.13u
w=2u
ng=1
m=7.5
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3960 -685 0 0 {name=Lupn
l=0.13u
w=2u
ng=1
m=3.5
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3640 -920 0 0 {name=p8
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 3640 -600 0 0 {name=p9
sig_type=std_logic
lab=vss}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 3120 -400 0 0 {name=xdlupb0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 3300 -400 0 0 {name=xdlupb1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 3540 -400 0 0 {name=xgupb
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13_lv_pmos3.sym} 3720 -475 0 0 {name=T1upbp
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3720 -325 0 0 {name=T1upbn
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 3960 -475 0 0 {name=Lupbp
l=0.13u
w=2u
ng=1
m=7.5
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3960 -325 0 0 {name=Lupbn
l=0.13u
w=2u
ng=1
m=3.5
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3640 -560 0 0 {name=p11
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 3640 -240 0 0 {name=p12
sig_type=std_logic
lab=vss}
C {sg13_lv_nmos3.sym} 2900 640 1 0 {name=TGnd
l=0.13u
w=0.74u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 2900 880 3 0 {name=TGpd
l=0.13u
w=1.12u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {devices/lab_pin.sym} 2900 620 0 0 {name=p13
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 2900 900 0 0 {name=p14
sig_type=std_logic
lab=vss}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 2900 400 0 0 {name=xid
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 3120 760 0 0 {name=xdldn0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 3300 760 0 0 {name=xdldn1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_or2_1.sym} 3540 760 0 0 {name=xgdn
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13_lv_pmos3.sym} 3720 685 0 0 {name=T1dnp
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3720 835 0 0 {name=T1dnn
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 3960 685 0 0 {name=Ldnp
l=0.13u
w=2u
ng=1
m=7.5
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3960 835 0 0 {name=Ldnn
l=0.13u
w=2u
ng=1
m=3.5
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3640 600 0 0 {name=p16
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 3640 920 0 0 {name=p17
sig_type=std_logic
lab=vss}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 3120 400 0 0 {name=xdldnb0
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 3300 400 0 0 {name=xdldnb1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_or2_1.sym} 3540 400 0 0 {name=xgdnb
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13_lv_pmos3.sym} 3720 325 0 0 {name=T1dnbp
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3720 475 0 0 {name=T1dnbn
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 3960 325 0 0 {name=Ldnbp
l=0.13u
w=2u
ng=1
m=7.5
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3960 475 0 0 {name=Ldnbn
l=0.13u
w=2u
ng=1
m=3.5
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3640 240 0 0 {name=p19
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 3640 560 0 0 {name=p20
sig_type=std_logic
lab=vss}
C {devices/lab_wire.sym} 290 -560 0 0 {name=w1
sig_type=std_logic
lab=pu0}
C {devices/lab_wire.sym} 470 -560 0 0 {name=w2
sig_type=std_logic
lab=pu1}
C {devices/lab_wire.sym} 650 -560 0 0 {name=w3
sig_type=std_logic
lab=pu2}
C {devices/lab_wire.sym} 830 -560 0 0 {name=w4
sig_type=std_logic
lab=pu3}
C {devices/lab_wire.sym} 1005 -560 0 0 {name=w5
sig_type=std_logic
lab=pu4}
C {devices/lab_wire.sym} 1260 -560 0 0 {name=w6
sig_type=std_logic
lab=sbu}
C {devices/lab_wire.sym} 1435 -480 0 0 {name=w7
sig_type=std_logic
lab=lqu}
C {devices/lab_wire.sym} 1455 -500 0 0 {name=w8
sig_type=std_logic
lab=lqbu}
C {devices/lab_wire.sym} 1760 -560 0 0 {name=w9
sig_type=std_logic
lab=qub}
C {devices/lab_wire.sym} 1995 -560 0 0 {name=w10
sig_type=std_logic
lab=dumu}
C {devices/lab_wire.sym} 290 560 0 0 {name=w11
sig_type=std_logic
lab=pd0}
C {devices/lab_wire.sym} 470 560 0 0 {name=w12
sig_type=std_logic
lab=pd1}
C {devices/lab_wire.sym} 650 560 0 0 {name=w13
sig_type=std_logic
lab=pd2}
C {devices/lab_wire.sym} 830 560 0 0 {name=w14
sig_type=std_logic
lab=pd3}
C {devices/lab_wire.sym} 1005 560 0 0 {name=w15
sig_type=std_logic
lab=pd4}
C {devices/lab_wire.sym} 1260 560 0 0 {name=w16
sig_type=std_logic
lab=sbd}
C {devices/lab_wire.sym} 1435 480 0 0 {name=w17
sig_type=std_logic
lab=lqd}
C {devices/lab_wire.sym} 1455 500 0 0 {name=w18
sig_type=std_logic
lab=lqbd}
C {devices/lab_wire.sym} 1760 560 0 0 {name=w19
sig_type=std_logic
lab=qdb}
C {devices/lab_wire.sym} 1995 560 0 0 {name=w20
sig_type=std_logic
lab=dumd}
C {devices/lab_wire.sym} 2290 -400 0 0 {name=w21
sig_type=std_logic
lab=qu}
C {devices/lab_wire.sym} 2290 400 0 0 {name=w22
sig_type=std_logic
lab=qd}
C {devices/lab_wire.sym} 2210 -70 0 0 {name=w23
sig_type=std_logic
lab=rst}
C {devices/lab_wire.sym} 2210 0 0 0 {name=w24
sig_type=std_logic
lab=rdl0}
C {devices/lab_wire.sym} 2370 0 0 0 {name=w25
sig_type=std_logic
lab=rdl1}
C {devices/lab_wire.sym} 1960 100 0 0 {name=w26
sig_type=std_logic
lab=rstb}
C {devices/lab_wire.sym} 3240 -830 0 0 {name=w27
sig_type=std_logic
lab=u_tg}
C {devices/lab_wire.sym} 3210 -760 0 0 {name=w28
sig_type=std_logic
lab=up_d0}
C {devices/lab_wire.sym} 3380 -760 0 0 {name=w29
sig_type=std_logic
lab=up_d1}
C {devices/lab_wire.sym} 3650 -760 0 0 {name=w30
sig_type=std_logic
lab=up_g}
C {devices/lab_wire.sym} 3840 -760 0 0 {name=w31
sig_type=std_logic
lab=up_t1}
C {devices/lab_wire.sym} 3240 -470 0 0 {name=w32
sig_type=std_logic
lab=u_inv}
C {devices/lab_wire.sym} 3210 -400 0 0 {name=w33
sig_type=std_logic
lab=upb_d0}
C {devices/lab_wire.sym} 3380 -400 0 0 {name=w34
sig_type=std_logic
lab=upb_d1}
C {devices/lab_wire.sym} 3650 -400 0 0 {name=w35
sig_type=std_logic
lab=upb_g}
C {devices/lab_wire.sym} 3840 -400 0 0 {name=w36
sig_type=std_logic
lab=upb_t1}
C {devices/lab_wire.sym} 3240 690 0 0 {name=w37
sig_type=std_logic
lab=d_tg}
C {devices/lab_wire.sym} 3210 760 0 0 {name=w38
sig_type=std_logic
lab=dn_d0}
C {devices/lab_wire.sym} 3380 760 0 0 {name=w39
sig_type=std_logic
lab=dn_d1}
C {devices/lab_wire.sym} 3650 760 0 0 {name=w40
sig_type=std_logic
lab=dn_g}
C {devices/lab_wire.sym} 3840 760 0 0 {name=w41
sig_type=std_logic
lab=dn_t1}
C {devices/lab_wire.sym} 3240 330 0 0 {name=w42
sig_type=std_logic
lab=d_inv}
C {devices/lab_wire.sym} 3210 400 0 0 {name=w43
sig_type=std_logic
lab=dnb_d0}
C {devices/lab_wire.sym} 3380 400 0 0 {name=w44
sig_type=std_logic
lab=dnb_d1}
C {devices/lab_wire.sym} 3650 400 0 0 {name=w45
sig_type=std_logic
lab=dnb_g}
C {devices/lab_wire.sym} 3840 400 0 0 {name=w46
sig_type=std_logic
lab=dnb_t1}
