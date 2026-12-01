"""P2 db-shrug – Képkockánkénti geometriai és kontaktus QA (Blender 4.3.2).

blender -b scene.blend --python docs/design/468/video/pilot/db-shrug/qa_geometry.py -- <out.json>
"""
import json
import sys

import bpy
import bmesh
from mathutils.bvhtree import BVHTree

OUT = sys.argv[sys.argv.index("--") + 1]
scn = bpy.context.scene
arm = bpy.data.objects["TP_Athlete"]
body = bpy.data.objects["TP_Body"]
HAND = ("wrist", "finger", "metacarpal")
LIMIT = {
    "contact_m": 0.02,
    "rigid_rel": 0.01,
    "floor_m": -0.01,
    "horiz_circle_drift_m": 0.018,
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


EQ_PARTS = [
    "EQ_DumbbellHandle.L", "EQ_DumbbellPlate.L.F", "EQ_DumbbellPlate.L.B",
    "EQ_DumbbellHandle.R", "EQ_DumbbellPlate.R.F", "EQ_DumbbellPlate.R.B",
]

rows, ref = [], None
for f in range(scn.frame_start, scn.frame_end + 1):
    scn.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    spans = {
        s: (
            bpy.data.objects[f"EQ_DumbbellPlate.{s}.B"].matrix_world.to_translation()
            - bpy.data.objects[f"EQ_DumbbellPlate.{s}.F"].matrix_world.to_translation()
        ).length
        for s in "LR"
    }
    db_locs = {s: bpy.data.objects[f"EQ_Dumbbell.{s}"].matrix_world.to_translation() for s in "LR"}
    if ref is None:
        ref = {"spans": spans, "xy": {s: (db_locs[s].x, db_locs[s].y) for s in "LR"}}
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
    body_tree, body_co = eval_bvh(body, dg)
    body_nohand_tree, _ = eval_bvh(body, dg, exclude=hand_v)
    floor_min = min(body_co[i].z for i in foot_v)
    overlaps = {}
    for name in EQ_PARTS:
        tree, _ = eval_bvh(bpy.data.objects[name], dg)
        overlaps[name] = len(body_nohand_tree.overlap(tree))
    horiz_drift = max(
        max(abs(db_locs[s].x - ref["xy"][s][0]), abs(db_locs[s].y - ref["xy"][s][1]))
        for s in "LR"
    )
    rows.append({
        "frame": f,
        "spans_m": spans,
        "horiz_drift_m": horiz_drift,
        "floor_min_z": floor_min,
        "contacts_m": contacts,
        "overlap_tris": overlaps,
    })

summary = {
    "frames": len(rows),
    "max_hand_contact_m": max(max(r["contacts_m"][k] for k in ("hand.L", "hand.R")) for r in rows),
    "max_foot_contact_m": max(max(r["contacts_m"][k] for k in ("foot.L", "foot.R")) for r in rows),
    "max_horiz_circle_drift_m": max(r["horiz_drift_m"] for r in rows),
    "db_span_rel_change": max(
        abs(r["spans_m"][s] - ref["spans"][s]) / max(ref["spans"][s], 1e-6)
        for r in rows for s in "LR"
    ),
    "min_floor_z": min(r["floor_min_z"] for r in rows),
    "overlap_frames": {n: [r["frame"] for r in rows if r["overlap_tris"][n] > 0] for n in EQ_PARTS},
}
checks = {
    "hand_contact": summary["max_hand_contact_m"] <= LIMIT["contact_m"],
    "foot_contact": summary["max_foot_contact_m"] <= LIMIT["contact_m"],
    "vertical_only_no_circle": summary["max_horiz_circle_drift_m"] <= LIMIT["horiz_circle_drift_m"],
    "dumbbell_rigid": summary["db_span_rel_change"] <= LIMIT["rigid_rel"],
    "no_floor_penetration": summary["min_floor_z"] >= LIMIT["floor_m"],
    "no_body_dumbbell_intersection": all(not v for v in summary["overlap_frames"].values()),
}
summary["checks"] = checks
summary["verdict_geometry"] = "PASS" if all(checks.values()) else "FAIL"
json.dump({"limits": LIMIT, "summary": summary, "frames": rows}, open(OUT, "w", encoding="utf-8"), indent=1)
print("TP_QA_GEOM", json.dumps(summary, ensure_ascii=False))
