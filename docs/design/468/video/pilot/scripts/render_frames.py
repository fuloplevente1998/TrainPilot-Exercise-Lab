"""Gyors előnézet: blender -b scene.blend --python render_frames.py -- <out_dir> <samples> <pct> f1 f2 ..."""
import sys, os, bpy
a = sys.argv[sys.argv.index("--") + 1:]
out, samples, pct, frames = a[0], int(a[1]), int(a[2]), [int(x) for x in a[3:]]
s = bpy.context.scene
s.cycles.samples = samples
s.render.resolution_percentage = pct
for f in frames:
    s.frame_set(f)
    s.render.filepath = os.path.join(out, f"f{f:04d}.png")
    bpy.ops.render.render(write_still=True)
print("TP_FRAMES_OK", frames)
