v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {Twisted pair A, B (A.D = B.qn, B.D = A.q) + copies C (D = B.q), D (D = C.q), all on the ring clock; D1: dummy next D for qd (clock low)} 300 -200 0 0 0.35 0.35 {}
T {quad_div4: divide-by-4 quadrature generator (TSPC)} -60 -470 0 0 0.7 0.7 {}
T {/4 quadrature divider (STATUS item 0u). Matt, 2026-12-29: sg13g2_dfrbp_1 replaced by his TSPC flip-flop (quad_ff), because the} -60 -390 0 0 0.3 0.3 {}
T {extracted dfrbp_1 version failed at ss 1.16 V 40 C at 1.74 GHz. Source: sim/quad/tspcq.py, bench sim/quad/tspc_quad.py.} -60 -364 0 0 0.3 0.3 {}
T {Every flip-flop is the same quad_ff, so every q sees the same load (next D, side inverter, tap inverter). No reset: a 2-bit} -60 -338 0 0 0.3 0.3 {}
T {twisted ring has no illegal state (qa qb 00 -> 10 -> 11 -> 01).} -60 -312 0 0 0.3 0.3 {}
T {PENDING: the real ring clock and its driver (about 110 um of clock gate); the tap inverters' real load (the phase interpolator).} -60 -286 0 0 0.3 0.3 {}
N 0 300 60 300 {}
N 0 340 60 340 {}
N 0 380 60 380 {}
N 0 420 60 420 {}
N 0 460 60 460 {}
N 0 500 60 500 {}
N 0 540 60 540 {}
C {devices/iopin.sym} 0 500 0 1 {name=p46
lab=vdd}
C {devices/iopin.sym} 0 540 0 1 {name=p48
lab=vss}
C {devices/iopin.sym} 0 300 0 1 {name=p36
lab=ck}
C {devices/iopin.sym} 0 340 0 1 {name=p38
lab=ta}
C {devices/iopin.sym} 0 380 0 1 {name=p40
lab=tb}
C {devices/iopin.sym} 0 420 0 1 {name=p42
lab=tc}
C {devices/iopin.sym} 0 460 0 1 {name=p44
lab=td}
C {quad_ff.sym} 300 0 0 0 {name=XA}
C {devices/lab_pin.sym} 200 -40 0 0 {name=p1
sig_type=std_logic
lab=qbn}
C {devices/lab_pin.sym} 200 0 0 0 {name=p2
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 400 -40 0 1 {name=p3
sig_type=std_logic
lab=qa}
C {devices/lab_pin.sym} 400 0 0 1 {name=p4
sig_type=std_logic
lab=qan}
C {devices/lab_pin.sym} 400 40 0 1 {name=p5
sig_type=std_logic
lab=ta}
C {devices/lab_pin.sym} 250 -90 0 0 {name=p6
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 250 90 0 0 {name=p7
sig_type=std_logic
lab=vss}
C {quad_ff.sym} 750 0 0 0 {name=XB}
C {devices/lab_pin.sym} 650 -40 0 0 {name=p8
sig_type=std_logic
lab=qa}
C {devices/lab_pin.sym} 650 0 0 0 {name=p9
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 850 -40 0 1 {name=p10
sig_type=std_logic
lab=qb}
C {devices/lab_pin.sym} 850 0 0 1 {name=p11
sig_type=std_logic
lab=qbn}
C {devices/lab_pin.sym} 850 40 0 1 {name=p12
sig_type=std_logic
lab=tb}
C {devices/lab_pin.sym} 700 -90 0 0 {name=p13
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 700 90 0 0 {name=p14
sig_type=std_logic
lab=vss}
C {quad_ff.sym} 1200 0 0 0 {name=XC}
C {devices/lab_pin.sym} 1100 -40 0 0 {name=p15
sig_type=std_logic
lab=qb}
C {devices/lab_pin.sym} 1100 0 0 0 {name=p16
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 1300 -40 0 1 {name=p17
sig_type=std_logic
lab=qc}
C {devices/lab_pin.sym} 1300 0 0 1 {name=p18
sig_type=std_logic
lab=qcn}
C {devices/lab_pin.sym} 1300 40 0 1 {name=p19
sig_type=std_logic
lab=tc}
C {devices/lab_pin.sym} 1150 -90 0 0 {name=p20
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1150 90 0 0 {name=p21
sig_type=std_logic
lab=vss}
C {quad_ff.sym} 1650 0 0 0 {name=XDD}
C {devices/lab_pin.sym} 1550 -40 0 0 {name=p22
sig_type=std_logic
lab=qc}
C {devices/lab_pin.sym} 1550 0 0 0 {name=p23
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 1750 -40 0 1 {name=p24
sig_type=std_logic
lab=qd}
C {devices/lab_pin.sym} 1750 0 0 1 {name=p25
sig_type=std_logic
lab=qdn}
C {devices/lab_pin.sym} 1750 40 0 1 {name=p26
sig_type=std_logic
lab=td}
C {devices/lab_pin.sym} 1600 -90 0 0 {name=p27
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1600 90 0 0 {name=p28
sig_type=std_logic
lab=vss}
C {quad_ff.sym} 2100 0 0 0 {name=XD1}
C {devices/lab_pin.sym} 2000 -40 0 0 {name=p29
sig_type=std_logic
lab=qd}
C {devices/lab_pin.sym} 2000 0 0 0 {name=p30
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 2200 -40 0 1 {name=p31
sig_type=std_logic
lab=dq1}
C {devices/lab_pin.sym} 2200 0 0 1 {name=p32
sig_type=std_logic
lab=dqn1}
C {devices/lab_pin.sym} 2200 40 0 1 {name=p33
sig_type=std_logic
lab=dt1}
C {devices/lab_pin.sym} 2050 -90 0 0 {name=p34
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 2050 90 0 0 {name=p35
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 60 300 0 1 {name=p37
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 60 340 0 1 {name=p39
sig_type=std_logic
lab=ta}
C {devices/lab_pin.sym} 60 380 0 1 {name=p41
sig_type=std_logic
lab=tb}
C {devices/lab_pin.sym} 60 420 0 1 {name=p43
sig_type=std_logic
lab=tc}
C {devices/lab_pin.sym} 60 460 0 1 {name=p45
sig_type=std_logic
lab=td}
C {devices/lab_pin.sym} 60 500 0 1 {name=p47
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 60 540 0 1 {name=p49
sig_type=std_logic
lab=vss}
