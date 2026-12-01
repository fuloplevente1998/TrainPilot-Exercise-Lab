"""P2 reverse-crunch – Biomechanikai QA (Q3 előszűrés, Blender 4.3.2)."""
import json
import math
import sys
import bpy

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


frames = {"start": 1, "start_hold_end": 9, "concentric_mid": 23, "peak": 37, "peak_hold_end": 47, "eccentric_mid": 67, "eccentric_end": 87, "last": scn.frame_end}
rows = {}
for name, f in frames.items():
    scn.frame_set(f)
    pelvis = (h("upperleg01.L") + h("upperleg01.R")) / 2.0
    shoulder = (h("upperarm01.L") + h("upperarm01.R")) / 2.0
    th = h("lowerleg01.L") - h("upperleg01.L")
    sh = t("lowerleg02.L") - h("lowerleg01.L")
    rows[name] = {
        "frame": f,
        "pelvis_z_m": round(pelvis.z, 4),
        "pelvis_y_m": round(pelvis.y, 4),
        "shoulder_z_m": round(shoulder.z, 4),
        "knee_flex.L": round(ang(th, sh), 2),
    }

pelvis_lift = rows["peak"]["pelvis_z_m"] - rows["start"]["pelvis_z_m"]
shoulder_drift = max(r["shoulder_z_m"] for r in rows.values()) - min(r["shoulder_z_m"] for r in rows.values())
summary = {
    "exercise_id": "reverse-crunch",
    "pelvis_lift_z_m": round(pelvis_lift, 4),
    "shoulder_vertical_drift_m": round(shoulder_drift, 4),
    "verdict_biomech_prefilter": "PASS" if (pelvis_lift >= 0.06 and shoulder_drift <= 0.04) else "FAIL",
}
json.dump({"phases": rows, "summary": summary}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("TP_BIO", json.dumps(summary, ensure_ascii=False))
