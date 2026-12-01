"""P1 cross-body-hammer-curl – Biomechanikai QA (Q3 előszűrés, Blender 4.3.2)."""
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


frames = {"start": 1, "peak_R": 35, "mid_rest": 61, "peak_L": 87, "last": scn.frame_end}
rows = {}
for name, f in frames.items():
    scn.frame_set(f)
    pelvis = (h("upperleg01.L") + h("upperleg01.R")) / 2.0
    shoulder = (h("upperarm01.L") + h("upperarm01.R")) / 2.0
    trunk = shoulder - pelvis
    r = {"frame": f, "trunk_from_vertical_deg": round(ang(trunk, Vector((0, 0, 1))), 2)}
    for s in "LR":
        ua = h(f"lowerarm01.{s}") - h(f"upperarm01.{s}")
        fa = t(f"lowerarm02.{s}") - h(f"lowerarm01.{s}")
        r[f"elbow_flex.{s}"] = round(ang(ua, fa), 2)
        r[f"wrist_x.{s}"] = round(t(f"lowerarm02.{s}").x, 4)
    rows[name] = r

rom_r = rows["peak_R"]["elbow_flex.R"] - rows["start"]["elbow_flex.R"]
rom_l = rows["peak_L"]["elbow_flex.L"] - rows["start"]["elbow_flex.L"]
trunk_drift = max(r["trunk_from_vertical_deg"] for r in rows.values()) - min(r["trunk_from_vertical_deg"] for r in rows.values())
summary = {
    "exercise_id": "cross-body-hammer-curl",
    "elbow_rom_R_deg": round(rom_r, 2),
    "elbow_rom_L_deg": round(rom_l, 2),
    "trunk_lean_drift_deg": round(trunk_drift, 2),
    "verdict_biomech_prefilter": "PASS" if (rom_r >= 85.0 and rom_l >= 85.0 and trunk_drift <= 3.0) else "FAIL",
}
json.dump({"phases": rows, "summary": summary}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("TP_BIO", json.dumps(summary, ensure_ascii=False))
