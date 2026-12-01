"""P2 hollow-hold – Biomechanikai QA (Q3 előszűrés, Blender 4.3.2)."""
import json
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


frames = {"start": 1, "quarter": 24, "mid": 48, "three_quarter": 72, "last": scn.frame_end}
rows = {}
for name, f in frames.items():
    scn.frame_set(f)
    pelvis = (h("upperleg01.L") + h("upperleg01.R")) / 2.0
    shoulder = (h("upperarm01.L") + h("upperarm01.R")) / 2.0
    rows[name] = {
        "frame": f,
        "pelvis_z_m": round(pelvis.z, 4),
        "shoulder_z_m": round(shoulder.z, 4),
        "wrist_z.L": round(t("lowerarm02.L").z, 4),
        "ankle_z.L": round(t("lowerleg02.L").z, 4),
    }

wrist_drift = max(r["wrist_z.L"] for r in rows.values()) - min(r["wrist_z.L"] for r in rows.values())
ankle_drift = max(r["ankle_z.L"] for r in rows.values()) - min(r["ankle_z.L"] for r in rows.values())
summary = {
    "exercise_id": "hollow-hold",
    "static_hold": True,
    "wrist_z_drift_m": round(wrist_drift, 4),
    "ankle_z_drift_m": round(ankle_drift, 4),
    "shoulder_lifted_above_pelvis": rows["mid"]["shoulder_z_m"] > rows["mid"]["pelvis_z_m"] + 0.04,
    "verdict_biomech_prefilter": "PASS" if (wrist_drift <= 0.005 and ankle_drift <= 0.005 and rows["mid"]["shoulder_z_m"] > rows["mid"]["pelvis_z_m"] + 0.04) else "FAIL",
}
json.dump({"phases": rows, "summary": summary}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("TP_BIO", json.dumps(summary, ensure_ascii=False))
