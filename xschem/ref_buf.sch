v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
B 4 -20 -113 691 192 {dash=4 fill=false}
T {ref_buf: 25 MHz reference buffer, PFD branch} 0 -260 0 0 0.8 0.8 {}
T {Reference buffer, PFD branch (Matt, STATUS item 10). Source: sim/ref/ref_buf.py. Supplied from the dedicated} 0 -190 0 0 0.32 0.32 {}
T {PFD / CP / reference trunk. PENDING: the real input edge from the Tiny Tapeout clk pad and multiplexer.} 0 -164 0 0 0.32 0.32 {}
T {pins} -200 -98 0 0 0.35 0.35 {}
T {inv_1 then inv_4 into about 10 fF (the PFD input)} 0 -98 0 0 0.45 0.45 {}
C {devices/iopin.sym} -120 -58 0 1 {name=p1
lab=vdd}
C {devices/iopin.sym} -120 -28 0 1 {name=p2
lab=vss}
C {devices/iopin.sym} -120 2 0 1 {name=p3
lab=in}
C {devices/iopin.sym} -120 32 0 1 {name=p4
lab=out}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 170 32 0 0 {name=x1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 130 32 0 0 {name=p5
sig_type=std_logic
lab=in}
C {devices/lab_pin.sym} 210 32 0 1 {name=p6
sig_type=std_logic
lab=n}
C {sg13g2_stdcells/sg13g2_inv_4.sym} 470 32 0 0 {name=x2
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_pin.sym} 430 32 0 0 {name=p7
sig_type=std_logic
lab=n}
C {devices/lab_pin.sym} 510 32 0 1 {name=p8
sig_type=std_logic
lab=out}
