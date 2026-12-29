v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {clock (labelled at the clocked gates)} 30 110 0 0 0.25 0.25 {}
T {quad_ff: TSPC D flip-flop + side and tap inverters} -120 -504 0 0 0.7 0.7 {}
T {One flip-flop of the /4 quadrature divider (Matt, 2026-12-29; sim/quad/tspcq.py quad_ff): Matt's TSPC flip-flop from} -120 -424 0 0 0.3 0.3 {}
T {tspc23 (S1, S2 PMOS-clocked, S3, S4 NMOS-clocked; NMOS 2 / PMOS 4 um, stacks doubled, S4 doubled again) as a plain D} -120 -398 0 0 0.3 0.3 {}
T {flip-flop; side inverter qn = not q (NMOS 2 / PMOS 4 um; in B it makes A.D, elsewhere a load copy); tap inverter t at the} -120 -372 0 0 0.3 0.3 {}
T {sg13g2_inv_1 sizes (NMOS 0.74 / PMOS 1.12 um). 2 um fingers. Bodies: NMOS to vss, PMOS to vdd unless drawn (3-terminal symbols carry the body as a property).} -120 -346 0 0 0.3 0.3 {}
N 0 20 100 20 {
lab=d}
N 200 -130 200 -80 {
lab=S1m}
N 200 -20 200 20 {
lab=a}
N 200 20 200 60 {
lab=a}
N 100 -160 100 90 {
lab=d}
N 100 -160 160 -160 {
lab=d}
N 100 90 160 90 {
lab=d}
N 200 20 360 20 {
lab=a}
N 460 -130 460 -80 {
lab=S2m}
N 460 -20 460 20 {
lab=bb}
N 460 20 460 60 {
lab=bb}
N 360 -160 360 90 {
lab=a}
N 360 -160 420 -160 {
lab=a}
N 360 90 420 90 {
lab=a}
N 460 20 620 20 {
lab=bb}
N 720 -130 720 -105 {
lab=x}
N 720 -105 720 -80 {
lab=x}
N 720 -20 720 60 {
lab=S3m}
N 620 -160 620 90 {
lab=bb}
N 620 -160 680 -160 {
lab=bb}
N 620 90 680 90 {
lab=bb}
N 720 -105 880 -105 {
lab=x}
N 980 -130 980 -105 {
lab=q}
N 980 -105 980 -80 {
lab=q}
N 980 -20 980 60 {
lab=S4m}
N 880 -160 880 90 {
lab=x}
N 880 -160 940 -160 {
lab=x}
N 880 90 940 90 {
lab=x}
N 1240 -75 1240 0 {
lab=q}
N 1240 0 1240 75 {
lab=q}
N 1280 -45 1280 0 {
lab=qn}
N 1280 0 1280 45 {
lab=qn}
N 1460 -75 1460 0 {
lab=q}
N 1460 0 1460 75 {
lab=q}
N 1500 -45 1500 0 {
lab=t}
N 1500 0 1500 45 {
lab=t}
N 980 -105 1060 -105 {
lab=q}
N 1060 -105 1060 0 {
lab=q}
N 1060 0 1240 0 {
lab=q}
N 1240 0 1240 220 {
lab=q}
N 1240 220 1460 220 {
lab=q}
N 1460 220 1460 0 {
lab=q}
N 1060 0 1060 300 {
lab=q}
N 1060 300 1700 300 {
lab=q}
N 1280 0 1340 0 {
lab=qn}
N 1340 0 1340 380 {
lab=qn}
N 1340 380 1700 380 {
lab=qn}
N 1500 0 1700 0 {
lab=t}
N 200 -190 200 -260 {
lab=vdd}
N 460 -190 460 -260 {
lab=vdd}
N 720 -190 720 -260 {
lab=vdd}
N 980 -190 980 -260 {
lab=vdd}
N 1280 -105 1280 -260 {
lab=vdd}
N 1500 -105 1500 -260 {
lab=vdd}
N -60 -260 200 -260 {
lab=vdd}
N 200 -260 460 -260 {
lab=vdd}
N 460 -260 720 -260 {
lab=vdd}
N 720 -260 980 -260 {
lab=vdd}
N 980 -260 1280 -260 {
lab=vdd}
N 1280 -260 1500 -260 {
lab=vdd}
N 1500 -260 1620 -260 {
lab=vdd}
N 200 120 200 460 {
lab=vss}
N 460 120 460 460 {
lab=vss}
N 720 120 720 460 {
lab=vss}
N 980 120 980 460 {
lab=vss}
N 1280 105 1280 460 {
lab=vss}
N 1500 105 1500 460 {
lab=vss}
N -60 460 200 460 {
lab=vss}
N 200 460 460 460 {
lab=vss}
N 460 460 720 460 {
lab=vss}
N 720 460 980 460 {
lab=vss}
N 980 460 1280 460 {
lab=vss}
N 1280 460 1500 460 {
lab=vss}
N 1500 460 1620 460 {
lab=vss}
C {devices/iopin.sym} 0 20 0 1 {name=p1
lab=d}
C {devices/iopin.sym} 0 120 0 1 {name=p11
lab=ck}
C {devices/iopin.sym} 1700 300 0 0 {name=p6
lab=q}
C {devices/iopin.sym} 1700 380 0 0 {name=p7
lab=qn}
C {devices/iopin.sym} 1700 0 0 0 {name=p8
lab=t}
C {devices/iopin.sym} -60 -260 0 1 {name=p9
lab=vdd}
C {devices/iopin.sym} -60 460 0 1 {name=p10
lab=vss}
C {sg13_lv_pmos3.sym} 180 -160 0 0 {name=S1pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 180 -50 0 0 {name=S1pc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 180 90 0 0 {name=S1ni
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 160 -50 0 0 {name=p2
sig_type=std_logic
lab=ck}
C {sg13_lv_pmos3.sym} 440 -160 0 0 {name=S2pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_pmos3.sym} 440 -50 0 0 {name=S2pc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 440 90 0 0 {name=S2ni
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 420 -50 0 0 {name=p3
sig_type=std_logic
lab=ck}
C {sg13_lv_pmos3.sym} 700 -160 0 0 {name=S3pi
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 700 -50 0 0 {name=S3nc
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 700 90 0 0 {name=S3ni
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 680 -50 0 0 {name=p4
sig_type=std_logic
lab=ck}
C {sg13_lv_pmos3.sym} 960 -160 0 0 {name=S4pi
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 960 -50 0 0 {name=S4nc
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_nmos3.sym} 960 90 0 0 {name=S4ni
l=0.13u
w=2u
ng=1
m=4
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_pin.sym} 940 -50 0 0 {name=p5
sig_type=std_logic
lab=ck}
C {sg13_lv_pmos3.sym} 1260 -75 0 0 {name=Ip
l=0.13u
w=2u
ng=1
m=2
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 1260 75 0 0 {name=In
l=0.13u
w=2u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {sg13_lv_pmos3.sym} 1480 -75 0 0 {name=Tp
l=0.13u
w=1.12u
ng=1
m=1
model=sg13_lv_pmos
spiceprefix=X
body=vdd}
C {sg13_lv_nmos3.sym} 1480 75 0 0 {name=Tn
l=0.13u
w=0.74u
ng=1
m=1
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_wire.sym} 200 -105 0 0 {name=w1
sig_type=std_logic
lab=S1m}
C {devices/lab_wire.sym} 360 -35 0 0 {name=w2
sig_type=std_logic
lab=a}
C {devices/lab_wire.sym} 460 -105 0 0 {name=w3
sig_type=std_logic
lab=S2m}
C {devices/lab_wire.sym} 620 -35 0 0 {name=w4
sig_type=std_logic
lab=bb}
C {devices/lab_wire.sym} 880 -35 0 0 {name=w5
sig_type=std_logic
lab=x}
C {devices/lab_wire.sym} 720 20 0 0 {name=w6
sig_type=std_logic
lab=S3m}
C {devices/lab_wire.sym} 980 20 0 0 {name=w7
sig_type=std_logic
lab=S4m}
