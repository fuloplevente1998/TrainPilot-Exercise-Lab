"""Közös geometriai és biomechanikai QA függvények a TrainPilot Exercise Labhoz (Blender 4.3.2)."""
import json
import math
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def _vertex_groups(body):
    gname = {g.index: g.name for g in body.vertex_groups}
    hand_v, foot_v = set(), set()
    for v in body.data.vertices:
        if v.groups:
            g = max(v.groups, key=lambda x: x.weight)
            nm = gname[g.group]
            if nm.startswith(("wrist", "finger", "metacarpal")):
                hand_v.add(v.index)
            if nm.startswith(("foot", "toe")):
                foot_v.add(v.index)
    return hand_v, foot_v


def eval_bvh(ob, dg, exclude=None):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(ob.matrix_world)
    if exclude:
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in exclude if i < len(bm.verts)], context="VERTS")
    coords = [v.co.copy() for v in bm.verts]
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    ev.to_mesh_clear()
    return tree, coords


def run_geometry_qa(
    out_path,
    rigid_pairs=(),
    eq_bvh_names=(),
    fixed_anchor_names=(),
    static_hold=False,
    floor_check_all_verts=False,
    contact_limit=0.02,
    floor_min_limit=-0.01,
):
    scn = bpy.context.scene
    arm = bpy.data.objects["TP_Athlete"]
    body = bpy.data.objects["TP_Body"]
    hand_v, foot_v = _vertex_groups(body)

    rows = []
    ref = None
    for f in range(scn.frame_start, scn.frame_end + 1):
        scn.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        contacts = {}
        limbs = {}
        for s in "LR":
            ht = bpy.data.objects.get(f"CT_Hand.{s}")
            ft = bpy.data.objects.get(f"CT_Foot.{s}")
            hw = (arm.matrix_world @ arm.pose.bones[f"lowerarm02.{s}"].tail).copy()
            fw = (arm.matrix_world @ arm.pose.bones[f"lowerleg02.{s}"].tail).copy()
            limbs[f"hand.{s}"] = hw
            limbs[f"foot.{s}"] = fw
            if ht:
                contacts[f"hand.{s}"] = (hw - ht.matrix_world.to_translation()).length
            if ft:
                contacts[f"foot.{s}"] = (fw - ft.matrix_world.to_translation()).length

        spans = {}
        for label, a_name, b_name in rigid_pairs:
            oa, ob = bpy.data.objects.get(a_name), bpy.data.objects.get(b_name)
            if oa and ob:
                spans[label] = (oa.matrix_world.to_translation() - ob.matrix_world.to_translation()).length

        anchors = {}
        for aname in fixed_anchor_names:
            oa = bpy.data.objects.get(aname)
            if oa:
                anchors[aname] = oa.matrix_world.to_translation().copy()

        if ref is None:
            ref = {"spans": spans, "anchors": anchors, "limbs": limbs}

        anchor_drift = max(((anchors[k] - ref["anchors"][k]).length for k in anchors), default=0.0)
        static_drift = max(((limbs[k] - ref["limbs"][k]).length for k in limbs), default=0.0) if static_hold else 0.0

        _, body_co = eval_bvh(body, dg)
        body_nohand_tree, _ = eval_bvh(body, dg, exclude=hand_v)
        z_indices = range(len(body_co)) if (floor_check_all_verts or not foot_v) else foot_v
        floor_min = min(body_co[i].z for i in z_indices)

        overlaps = {}
        for ename in eq_bvh_names:
            eob = bpy.data.objects.get(ename)
            if eob and eob.type == "MESH":
                etree, _ = eval_bvh(eob, dg)
                overlaps[ename] = len(body_nohand_tree.overlap(etree))

        rows.append({
            "frame": f,
            "contacts_m": contacts,
            "spans_m": spans,
            "anchor_drift_m": anchor_drift,
            "static_limb_drift_m": static_drift,
            "floor_min_z": floor_min,
            "overlap_tris": overlaps,
        })

    max_hand = max((max((r["contacts_m"].get(k, 0.0) for k in ("hand.L", "hand.R")), default=0.0) for r in rows), default=0.0)
    max_foot = max((max((r["contacts_m"].get(k, 0.0) for k in ("foot.L", "foot.R")), default=0.0) for r in rows), default=0.0)
    max_rigid = max(
        (abs(r["spans_m"][k] - ref["spans"][k]) / max(ref["spans"][k], 1e-6) for r in rows for k in r["spans_m"]),
        default=0.0,
    )
    max_anchor = max((r["anchor_drift_m"] for r in rows), default=0.0)
    max_static = max((r["static_limb_drift_m"] for r in rows), default=0.0)
    min_floor = min(r["floor_min_z"] for r in rows)
    overlap_frames = {n: [r["frame"] for r in rows if r["overlap_tris"].get(n, 0) > 0] for n in eq_bvh_names}

    checks = {
        "hand_contact": max_hand <= contact_limit,
        "foot_contact": max_foot <= contact_limit,
        "equipment_rigid": max_rigid <= 0.01,
        "fixed_anchors_stable": max_anchor <= 0.01,
        "no_floor_penetration": min_floor >= floor_min_limit,
        "no_body_equipment_intersection": all(not v for v in overlap_frames.values()),
    }
    if static_hold:
        checks["no_artificial_repetition"] = max_static <= 0.005

    summary = {
        "frames": len(rows),
        "max_hand_contact_m": round(max_hand, 4),
        "max_foot_contact_m": round(max_foot, 4),
        "max_rigid_rel_change": round(max_rigid, 5),
        "max_anchor_drift_m": round(max_anchor, 4),
        "max_static_limb_drift_m": round(max_static, 4),
        "min_floor_z": round(min_floor, 4),
        "overlap_frames": overlap_frames,
        "checks": checks,
        "verdict_geometry": "PASS" if all(checks.values()) else "FAIL",
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "frames": rows}, f, indent=1)
    print("TP_QA_GEOM", json.dumps(summary, ensure_ascii=False))
    return summary


