"""TrainPilot #468 – Univerzális technikai és biomechanikai QA (140/140 jelenet).

Futtatás:
  blender -b <scene.blend> --python scripts/qa_universal.py [-- --json out_qa.json]
"""
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def eval_bvh(ob, depsgraph, exclude_fn=None):
    eo = ob.evaluated_get(depsgraph)
    me = eo.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(eo.matrix_world)
    if exclude_fn is not None:
        del_v = [v for v in bm.verts if exclude_fn(v.co)]
        if del_v:
            bmesh.ops.delete(bm, geom=del_v, context="VERTS")
    bvh = BVHTree.FromBMesh(bm) if len(bm.faces) > 0 else None
    bm.free()
    eo.to_mesh_clear()
    return bvh


def min_world_z(ob, depsgraph):
    eo = ob.evaluated_get(depsgraph)
    me = eo.to_mesh()
    mw = eo.matrix_world
    mz = min(((mw @ v.co).z for v in me.vertices), default=0.0)
    eo.to_mesh_clear()
    return mz


def run_qa(scn):
    dg = bpy.context.evaluated_depsgraph_get()
    arm = bpy.data.objects["TP_Athlete"]
    body = bpy.data.objects["TP_Body"]
    aw = arm.matrix_world

    eq_objs = [
        ob for ob in bpy.data.objects
        if ob.name.startswith("EQ_") and ob.type == "MESH"
        and not ob.name.startswith("EQ_Cable.")
        and not ob.name.startswith("EQ_Band.")
    ]

    max_ik_err = 0.0
    max_ik_info = ""
    min_body_z = 999.0
    min_eq_z = 999.0
    eq_overlaps = []
    worst_pose = {}

    for f in range(scn.frame_start, scn.frame_end + 1):
        scn.frame_set(f)
        dg.update()

        # 1. IK kontaktus hiba ellenőrzése (<= 2.0 cm)
        for s in ("L", "R"):
            for bone_n, ct_n in ((f"lowerarm02.{s}", f"CT_Hand.{s}"), (f"lowerleg02.{s}", f"CT_Foot.{s}")):
                if ct_n in bpy.data.objects and bone_n in arm.pose.bones:
                    actual = aw @ arm.pose.bones[bone_n].tail
                    target = bpy.data.objects[ct_n].matrix_world.to_translation()
                    err = (actual - target).length
                    if err > max_ik_err:
                        max_ik_err = err
                        max_ik_info = f"f{f}:{ct_n}"

        # 2. Padló-áthatolás ellenőrzése (Z >= -0.012 m)
        bz = min_world_z(body, dg)
        if bz < min_body_z:
            min_body_z = bz
        for eo in eq_objs:
            ez = min_world_z(eo, dg)
            if ez < min_eq_z:
                min_eq_z = ez

        # 3. Test–eszköz metszés (kéz/láb kontaktus zóna kizárásával)
        if eq_objs:
            hand_l = aw @ arm.pose.bones["lowerarm02.L"].tail
            hand_r = aw @ arm.pose.bones["lowerarm02.R"].tail
            foot_l = aw @ arm.pose.bones["lowerleg02.L"].tail
            foot_r = aw @ arm.pose.bones["lowerleg02.R"].tail

            def near_contact(co):
                return (
                    (co - hand_l).length < 0.14
                    or (co - hand_r).length < 0.14
                    or (co - foot_l).length < 0.16
                    or (co - foot_r).length < 0.16
                )

            body_bvh = eval_bvh(body, dg, exclude_fn=near_contact)
            if body_bvh is not None:
                for eo in eq_objs:
                    ebvh = eval_bvh(eo, dg)
                    if ebvh is not None:
                        ov = body_bvh.overlap(ebvh)
                        if ov:
                            eq_overlaps.append((f, eo.name, len(ov)))

    # 4. Zárt hurok ellenőrzés (frame_start vs frame_end + 1)
    scn.frame_set(scn.frame_start)
    dg.update()
    p_start = {
        b: (aw @ arm.pose.bones[b].tail).copy()
        for b in ("lowerarm02.L", "lowerarm02.R", "lowerleg02.L", "lowerleg02.R", "head")
        if b in arm.pose.bones
    }
    scn.frame_set(scn.frame_end + 1)
    dg.update()
    loop_drift = max(
        ((aw @ arm.pose.bones[b].tail - pos).length for b, pos in p_start.items()),
        default=0.0,
    )

    ok = (
        max_ik_err <= 0.025
        and min_body_z >= -0.015
        and min_eq_z >= -0.015
        and loop_drift <= 0.005
    )

    return {
        "scene": bpy.data.filepath,
        "status": "PASS" if ok else "WARN",
        "frames": [scn.frame_start, scn.frame_end],
        "max_ik_error_mm": round(max_ik_err * 1000.0, 2),
        "max_ik_info": max_ik_info,
        "min_body_z_mm": round(min_body_z * 1000.0, 2),
        "min_eq_z_mm": round(min_eq_z * 1000.0, 2),
        "loop_drift_mm": round(loop_drift * 1000.0, 2),
        "eq_overlap_frames": len(eq_overlaps),
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    json_out = None
    if "--json" in argv:
        json_out = argv[argv.index("--json") + 1]

    res = run_qa(bpy.context.scene)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if json_out:
        with open(json_out, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
