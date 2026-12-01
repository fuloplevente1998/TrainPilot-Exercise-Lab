"""P2 reverse-crunch – Geometriai és kontaktus QA (Blender 4.3.2)."""
import json
import sys
import bpy
import bmesh
from mathutils.bvhtree import BVHTree

OUT = sys.argv[sys.argv.index("--") + 1]
scn = bpy.context.scene
arm = bpy.data.objects["TP_Athlete"]
body = bpy.data.objects["TP_Body"]
LIMIT = {"contact_m": 0.02, "floor_m": -0.01, "hand_drift_m": 0.015}


def eval_coords(ob, dg):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(ob.matrix_world)
    coords = [v.co.copy() for v in bm.verts]
    bm.free()
    ev.to_mesh_clear()
    return coords


rows, ref = [], None
for f in range(scn.frame_start, scn.frame_end + 1):
    scn.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    hand_pos = {s: (arm.matrix_world @ arm.pose.bones[f"lowerarm02.{s}"].tail).copy() for s in "LR"}
    if ref is None:
        ref = {"hand": hand_pos}
    contacts = {}
    for s in "LR":
        contacts[f"hand.{s}"] = (hand_pos[s] - bpy.data.objects[f"CT_Hand.{s}"].matrix_world.to_translation()).length
        contacts[f"foot.{s}"] = ((arm.matrix_world @ arm.pose.bones[f"lowerleg02.{s}"].tail) - bpy.data.objects[f"CT_Foot.{s}"].matrix_world.to_translation()).length
    coords = eval_coords(body, dg)
    floor_min = min(c.z for c in coords)
    hand_drift = max((hand_pos[s] - ref["hand"][s]).length for s in "LR")
    rows.append({"frame": f, "floor_min_z": floor_min, "hand_drift_m": hand_drift, "contacts_m": contacts})

summary = {
    "frames": len(rows),
    "max_hand_contact_m": max(max(r["contacts_m"][k] for k in ("hand.L", "hand.R")) for r in rows),
    "max_foot_contact_m": max(max(r["contacts_m"][k] for k in ("foot.L", "foot.R")) for r in rows),
    "max_hand_floor_drift_m": max(r["hand_drift_m"] for r in rows),
    "min_floor_z": min(r["floor_min_z"] for r in rows),
}
checks = {
    "hand_contact": summary["max_hand_contact_m"] <= LIMIT["contact_m"],
    "foot_ik_contact": summary["max_foot_contact_m"] <= LIMIT["contact_m"],
    "support_hands_stable": summary["max_hand_floor_drift_m"] <= LIMIT["hand_drift_m"],
    "no_floor_penetration": summary["min_floor_z"] >= LIMIT["floor_m"],
}
summary["checks"] = checks
summary["verdict_geometry"] = "PASS" if all(checks.values()) else "FAIL"
json.dump({"limits": LIMIT, "summary": summary, "frames": rows}, open(OUT, "w", encoding="utf-8"), indent=1)
print("TP_QA_GEOM", json.dumps(summary, ensure_ascii=False))
