v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
B 4 -20 -139 1569 406 {dash=4 fill=false}
T {std23: standard-cell divide-by-2/3 cell} 0 -260 0 0 0.8 0.8 {}
T {The /2/3 cell in IHP standard cells (divider cells 3-6), the same logic as tspc23. Source: sim/div/chain6lib.py STDC.} 0 -190 0 0 0.32 0.32 {}
T {pins} -200 -124 0 0 0.35 0.35 {}
T {q = DFF(NOR(q, hold)); hold = DFF(AND3(q, p, modin)); mod_out = AND(d, modin) through a latch open while ck is low} 0 -124 0 0 0.45 0.45 {}
C {devices/iopin.sym} -120 -84 0 1 {name=p1
lab=ck}
C {devices/iopin.sym} -120 -54 0 1 {name=p2
lab=q}
C {devices/iopin.sym} -120 -24 0 1 {name=p3
lab=p}
C {devices/iopin.sym} -120 6 0 1 {name=p4
lab=modin}
C {devices/iopin.sym} -120 36 0 1 {name=p5
lab=modout}
C {devices/iopin.sym} -120 66 0 1 {name=p6
lab=vdd}
C {devices/iopin.sym} -120 96 0 1 {name=p7
lab=vss}
C {sg13g2_stdcells/sg13g2_dfrbp_1.sym} 170 6 0 0 {name=XQ
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 260 -14 0 1 {name=p8
sig_type=std_logic
lab=q}
C {devices/lab_pin.sym} 260 6 0 1 {name=p9
sig_type=std_logic
lab=qn}
C {devices/lab_pin.sym} 80 -14 0 0 {name=p10
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 80 6 0 0 {name=p11
sig_type=std_logic
lab=d}
C {devices/lab_pin.sym} 80 26 0 0 {name=p12
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_nor2_1.sym} 590 6 0 0 {name=XN
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 650 6 0 1 {name=p13
sig_type=std_logic
lab=d}
C {devices/lab_pin.sym} 530 -14 0 0 {name=p14
sig_type=std_logic
lab=q}
C {devices/lab_pin.sym} 530 26 0 0 {name=p15
sig_type=std_logic
lab=hold}
C {sg13g2_stdcells/sg13g2_and3_1.sym} 930 6 0 0 {name=XA
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 990 6 0 1 {name=p16
sig_type=std_logic
lab=hd}
C {devices/lab_pin.sym} 870 -34 0 0 {name=p17
sig_type=std_logic
lab=q}
C {devices/lab_pin.sym} 870 6 0 0 {name=p18
sig_type=std_logic
lab=p}
C {devices/lab_pin.sym} 870 46 0 0 {name=p19
sig_type=std_logic
lab=modin}
C {sg13g2_stdcells/sg13g2_dfrbp_1.sym} 170 246 0 0 {name=XH
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 260 226 0 1 {name=p20
sig_type=std_logic
lab=hold}
C {devices/lab_pin.sym} 260 246 0 1 {name=p21
sig_type=std_logic
lab=holdn}
C {devices/lab_pin.sym} 80 226 0 0 {name=p22
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 80 246 0 0 {name=p23
sig_type=std_logic
lab=hd}
C {devices/lab_pin.sym} 80 266 0 0 {name=p24
sig_type=std_logic
lab=vdd}
C {sg13g2_stdcells/sg13g2_and2_1.sym} 590 246 0 0 {name=XM
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 650 246 0 1 {name=p25
sig_type=std_logic
lab=moa}
C {devices/lab_pin.sym} 530 226 0 0 {name=p26
sig_type=std_logic
lab=d}
C {devices/lab_pin.sym} 530 266 0 0 {name=p27
sig_type=std_logic
lab=modin}
C {sg13g2_stdcells/sg13g2_dllrq_1.sym} 930 246 0 0 {name=XL
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 1020 226 0 1 {name=p28
sig_type=std_logic
lab=modout}
C {devices/lab_pin.sym} 840 246 0 0 {name=p29
sig_type=std_logic
lab=moa}
C {devices/lab_pin.sym} 840 226 0 0 {name=p30
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 840 266 0 0 {name=p31
sig_type=std_logic
lab=vdd}
