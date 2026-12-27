v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {clock (labelled at CLK / GATE_N) and supplies (cell properties, RESET_B tied high)} 30 500 0 0 0.25 0.25 {}
T {std23: standard-cell divide-by-2/3 cell} -60 -488 0 0 0.7 0.7 {}
T {The /2/3 cell in IHP standard cells (divider cells 3-6), the same logic as tspc23. Source: sim/div/chain6lib.py STDC.} -60 -408 0 0 0.3 0.3 {}
T {q = DFF(NOR(q, hold)); hold = DFF(AND3(q, p, modin)); mod_out = AND(d, modin) through a latch open while ck is low.} -60 -382 0 0 0.3 0.3 {}
T {Standard cells: supplies VDD = vdd, VSS = vss as instance properties (no supply pins drawn).} -60 -356 0 0 0.3 0.3 {}
N 260 0 330 0 {
lab=d}
N 330 0 410 0 {
lab=d}
N 330 0 330 -270 {
lab=d}
N 330 -270 840 -270 {
lab=d}
N 590 -20 660 -20 {
lab=q}
N 660 -20 760 -20 {
lab=q}
N 660 -20 660 -100 {
lab=q}
N 660 -100 100 -100 {
lab=q}
N 100 -100 100 -20 {
lab=q}
N 100 -20 140 -20 {
lab=q}
N 660 -20 660 210 {
lab=q}
N 660 210 840 210 {
lab=q}
N 590 0 645 0 {
lab=qn}
N 960 250 1110 250 {
lab=hd}
N 1290 230 1380 230 {
lab=hold}
N 1380 230 1380 400 {
lab=hold}
N 1380 400 120 400 {
lab=hold}
N 120 400 120 20 {
lab=hold}
N 120 20 140 20 {
lab=hold}
N 1290 250 1350 250 {
lab=holdn}
N 960 -250 1110 -250 {
lab=moa}
N 1290 -270 1380 -270 {
lab=modout}
C {devices/iopin.sym} 0 520 0 1 {name=p12
lab=ck}
C {devices/iopin.sym} 760 -20 0 0 {name=p7
lab=q}
C {devices/iopin.sym} 840 250 0 1 {name=p8
lab=p}
C {devices/iopin.sym} 840 290 0 1 {name=p9
lab=modin}
C {devices/iopin.sym} 1380 -270 0 0 {name=p11
lab=modout}
C {devices/iopin.sym} 0 560 0 1 {name=p13
lab=vdd}
C {devices/iopin.sym} 0 600 0 1 {name=p14
lab=vss}
C {sg13g2_stdcells/sg13g2_nor2_1.sym} 200 0 0 0 {name=XN
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_dfrbp_1.sym} 500 0 0 0 {name=XQ
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_and3_1.sym} 900 250 0 0 {name=XA
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_dfrbp_1.sym} 1200 250 0 0 {name=XH
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 900 -250 0 0 {name=XM
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_dllrq_1.sym} 1200 -250 0 0 {name=XL
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 410 -20 0 0 {name=p1
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 410 20 0 0 {name=p2
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1110 230 0 0 {name=p3
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 1110 270 0 0 {name=p4
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1110 -270 0 0 {name=p5
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 1110 -230 0 0 {name=p6
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 840 -230 0 0 {name=p10
sig_type=std_logic
lab=modin}
C {devices/lab_wire.sym} 585 -270 0 0 {name=w1
sig_type=std_logic
lab=d}
C {devices/lab_wire.sym} 618 0 0 0 {name=w2
sig_type=std_logic
lab=qn}
C {devices/lab_wire.sym} 1035 250 0 0 {name=w3
sig_type=std_logic
lab=hd}
C {devices/lab_wire.sym} 750 400 0 0 {name=w4
sig_type=std_logic
lab=hold}
C {devices/lab_wire.sym} 1320 250 0 0 {name=w5
sig_type=std_logic
lab=holdn}
C {devices/lab_wire.sym} 1035 -250 0 0 {name=w6
sig_type=std_logic
lab=moa}
