"""P2 concentration-curl – Képkockánkénti geometriai és kontaktus QA (Blender 4.3.2).

blender -b scene.blend --python docs/design/468/video/pilot/concentration-curl/qa_geometry.py -- <out.json>
"""
import json
import sys

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT = sys.argv[sys.argv.index("--") + 1]
scn = bpy.context.scene
P = json.loads(scn["tp_params"])
arm = bpy.data.objects["TP_Athlete"]
body = bpy.data.objects["TP_Body"]
db = bpy.data.objects["EQ_Dumbbell"]
EQ_RIGID = ["EQ_DumbbellHandle", "EQ_DumbbellPlate.L", "EQ_DumbbellPlate.R", "EQ_Bench", "EQ_BenchFrame"]
HAND = ("wrist", "finger", "metacarpal")
LIMIT = {
    "contact_m": 0.02,
    "arm_support_drift_m": 0.02,
    "rigid_rel": 0.01,
    "floor_m": -0.01,
}

gname = {g.index: g.name for g in body.vertex_groups}
hand_v, foot_v = set(), set()
for v in body.data.vertices:
    if v.groups:
        g = max(v.groups, key=lambda x: x.weight)
        nm = gname[g.group]
        if nm.startswith(HAND):
            hand_v.add(v.index)
        if nm.startswith(("foot", "toe")):
            foot_v.add(v.index)


def eval_bvh(ob, dg, exclude=None):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(ob.matrix_world)
    if exclude:
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in exclude if i < len(bm.verts)], context="VERTS")
    coords = [v.co.copy() for v in bm.verts]
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    ev.to_mesh_clear()
    return tree, coords


act = P["active_side"]
sup = P["support_side"]
pl_l = bpy.data.objects["EQ_DumbbellPlate.L"]
pl_r = bpy.data.objects["EQ_DumbbellPlate.R"]
arm_sup_tgt = bpy.data.objects[f"CT_UpperArmSupport.{act}"]

rows, ref = [], None
for f in range(scn.frame_start, scn.frame_end + 1):
    scn.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    db_span = (pl_r.matrix_world.to_translation() - pl_l.matrix_world.to_translation()).length
    if ref is None:
        ref = {"db_span": db_span}
    contacts = {}
    for s in "LR":
        pb = arm.pose.bones[f"lowerarm02.{s}"]
        tip = arm.matrix_world @ pb.tail
        tgt = bpy.data.objects[f"CT_Hand.{s}"].matrix_world.to_translation()
        contacts[f"hand.{s}"] = (tip - tgt).length
        pf = arm.pose.bones[f"lowerleg02.{s}"]
        tipf = arm.matrix_world @ pf.tail
        tgtf = bpy.data.objects[f"CT_Foot.{s}"].matrix_world.to_translation()
        contacts[f"foot.{s}"] = (tipf - tgtf).length
    # Felkar-comb kontaktus: könyök fölötti felkar-végpont távolsága a rögzített belső comb támasztól
    elbow_pos = arm.matrix_world @ arm.pose.bones[f"lowerarm01.{act}"].head
    upper_arm_support_dist = (elbow_pos - arm_sup_tgt.matrix_world.to_translation()).length
    body_tree, body_co = eval_bvh(body, dg)
    body_nohand_tree, _ = eval_bvh(body, dg, exclude=hand_v)
    floor_min = min(body_co[i].z for i in foot_v)
    overlaps = {}
    for name in ("EQ_DumbbellHandle", "EQ_DumbbellPlate.L", "EQ_DumbbellPlate.R"):
        tree, _ = eval_bvh(bpy.data.objects[name], dg)
        overlaps[name] = len(body_nohand_tree.overlap(tree))
    rows.append({
        "frame": f,
        "db_span_m": db_span,
        "floor_min_z": floor_min,
        "upperarm_support_dist_m": upper_arm_support_dist,
        "contacts_m": contacts,
        "overlap_tris": overlaps,
    })

base_sup = rows[0]["upperarm_support_dist_m"]
summary = {
    "frames": len(rows),
    "max_hand_contact_m": max(max(r["contacts_m"][k] for k in ("hand.L", "hand.R")) for r in rows),
    "max_foot_contact_m": max(max(r["contacts_m"][k] for k in ("foot.L", "foot.R")) for r in rows),
    "max_upperarm_support_drift_m": max(abs(r["upperarm_support_dist_m"] - base_sup) for r in rows),
    "db_span_rel_change": max(abs(r["db_span_m"] - ref["db_span"]) / max(ref["db_span"], 1e-6) for r in rows),
    "min_floor_z": min(r["floor_min_z"] for r in rows),
    "overlap_frames": {n: [r["frame"] for r in rows if r["overlap_tris"][n] > 0] for n in ("EQ_DumbbellHandle", "EQ_DumbbellPlate.L", "EQ_DumbbellPlate.R")},
}
checks = {
    "hand_contact": summary["max_hand_contact_m"] <= LIMIT["contact_m"],
    "foot_contact": summary["max_foot_contact_m"] <= LIMIT["contact_m"],
    "upperarm_thigh_contact_stable": summary["max_upperarm_support_drift_m"] <= LIMIT["arm_support_drift_m"],
    "dumbbell_rigid": summary["db_span_rel_change"] <= LIMIT["rigid_rel"],
    "no_floor_penetration": summary["min_floor_z"] >= LIMIT["floor_m"],
    "no_body_dumbbell_intersection": all(not v for v in summary["overlap_frames"].values()),
}
summary["checks"] = checks
summary["verdict_geometry"] = "PASS" if all(checks.values()) else "FAIL"
json.dump({"limits": LIMIT, "summary": summary, "frames": rows}, open(OUT, "w", encoding="utf-8"), indent=1)
print("TP_QA_GEOM", json.dumps(summary, ensure_ascii=False))
