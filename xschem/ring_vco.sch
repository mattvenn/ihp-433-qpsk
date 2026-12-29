v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {5-stage ring, NMOS 2.5/0.13, PMOS 5/0.13 um, sources on vg (current fed); Cw / Cvg: wiring estimates} 150 370 0 0 0.35 0.35 {}
T {Clock tap: 9 fF + self-biased S1 (x3: 1.5 / 3 um; rhigh 0.5 x 12 um), S2, S3, S4a (x1.15) to the divider, S4b to the /4} 1650 410 0 0 0.35 0.35 {}
T {ring_vco: current-fed ring oscillator + clock tap} 90 -570 0 0 0.7 0.7 {}
T {Ring VCO and clock buffer, Matt's sizing. Sources: sim/div/clkbuf.py --newcell --s4 1.15 (ring as sim/bias/biaslib.py RING).} 90 -490 0 0 0.3 0.3 {}
T {Cw1-5 (2 fF per node) and Cvg (100 fF) are the benches' wiring estimates, not devices: delete them for LVS.} 90 -464 0 0 0.3 0.3 {}
T {B4a is the 15 % wider last inverter (Matt, 2026-12-25): 9.2 / 18.4 um as 4 / 8 fingers of 2.3 um, as laid out (2026-12-29; was m = 4.6 / 9.2 of 2 um).} 90 -438 0 0 0.3 0.3 {}
T {B1 x3 (N 1.5, P 2 x 1.5 um; was 0.5 / 1 um) and RFB 12 um (was 24 um), 2026-12-29: on the extraction the drawn tap gave no clock at ss (sim/vco/tap_sweep.py, layout/ring_dac_notes.md).} 90 -412 0 0 0.3 0.3 {}
T {Ring layout: layout/gen/ring5.py (PMOS folded into 2 fingers there). Bodies: NMOS to vss, PMOS to vdd unless drawn (3-terminal symbols carry the body as a property).} 90 -386 0 0 0.3 0.3 {}
N 260 -75 260 0 {
lab=n1}
N 260 0 260 75 {
lab=n1}
N 300 -45 300 0 {
lab=n2}
N 300 0 300 45 {
lab=n2}
N 420 0 420 50 {
lab=n2}
N 420 110 420 130 {
lab=vss}
N 300 0 420 0 {
lab=n2}
N 420 0 540 0 {
lab=n2}
N 540 -75 540 0 {
lab=n2}
N 540 0 540 75 {
lab=n2}
N 580 -45 580 0 {
lab=n3}
N 580 0 580 45 {
lab=n3}
N 700 0 700 50 {
lab=n3}
N 700 110 700 130 {
lab=vss}
N 580 0 700 0 {
lab=n3}
N 700 0 820 0 {
lab=n3}
N 820 -75 820 0 {
lab=n3}
N 820 0 820 75 {
lab=n3}
N 860 -45 860 0 {
lab=n4}
N 860 0 860 45 {
lab=n4}
N 980 0 980 50 {
lab=n4}
N 980 110 980 130 {
lab=vss}
N 860 0 980 0 {
lab=n4}
N 980 0 1100 0 {
lab=n4}
N 1100 -75 1100 0 {
lab=n4}
N 1100 0 1100 75 {
lab=n4}
N 1140 -45 1140 0 {
lab=n5}
N 1140 0 1140 45 {
lab=n5}
N 1260 0 1260 50 {
lab=n5}
N 1260 110 1260 130 {
lab=vss}
N 1140 0 1260 0 {
lab=n5}
N 1260 0 1380 0 {
lab=n5}
N 1380 -75 1380 0 {
lab=n5}
N 1380 0 1380 75 {
lab=n5}
N 1420 -45 1420 0 {
lab=n1}
N 1420 0 1420 45 {
lab=n1}
N 1540 0 1540 50 {
lab=n1}
N 1540 110 1540 130 {
lab=vss}
N 1420 0 1540 0 {
lab=n1}
N 1540 0 1600 0 {
lab=n1}
N 1600 0 1690 0 {
lab=n1}
N 1600 0 1600 -280 {
lab=n1}
N 1600 -280 200 -280 {
lab=n1}
N 200 -280 200 0 {
lab=n1}
N 200 0 260 0 {
lab=n1}
N 300 -105 300 -200 {
lab=vdd}
N 580 -105 580 -200 {
lab=vdd}
N 860 -105 860 -200 {
lab=vdd}
N 1140 -105 1140 -200 {
lab=vdd}
N 1420 -105 1420 -200 {
lab=vdd}
N 230 -200 300 -200 {
lab=vdd}
N 300 -200 580 -200 {
lab=vdd}
N 580 -200 860 -200 {
lab=vdd}
N 860 -200 1140 -200 {
lab=vdd}
N 1140 -200 1420 -200 {
lab=vdd}
N 1420 -200 1480 -200 {
lab=vdd}
N 300 105 300 170 {
lab=vg}
N 580 105 580 170 {
lab=vg}
N 860 105 860 170 {
lab=vg}
N 1140 105 1140 170 {
lab=vg}
N 1420 105 1420 170 {
lab=vg}
N 150 170 300 170 {
lab=vg}
N 300 170 580 170 {
lab=vg}
N 580 170 860 170 {
lab=vg}
N 860 170 1140 170 {
lab=vg}
N 1140 170 1420 170 {
lab=vg}
N 1420 170 1480 170 {
lab=vg}
N 1480 170 1480 200 {
lab=vg}
N 1860 -75 1860 0 {
lab=g1}
N 1860 0 1860 75 {
lab=g1}
N 1900 -45 1900 0 {
lab=o1}
N 1900 0 1900 45 {
lab=o1}
N 1750 0 1800 0 {
lab=g1}
N 1800 0 1860 0 {
lab=g1}
N 1800 0 1800 -200 {
lab=g1}
N 1800 -200 1930 -200 {
lab=g1}
N 1990 -200 2040 -200 {
lab=o1}
N 2040 -200 2040 0 {
lab=o1}
N 1900 0 2040 0 {
lab=o1}
N 2040 0 2160 0 {
lab=o1}
N 2160 -75 2160 0 {
lab=o1}
N 2160 0 2160 75 {
lab=o1}
N 2200 -45 2200 0 {
lab=o2}
N 2200 0 2200 45 {
lab=o2}
N 2200 0 2440 0 {
lab=o2}
N 2440 -75 2440 0 {
lab=o2}
N 2440 0 2440 75 {
lab=o2}
N 2480 -45 2480 0 {
lab=o3}
N 2480 0 2480 45 {
lab=o3}
N 2480 0 2620 0 {
lab=o3}
N 2620 0 2720 0 {
lab=o3}
N 2720 -75 2720 0 {
lab=o3}
N 2720 0 2720 75 {
lab=o3}
N 2760 -45 2760 0 {
lab=ck}
N 2760 0 2760 45 {
lab=ck}
N 2760 0 2900 0 {
lab=ck}
N 3020 -75 3020 0 {
lab=o3}
N 3020 0 3020 75 {
lab=o3}
N 3060 -45 3060 0 {
lab=ck4}
N 3060 0 3060 45 {
lab=ck4}
N 3060 0 3200 0 {
lab=ck4}
N 2620 0 2620 -200 {
lab=o3}
N 2620 -200 3020 -200 {
lab=o3}
N 3020 -200 3020 -75 {
lab=o3}
N 1900 -105 1900 -300 {
lab=vdd}
N 2200 -105 2200 -300 {
lab=vdd}
N 2480 -105 2480 -300 {
lab=vdd}
N 2760 -105 2760 -300 {
lab=vdd}
N 3060 -105 3060 -300 {
lab=vdd}
N 1650 -300 1900 -300 {
lab=vdd}
N 1900 -300 2200 -300 {
lab=vdd}
N 2200 -300 2480 -300 {
lab=vdd}
N 2480 -300 2760 -300 {
lab=vdd}
N 2760 -300 3060 -300 {
lab=vdd}
N 3060 -300 3200 -300 {
lab=vdd}
N 1480 260 1480 330 {
lab=vss}
N 1900 105 1900 330 {
lab=vss}
N 2200 105 2200 330 {
lab=vss}
N 2480 105 2480 330 {
lab=vss}
N 2760 105 2760 330 {
lab=vss}
N 3060 105 3060 330 {
lab=vss}
N 1300 330 1480 330 {
lab=vss}
N 1480 330 1900 330 {
lab=vss}
N 1900 330 2200 330 {
lab=vss}
N 2200 330 2480 330 {
lab=vss}
N 2480 330 2760 330 {
lab=vss}
N 2760 330 3060 330 {
lab=vss}
N 3060 330 3200 330 {
lab=vss}
C {devices/iopin.sym} 1480 -200 0 0 {name=p6
lab=vdd}
C {devices/iopin.sym} 1300 330 0 1 {name=p11
lab=vss}
C {devices/iopin.sym} 150 170 0 1 {name=p7
lab=vg}
C {devices/iopin.sym} 2900 0 0 0 {name=p8
lab=ck}
C {devices/iopin.sym} 3200 0 0 0 {name=p9
lab=ck4}
C {sg13_lv_pmos3.sym} 280 -75 0 0 {name=MP1
l=0.13u
w=5u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 280 75 0 0 {name=MN1
l=0.13u
w=2.5u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/capa.sym} 420 80 0 0 {name=Cw1
value=2f
m=1}
C {devices/lab_pin.sym} 420 130 0 0 {name=p1
sig_type=std_logic
lab=vss}
C {sg13_lv_pmos3.sym} 560 -75 0 0 {name=MP2
l=0.13u
w=5u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 560 75 0 0 {name=MN2
l=0.13u
w=2.5u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/capa.sym} 700 80 0 0 {name=Cw2
value=2f
m=1}
C {devices/lab_pin.sym} 700 130 0 0 {name=p2
sig_type=std_logic
lab=vss}
C {sg13_lv_pmos3.sym} 840 -75 0 0 {name=MP3
l=0.13u
w=5u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 840 75 0 0 {name=MN3
l=0.13u
w=2.5u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/capa.sym} 980 80 0 0 {name=Cw3
value=2f
m=1}
C {devices/lab_pin.sym} 980 130 0 0 {name=p3
sig_type=std_logic
lab=vss}
C {sg13_lv_pmos3.sym} 1120 -75 0 0 {name=MP4
l=0.13u
w=5u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 1120 75 0 0 {name=MN4
l=0.13u
w=2.5u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/capa.sym} 1260 80 0 0 {name=Cw4
value=2f
m=1}
C {devices/lab_pin.sym} 1260 130 0 0 {name=p4
sig_type=std_logic
lab=vss}
C {sg13_lv_pmos3.sym} 1400 -75 0 0 {name=MP5
l=0.13u
w=5u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 1400 75 0 0 {name=MN5
l=0.13u
w=2.5u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/capa.sym} 1540 80 0 0 {name=Cw5
value=2f
m=1}
C {devices/lab_pin.sym} 1540 130 0 0 {name=p5
sig_type=std_logic
lab=vss}
C {devices/capa.sym} 1480 230 0 0 {name=Cvg
value=100f
m=1}
C {devices/capa.sym} 1720 0 3 0 {name=Cc
value=9f
m=1}
C {sg13_lv_pmos3.sym} 1880 -75 0 0 {name=B1p
l=0.13u
w=1.5u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 1880 75 0 0 {name=B1n
l=0.13u
w=1.5u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13g2_pr/rhigh.sym} 1960 -200 3 0 {name=RFB
w=0.5e-6
l=12e-6
model=rhigh
body=vss
spiceprefix=X
b=0
m=1}
C {sg13_lv_pmos3.sym} 2180 -75 0 0 {name=B2p
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 2180 75 0 0 {name=B2n
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 2460 -75 0 0 {name=B3p
l=0.13u
w=2u
ng=1
m=8
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 2460 75 0 0 {name=B3n
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 2740 -75 0 0 {name=B4ap
l=0.13u
w=2.3u
ng=1
m=8
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 2740 75 0 0 {name=B4an
l=0.13u
w=2.3u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 3040 -75 0 0 {name=B4bp
l=0.13u
w=2u
ng=1
m=8
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 3040 75 0 0 {name=B4bn
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 1650 -300 0 0 {name=p10
sig_type=std_logic
lab=vdd}
C {devices/lab_wire.sym} 900 -280 0 0 {name=w1
sig_type=std_logic
lab=n1}
C {devices/lab_wire.sym} 360 0 0 0 {name=w2
sig_type=std_logic
lab=n2}
C {devices/lab_wire.sym} 640 0 0 0 {name=w3
sig_type=std_logic
lab=n3}
C {devices/lab_wire.sym} 920 0 0 0 {name=w4
sig_type=std_logic
lab=n4}
C {devices/lab_wire.sym} 1200 0 0 0 {name=w5
sig_type=std_logic
lab=n5}
C {devices/lab_wire.sym} 1800 -100 0 0 {name=w6
sig_type=std_logic
lab=g1}
C {devices/lab_wire.sym} 2040 -100 0 0 {name=w7
sig_type=std_logic
lab=o1}
C {devices/lab_wire.sym} 2320 0 0 0 {name=w8
sig_type=std_logic
lab=o2}
C {devices/lab_wire.sym} 2820 -200 0 0 {name=w9
sig_type=std_logic
lab=o3}
