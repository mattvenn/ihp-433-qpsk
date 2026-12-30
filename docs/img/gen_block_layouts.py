"""Render each block's first-cut layout, top down, for the explainer's Layout view (docs/img/layout_<cell>.png), and
write their bounding boxes to docs/img/layout_blocks.json (gendata.py reads both; the host has no KLayout).

The layouts are the AI's first cuts of 2026-12-29, five of them relaid out after Matt's review on 2026-12-30, plus cc_r
(layout/*.gds, layout/*_notes.md); nothing is floorplanned yet.
Colours are the PDK's own layer properties (sg13g2.lyp) on a dark background; fill and the boundary layers are hidden.
    tools/osic-mac python3 docs/img/gen_block_layouts.py        # about 10 s, KLayout only (no simulation)
    tools/osic-mac python3 docs/img/gen_block_layouts.py charge_pump pfd_cp bias_b cc_r    # only these cells
"""
import json
import os

import klayout.db as db
import klayout.lay as lay
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'docs', 'img')
LYP = os.path.join(os.environ.get('PDK_ROOT', '/foss/pdks'), 'ihp-sg13g2/libs.tech/klayout/tech/sg13g2.lyp')
# the blocks on the functional diagram, and the parts of the combined cells (pfd_cp = pfd + charge_pump,
# ring_dac = ring_vco + coarse_dac; cc_r, the replica amplifier's compensation capacitor, is its own cell beside the charge pump); clkbuf.gds is superseded (layout/divider_notes.md); ring5.gds is the core inside ring_vco
CELLS = ['ref_buf', 'pfd', 'charge_pump', 'pfd_cp', 'loop_filter', 'divider', 'tspc23', 'std23', 'bias_b', 'coarse_dac',
         'fine_leg', 'ring_vco', 'ring_dac', 'quad_div4', 'cc_r']
NOIMG = {'pfd_cp', 'ring_dac'}   # the combined cells: size only (the page links them to the 3D viewer)
LONG = 640           # pixels along the longer side: rendered at the size embedded (a PNG of the PDK hatching stays small; resampled, it does not)
BG = '#090612'       # the explainer's background
HIDE = {(189, 4), (189, 0), (63, 0), (51, 0)}   # prBoundary and seal / boundary layers: not drawn


def render(name, image=True):
    gds = os.path.join(ROOT, 'layout', name + '.gds')
    lv = lay.LayoutView()
    for k, v in (('background-color', BG), ('grid-visible', 'false'), ('text-visible', 'false')):
        lv.set_config(k, v)
    lv.load_layout(gds, 0)
    lv.load_layer_props(LYP)
    it = lv.begin_layers()
    while not it.at_end():
        lp = it.current()
        if (lp.source_layer, lp.source_datatype) in HIDE or 'fill' in (lp.name or '').lower():
            lp.visible = False
            lv.set_layer_properties(it, lp)
        it.next()
    lv.max_hier()
    cv = lv.active_cellview()
    bb = cv.cell.dbbox()
    m = max(bb.width(), bb.height()) * 0.01
    box = db.DBox(bb.left - m, bb.bottom - m, bb.right + m, bb.top + m)
    if box.width() >= box.height():
        w, h = LONG, max(40, round(LONG * box.height() / box.width()))
    else:
        w, h = max(40, round(LONG * box.width() / box.height())), LONG
    if image:
        png = os.path.join(OUT, f'layout_{name}.png')
        lv.save_image_with_options(png, w, h, 0, 0, 0, box, False)
        Image.open(png).convert('RGB').save(png, optimize=True)
    out = {'cell': cv.cell.name, 'w': round(bb.width(), 2), 'h': round(bb.height(), 2)}
    if image:
        out['img'] = f'docs/img/layout_{name}.png'
    return out


import sys  # noqa: E402
ONLY = sys.argv[1:]      # cell names: re-render only these, keep the other entries of layout_blocks.json (2026-12-30)
info = json.load(open(os.path.join(OUT, 'layout_blocks.json'))) if ONLY else {}
for n in CELLS:
    if ONLY and n not in ONLY:
        continue
    if not os.path.exists(os.path.join(ROOT, 'layout', n + '.gds')):
        print('missing', n)
        continue
    info[n] = render(n, n not in NOIMG)
    print(n, info[n])
json.dump(info, open(os.path.join(OUT, 'layout_blocks.json'), 'w'), indent=1)
print('wrote', os.path.join(OUT, 'layout_blocks.json'))
