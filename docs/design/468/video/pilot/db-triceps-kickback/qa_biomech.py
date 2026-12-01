"""P2 db-triceps-kickback – Biomechanikai QA (Q3 előszűrés, Blender 4.3.2)."""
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
rows, ua_vecs = {}, {}
for name, f in frames.items():
    scn.frame_set(f)
    pelvis = (h("upperleg01.L") + h("upperleg01.R")) / 2.0
    shoulder = (h("upperarm01.L") + h("upperarm01.R")) / 2.0
    trunk = shoulder - pelvis
    ua = h(f"lowerarm01.{ACT}") - h(f"upperarm01.{ACT}")
    fa = t(f"lowerarm02.{ACT}") - h(f"lowerarm01.{ACT}")
    ua_vecs[name] = ua.normalized()
    rows[name] = {
        "frame": f,
        "trunk_above_horizontal_deg": round(90.0 - ang(trunk, Vector((0, 0, 1))), 2),
        f"elbow_flex.{ACT}": round(ang(ua, fa), 2),
        "upperarm_vs_trunk_deg": round(ang(ua, -trunk), 2),
    }

ext_rom = rows["start"][f"elbow_flex.{ACT}"] - rows["peak"][f"elbow_flex.{ACT}"]
ua_drift = max(ang(ua_vecs["start"], v) for v in ua_vecs.values())
trunk_drift = max(r["trunk_above_horizontal_deg"] for r in rows.values()) - min(r["trunk_above_horizontal_deg"] for r in rows.values())
summary = {
    "exercise_id": "db-triceps-kickback",
    "elbow_extension_rom_deg": round(ext_rom, 2),
    "max_upperarm_drift_deg": round(ua_drift, 2),
    "trunk_lean_drift_deg": round(trunk_drift, 2),
    "verdict_biomech_prefilter": "PASS" if (ext_rom >= 70.0 and ua_drift <= 6.0 and trunk_drift <= 3.0) else "FAIL",
}
json.dump({"phases": rows, "summary": summary}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("TP_BIO", json.dumps(summary, ensure_ascii=False))
