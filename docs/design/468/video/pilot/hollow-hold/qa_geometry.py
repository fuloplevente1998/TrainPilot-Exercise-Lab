"""P2 hollow-hold – Geometriai és kontaktus QA (Blender 4.3.2)."""
import json
import sys
import bpy
import bmesh

OUT = sys.argv[sys.argv.index("--") + 1]
scn = bpy.context.scene
arm = bpy.data.objects["TP_Athlete"]
body = bpy.data.objects["TP_Body"]
LIMIT = {"contact_m": 0.02, "floor_m": -0.01, "static_limb_drift_m": 0.005, "max_lumbar_z_m": 0.16}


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
    limbs = {f"hand.{s}": (arm.matrix_world @ arm.pose.bones[f"lowerarm02.{s}"].tail).copy() for s in "LR"}
    limbs.update({f"foot.{s}": (arm.matrix_world @ arm.pose.bones[f"lowerleg02.{s}"].tail).copy() for s in "LR"})
    if ref is None:
        ref = limbs
    contacts = {}
    for s in "LR":
        contacts[f"hand.{s}"] = (limbs[f"hand.{s}"] - bpy.data.objects[f"CT_Hand.{s}"].matrix_world.to_translation()).length
        contacts[f"foot.{s}"] = (limbs[f"foot.{s}"] - bpy.data.objects[f"CT_Foot.{s}"].matrix_world.to_translation()).length
    drift = max((limbs[k] - ref[k]).length for k in limbs)
    pelvis_z = ((arm.matrix_world @ arm.pose.bones["upperleg01.L"].head).z + (arm.matrix_world @ arm.pose.bones["upperleg01.R"].head).z) * 0.5
    coords = eval_coords(body, dg)
    rows.append({"frame": f, "floor_min_z": min(c.z for c in coords), "lumbar_z_m": pelvis_z, "static_limb_drift_m": drift, "contacts_m": contacts})

summary = {
    "frames": len(rows),
    "max_hand_contact_m": max(max(r["contacts_m"][k] for k in ("hand.L", "hand.R")) for r in rows),
    "max_foot_contact_m": max(max(r["contacts_m"][k] for k in ("foot.L", "foot.R")) for r in rows),
    "max_static_limb_drift_m": max(r["static_limb_drift_m"] for r in rows),
    "max_lumbar_z_m": max(r["lumbar_z_m"] for r in rows),
    "min_floor_z": min(r["floor_min_z"] for r in rows),
}
checks = {
    "hand_contact": summary["max_hand_contact_m"] <= LIMIT["contact_m"],
    "foot_contact": summary["max_foot_contact_m"] <= LIMIT["contact_m"],
    "no_artificial_repetition": summary["max_static_limb_drift_m"] <= LIMIT["static_limb_drift_m"],
    "lumbar_grounded": summary["max_lumbar_z_m"] <= LIMIT["max_lumbar_z_m"],
    "no_floor_penetration": summary["min_floor_z"] >= LIMIT["floor_m"],
}
summary["checks"] = checks
summary["verdict_geometry"] = "PASS" if all(checks.values()) else "FAIL"
json.dump({"limits": LIMIT, "summary": summary, "frames": rows}, open(OUT, "w", encoding="utf-8"), indent=1)
print("TP_QA_GEOM", json.dumps(summary, ensure_ascii=False))
