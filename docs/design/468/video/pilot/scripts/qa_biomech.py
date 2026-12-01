"""Ízületi szögek a mozgásfázisokban (Q3 előszűrés, nem szakmai jóváhagyás).

blender -b scene.blend --python qa_biomech.py -- <out.json>
Fázis-képkockák a scene tp_params 'phases' mezőjéből + köztes fázisok.
Szögek (fok): könyök (felkar–alkar), térd (comb–lábszár), csípő (törzs–comb),
törzs dőlése a vízszinteshez, váll-extenzió (felkar a törzshöz), nyak (törzs–fej tengely).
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


def h(n):
    return W @ arm.pose.bones[n].head


def t(n):
    return W @ arm.pose.bones[n].tail


def ang(a, b):
    return math.degrees(a.angle(b))


frames = {"start": 1, "start_hold_end": 13, "concentric_mid": 28, "peak": 43, "peak_hold_end": 55,
          "eccentric_mid": 79, "eccentric_end": 103, "last": scn.frame_end}
rows = {}
for name, f in frames.items():
    scn.frame_set(f)
    r = {"frame": f}
    pelvis = (h("upperleg01.L") + h("upperleg01.R")) / 2
    shoulder = (h("upperarm01.L") + h("upperarm01.R")) / 2
    trunk = shoulder - pelvis
    r["trunk_above_horizontal"] = 90 - ang(trunk, Vector((0, 0, 1)))
    for s in "LR":
        ua = h(f"lowerarm01.{s}") - h(f"upperarm01.{s}")
        fa = t(f"lowerarm02.{s}") - h(f"lowerarm01.{s}")
        th = h(f"lowerleg01.{s}") - h(f"upperleg01.{s}")
        sh = t(f"lowerleg02.{s}") - h(f"lowerleg01.{s}")
        r[f"elbow_flex.{s}"] = ang(ua, fa)
        r[f"knee_flex.{s}"] = ang(th, sh)
        r[f"hip_angle.{s}"] = 180 - ang(trunk, th)
        r[f"shoulder_to_trunk.{s}"] = ang(ua, -trunk)
        r[f"elbow_behind_trunk_m.{s}"] = (h(f"lowerarm01.{s}") - shoulder).dot(-trunk.normalized())
    head_axis = t("head") - h("neck01")
    r["neck_head_vs_trunk"] = ang(head_axis, trunk)
    r["wrist_z.L"] = t("lowerarm02.L").z
    rows[name] = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()}
rise = rows["peak"]["wrist_z.L"] - rows["start"]["wrist_z.L"]
summary = {
    "hand_rise_m": round(rise, 3),
    "elbow_flex_range_deg": [rows["start"]["elbow_flex.L"], rows["peak"]["elbow_flex.L"]],
    "trunk_angle_range_deg": [min(r["trunk_above_horizontal"] for r in rows.values()),
                              max(r["trunk_above_horizontal"] for r in rows.values())],
    "knee_flex_range_deg": [min(r["knee_flex.L"] for r in rows.values()), max(r["knee_flex.L"] for r in rows.values())],
    "loop_start_equals_end": rows["start"]["wrist_z.L"] == rows["last"]["wrist_z.L"],
}
json.dump({"phases": rows, "summary": summary}, open(OUT, "w"), indent=1, ensure_ascii=False)
print("TP_BIO", json.dumps(summary))
for k in ("start", "concentric_mid", "peak", "eccentric_mid"):
    r = rows[k]
    print("TP_BIO_PHASE", k, r["frame"], "trunk", r["trunk_above_horizontal"], "elbow", r["elbow_flex.L"],
          "knee", r["knee_flex.L"], "hip", r["hip_angle.L"], "sh", r["shoulder_to_trunk.L"], "neck", r["neck_head_vs_trunk"])
