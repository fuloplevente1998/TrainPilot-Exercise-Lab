"""Diagnosztika (nem kapu): melyik testrész fed át melyik eszközzel, mennyire, és mit naplózott a megoldó.

blender -b <scene.blend> --python tools/overlap_diag.py -- <out.json>
Csak olvas; a QA-t és a jelenetet nem módosítja.
"""
import json
import sys

import bmesh
import bpy
from mathutils.bvhtree import BVHTree

OUT = sys.argv[sys.argv.index("--") + 1]
scn = bpy.context.scene
arm = bpy.data.objects["TP_Athlete"]
body = bpy.data.objects["TP_Body"]
gname = {g.index: g.name for g in body.vertex_groups}
vg = {v.index: gname[max(v.groups, key=lambda x: x.weight).group] for v in body.data.vertices if v.groups}
EQ = [o for o in bpy.data.objects if o.name.startswith("EQ_") and o.type == "MESH"
      and not o.name.startswith(("EQ_Cable.", "EQ_Band."))]


def tree_of(ob, dg, faces=False):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(ob.matrix_world)
    bm.faces.ensure_lookup_table()
    info = [(fc.verts[0].index, fc.calc_center_median().copy()) for fc in bm.faces] if faces else None
    t = BVHTree.FromBMesh(bm) if bm.faces else None
    bm.free()
    ev.to_mesh_clear()
    return t, info


res = {"overlap": {}, "frames": {}}
step = max(1, (scn.frame_end - scn.frame_start) // 24)
for f in range(scn.frame_start, scn.frame_end + 1):
    scn.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    bt, binfo = tree_of(body, dg, faces=True)
    if (f - scn.frame_start) % step == 0:
        rb = arm.matrix_world @ arm.pose.bones["root"].head
        res["frames"][f] = {"root": [round(x, 3) for x in rb],
                            "eq": {o.name: [round(x, 3) for x in o.matrix_world.to_translation()] for o in EQ if o.parent is None or o.parent.type != "MESH"}}
    for o in EQ:
        et, _ = tree_of(o, dg)
        if et is None:
            continue
        prs = bt.overlap(et)
        if not prs:
            continue
        d = res["overlap"].setdefault(o.name, {"frames": [], "groups": {}, "max_depth_mm": 0.0})
        d["frames"].append(f)
        for bi in {p[0] for p in prs}:
            vi, c = binfo[bi]
            g = vg.get(vi, "-")
            d["groups"][g] = d["groups"].get(g, 0) + 1
            loc, _n, _i, dist = et.find_nearest(c)
            if loc is not None:
                d["max_depth_mm"] = max(d["max_depth_mm"], round(dist * 1000, 1))
for d in res["overlap"].values():
    d["groups"] = dict(sorted(d["groups"].items(), key=lambda kv: -kv[1])[:8])
    fr = d["frames"]
    d["frames"] = [fr[0], fr[-1], len(fr)]
try:
    res["solver_log"] = json.loads(scn.get("tp_solver_log", "{}"))
except ValueError:
    res["solver_log"] = None
json.dump(res, open(OUT, "w"), indent=1)
print("TP_DIAG_OK")
