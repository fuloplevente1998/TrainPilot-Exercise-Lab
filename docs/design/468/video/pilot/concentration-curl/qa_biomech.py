"""P2 concentration-curl – Biomechanikai és fázis QA (Q3 előszűrés, Blender 4.3.2).

blender -b scene.blend --python docs/design/468/video/pilot/concentration-curl/qa_biomech.py -- <out.json>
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
P = json.loads(scn["tp_params"])
ACT = P["active_side"]


def h(n):
    return W @ arm.pose.bones[n].head


def t(n):
    return W @ arm.pose.bones[n].tail


def ang(a, b):
    return math.degrees(a.angle(b))


frames = {
    "start": 1,
    "start_hold_end": 9,
    "concentric_mid": 24,
    "peak": 39,
    "peak_hold_end": 49,
    "eccentric_mid": 69,
    "eccentric_end": 89,
    "last": scn.frame_end,
}

rows = {}
ua_vecs = {}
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
        f"wrist_z.{ACT}": round(t(f"lowerarm02.{ACT}").z, 4),
    }

ua_ref = ua_vecs["start"]
max_ua_drift = max(ang(ua_ref, v) for v in ua_vecs.values())
trunk_vals = [r["trunk_above_horizontal_deg"] for r in rows.values()]
elbow_rom = rows["peak"][f"elbow_flex.{ACT}"] - rows["start"][f"elbow_flex.{ACT}"]
summary = {
    "exercise_id": "concentration-curl",
    "active_side": ACT,
    "elbow_rom_deg": round(elbow_rom, 2),
    "max_upperarm_drift_deg": round(max_ua_drift, 2),
    "trunk_lean_drift_deg": round(max(trunk_vals) - min(trunk_vals), 2),
    "loop_start_equals_end": abs(rows["start"][f"wrist_z.{ACT}"] - rows["last"][f"wrist_z.{ACT}"]) < 0.005,
    "verdict_biomech_prefilter": "PASS" if (elbow_rom >= 95.0 and max_ua_drift <= 6.0 and (max(trunk_vals) - min(trunk_vals)) <= 3.0) else "FAIL",
}
json.dump({"phases": rows, "summary": summary}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("TP_BIO", json.dumps(summary, ensure_ascii=False))
