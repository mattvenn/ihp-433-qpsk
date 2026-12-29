v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {cell supplies VDD = vdd (top rail), VSS = vss (bottom rail), as instance properties} -160 160 0 0 0.25 0.25 {}
T {ref_buf: 25 MHz reference buffer, PFD branch} -260 -384 0 0 0.7 0.7 {}
T {Reference buffer, PFD branch (Matt, STATUS item 10). Source: sim/ref/ref_buf.py. Supplied from the dedicated} -260 -304 0 0 0.3 0.3 {}
T {PFD / CP / reference trunk. inv_1 then inv_4 into about 10 fF (the PFD input).} -260 -278 0 0 0.3 0.3 {}
T {PENDING: the real input edge from the Tiny Tapeout clk pad and multiplexer.} -260 -252 0 0 0.3 0.3 {}
T {Standard cells: supplies VDD = vdd, VSS = vss as instance properties (no supply pins drawn).} -260 -226 0 0 0.3 0.3 {}
N -200 0 -40 0 {
lab=in}
N 40 0 160 0 {
lab=n}
N 240 0 400 0 {
lab=out}
N -200 -140 400 -140 {
lab=vdd}
N -200 140 400 140 {
lab=vss}
C {devices/iopin.sym} -200 -140 0 1 {name=p3
lab=vdd}
C {devices/iopin.sym} -200 140 0 1 {name=p4
lab=vss}
C {devices/iopin.sym} -200 0 0 1 {name=p1
lab=in}
C {devices/iopin.sym} 400 0 0 0 {name=p2
lab=out}
C {sg13g2_stdcells/sg13g2_inv_1.sym} 0 0 0 0 {name=x1
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {sg13g2_stdcells/sg13g2_inv_4.sym} 200 0 0 0 {name=x2
VDD=vdd
VSS=vss
prefix=sg13g2_}
C {devices/lab_wire.sym} 100 0 0 0 {name=w1
sig_type=std_logic
lab=n}
