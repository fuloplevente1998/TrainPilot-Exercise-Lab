"""P1 farmer-carry – Biomechanikai QA (Q3 előszűrés, Blender 4.3.2)."""
import json
import math
import sys
import bpy
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1]
scn = bpy.context.scene
arm = bpy.data.objects["TP_Athlete"]
W = arm.matrix_world


def h(n):
    return W @ arm.pose.bones[n].head


def ang(a, b):
    return math.degrees(a.angle(b))


frames = {"start": 1, "step1_mid": 13, "step1_end": 25, "step2_mid": 37, "cycle1_end": 49, "step3_mid": 61, "step4_mid": 85, "last": scn.frame_end}
rows = {}
for name, f in frames.items():
    scn.frame_set(f)
    pelvis = (h("upperleg01.L") + h("upperleg01.R")) / 2.0
    shoulder = (h("upperarm01.L") + h("upperarm01.R")) / 2.0
    trunk = shoulder - pelvis
    rows[name] = {
        "frame": f,
        "hip_y_m": round(pelvis.y, 4),
        "trunk_lateral_sway_deg": round(ang(Vector((trunk.x, 0.0, trunk.z)), Vector((0, 0, 1))), 2),
        "trunk_ap_lean_deg": round(ang(Vector((0.0, trunk.y, trunk.z)), Vector((0, 0, 1))), 2),
    }

forward_dist = rows["start"]["hip_y_m"] - rows["last"]["hip_y_m"]
max_sway = max(r["trunk_lateral_sway_deg"] for r in rows.values())
summary = {
    "exercise_id": "farmer-carry",
    "forward_walk_distance_m": round(forward_dist, 4),
    "max_trunk_lateral_sway_deg": round(max_sway, 2),
    "verdict_biomech_prefilter": "PASS" if (forward_dist >= 1.60 and max_sway <= 4.0) else "FAIL",
}
json.dump({"phases": rows, "summary": summary}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("TP_BIO", json.dumps(summary, ensure_ascii=False))
