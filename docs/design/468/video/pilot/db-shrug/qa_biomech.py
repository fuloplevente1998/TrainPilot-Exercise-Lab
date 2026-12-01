"""P2 db-shrug – Biomechanikai és fázis QA (Q3 előszűrés, Blender 4.3.2).

blender -b scene.blend --python docs/design/468/video/pilot/db-shrug/qa_biomech.py -- <out.json>
"""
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


def t(n):
    return W @ arm.pose.bones[n].tail


def ang(a, b):
    return math.degrees(a.angle(b))


frames = {
    "start": 1,
    "start_hold_end": 9,
    "concentric_mid": 21,
    "peak": 33,
    "peak_hold_end": 49,
    "eccentric_mid": 67,
    "eccentric_end": 85,
    "last": scn.frame_end,
}

rows = {}
for name, f in frames.items():
    scn.frame_set(f)
    pelvis = (h("upperleg01.L") + h("upperleg01.R")) / 2.0
    shoulder = (h("upperarm01.L") + h("upperarm01.R")) / 2.0
    trunk = shoulder - pelvis
    r = {
        "frame": f,
        "trunk_from_vertical_deg": round(ang(trunk, Vector((0, 0, 1))), 2),
        "shoulder_z_avg_m": round(shoulder.z, 4),
        "shoulder_y_avg_m": round(shoulder.y, 4),
    }
    for s in "LR":
        ua = h(f"lowerarm01.{s}") - h(f"upperarm01.{s}")
        fa = t(f"lowerarm02.{s}") - h(f"lowerarm01.{s}")
        r[f"elbow_flex.{s}"] = round(ang(ua, fa), 2)
    rows[name] = r

sh_z_lift = rows["peak"]["shoulder_z_avg_m"] - rows["start"]["shoulder_z_avg_m"]
sh_y_drift = max(abs(r["shoulder_y_avg_m"] - rows["start"]["shoulder_y_avg_m"]) for r in rows.values())
max_elbow = max(max(r["elbow_flex.L"], r["elbow_flex.R"]) for r in rows.values())
trunk_drift = max(r["trunk_from_vertical_deg"] for r in rows.values()) - min(r["trunk_from_vertical_deg"] for r in rows.values())

summary = {
    "exercise_id": "db-shrug",
    "shoulder_vertical_lift_m": round(sh_z_lift, 4),
    "shoulder_ap_drift_m": round(sh_y_drift, 4),
    "max_elbow_flex_deg": round(max_elbow, 2),
    "trunk_lean_drift_deg": round(trunk_drift, 2),
    "peak_hold_preserved": abs(rows["peak"]["shoulder_z_avg_m"] - rows["peak_hold_end"]["shoulder_z_avg_m"]) < 0.002,
    "loop_start_equals_end": abs(rows["start"]["shoulder_z_avg_m"] - rows["last"]["shoulder_z_avg_m"]) < 0.002,
    "verdict_biomech_prefilter": "PASS" if (sh_z_lift >= 0.04 and sh_y_drift <= 0.018 and max_elbow <= 15.0 and trunk_drift <= 2.0) else "FAIL",
}
json.dump({"phases": rows, "summary": summary}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("TP_BIO", json.dumps(summary, ensure_ascii=False))
