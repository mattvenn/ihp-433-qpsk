v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {ring clock (labelled at CLK) and supplies (cell properties, RESET_B tied high)} 30 980 0 0 0.25 0.25 {}
T {Twisted pair A, B (A.D = B.Q_N, B.D = A.Q) + copies C (D = B.Q), D (D = C.Q), all on the ring clock} 100 -220 0 0 0.35 0.35 {}
T {Tap buffers: 0 / 90 / 180 / 270 degrees} 100 330 0 0 0.35 0.35 {}
T {Dummy D-input loads (clock held low): match every Q / Q_N load} 450 680 0 0 0.35 0.35 {}
T {quad_div4: divide-by-4 quadrature generator} -60 -438 0 0 0.7 0.7 {}
T {/4 quadrature divider (Matt, STATUS item 0u). Source: sim/quad/tpair_shift.py. All taps are Q outputs of identical cells.} -60 -358 0 0 0.3 0.3 {}
T {PENDING: the real ring clock and its skew to the 4 cells; the tap buffers' real load (the phase interpolator, not designed).} -60 -332 0 0 0.3 0.3 {}
T {Standard cells: supplies VDD = vdd, VSS = vss as instance properties (no supply pins drawn).} -60 -306 0 0 0.3 0.3 {}
N 390 -20 500 -20 {
lab=qa}
N 500 -20 500 0 {
lab=qa}
N 500 0 610 0 {
lab=qa}
N 790 -20 900 -20 {
lab=qb}
N 900 -20 900 0 {
lab=qb}
N 900 0 1010 0 {
lab=qb}
N 1190 -20 1300 -20 {
lab=qc}
N 1300 -20 1300 0 {
lab=qc}
N 1300 0 1410 0 {
lab=qc}
N 790 0 830 0 {
lab=qbn}
N 830 0 830 -120 {
lab=qbn}
N 830 -120 140 -120 {
lab=qbn}
N 140 -120 140 0 {
lab=qbn}
N 140 0 210 0 {
lab=qbn}
N 450 -20 450 250 {
lab=qa}
N 450 250 500 250 {
lab=qa}
N 870 -20 870 250 {
lab=qb}
N 870 250 920 250 {
lab=qb}
N 1250 -20 1250 250 {
lab=qc}
N 1250 250 1300 250 {
lab=qc}
N 1590 -20 1700 -20 {
lab=qd}
N 1700 -20 1700 250 {
lab=qd}
N 1700 250 1700 550 {
lab=qd}
N 1700 250 1760 250 {
lab=qd}
N 580 250 620 250 {
lab=ta}
N 1000 250 1040 250 {
lab=tb}
N 1380 250 1420 250 {
lab=tc}
N 1840 250 1880 250 {
lab=td}
N 1980 530 2090 530 {
lab=dq1}
N 1980 550 2090 550 {
lab=dqn1}
N 690 530 800 530 {
lab=dq2}
N 690 550 800 550 {
lab=dqn2}
N 1490 530 1600 530 {
lab=dq3}
N 1490 550 1600 550 {
lab=dqn3}
N 1980 830 2090 830 {
lab=dq4}
N 1980 850 2090 850 {
lab=dqn4}
N 1700 550 1800 550 {
lab=qd}
N 390 0 420 0 {
lab=qan}
N 420 0 420 550 {
lab=qan}
N 420 550 510 550 {
lab=qan}
N 1190 0 1220 0 {
lab=qcn}
N 1220 0 1220 550 {
lab=qcn}
N 1220 550 1310 550 {
lab=qcn}
N 1590 0 1640 0 {
lab=qdn}
N 1640 0 1640 850 {
lab=qdn}
N 1640 850 1800 850 {
lab=qdn}
C {devices/iopin.sym} 0 1040 0 1 {name=p22
lab=vdd}
C {devices/iopin.sym} 0 1080 0 1 {name=p23
lab=vss}
C {devices/iopin.sym} 0 1000 0 1 {name=p21
lab=ck}
C {devices/iopin.sym} 620 250 0 0 {name=p9
lab=ta}
C {devices/iopin.sym} 1040 250 0 0 {name=p10
lab=tb}
C {devices/iopin.sym} 1420 250 0 0 {name=p11
lab=tc}
C {devices/iopin.sym} 1880 250 0 0 {name=p12
lab=td}
C {sg13g2_stdcells/sg13g2_dfrbp_1.sym} 300 0 0 0 {name=XA
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 210 -20 0 0 {name=p1
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 210 20 0 0 {name=p2
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_dfrbp_1.sym} 700 0 0 0 {name=XB
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 610 -20 0 0 {name=p3
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 610 20 0 0 {name=p4
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_dfrbp_1.sym} 1100 0 0 0 {name=XC
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1010 -20 0 0 {name=p5
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 1010 20 0 0 {name=p6
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_dfrbp_1.sym} 1500 0 0 0 {name=XDD
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1410 -20 0 0 {name=p7
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 1410 20 0 0 {name=p8
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 540 250 0 0 {name=XIa
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 960 250 0 0 {name=XIb
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1340 250 0 0 {name=XIc
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 1800 250 0 0 {name=XId
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_dfrbp_1.sym} 1890 550 0 0 {name=XD1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1800 530 0 0 {name=p13
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 1800 570 0 0 {name=p14
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_dfrbp_1.sym} 600 550 0 0 {name=XD2
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 510 530 0 0 {name=p15
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 510 570 0 0 {name=p16
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_dfrbp_1.sym} 1400 550 0 0 {name=XD3
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1310 530 0 0 {name=p17
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 1310 570 0 0 {name=p18
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_dfrbp_1.sym} 1890 850 0 0 {name=XD4
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1800 830 0 0 {name=p19
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 1800 870 0 0 {name=p20
sig_type=std_logic
lab=vdd}
C {devices/lab_wire.sym} 450 115 0 0 {name=w1
sig_type=std_logic
lab=qa}
C {devices/lab_wire.sym} 870 115 0 0 {name=w2
sig_type=std_logic
lab=qb}
C {devices/lab_wire.sym} 1250 115 0 0 {name=w3
sig_type=std_logic
lab=qc}
C {devices/lab_wire.sym} 485 -120 0 0 {name=w4
sig_type=std_logic
lab=qbn}
C {devices/lab_wire.sym} 1700 400 0 0 {name=w5
sig_type=std_logic
lab=qd}
C {devices/lab_wire.sym} 2035 530 0 0 {name=w6
sig_type=std_logic
lab=dq1}
C {devices/lab_wire.sym} 2035 550 0 0 {name=w7
sig_type=std_logic
lab=dqn1}
C {devices/lab_wire.sym} 745 530 0 0 {name=w8
sig_type=std_logic
lab=dq2}
C {devices/lab_wire.sym} 745 550 0 0 {name=w9
sig_type=std_logic
lab=dqn2}
C {devices/lab_wire.sym} 1545 530 0 0 {name=w10
sig_type=std_logic
lab=dq3}
C {devices/lab_wire.sym} 1545 550 0 0 {name=w11
sig_type=std_logic
lab=dqn3}
C {devices/lab_wire.sym} 2035 830 0 0 {name=w12
sig_type=std_logic
lab=dq4}
C {devices/lab_wire.sym} 2035 850 0 0 {name=w13
sig_type=std_logic
lab=dqn4}
C {devices/lab_wire.sym} 420 275 0 0 {name=w14
sig_type=std_logic
lab=qan}
C {devices/lab_wire.sym} 1220 275 0 0 {name=w15
sig_type=std_logic
lab=qcn}
C {devices/lab_wire.sym} 1640 425 0 0 {name=w16
sig_type=std_logic
lab=qdn}
