"""Képkockánkénti geometriai QA (CLAUDE-EXECUTION §7 Q4, Blender-ág).

blender -b scene.blend --python qa_geometry.py -- <out.json>
Mér: kéz–fogantyú és boka–talp célpont távolsága, hátsó csap elmozdulása, rúd/tárcsa merevsége
és köríve, talp–padló, test–eszköz háromszög-átfedés (BVH) és legkisebb távolság.
A kéz és a markolat szándékos érintkezése nem metszéshiba: ott a kéz nélküli testet mérjük.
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
pivot = bpy.data.objects["EQ_Pivot"]
EQ = ["EQ_Bar", "EQ_Sleeve", "EQ_Collar", "EQ_Plate", "EQ_Handle", "EQ_Grip.L", "EQ_Grip.R"]
HAND = ("wrist", "finger", "metacarpal")
LIMIT = {"contact_m": 0.02, "pivot_m": 0.01, "rigid_rel": 0.01, "floor_m": -0.01}

# kéz-vertexek (domináns súly alapján)
gname = {g.index: g.name for g in body.vertex_groups}
hand_v = set()
for v in body.data.vertices:
    if v.groups:
        g = max(v.groups, key=lambda x: x.weight)
        if gname[g.group].startswith(HAND):
            hand_v.add(v.index)
foot_v = set()
for v in body.data.vertices:
    if v.groups:
        g = max(v.groups, key=lambda x: x.weight)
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


def local_extent(ob):
    ys = [v.co.y for v in ob.data.vertices]
    return min(ys), max(ys)


bar = bpy.data.objects["EQ_Bar"]
b0, b1 = local_extent(bar)
plate = bpy.data.objects["EQ_Plate"]
rows, worst = [], {}
ref = None
for f in range(scn.frame_start, scn.frame_end + 1):
    scn.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    bw = bar.matrix_world
    p_start, p_end = bw @ Vector((0, b1, 0)), bw @ Vector((0, b0, 0))
    bar_len = (p_end - p_start).length
    plate_c = plate.matrix_world.to_translation()
    pivot_drift = (p_start - Vector((0, pivot.location.y, P["pivot_z"]))).length
    plate_rad = (plate_c - pivot.matrix_world.to_translation()).length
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
    body_nohand_tree, body_co_nohand = eval_bvh(body, dg, exclude=hand_v)
    floor_min = min(body_co[i].z for i in foot_v)
    overlaps, nearest = {}, {}
    for name in EQ:
        tree, eq_co = eval_bvh(bpy.data.objects[name], dg)
        bt = body_nohand_tree if name.startswith(("EQ_Handle", "EQ_Grip")) else body_tree
        overlaps[name] = len(bt.overlap(tree))
        # test-vertexek távolsága az eszköz felületétől (a hosszú henger középszakasza is számít)
        src = body_co_nohand if name.startswith(("EQ_Handle", "EQ_Grip")) else body_co
        dmin = min(((tree.find_nearest(c) or (None, None, None, 9.0))[3] for c in src), default=9.0)
        nearest[name] = dmin
    row = {"frame": f, "bar_len": bar_len, "pivot_drift_m": pivot_drift, "plate_radius_from_pivot": plate_rad,
           "plate_center_x": plate_c.x, "floor_min_z": floor_min, "contacts_m": contacts,
           "overlap_tris": overlaps, "min_dist_m": nearest}
    if ref is None:
        ref = {"bar_len": bar_len, "plate_rad": plate_rad}
    rows.append(row)

summary = {
    "frames": len(rows),
    "max_contact_m": max(max(r["contacts_m"].values()) for r in rows),
    "max_hand_contact_m": max(max(r["contacts_m"][k] for k in ("hand.L", "hand.R")) for r in rows),
    "max_foot_contact_m": max(max(r["contacts_m"][k] for k in ("foot.L", "foot.R")) for r in rows),
    "max_pivot_drift_m": max(r["pivot_drift_m"] for r in rows),
    "bar_len_rel_change": max(abs(r["bar_len"] - ref["bar_len"]) / ref["bar_len"] for r in rows),
    "plate_arc_rel_change": max(abs(r["plate_radius_from_pivot"] - ref["plate_rad"]) / ref["plate_rad"] for r in rows),
    "plate_center_x_max_abs": max(abs(r["plate_center_x"]) for r in rows),
    "min_floor_z": min(r["floor_min_z"] for r in rows),
    "overlap_frames": {n: [r["frame"] for r in rows if r["overlap_tris"][n] > 0] for n in EQ},
    "min_clearance_m": {n: min(r["min_dist_m"][n] for r in rows) for n in EQ},
}
checks = {
    "hand_contact": summary["max_hand_contact_m"] <= LIMIT["contact_m"],
    "foot_contact": summary["max_foot_contact_m"] <= LIMIT["contact_m"],
    "pivot_fixed": summary["max_pivot_drift_m"] <= LIMIT["pivot_m"],
    "bar_rigid": summary["bar_len_rel_change"] <= LIMIT["rigid_rel"],
    "plate_single_arc": summary["plate_arc_rel_change"] <= LIMIT["rigid_rel"] and summary["plate_center_x_max_abs"] <= 0.005,
    "no_floor_penetration": summary["min_floor_z"] >= LIMIT["floor_m"],
    "no_body_equipment_intersection": all(not v for v in summary["overlap_frames"].values()),
}
summary["checks"] = checks
summary["verdict_geometry"] = "PASS" if all(checks.values()) else "FAIL"
json.dump({"limits": LIMIT, "summary": summary, "frames": rows}, open(OUT, "w"), indent=1)
print("TP_QA", json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in summary.items()
                            if k not in ("overlap_frames", "min_clearance_m")}))
print("TP_QA_OVERLAP", json.dumps({k: (v[:3] + ["..."] if len(v) > 3 else v) + [len(v)] for k, v in summary["overlap_frames"].items()}))
print("TP_QA_CLEAR", json.dumps({k: round(v, 4) for k, v in summary["min_clearance_m"].items()}))
