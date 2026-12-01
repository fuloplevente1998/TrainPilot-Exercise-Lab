"""A közös karakter QA-nézetei (elöl, 3/4, profil) nyugalmi pózban.

blender -b shared/character.blend --python scripts/render_character_views.py -- <old_tbar.blend> <out_dir>
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(__file__))
import tp_studio  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
OLD, OUT = argv[0], argv[1]
scn = bpy.context.scene
studio = tp_studio.collection(scn, "lights")
_, world = tp_studio.append_from(OLD, tp_studio.STUDIO_OBJECTS, studio)
scn.world = world
tp_studio.setup_render(scn, res=(512, 640), samples=32)

cam_data = bpy.data.cameras.new("QA")
cam_data.lens = 70
cam = bpy.data.objects.new("QA", cam_data)
scn.collection.objects.link(cam)
scn.camera = cam
target = Vector((0, 0, 1.0))
for name, ang in (("front", 0), ("3q", 40), ("profile", 90)):
    a = math.radians(ang)
    cam.location = Vector((5.2 * math.sin(a), -5.2 * math.cos(a), 1.05))
    d = target - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scn.render.filepath = os.path.join(OUT, f"character-{name}.png")
    bpy.ops.render.render(write_still=True)
print("TP_VIEWS_OK")
