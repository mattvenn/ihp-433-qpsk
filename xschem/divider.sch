v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
T {supplies (labelled at the cells)} 30 480 0 0 0.25 0.25 {}
T {divider: 6-cell multi-modulus divider (64-127)} -60 -412 0 0 0.7 0.7 {}
T {Multi-modulus feedback divider, Matt's architecture (STATUS roadmap 8). Source: sim/div/chain6lib.py chain() (sim/div/div_chain6.py).} -60 -332 0 0 0.3 0.3 {}
T {Six /2/3 cells: N = 64 + p (64-127); cell k clocked by q(k-1), modin = mod_out(k+1) (drawn under the cells), cell 6 modin high.} -60 -306 0 0 0.3 0.3 {}
T {Cells 1-3 TSPC (tspc23), 4-6 standard cells (std23). Cell 3 was std23 until 2026-12-29 (Matt): on the extraction its latch} -60 -280 0 0 0.3 0.3 {}
T {delivered mo3 to cell 2 too late at ss (N 69 ran as 68, layout/divider_notes.md).} -60 -254 0 0 0.3 0.3 {}
T {mo1 goes to the PFD (Matt, 2026-12-25); mo6 clocks the sigma-delta through a kept sg13g2_buf_8 (verilog/rtl/sd_clkgen.v, in the} -60 -228 0 0 0.3 0.3 {}
T {digital block). The sigma-delta is Verilog (verilog/rtl/sd_mash111.v): shown only as a block in pll_top.sch.} -60 -202 0 0 0.3 0.3 {}
T {PENDING: a buffer between mo1 and the PFD wire (so it does not load cell 1's mod latch), STATUS roadmap 8.} -60 -176 0 0 0.3 0.3 {}
N 422 -40 598 -40 {
lab=q1}
N 842 -40 1018 -40 {
lab=q2}
N 1262 -40 1438 -40 {
lab=q3}
N 1682 -40 1858 -40 {
lab=q4}
N 2102 -40 2278 -40 {
lab=q5}
N 842 0 862 0 {
lab=mo2}
N 862 0 862 330 {
lab=mo2}
N 862 330 158 330 {
lab=mo2}
N 158 330 158 40 {
lab=mo2}
N 158 40 178 40 {
lab=mo2}
N 1262 0 1282 0 {
lab=mo3}
N 1282 0 1282 290 {
lab=mo3}
N 1282 290 578 290 {
lab=mo3}
N 578 290 578 40 {
lab=mo3}
N 578 40 598 40 {
lab=mo3}
N 1682 0 1702 0 {
lab=mo4}
N 1702 0 1702 250 {
lab=mo4}
N 1702 250 998 250 {
lab=mo4}
N 998 250 998 40 {
lab=mo4}
N 998 40 1018 40 {
lab=mo4}
N 2102 0 2122 0 {
lab=mo5}
N 2122 0 2122 210 {
lab=mo5}
N 2122 210 1418 210 {
lab=mo5}
N 1418 210 1418 40 {
lab=mo5}
N 1418 40 1438 40 {
lab=mo5}
N 2522 0 2542 0 {
lab=mo6}
N 2542 0 2542 170 {
lab=mo6}
N 2542 170 1838 170 {
lab=mo6}
N 1838 170 1838 40 {
lab=mo6}
N 1838 40 1858 40 {
lab=mo6}
C {devices/iopin.sym} 0 500 0 1 {name=p24
lab=vdd}
C {devices/iopin.sym} 0 540 0 1 {name=p25
lab=vss}
C {devices/iopin.sym} 178 -40 0 1 {name=p19
lab=ck}
C {devices/iopin.sym} 178 0 0 1 {name=p3
lab=p0}
C {devices/iopin.sym} 598 0 0 1 {name=p6
lab=p1}
C {devices/iopin.sym} 1018 0 0 1 {name=p9
lab=p2}
C {devices/iopin.sym} 1438 0 0 1 {name=p12
lab=p3}
C {devices/iopin.sym} 1858 0 0 1 {name=p15
lab=p4}
C {devices/iopin.sym} 2278 0 0 1 {name=p18
lab=p5}
C {devices/iopin.sym} 422 0 0 0 {name=p21
lab=mo1}
C {devices/iopin.sym} 2522 0 0 0 {name=p22
lab=mo6}
C {devices/iopin.sym} 2522 -40 0 0 {name=p23
lab=q6}
C {tspc23.sym} 300 0 0 0 {name=x1}
C {devices/lab_pin.sym} 228 -90 0 0 {name=p1
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 228 90 0 0 {name=p2
sig_type=std_logic
lab=vss}
C {tspc23.sym} 720 0 0 0 {name=x2}
C {devices/lab_pin.sym} 648 -90 0 0 {name=p4
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 648 90 0 0 {name=p5
sig_type=std_logic
lab=vss}
C {tspc23.sym} 1140 0 0 0 {name=x3}
C {devices/lab_pin.sym} 1068 -90 0 0 {name=p7
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1068 90 0 0 {name=p8
sig_type=std_logic
lab=vss}
C {std23.sym} 1560 0 0 0 {name=x4}
C {devices/lab_pin.sym} 1488 -90 0 0 {name=p10
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1488 90 0 0 {name=p11
sig_type=std_logic
lab=vss}
C {std23.sym} 1980 0 0 0 {name=x5}
C {devices/lab_pin.sym} 1908 -90 0 0 {name=p13
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1908 90 0 0 {name=p14
sig_type=std_logic
lab=vss}
C {std23.sym} 2400 0 0 0 {name=x6}
C {devices/lab_pin.sym} 2328 -90 0 0 {name=p16
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 2328 90 0 0 {name=p17
sig_type=std_logic
lab=vss}
C {devices/lab_pin.sym} 2278 40 0 0 {name=p20
sig_type=std_logic
lab=vdd}
C {devices/lab_wire.sym} 510 -40 0 0 {name=w1
sig_type=std_logic
lab=q1}
C {devices/lab_wire.sym} 930 -40 0 0 {name=w2
sig_type=std_logic
lab=q2}
C {devices/lab_wire.sym} 1350 -40 0 0 {name=w3
sig_type=std_logic
lab=q3}
C {devices/lab_wire.sym} 1770 -40 0 0 {name=w4
sig_type=std_logic
lab=q4}
C {devices/lab_wire.sym} 2190 -40 0 0 {name=w5
sig_type=std_logic
lab=q5}
C {devices/lab_wire.sym} 510 330 0 0 {name=w6
sig_type=std_logic
lab=mo2}
C {devices/lab_wire.sym} 930 290 0 0 {name=w7
sig_type=std_logic
lab=mo3}
C {devices/lab_wire.sym} 1350 250 0 0 {name=w8
sig_type=std_logic
lab=mo4}
C {devices/lab_wire.sym} 1770 210 0 0 {name=w9
sig_type=std_logic
lab=mo5}
