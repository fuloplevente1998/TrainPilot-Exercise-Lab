"""P2 single-leg-glute-bridge – Geometriai és kontaktus QA (Blender 4.3.2)."""
import json
import sys
import bpy
import bmesh

OUT = sys.argv[sys.argv.index("--") + 1]
scn = bpy.context.scene
P = json.loads(scn["tp_params"])
SUP = P["support_leg"]
arm = bpy.data.objects["TP_Athlete"]
body = bpy.data.objects["TP_Body"]
LIMIT = {"contact_m": 0.02, "floor_m": -0.01}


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


rows = []
for f in range(scn.frame_start, scn.frame_end + 1):
    scn.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    contacts = {}
    for s in "LR":
        contacts[f"hand.{s}"] = ((arm.matrix_world @ arm.pose.bones[f"lowerarm02.{s}"].tail) - bpy.data.objects[f"CT_Hand.{s}"].matrix_world.to_translation()).length
        contacts[f"foot.{s}"] = ((arm.matrix_world @ arm.pose.bones[f"lowerleg02.{s}"].tail) - bpy.data.objects[f"CT_Foot.{s}"].matrix_world.to_translation()).length
    coords = eval_coords(body, dg)
    rows.append({"frame": f, "floor_min_z": min(c.z for c in coords), "contacts_m": contacts, "support_foot_contact_m": contacts[f"foot.{SUP}"]})

summary = {
    "frames": len(rows),
    "max_hand_contact_m": max(max(r["contacts_m"][k] for k in ("hand.L", "hand.R")) for r in rows),
    "max_foot_contact_m": max(max(r["contacts_m"][k] for k in ("foot.L", "foot.R")) for r in rows),
    "max_support_foot_contact_m": max(r["support_foot_contact_m"] for r in rows),
    "min_floor_z": min(r["floor_min_z"] for r in rows),
}
checks = {
    "hand_contact": summary["max_hand_contact_m"] <= LIMIT["contact_m"],
    "foot_contact": summary["max_foot_contact_m"] <= LIMIT["contact_m"],
    "no_floor_penetration": summary["min_floor_z"] >= LIMIT["floor_m"],
}
summary["checks"] = checks
summary["verdict_geometry"] = "PASS" if all(checks.values()) else "FAIL"
json.dump({"limits": LIMIT, "summary": summary, "frames": rows}, open(OUT, "w", encoding="utf-8"), indent=1)
print("TP_QA_GEOM", json.dumps(summary, ensure_ascii=False))
