"""Egységes, szigorú geometriai QA bármely Lab-jelenetre (AI Studio és Gemini változat egyaránt).

blender -b <scene.blend> --python tools/strict_qa.py -- <out.json>
Elvárt nevek: TP_Athlete, TP_Body, CT_Hand.L/R, CT_Foot.L/R, EQ_* hálók. Küszöbök nem lazíthatók.
Kéz/láb: lowerarm02/lowerleg02 csontvég a CT célponttól <= 20 mm. Padló: test és eszköz z >= -10 mm.
Test-eszköz: a kéz nélküli test (domináns csontsúly wrist/finger/metacarpal kizárva) és az EQ-háló
háromszög-átfedése 0 minden kockán (EQ_Cable./EQ_Band. vékony vonalak kivételével). Hurok: <= 5 mm.
"""
import json
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT = sys.argv[sys.argv.index("--") + 1]
L = {"contact_m": 0.02, "floor_m": -0.01, "loop_m": 0.005}
scn = bpy.context.scene
arm = bpy.data.objects["TP_Athlete"]
body = bpy.data.objects["TP_Body"]
gname = {g.index: g.name for g in body.vertex_groups}
hand_v = {v.index for v in body.data.vertices if v.groups
          and gname[max(v.groups, key=lambda x: x.weight).group].startswith(("wrist", "finger", "metacarpal"))}
EQ = [o for o in bpy.data.objects if o.name.startswith("EQ_") and o.type == "MESH"
      and not o.name.startswith(("EQ_Cable.", "EQ_Band."))]
TIPS = (("lowerarm02.L", "CT_Hand.L"), ("lowerarm02.R", "CT_Hand.R"), ("lowerleg02.L", "CT_Foot.L"), ("lowerleg02.R", "CT_Foot.R"))


def mesh(ob, dg, exclude=()):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(ob.matrix_world)
    if exclude:
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in exclude if i < len(bm.verts)], context="VERTS")
    zmin = min((v.co.z for v in bm.verts), default=9.0)
    tree = BVHTree.FromBMesh(bm) if bm.faces else None
    bm.free()
    ev.to_mesh_clear()
    return tree, zmin


def tips():
    return {b: arm.matrix_world @ arm.pose.bones[b].tail for b, _ in TIPS if b in arm.pose.bones}


worst_contact, worst_where, floor_min, overlap_frames = 0.0, "", 9.0, {}
p0 = None
for f in range(scn.frame_start, scn.frame_end + 1):
    scn.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    t = tips()
    if p0 is None:
        p0 = {k: v.copy() for k, v in t.items()}
    for b, c in TIPS:
        if b in t and c in bpy.data.objects:
            e = (t[b] - bpy.data.objects[c].matrix_world.to_translation()).length
            if e > worst_contact:
                worst_contact, worst_where = e, f"f{f}:{c}"
    bt, bz = mesh(body, dg)
    bnt, _ = mesh(body, dg, hand_v)
    floor_min = min(floor_min, bz)
    for o in EQ:
        et, ez = mesh(o, dg)
        floor_min = min(floor_min, ez)
        if bnt and et and bnt.overlap(et):
            overlap_frames.setdefault(o.name, []).append(f)
scn.frame_set(scn.frame_end + 1)
t = tips()
loop = max(((t[k] - p0[k]).length for k in p0), default=0.0)
checks = {
    "contact": worst_contact <= L["contact_m"],
    "floor": floor_min >= L["floor_m"],
    "no_body_equipment_overlap": not overlap_frames,
    "loop": loop <= L["loop_m"],
}
res = {"frames": scn.frame_end - scn.frame_start + 1, "max_contact_mm": round(worst_contact * 1000, 1), "max_contact_at": worst_where,
       "min_floor_mm": round(floor_min * 1000, 1), "overlap": {k: [v[0], len(v)] for k, v in overlap_frames.items()},
       "loop_mm": round(loop * 1000, 1), "checks": checks, "verdict": "PASS" if all(checks.values()) else "FAIL"}
json.dump(res, open(OUT, "w"), indent=1)
print("TP_STRICT", json.dumps(res))
