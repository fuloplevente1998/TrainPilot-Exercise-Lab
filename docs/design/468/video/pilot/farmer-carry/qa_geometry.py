"""P1 farmer-carry – Geometriai és járáskontaktus QA (Blender 4.3.2)."""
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
LIMIT = {"contact_m": 0.02, "rigid_rel": 0.01, "floor_m": -0.01, "stance_slip_m": 0.018}

gname = {g.index: g.name for g in body.vertex_groups}
hand_v, foot_v = set(), set()
for v in body.data.vertices:
    if v.groups:
        g = max(v.groups, key=lambda x: x.weight)
        if gname[g.group].startswith(HAND):
            hand_v.add(v.index)
        if gname[g.group].startswith(("foot", "toe")):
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
stance_slips = []
prev_stance = {"L": None, "R": None}
for f in range(scn.frame_start, scn.frame_end + 1):
    scn.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    spans = {
        s: (bpy.data.objects[f"EQ_DumbbellPlate.{s}.B"].matrix_world.to_translation() - bpy.data.objects[f"EQ_DumbbellPlate.{s}.F"].matrix_world.to_translation()).length
        for s in "LR"
    }
    if ref is None:
        ref = {"spans": spans}
    contacts = {}
    ankles = {}
    for s in "LR":
        contacts[f"hand.{s}"] = ((arm.matrix_world @ arm.pose.bones[f"lowerarm02.{s}"].tail) - bpy.data.objects[f"CT_Hand.{s}"].matrix_world.to_translation()).length
        ank = (arm.matrix_world @ arm.pose.bones[f"lowerleg02.{s}"].tail).copy()
        ankles[s] = ank
        contacts[f"foot.{s}"] = (ank - bpy.data.objects[f"CT_Foot.{s}"].matrix_world.to_translation()).length
    # Támaszfázis-csúszás ellenőrzése (ha a boka padlómagasságon van: z < min_ankle + 0.015)
    u = (f - 1) % 48
    stance_side = "L" if u <= 24 else "R"
    other_side = "R" if stance_side == "L" else "L"
    if prev_stance[stance_side] is not None:
        stance_slips.append((ankles[stance_side] - prev_stance[stance_side]).length)
    prev_stance[stance_side] = ankles[stance_side].copy()
    prev_stance[other_side] = None

    _, body_co = eval_bvh(body, dg)
    body_nohand_tree, _ = eval_bvh(body, dg, exclude=hand_v)
    floor_min = min(body_co[i].z for i in foot_v)
    overlaps = {n: len(body_nohand_tree.overlap(eval_bvh(bpy.data.objects[n], dg)[0])) for n in EQ_PARTS}
    rows.append({"frame": f, "spans_m": spans, "floor_min_z": floor_min, "contacts_m": contacts, "overlap_tris": overlaps})

max_slip = max(stance_slips) if stance_slips else 0.0
summary = {
    "frames": len(rows),
    "max_hand_contact_m": max(max(r["contacts_m"][k] for k in ("hand.L", "hand.R")) for r in rows),
    "max_foot_contact_m": max(max(r["contacts_m"][k] for k in ("foot.L", "foot.R")) for r in rows),
    "max_stance_foot_slip_m": round(max_slip, 4),
    "db_span_rel_change": max(abs(r["spans_m"][s] - ref["spans"][s]) / max(ref["spans"][s], 1e-6) for r in rows for s in "LR"),
    "min_floor_z": min(r["floor_min_z"] for r in rows),
    "overlap_frames": {n: [r["frame"] for r in rows if r["overlap_tris"][n] > 0] for n in EQ_PARTS},
}
checks = {
    "hand_contact": summary["max_hand_contact_m"] <= LIMIT["contact_m"],
    "foot_contact": summary["max_foot_contact_m"] <= LIMIT["contact_m"],
    "no_stance_foot_slip": summary["max_stance_foot_slip_m"] <= LIMIT["stance_slip_m"],
    "dumbbell_rigid": summary["db_span_rel_change"] <= LIMIT["rigid_rel"],
    "no_floor_penetration": summary["min_floor_z"] >= LIMIT["floor_m"],
    "no_body_dumbbell_intersection": all(not v for v in summary["overlap_frames"].values()),
}
summary["checks"] = checks
summary["verdict_geometry"] = "PASS" if all(checks.values()) else "FAIL"
json.dump({"limits": LIMIT, "summary": summary, "frames": rows}, open(OUT, "w", encoding="utf-8"), indent=1)
print("TP_QA_GEOM", json.dumps(summary, ensure_ascii=False))
