v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {loop_filter: second-order passive filter, MOS capacitors} -160 -244 0 0 0.7 0.7 {}
T {Loop filter, Matt's sizing (STATUS item 0w, 2026-12-26): C1 9.3 pF, C2 0.72 pF at 11.5 fF/um^2, R 64 kOhm.} -160 -164 0 0 0.3 0.3 {}
T {C2 (6 fingers, 63 um^2) || R + C1 (81 fingers, 810 um^2): NMOS gate on the node, source / drain / body to the CP ground.} -160 -138 0 0 0.3 0.3 {}
T {No bench simulates this whole filter yet: the device form is sim/lf/lf_moscap.py's (sg13_lv_nmos 2/5 um fingers), the} -160 -112 0 0 0.3 0.3 {}
T {topology sim/lf/lf_cscale.py's. PENDING: the resistor type and geometry (drawn as an ideal 64 kOhm).} -160 -86 0 0 0.3 0.3 {}
N 100 110 100 90 {
lab=vss}
N 100 90 230 90 {
lab=vss}
N 230 90 230 330 {
lab=vss}
N 100 170 100 330 {
lab=vss}
N -100 0 60 0 {
lab=vctrl}
N 60 0 420 0 {
lab=vctrl}
N 60 0 60 140 {
lab=vctrl}
N 420 0 420 30 {
lab=vctrl}
N 460 170 460 150 {
lab=vss}
N 460 150 590 150 {
lab=vss}
N 590 150 590 330 {
lab=vss}
N 460 230 460 330 {
lab=vss}
N 420 90 420 200 {
lab=vc1}
N -100 330 100 330 {
lab=vss}
N 100 330 230 330 {
lab=vss}
N 230 330 460 330 {
lab=vss}
N 460 330 590 330 {
lab=vss}
N 590 330 640 330 {
lab=vss}
C {devices/iopin.sym} -100 0 0 1 {name=p1
lab=vctrl}
C {devices/iopin.sym} -100 330 0 1 {name=p2
lab=vss}
C {sg13_lv_nmos3.sym} 80 140 0 0 {name=C2
l=5u
w=2u
ng=1
m=6
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/res.sym} 420 60 0 0 {name=R1
value=64k
m=1}
C {sg13_lv_nmos3.sym} 440 200 0 0 {name=C1
l=5u
w=2u
ng=1
m=81
model=sg13_lv_nmos
spiceprefix=X
body=vss}
C {devices/lab_wire.sym} 420 145 0 0 {name=w1
sig_type=std_logic
lab=vc1}
