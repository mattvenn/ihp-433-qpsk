v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {qbn: the twist (A.d = not B.q)} 360 -240 0 0 0.3 0.3 {}
T {supplies (labelled at the blocks)} 30 480 0 0 0.25 0.25 {}
T {D1: dummy next d for qd (clock low)} 2090 110 0 0 0.3 0.3 {}
T {0 / 90 / 180 / 270 degree taps (tap inverter inside each quad_ff)} 850 440 0 0 0.3 0.3 {}
T {quad_div4: divide-by-4 quadrature generator (TSPC)} -60 -510 0 0 0.7 0.7 {}
T {/4 quadrature divider (STATUS item 0u). Matt, 2026-12-29: sg13g2_dfrbp_1 replaced by his TSPC flip-flop (quad_ff), because the} -60 -430 0 0 0.3 0.3 {}
T {extracted dfrbp_1 version failed at ss 1.16 V 40 C at 1.74 GHz. Source: sim/quad/tspcq.py, bench sim/quad/tspc_quad.py.} -60 -404 0 0 0.3 0.3 {}
T {Every flip-flop is the same quad_ff, so every q sees the same load (next D, side inverter, tap inverter). No reset: a 2-bit} -60 -378 0 0 0.3 0.3 {}
T {twisted ring has no illegal state (qa qb 00 -> 10 -> 11 -> 01).} -60 -352 0 0 0.3 0.3 {}
T {PENDING: the real ring clock and its driver (about 110 um of clock gate); the tap inverters' real load (the phase interpolator).} -60 -326 0 0 0.3 0.3 {}
N 400 -40 650 -40 {
lab=qa}
N 850 -40 1100 -40 {
lab=qb}
N 1300 -40 1550 -40 {
lab=qc}
N 1750 -40 2000 -40 {
lab=qd}
N 850 0 880 0 {
lab=qbn}
N 880 0 880 -200 {
lab=qbn}
N 880 -200 130 -200 {
lab=qbn}
N 130 -200 130 -40 {
lab=qbn}
N 130 -40 200 -40 {
lab=qbn}
N 400 0 460 0 {
lab=qan}
N 1300 0 1360 0 {
lab=qcn}
N 1750 0 1810 0 {
lab=qdn}
N 2200 0 2260 0 {
lab=dqn1}
N 2200 -40 2260 -40 {
lab=dq1}
N 2200 40 2260 40 {
lab=dt1}
N 0 200 160 200 {
lab=ck}
N 160 200 610 200 {
lab=ck}
N 610 200 1060 200 {
lab=ck}
N 1060 200 1510 200 {
lab=ck}
N 160 200 160 0 {
lab=ck}
N 160 0 200 0 {
lab=ck}
N 610 200 610 0 {
lab=ck}
N 610 0 650 0 {
lab=ck}
N 1060 200 1060 0 {
lab=ck}
N 1060 0 1100 0 {
lab=ck}
N 1510 200 1510 0 {
lab=ck}
N 1510 0 1550 0 {
lab=ck}
N 400 40 450 40 {
lab=ta}
N 450 40 450 300 {
lab=ta}
N 450 300 2360 300 {
lab=ta}
N 850 40 900 40 {
lab=tb}
N 900 40 900 340 {
lab=tb}
N 900 340 2360 340 {
lab=tb}
N 1300 40 1350 40 {
lab=tc}
N 1350 40 1350 380 {
lab=tc}
N 1350 380 2360 380 {
lab=tc}
N 1750 40 1800 40 {
lab=td}
N 1800 40 1800 420 {
lab=td}
N 1800 420 2360 420 {
lab=td}
C {devices/iopin.sym} 0 500 0 1 {name=p17
lab=vdd}
C {devices/iopin.sym} 0 540 0 1 {name=p18
lab=vss}
C {devices/iopin.sym} 0 200 0 1 {name=p11
lab=ck}
C {devices/iopin.sym} 2360 300 0 0 {name=p13
lab=ta}
C {devices/iopin.sym} 2360 340 0 0 {name=p14
lab=tb}
C {devices/iopin.sym} 2360 380 0 0 {name=p15
lab=tc}
C {devices/iopin.sym} 2360 420 0 0 {name=p16
lab=td}
C {quad_ff.sym} 300 0 0 0 {name=XA}
C {devices/lab_pin.sym} 250 -90 0 0 {name=p1
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 250 90 0 0 {name=p2
sig_type=std_logic
lab=vss}
C {quad_ff.sym} 750 0 0 0 {name=XB}
C {devices/lab_pin.sym} 700 -90 0 0 {name=p3
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 700 90 0 0 {name=p4
sig_type=std_logic
lab=vss}
C {quad_ff.sym} 1200 0 0 0 {name=XC}
C {devices/lab_pin.sym} 1150 -90 0 0 {name=p5
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1150 90 0 0 {name=p6
sig_type=std_logic
lab=vss}
C {quad_ff.sym} 1650 0 0 0 {name=XDD}
C {devices/lab_pin.sym} 1600 -90 0 0 {name=p7
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1600 90 0 0 {name=p8
sig_type=std_logic
lab=vss}
C {quad_ff.sym} 2100 0 0 0 {name=XD1}
C {devices/lab_pin.sym} 2050 -90 0 0 {name=p9
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 2050 90 0 0 {name=p10
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 2000 0 0 0 {name=p12
sig_type=std_logic
lab=vss}
C {devices/lab_wire.sym} 525 -40 0 0 {name=w1
sig_type=std_logic
lab=qa}
C {devices/lab_wire.sym} 975 -40 0 0 {name=w2
sig_type=std_logic
lab=qb}
C {devices/lab_wire.sym} 1425 -40 0 0 {name=w3
sig_type=std_logic
lab=qc}
C {devices/lab_wire.sym} 1875 -40 0 0 {name=w4
sig_type=std_logic
lab=qd}
C {devices/lab_wire.sym} 505 -200 0 0 {name=w5
sig_type=std_logic
lab=qbn}
C {devices/lab_wire.sym} 430 0 0 0 {name=w6
sig_type=std_logic
lab=qan}
C {devices/lab_wire.sym} 1330 0 0 0 {name=w7
sig_type=std_logic
lab=qcn}
C {devices/lab_wire.sym} 1780 0 0 0 {name=w8
sig_type=std_logic
lab=qdn}
C {devices/lab_wire.sym} 2230 0 0 0 {name=w9
sig_type=std_logic
lab=dqn1}
C {devices/lab_wire.sym} 2230 -40 0 0 {name=w10
sig_type=std_logic
lab=dq1}
C {devices/lab_wire.sym} 2230 40 0 0 {name=w11
sig_type=std_logic
lab=dt1}
