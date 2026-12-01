"""Közös stúdió külön fájlba: blender -b --factory-startup --python build_studio.py -- <old_tbar.blend> <out.blend>"""
import os, sys
import bpy
sys.path.insert(0, os.path.dirname(__file__))
import tp_studio  # noqa: E402
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
_, world = tp_studio.append_from(a[0], tp_studio.STUDIO_OBJECTS, tp_studio.collection(s, "lights"))
s.world = world
tp_studio.setup_render(s)
bpy.ops.wm.save_as_mainfile(filepath=a[1])
print("TP_STUDIO_OK")
