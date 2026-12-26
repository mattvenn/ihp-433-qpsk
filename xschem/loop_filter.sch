v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
B 4 -20 -87 1515 218 {dash=4 fill=false}
T {loop_filter: second-order passive filter, MOS capacitors} 0 -260 0 0 0.8 0.8 {}
T {Loop filter, Matt's sizing (STATUS item 0w, 2026-12-26): C1 9.3 pF, C2 0.72 pF at 11.5 fF/um^2, R 64 kOhm.} 0 -190 0 0 0.32 0.32 {}
T {No bench simulates this whole filter yet: the device form is sim/lf/lf_moscap.py's (sg13_lv_nmos 2/5 um fingers), the} 0 -164 0 0 0.32 0.32 {}
T {topology sim/lf/lf_cscale.py's. PENDING: the resistor type and geometry (drawn as an ideal 64 kOhm).} 0 -138 0 0 0.32 0.32 {}
T {pins} -200 -72 0 0 0.35 0.35 {}
T {C2 (6 fingers, 63 um^2) || R + C1 (81 fingers, 810 um^2): NMOS gate on the node, S / D / body to the CP ground} 0 -72 0 0 0.45 0.45 {}
N 90 28 90 8 {}
N 90 88 90 108 {}
N 90 58 90 88 {}
N 320 28 320 8 {}
N 320 88 320 108 {}
N 590 28 590 8 {}
N 590 88 590 108 {}
N 590 58 590 88 {}
C {devices/iopin.sym} -120 -32 0 1 {name=p1
lab=vctrl}
C {devices/iopin.sym} -120 -2 0 1 {name=p2
lab=vss}
C {sg13g2_pr/sg13_lv_nmos.sym} 70 58 0 0 {name=C2
l=5u
w=2u
ng=1
m=6
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 50 58 0 0 {name=p3
sig_type=std_logic
lab=vctrl}
C {devices/lab_pin.sym} 90 8 0 1 {name=p4
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 90 108 0 0 {name=p5
sig_type=std_logic
lab=vss}
C {devices/res.sym} 320 58 0 0 {name=R1
value=64k
m=1}
C {devices/lab_pin.sym} 320 8 0 1 {name=p6
sig_type=std_logic
lab=vctrl}
C {devices/lab_pin.sym} 320 108 0 1 {name=p7
sig_type=std_logic
lab=vc1}
C {sg13g2_pr/sg13_lv_nmos.sym} 570 58 0 0 {name=C1
l=5u
w=2u
ng=1
m=81
model=sg13_lv_nmos
spiceprefix=X}
C {devices/lab_pin.sym} 550 58 0 0 {name=p8
sig_type=std_logic
lab=vc1}
C {devices/lab_pin.sym} 590 8 0 1 {name=p9
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 590 108 0 0 {name=p10
sig_type=std_logic
lab=vss}
