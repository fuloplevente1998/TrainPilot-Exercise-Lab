"""Kontaktlap-képkockák (vizuális forma-ellenőrzéshez): 6 egyenletes kocka a ciklusból, alacsony mintaszámmal.

blender -b <scene.blend> --python tools/contact_sheet.py -- <out_dir>
Csak megjelenítés; a QA-t nem érinti.
"""
import os
import sys

import bpy

out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.device = "CPU"
s.cycles.samples = 12
s.cycles.use_adaptive_sampling = True
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 480, 360, 100
s.render.image_settings.file_format = "PNG"
a, b = s.frame_start, s.frame_end
for i, fr in enumerate(round(a + (b - a) * t) for t in (0.0, 0.2, 0.4, 0.6, 0.8, 0.95)):
    s.frame_set(fr)
    s.render.filepath = os.path.join(out, f"fr_{i}.png")
    bpy.ops.render.render(write_still=True)
print("TP_SHEET_OK")
