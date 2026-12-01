"""Alsótest- és csípődomináns mozgásépítők (guggolás, kitörés, csípőhajlítás, vádli, kettlebell ballisztika)."""
import math
import bpy
from mathutils import Euler, Matrix, Vector

try:
    from . import tp_lab_rig as R
    from . import tp_lab_equip as E
except ImportError:
    import tp_lab_rig as R
    import tp_lab_equip as E


def _feet_and_hip(arm, col, feet_x=0.18, feet_y=0.0, yaw_deg=0.0):
    aw = arm.matrix_world
    bones = arm.data.bones
    ankle_z = (aw @ bones["lowerleg02.L"].tail_local).z
    ft, fr = {}, {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        ft[s] = R.make_empty(col, f"CT_Foot.{s}", (sx * feet_x, feet_y, ankle_z))
        fr[s] = R.make_empty(col, f"CT_FootRot.{s}", (sx * feet_x, feet_y, ankle_z), size=0.025)
        e = (aw @ bones[f"foot.{s}"].matrix_local).to_euler()
        e.z += math.radians(sx * yaw_deg)
        fr[s].rotation_euler = e
    return ft, fr, (aw @ bones["root"].matrix_local).to_translation()


def _hand_targets(col, parents=None):
    parents = parents or {}
    ht, hr = {}, {}
    for s in "LR":
        par = parents.get(s)
        ht[s] = R.make_empty(col, f"CT_Hand.{s}", (0, 0, 0), parent=par)
        hr[s] = R.make_empty(col, f"CT_HandRot.{s}", (0, 0, 0), parent=par, size=0.025)
    return ht, hr


def build_squat(spec, scn, arm, col, STUDIO_SRC, OUT):
    """db-squat, goblet-squat, bodyweight-squat, prisoner-squat, single-leg-squat,
    db-front-squat, kb-goblet-squat, barbell-back-squat, barbell-front-squat."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "bodyweight")
    ft, fr, hip0 = _feet_and_hip(arm, col, feet_x=P.get("feet_x", 0.21), feet_y=0.0, yaw_deg=8.0)

    eq_objs = []
    if mode in ("bar_back", "bar_front"):
        E.make_rack(col, width=1.20, height=2.05, jhook_z=1.34, y=0.36)
        bar = E.make_barbell(col, bar_len=2.0, plate_r=0.20, plate_w=0.045, ez=False)
        ht, hr = _hand_targets(col, {"L": bar, "R": bar})
        gx = 0.36 if mode == "bar_back" else 0.28
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * gx, 0.0, 0.0)
            hr[s].location = (sx * gx, 0.0, 0.0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, 1), (-sx, 0, 0))
        eq_objs = [bar]
        el_poles = {"L": (0.40, 0.45, 1.35) if mode == "bar_back" else (0.30, -0.55, 1.38),
                    "R": (-0.40, 0.45, 1.35) if mode == "bar_back" else (-0.30, -0.55, 1.38)}
    elif mode in ("db_sides", "db_front"):
        db_l = E.make_dumbbell(col, "L", axis="Y")
        db_r = E.make_dumbbell(col, "R", axis="Y")
        ht, hr = _hand_targets(col, {"L": db_l, "R": db_r})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (0, 0, 0)
            hr[s].location = (0, 0, 0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0) if mode == "db_front" else (0, 0, -1), (-sx, 0, 0))
        eq_objs = [db_l, db_r]
        el_poles = {"L": (0.32, 0.45, 1.05), "R": (-0.32, 0.45, 1.05)}
    elif mode in ("goblet_db", "goblet_kb"):
        eq = E.make_kettlebell(col, body_r=0.095) if mode == "goblet_kb" else E.make_dumbbell(col, axis="Z", handle_len=0.14, plate_r=0.085)
        ht, hr = _hand_targets(col, {"L": eq, "R": eq})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.075, -0.02, 0.11 if mode == "goblet_kb" else 0.06)
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, 0, 1))
        eq_objs = [eq]
        el_poles = {"L": (0.28, -0.35, 1.10), "R": (-0.28, -0.35, 1.10)}
    elif mode == "single_leg":
        E.make_rack(col, width=1.18, height=1.95, jhook_z=1.10, y=0.0)
        ht, hr = _hand_targets(col)
        # Bal kéz stabil támasz az állványoszlopon, jobb kéz egyensúlyoz elöl
        ht["L"].location = (0.56, -0.04, 1.05)
        hr["L"].location = ht["L"].location
        hr["L"].rotation_euler = R.wrist_rot_for_frame(arm, "L", (0, -1, 0), (0, 0, 1))
        ht["R"].location = (-0.20, -0.38, 1.05)
        hr["R"].location = ht["R"].location
        hr["R"].rotation_euler = R.wrist_rot_for_frame(arm, "R", (0, -1, 0), (1, 0, 0))
        el_poles = {"L": (0.45, 0.25, 1.00), "R": (-0.32, 0.20, 1.00)}
    else:
        # bodyweight | prisoner
        ht, hr = _hand_targets(col)
        el_poles = {"L": (0.36, -0.15, 1.25), "R": (-0.36, -0.15, 1.25)}

    if mode == "single_leg":
        # Csak bal láb van talajon, jobb láb előrenyújtva
        ft["L"].location = (0.04, 0.0, ft["L"].location.z)
        fr["L"].location = ft["L"].location
    R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles=el_poles, knee_poles={"L": (0.30, -0.85, 0.55), "R": (-0.30, -0.85, 0.55)})
    for s in "LR":
        R.curl_fingers(arm, s, 64.0 if eq_objs else 20.0, 36.0 if eq_objs else 15.0)

    for frame, phase in P["phases"]:
        scn.frame_set(frame)
        depth = 1.0 if phase == "bottom" else 0.0
        drop_z = P.get("drop_z", 0.36) * depth
        lean = P.get("lean_deg", 22.0) * depth
        back_y = P.get("hip_back_y", 0.14) * depth
        R.reset_pose_root(arm, (hip0.x, hip0.y + back_y, hip0.z - drop_z), pitch_deg=lean)
        R.pose_spine(arm, head_pitch_deg=-lean * 0.45)
        bpy.context.view_layer.update()

        if mode == "single_leg":
            ft["R"].location = (-0.16, -0.42 - 0.14 * depth, 0.26 - 0.08 * depth)
            fr["R"].location = ft["R"].location
            R.key_objects([ft["R"], fr["R"]], frame)

        sh_l = (arm.matrix_world @ arm.pose.bones["upperarm01.L"].head).copy()
        sh_r = (arm.matrix_world @ arm.pose.bones["upperarm01.R"].head).copy()
        sh_mid = (sh_l + sh_r) * 0.5
        head_top = (arm.matrix_world @ arm.pose.bones["head"].head).copy()

        if mode == "bar_back":
            eq_objs[0].location = sh_mid + Vector((0.0, 0.09, 0.03))
            eq_objs[0].rotation_euler = (0, 0, 0)
            R.key_objects(eq_objs, frame)
        elif mode == "bar_front":
            eq_objs[0].location = sh_mid + Vector((0.0, -0.10, 0.04))
            eq_objs[0].rotation_euler = (0, 0, 0)
            R.key_objects(eq_objs, frame)
        elif mode == "db_sides":
            for s, sx, db in (("L", 1.0, eq_objs[0]), ("R", -1.0, eq_objs[1])):
                db.location = (sh_mid.x + sx * 0.28, sh_mid.y - 0.04, sh_mid.z - 0.52)
                db.rotation_euler = (0, 0, 0)
                R.key_objects([db], frame)
        elif mode == "db_front":
            for s, sx, db in (("L", 1.0, eq_objs[0]), ("R", -1.0, eq_objs[1])):
                db.location = (sh_mid.x + sx * 0.22, sh_mid.y - 0.14, sh_mid.z - 0.04)
                db.rotation_euler = (0, 0, math.radians(-sx * 16.0))
                R.key_objects([db], frame)
        elif mode in ("goblet_db", "goblet_kb"):
            eq_objs[0].location = sh_mid + Vector((0.0, -0.22, -0.18 if mode == "goblet_kb" else -0.10))
            eq_objs[0].rotation_euler = (0, 0, 0)
            R.key_objects(eq_objs, frame)
        elif mode == "prisoner":
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = head_top + Vector((sx * 0.14, 0.05, 0.06))
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, 0, -1))
            R.key_objects([ht["L"], ht["R"], hr["L"], hr["R"]], frame)
        elif mode == "bodyweight":
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sh_mid.x + sx * 0.20, sh_mid.y - 0.44 * depth - 0.08, sh_mid.z - 0.45 * (1.0 - depth) - 0.06)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (0, 0, 1))
            R.key_objects([ht["L"], ht["R"], hr["L"], hr["R"]], frame)
        R.key_arm_pose(arm, frame)

    R.smooth_curves(eq_objs + [ht["L"], ht["R"], ft["R"], arm])
    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)


def build_lunge(spec, scn, arm, col, STUDIO_SRC, OUT):
    """reverse-lunge, kb-reverse-lunge, walking-lunge, lateral-lunge, bulgarian-split-squat, db-step-up."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "reverse")  # reverse | kb_reverse | walking | lateral | bulgarian | step_up

    if mode == "bulgarian":
        E.make_bench(col, loc=(0.0, 0.66, 0.0), seat_z=0.45, length=1.18, width=0.30, incline_deg=0.0, axis="X")
    elif mode == "step_up":
        E.make_plyo_box(col, sx=0.60, sy=0.50, sz=0.40, loc=(0.0, -0.44, 0.0))

    ft, fr, hip0 = _feet_and_hip(arm, col, feet_x=0.16, feet_y=0.0)
    ankle_z = ft["L"].location.z

    if mode == "kb_reverse":
        kb = E.make_kettlebell(col, body_r=0.09)
        ht, hr = _hand_targets(col, {"L": kb, "R": kb})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.07, -0.02, 0.11)
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, 0, 1))
        eq_objs = [kb]
    else:
        db_l = E.make_dumbbell(col, "L", axis="Y")
        db_r = E.make_dumbbell(col, "R", axis="Y")
        ht, hr = _hand_targets(col, {"L": db_l, "R": db_r})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (0, 0, 0)
            hr[s].location = (0, 0, 0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, -1), (-sx, 0, 0))
        eq_objs = [db_l, db_r]

    R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.28, 0.35, 1.00), "R": (-0.28, 0.35, 1.00)})
    for s in "LR":
        R.curl_fingers(arm, s, 64.0, 36.0)

    def place_weights(hip_vec, lean_d=6.0):
        sh_mid = hip_vec + Vector((0.0, -math.sin(math.radians(lean_d)) * 0.45, 0.45))
        if mode == "kb_reverse":
            eq_objs[0].location = sh_mid + Vector((0.0, -0.22, -0.14))
            eq_objs[0].rotation_euler = (0, 0, 0)
        else:
            for s, sx, db in (("L", 1.0, eq_objs[0]), ("R", -1.0, eq_objs[1])):
                db.location = (hip_vec.x + sx * 0.25, hip_vec.y - 0.04, hip_vec.z - 0.12)
                db.rotation_euler = (0, 0, 0)

    if mode == "walking":
        # 2 előrelépő kitörés (-Y irányba 1.30m) kamerakövetéssel
        cam_cfg = spec["camera"]
        cam = R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
        steps = [
            (1, (0.0, 0.0), (0.16, 0.0, ankle_z), (-0.16, 0.0, ankle_z)),
            (14, (0.0, -0.22), (0.16, -0.34, ankle_z + 0.08), (-0.16, 0.0, ankle_z)),
            (28, (0.0, -0.36), (0.16, -0.66, ankle_z), (-0.16, 0.0, ankle_z)),
            (40, (0.0, -0.38), (0.16, -0.66, ankle_z), (-0.16, 0.0, ankle_z + 0.06)),
            (54, (0.0, -0.66), (0.16, -0.66, ankle_z), (-0.16, -0.66, ankle_z)),
            (68, (0.0, -0.92), (0.16, -0.66, ankle_z), (-0.16, -1.32, ankle_z)),
            (82, (0.0, -1.02), (0.16, -0.66, ankle_z + 0.06), (-0.16, -1.32, ankle_z)),
            (96, (0.0, -1.32), (0.16, -1.32, ankle_z), (-0.16, -1.32, ankle_z)),
        ]
        for frame, hy, fl, fr_loc in steps:
            scn.frame_set(frame)
            drop = 0.26 if frame in (28, 40, 68, 82) else 0.0
            hv = Vector((hy[0], hy[1], hip0.z - drop))
            R.reset_pose_root(arm, hv, pitch_deg=6.0)
            ft["L"].location = fl
            fr["L"].location = fl
            ft["R"].location = fr_loc
            fr["R"].location = fr_loc
            place_weights(hv, 6.0)
            cam.location = Vector(cam_cfg["location"]) + Vector((0.0, hy[1] * 0.65, 0.0))
            cam.rotation_euler = (Vector(cam_cfg["aim"]) + Vector((0.0, hy[1] * 0.65, 0.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
            R.key_objects(eq_objs + [ft["L"], ft["R"], fr["L"], fr["R"], cam], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves(eq_objs + [ft["L"], ft["R"], cam, arm])
        R.save_scene(scn, ex_id, P, OUT)
        return

    for frame, phase in P["phases"]:
        scn.frame_set(frame)
        depth = 1.0 if phase == "bottom" else 0.0
        if mode == "bulgarian":
            hv = Vector((0.0, 0.04 * depth, hip0.z - 0.30 * depth))
            R.reset_pose_root(arm, hv, pitch_deg=10.0 * depth)
            ft["L"].location = (0.16, -0.18, ankle_z)
            ft["R"].location = (-0.16, 0.64, 0.48)
            fr["R"].rotation_euler = (math.radians(-62.0), 0.0, 0.0)
        elif mode == "step_up":
            up = 1.0 if phase == "top" else 0.0
            hv = Vector((0.0, -0.40 * up, hip0.z + 0.40 * up))
            R.reset_pose_root(arm, hv, pitch_deg=8.0 * (1.0 - up))
            ft["L"].location = (0.16, -0.44, 0.40 + ankle_z)
            ft["R"].location = (-0.16, -0.44 if up > 0.5 else 0.06, (0.40 + ankle_z) if up > 0.5 else ankle_z)
        elif mode == "lateral":
            hv = Vector((-0.34 * depth, 0.10 * depth, hip0.z - 0.28 * depth))
            R.reset_pose_root(arm, hv, pitch_deg=18.0 * depth)
            ft["L"].location = (0.16, 0.0, ankle_z)
            ft["R"].location = (-0.16 - 0.56 * depth, 0.0, ankle_z)
        else:
            # reverse / kb_reverse
            hv = Vector((0.0, 0.30 * depth, hip0.z - 0.28 * depth))
            R.reset_pose_root(arm, hv, pitch_deg=8.0 * depth)
            ft["L"].location = (0.16, 0.0, ankle_z)
            ft["R"].location = (-0.16, 0.66 * depth, ankle_z + (0.04 * depth))
        fr["L"].location = ft["L"].location
        fr["R"].location = ft["R"].location
        place_weights(hv, 10.0)
        R.key_objects(eq_objs + [ft["L"], ft["R"], fr["L"], fr["R"]], frame)
        R.key_arm_pose(arm, frame)

    R.smooth_curves(eq_objs + [ft["L"], ft["R"], fr["R"], arm])
    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)


def build_hinge(spec, scn, arm, col, STUDIO_SRC, OUT):
    """rdl, conventional-deadlift, sumo-deadlift, barbell-good-morning, stiff-leg-deadlift,
    db-rdl, kb-deadlift, single-leg-db-rdl, glute-bridge, barbell-hip-thrust,
    back-extension-45, kb-swing, kb-clean, kb-halo."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "rdl")

    if mode == "back_ext":
        E.make_hyperextension_bench(col, pad_loc=(0.0, -0.05, 0.78))
        ft, fr, _ = _feet_and_hip(arm, col, feet_x=0.14, feet_y=0.58)
        for s in "LR":
            ft[s].location = ((0.14 if s == "L" else -0.14), 0.56, 0.24)
            fr[s].location = ft[s].location
            fr[s].rotation_euler = (math.radians(-45.0), 0.0, 0.0)
        ht, hr = _hand_targets(col)
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.28, -0.35, 0.90), "R": (-0.28, -0.35, 0.90)})
        for s in "LR":
            R.curl_fingers(arm, s, 26.0, 16.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            ang = 45.0 if phase == "top" else 108.0
            R.reset_pose_root(arm, (0.0, -0.04, 0.84), pitch_deg=ang)
            bpy.context.view_layer.update()
            sh = (arm.matrix_world @ arm.pose.bones["upperarm01.L"].head + arm.matrix_world @ arm.pose.bones["upperarm01.R"].head) * 0.5
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = sh + Vector((sx * 0.14, -0.08, -0.04))
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, 0, 1))
            R.key_objects([ht["L"], ht["R"], hr["L"], hr["R"]], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([ht["L"], ht["R"], arm])
    elif mode in ("glute_bridge", "hip_thrust"):
        is_thrust = mode == "hip_thrust"
        if is_thrust:
            E.make_bench(col, loc=(0.0, 0.58, 0.0), seat_z=0.45, length=1.18, width=0.30, incline_deg=0.0, axis="X")
            bar = E.make_barbell(col, bar_len=2.0, plate_r=0.20, plate_w=0.045, ez=False)
            ht, hr = _hand_targets(col, {"L": bar, "R": bar})
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sx * 0.28, 0.0, 0.0)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
            eq_objs = [bar]
        else:
            ht, hr = _hand_targets(col)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sx * 0.28, -0.10, 0.05)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
            eq_objs = []
        ft, fr, _ = _feet_and_hip(arm, col, feet_x=0.18, feet_y=-0.52)
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, knee_poles={"L": (0.20, -0.58, 0.72), "R": (-0.20, -0.58, 0.72)})
        for s in "LR":
            R.curl_fingers(arm, s, 64.0 if eq_objs else 18.0, 36.0 if eq_objs else 12.0)

        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            up = 1.0 if phase == "peak" else 0.0
            if is_thrust:
                hz = 0.22 + 0.24 * up
                pitch = -42.0 - 44.0 * up
                R.reset_pose_root(arm, (0.0, 0.06, hz), pitch_deg=pitch)
                bar.location = (0.0, -0.02, hz + 0.09)
                bar.rotation_euler = (0, 0, 0)
                R.key_objects([bar], frame)
            else:
                hz = 0.11 + 0.20 * up
                pitch = -86.0 + 18.0 * up
                R.reset_pose_root(arm, (0.0, 0.02, hz), pitch_deg=pitch)
            R.key_arm_pose(arm, frame)
        R.smooth_curves(eq_objs + [arm])
    elif mode == "kb_halo":
        kb = E.make_kettlebell(col, body_r=0.088)
        ft, fr, hip0 = _feet_and_hip(arm, col, feet_x=0.18, feet_y=0.0)
        ht, hr = _hand_targets(col, {"L": kb, "R": kb})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.075, 0.0, 0.09)
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, 0, 1))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.34, -0.25, 1.48), "R": (-0.34, -0.25, 1.48)})
        for s in "LR":
            R.curl_fingers(arm, s, 60.0, 34.0)
        R.reset_pose_root(arm, hip0)
        bpy.context.view_layer.update()
        head_c = (arm.matrix_world @ arm.pose.bones["head"].head) + Vector((0.0, 0.0, 0.04))
        for frame, az_deg in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, hip0)
            rad = math.radians(az_deg)
            kb.location = head_c + Vector((0.25 * math.sin(rad), -0.25 * math.cos(rad), -0.06 + 0.04 * math.cos(rad)))
            kb.rotation_euler = (0, 0, rad)
            R.key_objects([kb], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([kb, arm])
    elif mode in ("kb_swing", "kb_clean"):
        kb = E.make_kettlebell(col, body_r=0.092)
        ft, fr, hip0 = _feet_and_hip(arm, col, feet_x=0.23, feet_y=0.0, yaw_deg=8.0)
        if mode == "kb_clean":
            ht, hr = _hand_targets(col, {"R": kb})
            ht["R"].location = (0, 0, 0.14)
            hr["R"].location = ht["R"].location
            hr["R"].rotation_euler = R.wrist_rot_for_frame(arm, "R", (1, 0, 0), (0, 1, 0))
            ht["L"].location = (0.30, -0.10, 0.96)
            hr["L"].location = ht["L"].location
            hr["L"].rotation_euler = R.wrist_rot_for_frame(arm, "L", (0, 0, -1), (-1, 0, 0))
        else:
            ht, hr = _hand_targets(col, {"L": kb, "R": kb})
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sx * 0.04, 0.0, 0.15)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, -1), (-sx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.30, 0.35, 1.05), "R": (-0.30, 0.35, 1.05)})
        for s in "LR":
            R.curl_fingers(arm, s, 64.0, 36.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            hinge = 1.0 if phase == "hinge" else 0.0
            R.reset_pose_root(arm, (0.0, 0.14 * hinge, hip0.z - 0.10 * hinge), pitch_deg=48.0 * hinge)
            if mode == "kb_clean":
                if hinge > 0.5:
                    kb.location = (-0.04, -0.02, 0.42)
                    kb.rotation_euler = (math.radians(-40), 0, 0)
                else:
                    kb.location = (-0.18, -0.15, 1.24)
                    kb.rotation_euler = (math.radians(-12), math.radians(-18), 0)
            else:
                if hinge > 0.5:
                    kb.location = (0.0, 0.08, 0.44)
                    kb.rotation_euler = (math.radians(-62), 0, 0)
                else:
                    kb.location = (0.0, -0.62, 1.18)
                    kb.rotation_euler = (math.radians(78), 0, 0)
            R.key_objects([kb], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([kb, arm])
    else:
        # rdl | deadlift | sumo | good_morning | stiff_leg | db_rdl | kb_deadlift | single_leg_db_rdl
        feet_x = 0.38 if mode == "sumo" else 0.18
        ft, fr, hip0 = _feet_and_hip(arm, col, feet_x=feet_x, feet_y=0.0, yaw_deg=24.0 if mode == "sumo" else 4.0)
        plate_r = 0.20
        if mode == "good_morning":
            E.make_rack(col, width=1.20, height=2.05, jhook_z=1.34, y=0.36)
        if mode in ("rdl", "deadlift", "sumo", "good_morning", "stiff_leg"):
            bar = E.make_barbell(col, bar_len=2.0, plate_r=plate_r, plate_w=0.045, ez=False)
            gx = 0.22 if mode == "sumo" else 0.32
            ht, hr = _hand_targets(col, {"L": bar, "R": bar})
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sx * gx, 0.0, 0.0)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, -1 if mode != "good_morning" else 1), (-sx, 0, 0))
            eq_objs = [bar]
        elif mode == "db_rdl":
            dl, dr = E.make_dumbbell(col, "L", axis="X"), E.make_dumbbell(col, "R", axis="X")
            ht, hr = _hand_targets(col, {"L": dl, "R": dr})
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (0, 0, 0)
                hr[s].location = (0, 0, 0)
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, -1), (-sx, 0, 0))
            eq_objs = [dl, dr]
        elif mode == "kb_deadlift":
            kb = E.make_kettlebell(col, body_r=0.095)
            ht, hr = _hand_targets(col, {"L": kb, "R": kb})
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sx * 0.04, 0.0, 0.16)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, -1), (-sx, 0, 0))
            eq_objs = [kb]
        else:
            # single_leg_db_rdl
            db = E.make_dumbbell(col, "R", axis="X")
            ht, hr = _hand_targets(col, {"R": db})
            ht["R"].location = (0, 0, 0)
            hr["R"].location = (0, 0, 0)
            hr["R"].rotation_euler = R.wrist_rot_for_frame(arm, "R", (0, 0, -1), (1, 0, 0))
            ht["L"].location = (0.34, -0.05, 0.95)
            hr["L"].location = ht["L"].location
            hr["L"].rotation_euler = R.wrist_rot_for_frame(arm, "L", (0, 0, -1), (-1, 0, 0))
            ft["L"].location = (0.04, 0.0, ft["L"].location.z)
            fr["L"].location = ft["L"].location
            eq_objs = [db]

        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.34, 0.35, 1.05), "R": (-0.34, 0.35, 1.05)})
        for s in "LR":
            R.curl_fingers(arm, s, 66.0, 38.0)

        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            h_amt = 1.0 if phase == "hinge" else 0.0
            lean = P.get("lean_deg", 64.0) * h_amt
            drop = P.get("drop_z", 0.14) * h_amt
            back_y = P.get("hip_back_y", 0.18) * h_amt
            R.reset_pose_root(arm, (0.0, back_y, hip0.z - drop), pitch_deg=lean)
            R.pose_spine(arm, head_pitch_deg=-lean * 0.35)
            bpy.context.view_layer.update()
            sh_mid = ((arm.matrix_world @ arm.pose.bones["upperarm01.L"].head) + (arm.matrix_world @ arm.pose.bones["upperarm01.R"].head)) * 0.5
            if mode == "good_morning":
                eq_objs[0].location = sh_mid + Vector((0.0, 0.09, 0.03))
                eq_objs[0].rotation_euler = (0, 0, 0)
            elif mode in ("rdl", "deadlift", "sumo", "stiff_leg"):
                z_bot = plate_r if mode in ("deadlift", "sumo") else (0.34 if mode == "stiff_leg" else 0.42)
                eq_objs[0].location = (0.0, -0.14 - 0.05 * h_amt, (1.0 - h_amt) * 0.78 + h_amt * z_bot)
                eq_objs[0].rotation_euler = (0, 0, 0)
            elif mode == "db_rdl":
                for s, sx, db in (("L", 1.0, eq_objs[0]), ("R", -1.0, eq_objs[1])):
                    db.location = (sx * 0.24, -0.14, (1.0 - h_amt) * 0.78 + h_amt * 0.40)
                    db.rotation_euler = (0, 0, 0)
            elif mode == "kb_deadlift":
                eq_objs[0].location = (0.0, -0.06, (1.0 - h_amt) * 0.62 + h_amt * 0.10)
                eq_objs[0].rotation_euler = (0, 0, 0)
            else:
                ft["R"].location = (-0.16, 0.76 * h_amt, ft["L"].location.z + 0.68 * h_amt)
                fr["R"].location = ft["R"].location
                eq_objs[0].location = (-0.10, -0.14, (1.0 - h_amt) * 0.78 + h_amt * 0.36)
                eq_objs[0].rotation_euler = (0, 0, 0)
                ht["L"].location = (0.30, -0.06 + 0.05 * h_amt, 0.92 - 0.16 * h_amt)
                hr["L"].location = ht["L"].location
            R.key_objects(eq_objs + [ft["R"], fr["R"], ht["L"], hr["L"]], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves(eq_objs + [ft["R"], ht["L"], arm])

    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)


def build_calf(spec, scn, arm, col, STUDIO_SRC, OUT):
    """calf-raise (állva támasz mellett sarokemelés)."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    E.make_rack(col, width=1.18, height=1.95, jhook_z=1.10, y=-0.38)
    ft, fr, hip0 = _feet_and_hip(arm, col, feet_x=0.14, feet_y=0.0)
    ankle_z = ft["L"].location.z
    ht, hr = _hand_targets(col)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        ht[s].location = (sx * 0.34, -0.34, 1.04)
        hr[s].location = ht[s].location
        hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
    R.setup_limb_ik(arm, col, ht, hr, ft, fr)
    for s in "LR":
        R.curl_fingers(arm, s, 45.0, 26.0)
    for frame, phase in P["phases"]:
        scn.frame_set(frame)
        rise = 0.085 if phase == "peak" else 0.0
        tilt = -26.0 if phase == "peak" else 0.0
        R.reset_pose_root(arm, (0.0, 0.0, hip0.z + rise))
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ft[s].location = (sx * 0.14, 0.0, ankle_z + rise)
            fr[s].location = ft[s].location
            fr[s].rotation_euler = (math.radians(tilt), 0.0, 0.0)
        R.key_objects([ft["L"], ft["R"], fr["L"], fr["R"]], frame)
        R.key_arm_pose(arm, frame)
    R.smooth_curves([ft["L"], ft["R"], fr["L"], fr["R"], arm])
    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)
