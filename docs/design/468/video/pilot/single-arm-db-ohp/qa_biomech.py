"""P1 single-arm-db-ohp – Biomechanikai QA (Q3 előszűrés, Blender 4.3.2)."""
import json
import math
import sys
import bpy
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1]
scn = bpy.context.scene
P = json.loads(scn["tp_params"])
ACT = P["active_side"]
arm = bpy.data.objects["TP_Athlete"]
W = arm.matrix_world


def h(n):
    return W @ arm.pose.bones[n].head


def t(n):
    return W @ arm.pose.bones[n].tail


def ang(a, b):
    return math.degrees(a.angle(b))


frames = {"start": 1, "start_hold_end": 9, "concentric_mid": 23, "peak": 37, "peak_hold_end": 47, "eccentric_mid": 67, "eccentric_end": 87, "last": scn.frame_end}
rows = {}
for name, f in frames.items():
    scn.frame_set(f)
    pelvis = (h("upperleg01.L") + h("upperleg01.R")) / 2.0
    shoulder = (h("upperarm01.L") + h("upperarm01.R")) / 2.0
    trunk = shoulder - pelvis
    ua = h(f"lowerarm01.{ACT}") - h(f"upperarm01.{ACT}")
    fa = t(f"lowerarm02.{ACT}") - h(f"lowerarm01.{ACT}")
    rows[name] = {
        "frame": f,
        "trunk_lateral_lean_deg": round(ang(Vector((trunk.x, 0.0, trunk.z)), Vector((0, 0, 1))), 2),
        f"elbow_flex.{ACT}": round(ang(ua, fa), 2),
        f"wrist_z.{ACT}": round(t(f"lowerarm02.{ACT}").z, 4),
    }

press_rise = rows["peak"][f"wrist_z.{ACT}"] - rows["start"][f"wrist_z.{ACT}"]
max_lat = max(r["trunk_lateral_lean_deg"] for r in rows.values())
summary = {
    "exercise_id": "single-arm-db-ohp",
    "press_rise_m": round(press_rise, 4),
    "max_trunk_lateral_lean_deg": round(max_lat, 2),
    "peak_elbow_flex_deg": rows["peak"][f"elbow_flex.{ACT}"],
    "verdict_biomech_prefilter": "PASS" if (press_rise >= 0.36 and max_lat <= 3.0) else "FAIL",
}
json.dump({"phases": rows, "summary": summary}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("TP_BIO", json.dumps(summary, ensure_ascii=False))
