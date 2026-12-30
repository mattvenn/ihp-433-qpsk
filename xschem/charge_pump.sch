v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {Layout dummies (one finger at each end of each matched row): all terminals on the rail} -100 620 0 0 0.3 0.3 {}
T {from the PFD} -130 -260 0 0 0.3 0.3 {}
T {Current-steering pump: sources MPS 320/0.5, MNS 68 (+8, +16 trim) x 2/4; switches 24/0.13, 20/0.13; C_dum 2 pF} -100 370 0 0 0.35 0.35 {}
T {Bias (Matt, 2026-12-30): icp_ref -> MNR 8 x 2/4 (x10 to I_cp at 80 fingers); hv_ref -> MHR 8 x 2/4 hv, 2 uA a finger; mirrors 4 um long (Matt)} -160 405 0 0 0.35 0.35 {}
T {Dummy buffer (3.3 V hv OTA, output stage from 1.2 V): holds dummy at vctrl} 1000 405 0 0 0.35 0.35 {}
T {Replica (1/4 size, always on) + replica amplifier (3.3 V hv): sets pb so that rep = vctrl; 2 uA first stage, 200 uA output stage; Cc 30 pF, Rz 1 kOhm; MNSr 17 + 2 + 4 (trim)} 2200 370 0 0 0.35 0.35 {}
T {charge_pump: current-steering charge pump, replica bias, dummy buffer} -220 -958 0 0 0.7 0.7 {}
T {Charge pump (CP), Matt's topology and switches; sources, replica and amplifiers first cut by the AI, re-sized by Matt} -220 -878 0 0 0.3 0.3 {}
T {(docs/cp_results.md). Source: sim/cp/cplib.py cpnet(replica="real") + bufnet() (bias "real") as run by sim/cp/cp_pfd.py.} -220 -852 0 0 0.3 0.3 {}
T {Replica amplifier Cc = 30 pF (20 pF until 2026-12-30: raised by Matt for the 4 um mirrors), Rz = 1 kOhm (STATUS roadmap 6).} -220 -826 0 0 0.3 0.3 {}
T {Bias (Matt, 2026-12-30; docs/cp_results.md Result 8): no ideal sources. icp_ref (bias B, 9 + 9 fingers, about 18 uA) into MNR (8);} -220 -800 0 0 0.3 0.3 {}
T {MNS = 68 + 8 (icp_trim0) + 16 (icp_trim1) fingers, the groups switched at their sources by MSW0 / MSW1 (lv 2/0.13 um, 4 / 8 fingers);} -220 -774 0 0 0.3 0.3 {}
T {MNSr = 17 + 2 + 4 on the same bits (MSWr0 / MSWr1, 1 / 2 fingers): 1/4 of MNS at every code, x0.85 / 0.95 / 1.05 / 1.15 (Matt, option B).} -220 -748 0 0 0.3 0.3 {}
T {Mirrors 4 um long (Matt, 2026-12-30, against channel-length modulation): MNR, MNS, MNSr lv and MHR, MS, MS_r, MTS, MTS_r hv all 2/4 um.} -220 -722 0 0 0.3 0.3 {}
T {hv_ref (bias B, 8 + 8, about 16 uA) into the hv diode MHR (8): MS 25 (50 uA), MS_r 100 (200 uA), MTS 20 (40 uA), MTS_r 1 (2 uA).} -220 -696 0 0 0.3 0.3 {}
T {Layout (2026-12-29, layout/charge_pump_notes.md): C_dum an NMOS capacitor, Rz / Rz_r rppd, dummies added. Cc stays an} -220 -670 0 0 0.3 0.3 {}
T {ideal capacitor here and is a metal-finger capacitor in the layout; Cc_r stays ideal here and is laid out as its own cell cc_r} -220 -644 0 0 0.3 0.3 {}
T {(NMOS capacitor, gate on pb, 360 x 10/2 um for 30 pF at ss: layout/cc_r_notes.md). Fractional m as simulated (MNUr m = 2.5: 2 x 2.5 um).} -220 -618 0 0 0.3 0.3 {}
T {Labels: up / upb / dn / dnb from the PFD, vctrl (sheet pin), and the bias lines pb (replica amplifier output), icp_ref (MNR) and hv_ref (MHR).} -220 -592 0 0 0.3 0.3 {}
T {Input pair bodies tied to their source t (drawn); hv PMOS bodies to vapwr, MO body to vdd. Bodies: NMOS to vss, PMOS to vdd unless drawn (3-terminal symbols carry the body as a property).} -220 -566 0 0 0.3 0.3 {}
N 100 60 100 140 {
lab=icp_ref}
N 100 140 100 170 {
lab=icp_ref}
N 100 140 180 140 {
lab=icp_ref}
N 180 140 180 200 {
lab=icp_ref}
N 140 200 180 200 {
lab=icp_ref}
N -40 60 -40 140 {
lab=hv_ref}
N -40 140 -40 170 {
lab=hv_ref}
N -40 140 40 140 {
lab=hv_ref}
N 40 140 40 200 {
lab=hv_ref}
N 0 200 40 200 {
lab=hv_ref}
N 400 -130 550 -130 {
lab=x}
N 550 -130 700 -130 {
lab=x}
N 550 -170 550 -130 {
lab=x}
N 400 -90 400 -130 {
lab=x}
N 700 -90 700 -130 {
lab=x}
N 400 130 550 130 {
lab=y}
N 550 130 700 130 {
lab=y}
N 400 90 400 130 {
lab=y}
N 400 130 400 170 {
lab=y}
N 550 170 550 130 {
lab=y}
N 700 90 700 130 {
lab=y}
N 700 130 700 170 {
lab=y}
N 400 230 400 260 {
lab=ts0}
N 700 230 700 260 {
lab=ts1}
N 400 -30 400 0 {
lab=vctrl}
N 400 0 400 30 {
lab=vctrl}
N 400 0 250 0 {
lab=vctrl}
N 700 -30 700 0 {
lab=dummy}
N 700 0 700 30 {
lab=dummy}
N 700 0 830 0 {
lab=dummy}
N 830 0 960 0 {
lab=dummy}
N 830 0 830 120 {
lab=dummy}
N 830 120 860 120 {
lab=dummy}
N 550 -230 550 -420 {
lab=vdd}
N -100 -420 550 -420 {
lab=vdd}
N 550 -420 780 -420 {
lab=vdd}
N 1100 -300 1130 -300 {
lab=tb}
N 1130 -300 1260 -300 {
lab=tb}
N 1060 -270 1060 -240 {
lab=tb}
N 1060 -240 1060 -90 {
lab=tb}
N 1060 -240 1130 -240 {
lab=tb}
N 1130 -240 1130 -300 {
lab=tb}
N 1200 -150 1200 -180 {}
N 1400 -150 1400 -180 {}
N 1200 -220 1300 -220 {
lab=t}
N 1300 -220 1400 -220 {
lab=t}
N 1300 -270 1300 -220 {
lab=t}
N 1200 -180 1200 -220 {
lab=t}
N 1400 -180 1400 -220 {
lab=t}
N 1240 50 1270 50 {
lab=o1a}
N 1270 50 1360 50 {
lab=o1a}
N 1200 -120 1200 0 {
lab=o1a}
N 1200 0 1200 20 {
lab=o1a}
N 1200 0 1270 0 {
lab=o1a}
N 1270 0 1270 50 {
lab=o1a}
N 1400 -120 1400 -60 {
lab=o1}
N 1400 -60 1400 20 {
lab=o1}
N 1740 -230 1740 -260 {
lab=vdd}
N 1400 -60 1500 -60 {
lab=o1}
N 1500 -60 1500 -200 {
lab=o1}
N 1500 -200 1700 -200 {
lab=o1}
N 1500 -60 1570 -60 {
lab=o1}
N 1570 -60 1570 -90 {
lab=o1}
N 1570 -30 1640 -30 {
lab=cz}
N 1640 -30 1640 -60 {
lab=cz}
N 1740 -170 1740 -60 {
lab=dummy}
N 1740 -60 1740 100 {
lab=dummy}
N 1740 100 1740 170 {
lab=dummy}
N 1700 -60 1740 -60 {
lab=dummy}
N 1060 -330 1060 -420 {
lab=vapwr}
N 1300 -330 1300 -420 {
lab=vapwr}
N 1000 -420 1060 -420 {
lab=vapwr}
N 1060 -420 1300 -420 {
lab=vapwr}
N 1300 -420 1340 -420 {
lab=vapwr}
N 960 0 960 -150 {
lab=dummy}
N 960 -150 1160 -150 {
lab=dummy}
N 1740 100 1840 100 {
lab=dummy}
N 1840 100 1840 -480 {
lab=dummy}
N 1840 -480 960 -480 {
lab=dummy}
N 960 -480 960 -150 {
lab=dummy}
N 2800 -290 2800 -320 {
lab=vdd}
N 2800 -230 2800 -180 {
lab=xr}
N 2800 -120 2800 -100 {
lab=rep}
N 2800 -100 2800 70 {
lab=rep}
N 2800 130 2800 160 {
lab=yr}
N 2800 160 2800 190 {
lab=yr}
N 2800 160 2950 160 {
lab=yr}
N 2950 160 3100 160 {
lab=yr}
N 2950 160 2950 190 {
lab=yr}
N 3100 160 3100 190 {
lab=yr}
N 2950 250 2950 280 {
lab=tsr0}
N 3100 250 3100 280 {
lab=tsr1}
N 2300 -300 2330 -300 {
lab=tb_r}
N 2330 -300 2460 -300 {
lab=tb_r}
N 2260 -270 2260 -240 {
lab=tb_r}
N 2260 -240 2260 -90 {
lab=tb_r}
N 2260 -240 2330 -240 {
lab=tb_r}
N 2330 -240 2330 -300 {
lab=tb_r}
N 2400 -150 2400 -180 {}
N 2600 -150 2600 -180 {}
N 2400 -220 2500 -220 {
lab=t_r}
N 2500 -220 2600 -220 {
lab=t_r}
N 2500 -270 2500 -220 {
lab=t_r}
N 2400 -180 2400 -220 {
lab=t_r}
N 2600 -180 2600 -220 {
lab=t_r}
N 2440 50 2470 50 {
lab=o1a_r}
N 2470 50 2560 50 {
lab=o1a_r}
N 2400 -120 2400 0 {
lab=o1a_r}
N 2400 0 2400 20 {
lab=o1a_r}
N 2400 0 2470 0 {
lab=o1a_r}
N 2470 0 2470 50 {
lab=o1a_r}
N 2600 -120 2600 -60 {
lab=o1_r}
N 2600 -60 2600 20 {
lab=o1_r}
N 3360 -230 3360 -260 {
lab=vdd}
N 2600 -60 3120 -60 {
lab=o1_r}
N 3120 -60 3120 -200 {
lab=o1_r}
N 3120 -200 3320 -200 {
lab=o1_r}
N 3120 -60 3190 -60 {
lab=o1_r}
N 3190 -60 3190 -90 {
lab=o1_r}
N 3190 -30 3260 -30 {
lab=cz_r}
N 3260 -30 3260 -60 {
lab=cz_r}
N 3360 -170 3360 -60 {
lab=pb}
N 3360 -60 3360 100 {
lab=pb}
N 3360 100 3360 170 {
lab=pb}
N 3320 -60 3360 -60 {
lab=pb}
N 2260 -330 2260 -420 {
lab=vapwr}
N 2500 -330 2500 -420 {
lab=vapwr}
N 2200 -420 2260 -420 {
lab=vapwr}
N 2260 -420 2500 -420 {
lab=vapwr}
N 2500 -420 2540 -420 {
lab=vapwr}
N 2800 -100 2700 -100 {
lab=rep}
N 2700 -100 2700 -150 {
lab=rep}
N 2700 -150 2640 -150 {
lab=rep}
N 3360 100 3460 100 {
lab=pb}
N -40 230 -40 340 {
lab=vss}
N 100 230 100 340 {
lab=vss}
N 550 230 550 340 {
lab=vss}
N 400 320 400 340 {
lab=vss}
N 700 320 700 340 {
lab=vss}
N 900 150 900 340 {
lab=vss}
N 1060 -30 1060 340 {
lab=vss}
N 1200 80 1200 340 {
lab=vss}
N 1400 80 1400 340 {
lab=vss}
N 1740 230 1740 340 {
lab=vss}
N 2800 250 2800 340 {
lab=vss}
N 2260 -30 2260 340 {
lab=vss}
N 2400 80 2400 340 {
lab=vss}
N 2600 80 2600 340 {
lab=vss}
N 3360 230 3360 340 {
lab=vss}
N -160 340 -40 340 {
lab=vss}
N -40 340 100 340 {
lab=vss}
N 100 340 400 340 {
lab=vss}
N 400 340 550 340 {
lab=vss}
N 550 340 700 340 {
lab=vss}
N 700 340 900 340 {
lab=vss}
N 900 340 1060 340 {
lab=vss}
N 1060 340 1200 340 {
lab=vss}
N 1200 340 1400 340 {
lab=vss}
N 1400 340 1740 340 {
lab=vss}
N 1740 340 2260 340 {
lab=vss}
N 2260 340 2400 340 {
lab=vss}
N 2400 340 2600 340 {
lab=vss}
N 2600 340 2800 340 {
lab=vss}
N 2800 340 2950 340 {
lab=vss}
N 2950 340 3100 340 {
lab=vss}
N 3100 340 3360 340 {
lab=vss}
N 3360 340 3620 340 {
lab=vss}
C {devices/iopin.sym} -100 -420 0 1 {name=p30
lab=vdd}
C {devices/iopin.sym} 1000 -420 0 1 {name=p38
lab=vapwr}
C {devices/iopin.sym} -160 340 0 1 {name=p55
lab=vss}
C {devices/iopin.sym} 250 0 0 1 {name=p13
lab=vctrl}
C {devices/iopin.sym} -100 -200 0 1 {name=p31
lab=up}
C {devices/iopin.sym} -100 -160 0 1 {name=p32
lab=upb}
C {devices/iopin.sym} -100 -120 0 1 {name=p33
lab=dn}
C {devices/iopin.sym} -100 -80 0 1 {name=p34
lab=dnb}
C {devices/iopin.sym} 100 60 0 1 {name=p1
lab=icp_ref}
C {devices/iopin.sym} -40 60 0 1 {name=p2
lab=hv_ref}
C {devices/iopin.sym} 360 290 0 1 {name=p11
lab=icp_trim0}
C {devices/iopin.sym} 660 290 0 1 {name=p12
lab=icp_trim1}
C {sg13_lv_nmos3.sym} 120 200 0 1 {name=MNR
l=4u
w=2u
ng=1
m=8
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_hv_nmos3.sym} -20 200 0 1 {name=MHR
l=4u
w=2u
ng=1
m=8
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 530 -200 0 0 {name=MPS
l=0.5u
w=2u
ng=1
m=160
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {devices/lab_pin.sym} 510 -200 0 0 {name=p3
sig_type=std_logic
lab=pb}
C {sg13_lv_pmos3.sym} 380 -60 0 0 {name=MPU
l=0.13u
w=2u
ng=1
m=12
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 680 -60 0 0 {name=MPUD
l=0.13u
w=2u
ng=1
m=12
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {devices/lab_pin.sym} 360 -60 0 0 {name=p4
sig_type=std_logic
lab=upb}
C {devices/lab_pin.sym} 660 -60 0 0 {name=p5
sig_type=std_logic
lab=up}
C {sg13_lv_nmos3.sym} 380 60 0 0 {name=MNU
l=0.13u
w=2u
ng=1
m=10
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 680 60 0 0 {name=MNUD
l=0.13u
w=2u
ng=1
m=10
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 360 60 0 0 {name=p6
sig_type=std_logic
lab=dn}
C {devices/lab_pin.sym} 660 60 0 0 {name=p7
sig_type=std_logic
lab=dnb}
C {sg13_lv_nmos3.sym} 530 200 0 0 {name=MNS
l=4u
w=2u
ng=1
m=68
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 380 200 0 0 {name=MNS8
l=4u
w=2u
ng=1
m=8
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 680 200 0 0 {name=MNS16
l=4u
w=2u
ng=1
m=16
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 510 200 0 0 {name=p8
sig_type=std_logic
lab=icp_ref}
C {devices/lab_pin.sym} 360 200 0 0 {name=p9
sig_type=std_logic
lab=icp_ref}
C {devices/lab_pin.sym} 660 200 0 0 {name=p10
sig_type=std_logic
lab=icp_ref}
C {sg13_lv_nmos3.sym} 380 290 0 0 {name=MSW0
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 680 290 0 0 {name=MSW1
l=0.13u
w=2u
ng=1
m=8
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 880 120 0 0 {name=Cdum
l=5u
w=8.75u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 900 90 0 0 {name=p14
sig_type=std_logic
lab=vss}
C {sg13_lv_nmos3.sym} -80 560 0 0 {name=MNSdum
l=4u
w=2u
ng=1
m=10
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} -60 530 0 0 {name=p15
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} -100 560 0 0 {name=p16
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} -60 590 0 0 {name=p17
sig_type=std_logic
lab=vss}
C {sg13_lv_nmos3.sym} 90 560 0 0 {name=MNUdum
l=0.13u
w=2.5u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 110 530 0 0 {name=p18
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 70 560 0 0 {name=p19
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 110 590 0 0 {name=p20
sig_type=std_logic
lab=vss}
C {sg13_lv_pmos3.sym} 260 560 0 0 {name=MPUdum
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {devices/lab_pin.sym} 280 590 0 0 {name=p21
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 240 560 0 0 {name=p22
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 280 530 0 0 {name=p23
sig_type=std_logic
lab=vdd}
C {sg13_lv_pmos3.sym} 430 560 0 0 {name=MPSdum
l=0.5u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {devices/lab_pin.sym} 450 590 0 0 {name=p24
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 410 560 0 0 {name=p25
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 450 530 0 0 {name=p26
sig_type=std_logic
lab=vdd}
C {sg13_hv_nmos3.sym} 600 560 0 0 {name=MHdum
l=4u
w=2u
ng=1
m=15
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 620 530 0 0 {name=p27
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 580 560 0 0 {name=p28
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 620 590 0 0 {name=p29
sig_type=std_logic
lab=vss}
C {sg13_hv_pmos3.sym} 1080 -300 0 1 {name=MTR
l=1u
w=2u
ng=1
m=20
model=sg13_hv_pmos
spiceprefix=X
body=vapwr}
C {sg13_hv_pmos3.sym} 1280 -300 0 0 {name=MT
l=1u
w=2u
ng=1
m=20
model=sg13_hv_pmos
spiceprefix=X
body=vapwr}
C {sg13_hv_nmos3.sym} 1040 -60 0 0 {name=MTS
l=4u
w=2u
ng=1
m=20
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 1020 -60 0 0 {name=p35
sig_type=std_logic
lab=hv_ref}
C {sg13g2_pr/sg13_hv_pmos.sym} 1180 -150 0 0 {name=MI1
l=0.45u
w=2u
ng=1
m=20
model=sg13_hv_pmos
spiceprefix=X}
C {sg13g2_pr/sg13_hv_pmos.sym} 1420 -150 0 1 {name=MI2
l=0.45u
w=2u
ng=1
m=20
model=sg13_hv_pmos
spiceprefix=X}
C {sg13_hv_nmos3.sym} 1220 50 0 1 {name=ML1
l=2u
w=2u
ng=1
m=10
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {sg13_hv_nmos3.sym} 1380 50 0 0 {name=ML2
l=2u
w=2u
ng=1
m=10
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {sg13_hv_pmos3.sym} 1720 -200 0 0 {name=MO
l=0.45u
w=2u
ng=1
m=25
model=sg13_hv_pmos
spiceprefix=X
body=vdd}
C {devices/lab_pin.sym} 1740 -260 0 0 {name=p36
sig_type=std_logic
lab=vdd}
C {sg13g2_pr/rppd.sym} 1570 -60 0 0 {name=Rz
w=1e-6
l=7.5e-6
model=rppd
body=vss
spiceprefix=X
b=0
m=1}
C {devices/capa.sym} 1670 -60 3 0 {name=Cc
value=2p
m=1}
C {sg13_hv_nmos3.sym} 1760 200 0 1 {name=MS
l=4u
w=2u
ng=1
m=25
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 1780 200 0 1 {name=p37
sig_type=std_logic
lab=hv_ref}
C {devices/lab_pin.sym} 1440 -150 0 1 {name=p39
sig_type=std_logic
lab=vctrl}
C {sg13_lv_pmos3.sym} 2780 -260 0 0 {name=MPSr
l=0.5u
w=2u
ng=1
m=40
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 2780 -150 0 0 {name=MPUr
l=0.13u
w=2u
ng=1
m=3
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 2780 100 0 0 {name=MNUr
l=0.13u
w=2u
ng=1
m=2.5
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 2780 220 0 0 {name=MNSr
l=4u
w=2u
ng=1
m=17
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 2930 220 0 0 {name=MNSr2
l=4u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 3080 220 0 0 {name=MNSr4
l=4u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 2760 -260 0 0 {name=p40
sig_type=std_logic
lab=pb}
C {devices/lab_pin.sym} 2760 -150 0 0 {name=p41
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 2760 100 0 0 {name=p42
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 2760 220 0 0 {name=p43
sig_type=std_logic
lab=icp_ref}
C {devices/lab_pin.sym} 2910 220 0 0 {name=p44
sig_type=std_logic
lab=icp_ref}
C {devices/lab_pin.sym} 3060 220 0 0 {name=p45
sig_type=std_logic
lab=icp_ref}
C {devices/lab_pin.sym} 2800 -320 0 0 {name=p46
sig_type=std_logic
lab=vdd}
C {sg13_lv_nmos3.sym} 2930 310 0 0 {name=MSWr0
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 3080 310 0 0 {name=MSWr1
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 2910 310 0 0 {name=p47
sig_type=std_logic
lab=icp_trim0}
C {devices/lab_pin.sym} 3060 310 0 0 {name=p48
sig_type=std_logic
lab=icp_trim1}
C {sg13_hv_pmos3.sym} 2280 -300 0 1 {name=MTR_r
l=1u
w=2u
ng=1
m=10
model=sg13_hv_pmos
spiceprefix=X
body=vapwr}
C {sg13_hv_pmos3.sym} 2480 -300 0 0 {name=MT_r
l=1u
w=2u
ng=1
m=10
model=sg13_hv_pmos
spiceprefix=X
body=vapwr}
C {sg13_hv_nmos3.sym} 2240 -60 0 0 {name=MTS_r
l=4u
w=2u
ng=1
m=1
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 2220 -60 0 0 {name=p49
sig_type=std_logic
lab=hv_ref}
C {sg13g2_pr/sg13_hv_pmos.sym} 2380 -150 0 0 {name=MI1_r
l=1u
w=2u
ng=1
m=10
model=sg13_hv_pmos
spiceprefix=X}
C {sg13g2_pr/sg13_hv_pmos.sym} 2620 -150 0 1 {name=MI2_r
l=1u
w=2u
ng=1
m=10
model=sg13_hv_pmos
spiceprefix=X}
C {sg13_hv_nmos3.sym} 2420 50 0 1 {name=ML1_r
l=2u
w=2u
ng=1
m=10
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {sg13_hv_nmos3.sym} 2580 50 0 0 {name=ML2_r
l=2u
w=2u
ng=1
m=10
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {sg13_hv_pmos3.sym} 3340 -200 0 0 {name=MO_r
l=0.45u
w=2u
ng=1
m=100
model=sg13_hv_pmos
spiceprefix=X
body=vdd}
C {devices/lab_pin.sym} 3360 -260 0 0 {name=p50
sig_type=std_logic
lab=vdd}
C {sg13g2_pr/rppd.sym} 3190 -60 0 0 {name=Rz_r
w=1e-6
l=3.66e-6
model=rppd
body=vss
spiceprefix=X
b=0
m=1}
C {devices/capa.sym} 3290 -60 3 0 {name=Cc_r
value=30p
m=1}
C {sg13_hv_nmos3.sym} 3380 200 0 1 {name=MS_r
l=4u
w=2u
ng=1
m=100
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 3400 200 0 1 {name=p51
sig_type=std_logic
lab=hv_ref}
C {devices/lab_pin.sym} 2200 -420 0 0 {name=p52
sig_type=std_logic
lab=vapwr}
C {devices/lab_pin.sym} 2360 -150 0 0 {name=p53
sig_type=std_logic
lab=vctrl}
C {devices/lab_pin.sym} 3460 100 0 1 {name=p54
sig_type=std_logic
lab=pb}
C {devices/lab_wire.sym} 475 -130 0 0 {name=w1
sig_type=std_logic
lab=x}
C {devices/lab_wire.sym} 475 130 0 0 {name=w2
sig_type=std_logic
lab=y}
C {devices/lab_wire.sym} 400 245 0 0 {name=w3
sig_type=std_logic
lab=ts0}
C {devices/lab_wire.sym} 700 245 0 0 {name=w4
sig_type=std_logic
lab=ts1}
C {devices/lab_wire.sym} 1400 -480 0 0 {name=w5
sig_type=std_logic
lab=dummy}
C {devices/lab_wire.sym} 1060 -165 0 0 {name=w6
sig_type=std_logic
lab=tb}
C {devices/lab_wire.sym} 1250 -220 0 0 {name=w7
sig_type=std_logic
lab=t}
C {devices/lab_wire.sym} 1200 -60 0 0 {name=w8
sig_type=std_logic
lab=o1a}
C {devices/lab_wire.sym} 1600 -200 0 0 {name=w9
sig_type=std_logic
lab=o1}
C {devices/lab_wire.sym} 1605 -30 0 0 {name=w10
sig_type=std_logic
lab=cz}
C {devices/lab_wire.sym} 2800 -205 0 0 {name=w11
sig_type=std_logic
lab=xr}
C {devices/lab_wire.sym} 2800 -15 0 0 {name=w12
sig_type=std_logic
lab=rep}
C {devices/lab_wire.sym} 2875 160 0 0 {name=w13
sig_type=std_logic
lab=yr}
C {devices/lab_wire.sym} 2950 265 0 0 {name=w14
sig_type=std_logic
lab=tsr0}
C {devices/lab_wire.sym} 3100 265 0 0 {name=w15
sig_type=std_logic
lab=tsr1}
C {devices/lab_wire.sym} 2260 -165 0 0 {name=w16
sig_type=std_logic
lab=tb_r}
C {devices/lab_wire.sym} 2450 -220 0 0 {name=w17
sig_type=std_logic
lab=t_r}
C {devices/lab_wire.sym} 2400 -60 0 0 {name=w18
sig_type=std_logic
lab=o1a_r}
C {devices/lab_wire.sym} 2860 -60 0 0 {name=w19
sig_type=std_logic
lab=o1_r}
C {devices/lab_wire.sym} 3225 -30 0 0 {name=w20
sig_type=std_logic
lab=cz_r}
