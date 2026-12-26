v {xschem version=3.4.5 file_version=1.2
}
G {}
K {}
V {}
S {}
E {}
B 4 -20 -61 2630 394 {dash=4 fill=false}
T {divider: 6-cell multi-modulus divider (64-127)} 0 -260 0 0 0.8 0.8 {}
T {Multi-modulus feedback divider, Matt's architecture (STATUS roadmap 8). Source: sim/div/chain6lib.py chain() (sim/div/div_chain6.py).} 0 -190 0 0 0.32 0.32 {}
T {mo1 goes to the PFD (Matt, 2026-12-25); mo6 clocks the sigma-delta through a kept sg13g2_buf_8 (verilog/rtl/sd_clkgen.v, in the} 0 -164 0 0 0.32 0.32 {}
T {digital block). The sigma-delta is Verilog (verilog/rtl/sd_mash111.v): shown only as a block in pll_top.sch.} 0 -138 0 0 0.32 0.32 {}
T {PENDING: a buffer between mo1 and the PFD wire (so it does not load cell 1's mod latch), STATUS roadmap 8.} 0 -112 0 0 0.32 0.32 {}
T {pins} -200 -46 0 0 0.35 0.35 {}
T {Six /2/3 cells: N = 64 + p (64-127); cell k clocked by q(k-1), modin = mod_out(k+1), cell 6 modin high} 0 -46 0 0 0.45 0.45 {}
N 138 94 138 74 {}
N 138 274 138 294 {}
N 558 94 558 74 {}
N 558 274 558 294 {}
N 978 94 978 74 {}
N 978 274 978 294 {}
N 1398 94 1398 74 {}
N 1398 274 1398 294 {}
N 1818 94 1818 74 {}
N 1818 274 1818 294 {}
N 2238 94 2238 74 {}
N 2238 274 2238 294 {}
C {devices/iopin.sym} -120 -6 0 1 {name=p1
lab=vdd}
C {devices/iopin.sym} -120 24 0 1 {name=p2
lab=vss}
C {devices/iopin.sym} -120 54 0 1 {name=p3
lab=ck}
C {devices/iopin.sym} -120 84 0 1 {name=p4
lab=p0}
C {devices/iopin.sym} -120 114 0 1 {name=p5
lab=p1}
C {devices/iopin.sym} -120 144 0 1 {name=p6
lab=p2}
C {devices/iopin.sym} -120 174 0 1 {name=p7
lab=p3}
C {devices/iopin.sym} -120 204 0 1 {name=p8
lab=p4}
C {devices/iopin.sym} -120 234 0 1 {name=p9
lab=p5}
C {devices/iopin.sym} -120 264 0 1 {name=p10
lab=mo1}
C {devices/iopin.sym} -120 294 0 1 {name=p11
lab=mo6}
C {devices/iopin.sym} -120 324 0 1 {name=p12
lab=q6}
C {tspc23.sym} 210 184 0 0 {name=x1}
C {devices/lab_pin.sym} 88 144 0 0 {name=p13
sig_type=std_logic
lab=ck}
C {devices/lab_pin.sym} 332 144 0 1 {name=p14
sig_type=std_logic
lab=q1}
C {devices/lab_pin.sym} 88 184 0 0 {name=p15
sig_type=std_logic
lab=p0}
C {devices/lab_pin.sym} 88 224 0 0 {name=p16
sig_type=std_logic
lab=mo2}
C {devices/lab_pin.sym} 332 184 0 1 {name=p17
sig_type=std_logic
lab=mo1}
C {devices/lab_pin.sym} 138 74 0 1 {name=p18
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 138 294 0 1 {name=p19
sig_type=std_logic
lab=vss}
C {tspc23.sym} 630 184 0 0 {name=x2}
C {devices/lab_pin.sym} 508 144 0 0 {name=p20
sig_type=std_logic
lab=q1}
C {devices/lab_pin.sym} 752 144 0 1 {name=p21
sig_type=std_logic
lab=q2}
C {devices/lab_pin.sym} 508 184 0 0 {name=p22
sig_type=std_logic
lab=p1}
C {devices/lab_pin.sym} 508 224 0 0 {name=p23
sig_type=std_logic
lab=mo3}
C {devices/lab_pin.sym} 752 184 0 1 {name=p24
sig_type=std_logic
lab=mo2}
C {devices/lab_pin.sym} 558 74 0 1 {name=p25
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 558 294 0 1 {name=p26
sig_type=std_logic
lab=vss}
C {std23.sym} 1050 184 0 0 {name=x3}
C {devices/lab_pin.sym} 928 144 0 0 {name=p27
sig_type=std_logic
lab=q2}
C {devices/lab_pin.sym} 1172 144 0 1 {name=p28
sig_type=std_logic
lab=q3}
C {devices/lab_pin.sym} 928 184 0 0 {name=p29
sig_type=std_logic
lab=p2}
C {devices/lab_pin.sym} 928 224 0 0 {name=p30
sig_type=std_logic
lab=mo4}
C {devices/lab_pin.sym} 1172 184 0 1 {name=p31
sig_type=std_logic
lab=mo3}
C {devices/lab_pin.sym} 978 74 0 1 {name=p32
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 978 294 0 1 {name=p33
sig_type=std_logic
lab=vss}
C {std23.sym} 1470 184 0 0 {name=x4}
C {devices/lab_pin.sym} 1348 144 0 0 {name=p34
sig_type=std_logic
lab=q3}
C {devices/lab_pin.sym} 1592 144 0 1 {name=p35
sig_type=std_logic
lab=q4}
C {devices/lab_pin.sym} 1348 184 0 0 {name=p36
sig_type=std_logic
lab=p3}
C {devices/lab_pin.sym} 1348 224 0 0 {name=p37
sig_type=std_logic
lab=mo5}
C {devices/lab_pin.sym} 1592 184 0 1 {name=p38
sig_type=std_logic
lab=mo4}
C {devices/lab_pin.sym} 1398 74 0 1 {name=p39
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1398 294 0 1 {name=p40
sig_type=std_logic
lab=vss}
C {std23.sym} 1890 184 0 0 {name=x5}
C {devices/lab_pin.sym} 1768 144 0 0 {name=p41
sig_type=std_logic
lab=q4}
C {devices/lab_pin.sym} 2012 144 0 1 {name=p42
sig_type=std_logic
lab=q5}
C {devices/lab_pin.sym} 1768 184 0 0 {name=p43
sig_type=std_logic
lab=p4}
C {devices/lab_pin.sym} 1768 224 0 0 {name=p44
sig_type=std_logic
lab=mo6}
C {devices/lab_pin.sym} 2012 184 0 1 {name=p45
sig_type=std_logic
lab=mo5}
C {devices/lab_pin.sym} 1818 74 0 1 {name=p46
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 1818 294 0 1 {name=p47
sig_type=std_logic
lab=vss}
C {std23.sym} 2310 184 0 0 {name=x6}
C {devices/lab_pin.sym} 2188 144 0 0 {name=p48
sig_type=std_logic
lab=q5}
C {devices/lab_pin.sym} 2432 144 0 1 {name=p49
sig_type=std_logic
lab=q6}
C {devices/lab_pin.sym} 2188 184 0 0 {name=p50
sig_type=std_logic
lab=p5}
C {devices/lab_pin.sym} 2188 224 0 0 {name=p51
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 2432 184 0 1 {name=p52
sig_type=std_logic
lab=mo6}
C {devices/lab_pin.sym} 2238 74 0 1 {name=p53
sig_type=std_logic
lab=vdd}
C {devices/lab_pin.sym} 2238 294 0 1 {name=p54
sig_type=std_logic
lab=vss}
