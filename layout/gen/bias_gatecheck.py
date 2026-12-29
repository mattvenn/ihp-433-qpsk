"""Check Matt's rule (2026-12-29) on layout/bias_b.gds: no metal above Metal1 over the gates of the matched devices
(the 2/4 um PMOS copies / mirror and MN1 : MN2, i.e. every L = 4 um gate), and the same metal over each of them.
    tools/osic-mac klayout -b -r layout/gen/bias_gatecheck.py [-rd gds=layout/bias_b.gds]   (Claude, 2026-12-29)"""
import pya
gds = globals().get("gds", "layout/bias_b.gds")
ly = pya.Layout()
ly.read(gds)
top = ly.top_cell()
R = lambda l, d: pya.Region(top.begin_shapes_rec(ly.layer(l, d)))
gates = (R(5, 0) & R(1, 0)).merged()
big = pya.Region([p for p in gates.each() if p.bbox().width() >= 3900 and p.bbox().height() == 2000])
print(f"L = 4 um gates: {big.count()}")
for name, ld in (("Metal1", (8, 0)), ("Metal2", (10, 0)), ("Metal3", (30, 0)), ("Metal4", (50, 0))):
    cover = R(*ld)
    areas = sorted({round((pya.Region(g) & cover).area() * 1e-6, 3) for g in big.each()})
    print(f"  {name} over them: area per gate (um^2) {areas}")