def run_biomech_qa(
    out_path,
    exercise_id,
    phase_frames,
    static_hold=False,
    check_loop=True,
    min_elbow_rom=None,
    min_knee_rom=None,
    min_hip_rom=None,
    min_wrist_rise=None,
):
    scn = bpy.context.scene
    arm = bpy.data.objects["TP_Athlete"]
    W = arm.matrix_world

    def h(n):
        return W @ arm.pose.bones[n].head

    def t(n):
        return W @ arm.pose.bones[n].tail

    def ang(a, b):
        return math.degrees(a.angle(b))

    rows = {}
    for name, f in phase_frames.items():
        scn.frame_set(min(max(int(f), scn.frame_start), scn.frame_end))
        pelvis = (h("upperleg01.L") + h("upperleg01.R")) / 2.0
        shoulder = (h("upperarm01.L") + h("upperarm01.R")) / 2.0
        trunk = shoulder - pelvis
        r = {
            "frame": scn.frame_current,
            "pelvis_z_m": round(pelvis.z, 4),
            "pelvis_y_m": round(pelvis.y, 4),
            "trunk_from_vertical_deg": round(ang(trunk, Vector((0, 0, 1))), 2),
        }
        for s in "LR":
            ua = h(f"lowerarm01.{s}") - h(f"upperarm01.{s}")
            fa = t(f"lowerarm02.{s}") - h(f"lowerarm01.{s}")
            th = h(f"lowerleg01.{s}") - h(f"upperleg01.{s}")
            sh = t(f"lowerleg02.{s}") - h(f"lowerleg01.{s}")
            r[f"elbow_flex.{s}"] = round(ang(ua, fa), 2)
            r[f"knee_flex.{s}"] = round(ang(th, sh), 2)
            r[f"hip_angle.{s}"] = round(180.0 - ang(trunk, th), 2)
            r[f"wrist_z.{s}"] = round(t(f"lowerarm02.{s}").z, 4)
            r[f"ankle_z.{s}"] = round(t(f"lowerleg02.{s}").z, 4)
        rows[name] = r

    vals = list(rows.values())
    elbow_rom_l = max(r["elbow_flex.L"] for r in vals) - min(r["elbow_flex.L"] for r in vals)
    elbow_rom_r = max(r["elbow_flex.R"] for r in vals) - min(r["elbow_flex.R"] for r in vals)
    knee_rom_l = max(r["knee_flex.L"] for r in vals) - min(r["knee_flex.L"] for r in vals)
    knee_rom_r = max(r["knee_flex.R"] for r in vals) - min(r["knee_flex.R"] for r in vals)
    hip_rom = max(r["hip_angle.L"] for r in vals) - min(r["hip_angle.L"] for r in vals)
    wrist_rise = max(max(r["wrist_z.L"] for r in vals) - min(r["wrist_z.L"] for r in vals),
                     max(r["wrist_z.R"] for r in vals) - min(r["wrist_z.R"] for r in vals))

    checks = {}
    if static_hold:
        checks["static_wrist_stable"] = wrist_rise <= 0.005
    if check_loop and "start" in rows and "last" in rows:
        checks["loop_continuity"] = (
            abs(rows["start"]["wrist_z.L"] - rows["last"]["wrist_z.L"]) < 0.02
            and abs(rows["start"]["pelvis_z_m"] - rows["last"]["pelvis_z_m"]) < 0.02
        )
    if min_elbow_rom is not None:
        checks["elbow_rom"] = max(elbow_rom_l, elbow_rom_r) >= min_elbow_rom
    if min_knee_rom is not None:
        checks["knee_rom"] = max(knee_rom_l, knee_rom_r) >= min_knee_rom
    if min_hip_rom is not None:
        checks["hip_rom"] = hip_rom >= min_hip_rom
    if min_wrist_rise is not None:
        checks["wrist_rise"] = wrist_rise >= min_wrist_rise

    summary = {
        "exercise_id": exercise_id,
        "static_hold": static_hold,
        "elbow_rom_max_deg": round(max(elbow_rom_l, elbow_rom_r), 2),
        "knee_rom_max_deg": round(max(knee_rom_l, knee_rom_r), 2),
        "hip_rom_deg": round(hip_rom, 2),
        "wrist_z_range_m": round(wrist_rise, 4),
        "checks": checks,
        "verdict_biomech_prefilter": "PASS" if all(checks.values()) else "FAIL",
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"phases": rows, "summary": summary}, f, indent=1, ensure_ascii=False)
    print("TP_BIO", json.dumps(summary, ensure_ascii=False))
    return summary
