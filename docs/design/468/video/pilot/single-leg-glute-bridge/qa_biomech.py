"""P2 single-leg-glute-bridge – Biomechanikai QA (Q3 előszűrés, Blender 4.3.2)."""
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


frames = {"start": 1, "start_hold_end": 9, "concentric_mid": 23, "peak": 37, "peak_hold_end": 47, "eccentric_mid": 67, "eccentric_end": 87, "last": scn.frame_end}
rows = {}
for name, f in frames.items():
    scn.frame_set(f)
    hl, hr = h("upperleg01.L"), h("upperleg01.R")
    hip_mid = (hl + hr) / 2.0
    pelvis_vec = hl - hr
    roll_deg = math.degrees(math.atan2(pelvis_vec.z, math.hypot(pelvis_vec.x, pelvis_vec.y)))
    rows[name] = {
        "frame": f,
        "hip_z_m": round(hip_mid.z, 4),
        "pelvis_roll_deg": round(roll_deg, 2),
    }

hip_lift = rows["peak"]["hip_z_m"] - rows["start"]["hip_z_m"]
max_roll = max(abs(r["pelvis_roll_deg"]) for r in rows.values())
summary = {
    "exercise_id": "single-leg-glute-bridge",
    "hip_lift_z_m": round(hip_lift, 4),
    "max_pelvis_roll_deg": round(max_roll, 2),
    "verdict_biomech_prefilter": "PASS" if (hip_lift >= 0.16 and max_roll <= 3.0) else "FAIL",
}
json.dump({"phases": rows, "summary": summary}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("TP_BIO", json.dumps(summary, ensure_ascii=False))
