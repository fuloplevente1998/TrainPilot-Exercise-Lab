"""P1 russian-twist – Biomechanikai QA (Q3 előszűrés, Blender 4.3.2)."""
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


def yaw_deg(vec):
    return math.degrees(math.atan2(vec.y, vec.x))


frames = {"center_start": 1, "left_peak": 29, "center_mid": 53, "right_peak": 77, "last": scn.frame_end}
rows = {}
for name, f in frames.items():
    scn.frame_set(f)
    sh_line = h("upperarm01.L") - h("upperarm01.R")
    hip_line = h("upperleg01.L") - h("upperleg01.R")
    rows[name] = {
        "frame": f,
        "shoulder_yaw_deg": round(yaw_deg(sh_line), 2),
        "pelvis_yaw_deg": round(yaw_deg(hip_line), 2),
    }

sh_sweep = max(r["shoulder_yaw_deg"] for r in rows.values()) - min(r["shoulder_yaw_deg"] for r in rows.values())
pelvis_drift = max(r["pelvis_yaw_deg"] for r in rows.values()) - min(r["pelvis_yaw_deg"] for r in rows.values())
summary = {
    "exercise_id": "russian-twist",
    "shoulder_rotation_sweep_deg": round(sh_sweep, 2),
    "pelvis_yaw_drift_deg": round(pelvis_drift, 2),
    "verdict_biomech_prefilter": "PASS" if (sh_sweep >= 48.0 and pelvis_drift <= 6.0) else "FAIL",
}
json.dump({"phases": rows, "summary": summary}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("TP_BIO", json.dumps(summary, ensure_ascii=False))
