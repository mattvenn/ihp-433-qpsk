v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {Layout dummies (one finger at each end of each matched row): all terminals on the rail} -100 620 0 0 0.3 0.3 {}
T {from the PFD} -130 -260 0 0 0.3 0.3 {}
T {Current-steering pump: sources MPS 320/0.5, MNS 160/1; switches 24/0.13, 20/0.13; C_dum 2 pF} -100 370 0 0 0.35 0.35 {}
T {Dummy buffer (3.3 V hv OTA, output stage from 1.2 V): holds dummy at vctrl} 1000 405 0 0 0.35 0.35 {}
T {Replica (1/4 size, always on) + replica amplifier (3.3 V hv): sets pb so that rep = vctrl; 2 uA first stage, 200 uA output stage; Cc 20 pF, Rz 1 kOhm} 2200 370 0 0 0.35 0.35 {}
T {charge_pump: current-steering charge pump, replica bias, dummy buffer} -190 -854 0 0 0.7 0.7 {}
T {Charge pump (CP), Matt's topology and switches; sources, replica and amplifiers first cut by the AI, re-sized by Matt} -190 -774 0 0 0.3 0.3 {}
T {(docs/cp_results.md). Source: sim/cp/cplib.py cpnet(replica="real") + bufnet() as run by sim/cp/cp_pfd.py.} -190 -748 0 0 0.3 0.3 {}
T {Replica amplifier Cc = 20 pF, Rz = 1 kOhm: Matt's choice (STATUS roadmap 6, 2026-12-23); cplib.py still holds 10 pF.} -190 -722 0 0 0.3 0.3 {}
T {PENDING: I_nref, I_tref, I_sref (and _r) are ideal current sources in the benches: their bias source is not designed.} -190 -696 0 0 0.3 0.3 {}
T {Layout (2026-12-29, layout/charge_pump_notes.md): C_dum an NMOS capacitor, Rz / Rz_r rppd, dummies added. Cc stays an} -190 -670 0 0 0.3 0.3 {}
T {ideal capacitor here and is a metal-finger capacitor in the layout; Cc_r stays ideal and is NOT laid out (no MOS-capacitor} -190 -644 0 0 0.3 0.3 {}
T {option at its 0.33 V bias: Matt to decide). Fractional m as simulated (MNUr m = 2.5 is drawn as 2 fingers of 2.5 um).} -190 -618 0 0 0.3 0.3 {}
T {Labels: up / upb / dn / dnb from the PFD, vctrl (sheet pin), and the bias lines pb (replica amplifier output) and nb (MNR).} -190 -592 0 0 0.3 0.3 {}
T {Input pair bodies tied to their source t (drawn); hv PMOS bodies to vapwr, MO body to vdd. Bodies: NMOS to vss, PMOS to vdd unless drawn (3-terminal symbols carry the body as a property).} -190 -566 0 0 0.3 0.3 {}
N 100 -220 100 140 {
lab=nb}
N 100 140 100 170 {
lab=nb}
N 100 140 180 140 {
lab=nb}
N 180 140 180 200 {
lab=nb}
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
N 140 200 180 200 {
lab=nb}
N 180 200 510 200 {
lab=nb}
N 400 130 550 130 {
lab=y}
N 550 130 700 130 {
lab=y}
N 550 170 550 130 {
lab=y}
N 400 90 400 130 {
lab=y}
N 700 90 700 130 {
lab=y}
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
N 100 -280 100 -420 {
lab=vdd}
N 550 -230 550 -420 {
lab=vdd}
N -100 -420 100 -420 {
lab=vdd}
N 100 -420 550 -420 {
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
N 1780 200 1870 200 {
lab=sb}
N 1870 200 1900 200 {
lab=sb}
N 1940 -30 1940 -60 {
lab=vapwr}
N 1940 30 1940 130 {
lab=sb}
N 1940 130 1940 170 {
lab=sb}
N 1940 130 1870 130 {
lab=sb}
N 1870 130 1870 200 {
lab=sb}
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
N 2800 130 2800 190 {
lab=yr}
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
N 3400 200 3490 200 {
lab=sb_r}
N 3490 200 3520 200 {
lab=sb_r}
N 3560 -30 3560 -60 {
lab=vapwr}
N 3560 30 3560 130 {
lab=sb_r}
N 3560 130 3560 170 {
lab=sb_r}
N 3560 130 3490 130 {
lab=sb_r}
N 3490 130 3490 200 {
lab=sb_r}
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
N 100 230 100 340 {
lab=vss}
N 550 230 550 340 {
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
N 1940 230 1940 340 {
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
N 3560 230 3560 340 {
lab=vss}
N -100 340 100 340 {
lab=vss}
N 100 340 550 340 {
lab=vss}
N 550 340 900 340 {
lab=vss}
N 900 340 1060 340 {
lab=vss}
N 1060 340 1200 340 {
lab=vss}
N 1200 340 1400 340 {
lab=vss}
N 1400 340 1740 340 {
lab=vss}
N 1740 340 1940 340 {
lab=vss}
N 1940 340 2260 340 {
lab=vss}
N 2260 340 2400 340 {
lab=vss}
N 2400 340 2600 340 {
lab=vss}
N 2600 340 2800 340 {
lab=vss}
N 2800 340 3360 340 {
lab=vss}
N 3360 340 3560 340 {
lab=vss}
N 3560 340 3620 340 {
lab=vss}
C {devices/iopin.sym} -100 -420 0 1 {name=p20
lab=vdd}
C {devices/iopin.sym} 1000 -420 0 1 {name=p27
lab=vapwr}
C {devices/iopin.sym} -100 340 0 1 {name=p39
lab=vss}
C {devices/iopin.sym} 250 0 0 1 {name=p6
lab=vctrl}
C {devices/iopin.sym} -100 -200 0 1 {name=p21
lab=up}
C {devices/iopin.sym} -100 -160 0 1 {name=p22
lab=upb}
C {devices/iopin.sym} -100 -120 0 1 {name=p23
lab=dn}
C {devices/iopin.sym} -100 -80 0 1 {name=p24
lab=dnb}
C {devices/isource.sym} 100 -250 0 0 {name=I_nref
value=178u}
C {sg13_lv_nmos3.sym} 120 200 0 1 {name=MNR
l=1u
w=2u
ng=1
m=80
model=sg13_lv_nmos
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
C {devices/lab_pin.sym} 510 -200 0 0 {name=p1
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
C {devices/lab_pin.sym} 360 -60 0 0 {name=p2
sig_type=std_logic
lab=upb}
C {devices/lab_pin.sym} 660 -60 0 0 {name=p3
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
C {devices/lab_pin.sym} 360 60 0 0 {name=p4
sig_type=std_logic
lab=dn}
C {devices/lab_pin.sym} 660 60 0 0 {name=p5
sig_type=std_logic
lab=dnb}
C {sg13_lv_nmos3.sym} 530 200 0 0 {name=MNS
l=1u
w=2u
ng=1
m=80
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
C {devices/lab_pin.sym} 900 90 0 0 {name=p7
sig_type=std_logic
lab=vss}
C {sg13_lv_nmos3.sym} -80 560 0 0 {name=MNSdum
l=1u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} -60 530 0 0 {name=p8
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} -100 560 0 0 {name=p9
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} -60 590 0 0 {name=p10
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
C {devices/lab_pin.sym} 110 530 0 0 {name=p11
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 70 560 0 0 {name=p12
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 110 590 0 0 {name=p13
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
C {devices/lab_pin.sym} 280 590 0 0 {name=p14
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 240 560 0 0 {name=p15
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 280 530 0 0 {name=p16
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
C {devices/lab_pin.sym} 450 590 0 0 {name=p17
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 410 560 0 0 {name=p18
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 450 530 0 0 {name=p19
sig_type=std_logic
lab=vdd}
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
C {devices/isource.sym} 1060 -60 0 0 {name=I_tref
value=40u}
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
C {devices/lab_pin.sym} 1740 -260 0 0 {name=p25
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
l=1u
w=2u
ng=1
m=10
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {sg13_hv_nmos3.sym} 1920 200 0 0 {name=MSR
l=1u
w=2u
ng=1
m=10
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {devices/isource.sym} 1940 0 0 0 {name=I_sref
value=50u}
C {devices/lab_pin.sym} 1940 -60 0 0 {name=p26
sig_type=std_logic
lab=vapwr}
C {devices/lab_pin.sym} 1440 -150 0 1 {name=p28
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
l=1u
w=2u
ng=1
m=20
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 2760 -260 0 0 {name=p29
sig_type=std_logic
lab=pb}
C {devices/lab_pin.sym} 2760 -150 0 0 {name=p30
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 2760 100 0 0 {name=p31
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 2760 220 0 0 {name=p32
sig_type=std_logic
lab=nb}
C {devices/lab_pin.sym} 2800 -320 0 0 {name=p33
sig_type=std_logic
lab=vdd}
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
C {devices/isource.sym} 2260 -60 0 0 {name=I_tref_r
value=2u}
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
C {devices/lab_pin.sym} 3360 -260 0 0 {name=p34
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
value=20p
m=1}
C {sg13_hv_nmos3.sym} 3380 200 0 1 {name=MS_r
l=1u
w=2u
ng=1
m=40
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {sg13_hv_nmos3.sym} 3540 200 0 0 {name=MSR_r
l=1u
w=2u
ng=1
m=40
model=sg13_hv_nmos
spiceprefix=X
body=vss}
C {devices/isource.sym} 3560 0 0 0 {name=I_sref_r
value=200u}
C {devices/lab_pin.sym} 3560 -60 0 0 {name=p35
sig_type=std_logic
lab=vapwr}
C {devices/lab_pin.sym} 2200 -420 0 0 {name=p36
sig_type=std_logic
lab=vapwr}
C {devices/lab_pin.sym} 2360 -150 0 0 {name=p37
sig_type=std_logic
lab=vctrl}
C {devices/lab_pin.sym} 3460 100 0 1 {name=p38
sig_type=std_logic
lab=pb}
C {devices/lab_wire.sym} 100 -40 0 0 {name=w1
sig_type=std_logic
lab=nb}
C {devices/lab_wire.sym} 475 -130 0 0 {name=w2
sig_type=std_logic
lab=x}
C {devices/lab_wire.sym} 475 130 0 0 {name=w3
sig_type=std_logic
lab=y}
C {devices/lab_wire.sym} 1400 -480 0 0 {name=w4
sig_type=std_logic
lab=dummy}
C {devices/lab_wire.sym} 1060 -165 0 0 {name=w5
sig_type=std_logic
lab=tb}
C {devices/lab_wire.sym} 1250 -220 0 0 {name=w6
sig_type=std_logic
lab=t}
C {devices/lab_wire.sym} 1200 -60 0 0 {name=w7
sig_type=std_logic
lab=o1a}
C {devices/lab_wire.sym} 1600 -200 0 0 {name=w8
sig_type=std_logic
lab=o1}
C {devices/lab_wire.sym} 1605 -30 0 0 {name=w9
sig_type=std_logic
lab=cz}
C {devices/lab_wire.sym} 1940 80 0 0 {name=w10
sig_type=std_logic
lab=sb}
C {devices/lab_wire.sym} 2800 -205 0 0 {name=w11
sig_type=std_logic
lab=xr}
C {devices/lab_wire.sym} 2800 -15 0 0 {name=w12
sig_type=std_logic
lab=rep}
C {devices/lab_wire.sym} 2800 160 0 0 {name=w13
sig_type=std_logic
lab=yr}
C {devices/lab_wire.sym} 2260 -165 0 0 {name=w14
sig_type=std_logic
lab=tb_r}
C {devices/lab_wire.sym} 2450 -220 0 0 {name=w15
sig_type=std_logic
lab=t_r}
C {devices/lab_wire.sym} 2400 -60 0 0 {name=w16
sig_type=std_logic
lab=o1a_r}
C {devices/lab_wire.sym} 2860 -60 0 0 {name=w17
sig_type=std_logic
lab=o1_r}
C {devices/lab_wire.sym} 3225 -30 0 0 {name=w18
sig_type=std_logic
lab=cz_r}
C {devices/lab_wire.sym} 3560 80 0 0 {name=w19
sig_type=std_logic
lab=sb_r}
