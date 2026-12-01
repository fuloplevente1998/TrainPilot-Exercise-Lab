"""P2 db-front-raise – Biomechanikai QA (Q3 előszűrés, Blender 4.3.2)."""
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


frames = {"start": 1, "start_hold_end": 9, "concentric_mid": 23, "peak": 37, "peak_hold_end": 47, "eccentric_mid": 67, "eccentric_end": 87, "last": scn.frame_end}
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
        r[f"shoulder_flex.{s}"] = round(ang(ua, -trunk), 2)
        r[f"wrist_z.{s}"] = round(t(f"lowerarm02.{s}").z, 4)
    rows[name] = r

sh_rom = rows["peak"]["shoulder_flex.L"] - rows["start"]["shoulder_flex.L"]
max_el = max(max(r["elbow_flex.L"], r["elbow_flex.R"]) for r in rows.values())
trunk_drift = max(r["trunk_from_vertical_deg"] for r in rows.values()) - min(r["trunk_from_vertical_deg"] for r in rows.values())
summary = {
    "exercise_id": "db-front-raise",
    "shoulder_flex_rom_deg": round(sh_rom, 2),
    "max_elbow_flex_deg": round(max_el, 2),
    "trunk_lean_drift_deg": round(trunk_drift, 2),
    "bilateral_symmetry_diff_m": round(abs(rows["peak"]["wrist_z.L"] - rows["peak"]["wrist_z.R"]), 4),
    "loop_start_equals_end": abs(rows["start"]["wrist_z.L"] - rows["last"]["wrist_z.L"]) < 0.004,
    "verdict_biomech_prefilter": "PASS" if (sh_rom >= 65.0 and max_el <= 30.0 and trunk_drift <= 3.0) else "FAIL",
}
json.dump({"phases": rows, "summary": summary}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("TP_BIO", json.dumps(summary, ensure_ascii=False))
