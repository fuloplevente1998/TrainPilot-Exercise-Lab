"""Saját testsúlyos, függeszkedő, törzs- és kardió/pliometrikus mozgásépítők a TrainPilot Exercise Labhoz."""
import math
import bpy
from mathutils import Euler, Matrix, Vector

try:
    from . import tp_lab_rig as R
    from . import tp_lab_equip as E
except ImportError:
    import tp_lab_rig as R
    import tp_lab_equip as E


def _hand_targets(col):
    ht, hr = {}, {}
    for s in "LR":
        ht[s] = R.make_empty(col, f"CT_Hand.{s}", (0, 0, 0))
        hr[s] = R.make_empty(col, f"CT_HandRot.{s}", (0, 0, 0), size=0.025)
    return ht, hr


def _foot_targets(arm, col):
    aw = arm.matrix_world
    bones = arm.data.bones
    ft, fr = {}, {}
    for s in "LR":
        ft[s] = R.make_empty(col, f"CT_Foot.{s}", (0, 0, 0))
        fr[s] = R.make_empty(col, f"CT_FootRot.{s}", (0, 0, 0), size=0.025)
        fr[s].rotation_euler = (aw @ bones[f"foot.{s}"].matrix_local).to_euler()
    return ft, fr


def build_pushup(spec, scn, arm, col, STUDIO_SRC, OUT):
    """pushup, close-pushup, incline-pushup, modified-pushup, decline-pushup,
    pike-pushup, archer-pushup, diamond-pushup, pseudo-planche-pushup."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "standard")
    ht, hr = _hand_targets(col)
    ft, fr = _foot_targets(arm, col)

    hand_z = 0.045
    foot_z = 0.09
    hand_x = 0.30
    hand_y = -0.52
    foot_y = 0.72
    if mode == "incline":
        E.make_bench(col, loc=(0.0, -0.56, 0.0), seat_z=0.45, length=1.18, width=0.30, incline_deg=0.0, axis="X")
        hand_z = 0.455
    elif mode == "decline":
        E.make_bench(col, loc=(0.0, 0.74, 0.0), seat_z=0.45, length=1.18, width=0.30, incline_deg=0.0, axis="X")
        foot_z = 0.48
    elif mode == "close":
        hand_x = 0.16
    elif mode == "diamond":
        hand_x = 0.065
    elif mode == "archer":
        hand_x = 0.48
    elif mode == "pseudo_planche":
        hand_y = -0.32
    elif mode == "pike":
        hand_y = -0.36
        foot_y = 0.44

    for s, sx in (("L", 1.0), ("R", -1.0)):
        ht[s].location = (sx * hand_x, hand_y, hand_z)
        hr[s].location = ht[s].location
        yaw = -25.0 * sx if mode == "diamond" else (-18.0 * sx if mode == "pseudo_planche" else 0.0)
        hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx * math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0))
        ft[s].location = (sx * 0.14, foot_y, foot_z)
        fr[s].location = ft[s].location
        fr[s].rotation_euler = (math.radians(52.0 if mode != "modified" else 70.0), 0.0, 0.0)

    R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.45, -0.35, hand_z + 0.40), "R": (-0.45, -0.35, hand_z + 0.40)})
    for s in "LR":
        R.curl_fingers(arm, s, 8.0, 12.0)

    for frame, phase in P["phases"]:
        scn.frame_set(frame)
        if mode == "pike":
            hz = 0.72 if phase == "bottom" else 0.88
            pitch = 128.0 if phase == "bottom" else 112.0
            R.reset_pose_root(arm, (0.0, 0.08, hz), pitch_deg=pitch)
        elif mode == "modified":
            # Térdek padlón (z ≈ 0.10), csípő egyenes térdtől fejig
            hz = 0.24 if phase == "bottom" else 0.36
            pitch = 84.0 if phase == "bottom" else 68.0
            R.reset_pose_root(arm, (0.0, 0.24, hz), pitch_deg=pitch)
            for s in "LR":
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", 28.0)
        elif mode == "archer":
            shift_x = 0.24 if phase == "bottom_L" else (-0.24 if phase == "bottom_R" else 0.0)
            hz = 0.18 if "bottom" in phase else 0.34
            pitch = 88.0 if "bottom" in phase else 76.0
            R.reset_pose_root(arm, (shift_x, 0.26, hz), pitch_deg=pitch)
        elif mode == "incline":
            hz = 0.36 if phase == "bottom" else 0.52
            pitch = 66.0 if phase == "bottom" else 52.0
            R.reset_pose_root(arm, (0.0, 0.28, hz), pitch_deg=pitch)
        elif mode == "decline":
            hz = 0.28 if phase == "bottom" else 0.46
            pitch = 104.0 if phase == "bottom" else 92.0
            R.reset_pose_root(arm, (0.0, 0.26, hz), pitch_deg=pitch)
        else:
            hz = 0.18 if phase == "bottom" else 0.36
            pitch = 89.0 if phase == "bottom" else 76.0
            R.reset_pose_root(arm, (0.0, 0.26, hz), pitch_deg=pitch)
        R.pose_spine(arm, head_pitch_deg=-10.0)
        R.key_arm_pose(arm, frame)

    R.smooth_curves([arm])
    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)


def build_hang(spec, scn, arm, col, STUDIO_SRC, OUT):
    """pullup, chinup, negative-pullup, scapular-pullup, hanging-knee-raise, hanging-leg-raise."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "pullup")
    bar_z = 2.24
    E.make_pullup_rig(col, bar_z=bar_z, width=1.18, y=0.0)
    ht, hr = _hand_targets(col)
    ft, fr = _foot_targets(arm, col)

    gx = 0.26 if mode == "chinup" else 0.38
    for s, sx in (("L", 1.0), ("R", -1.0)):
        ht[s].location = (sx * gx, 0.0, bar_z)
        hr[s].location = ht[s].location
        if mode == "chinup":
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 1, 0), (sx, 0, 0))
        else:
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))

    R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.46, -0.35, 1.78), "R": (-0.46, -0.35, 1.78)})
    for s in "LR":
        R.curl_fingers(arm, s, 68.0, 40.0)

    for frame, phase in P["phases"]:
        scn.frame_set(frame)
        if mode == "scapular":
            hz = 1.24 if phase == "peak" else 1.16
            R.reset_pose_root(arm, (0.0, 0.04, hz), pitch_deg=-3.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ft[s].location = (sx * 0.14, 0.06, hz - 0.88)
                fr[s].location = ft[s].location
        elif mode in ("knee_raise", "leg_raise"):
            hz = 1.18
            R.reset_pose_root(arm, (0.0, 0.04, hz), pitch_deg=-6.0 if phase == "peak" else 0.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                if phase == "peak":
                    if mode == "knee_raise":
                        ft[s].location = (sx * 0.14, -0.34, hz + 0.08)
                        R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -105.0)
                    else:
                        ft[s].location = (sx * 0.14, -0.78, hz + 0.05)
                else:
                    ft[s].location = (sx * 0.14, 0.04, hz - 0.88)
                fr[s].location = ft[s].location
        else:
            # pullup | chinup | negative
            hz = 1.58 if phase == "top" else 1.18
            R.reset_pose_root(arm, (0.0, 0.04, hz), pitch_deg=-4.0 if phase == "top" else 0.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ft[s].location = (sx * 0.14, 0.18 if phase == "top" else 0.06, hz - 0.82)
                fr[s].location = ft[s].location
        R.key_objects([ft["L"], ft["R"], fr["L"], fr["R"]], frame)
        R.key_arm_pose(arm, frame)

    R.smooth_curves([ft["L"], ft["R"], arm])
    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 42))
    R.save_scene(scn, ex_id, P, OUT)


def build_core_floor(spec, scn, arm, col, STUDIO_SRC, OUT):
    """crunch, dead-bug, bird-dog, side-plank (static), plank (static)."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "crunch")
    ht, hr = _hand_targets(col)
    ft, fr = _foot_targets(arm, col)

    if mode in ("plank", "side_plank"):
        # STATIKUS TARTÁS: nincs mesterséges ismétlés, csak finom légzés
        if mode == "side_plank":
            # Bal alkar és láb oldalsó támaszban (+Z = jobb oldal felfelé)
            ht["L"].location = (0.0, -0.45, 0.05)
            hr["L"].location = ht["L"].location
            hr["L"].rotation_euler = R.wrist_rot_for_frame(arm, "L", (-1, 0, 0), (0, 0, 1))
            ht["R"].location = (-0.02, 0.02, 0.56)
            hr["R"].location = ht["R"].location
            hr["R"].rotation_euler = R.wrist_rot_for_frame(arm, "R", (0, 1, 0), (-1, 0, 0))
            for s in "LR":
                ft[s].location = (0.0, 0.68, 0.09 if s == "L" else 0.17)
                fr[s].location = ft[s].location
                fr[s].rotation_euler = (0.0, math.radians(82.0), math.radians(-85.0))
            R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.0, -0.70, 0.05), "R": (-0.15, 0.0, 0.72)})
            for s in "LR":
                R.curl_fingers(arm, s, 24.0, 16.0)
            for frame, breath in P["phases"]:
                scn.frame_set(frame)
                dz = 0.002 if breath == "inhale" else 0.0
                R.reset_pose_root(arm, (0.0, 0.22, 0.32 + dz), pitch_deg=82.0, roll_deg=-86.0)
                R.key_arm_pose(arm, frame)
        else:
            # Alkartámasz plank
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sx * 0.16, -0.58, 0.05)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (0, 0, 1))
                ft[s].location = (sx * 0.14, 0.74, 0.085)
                fr[s].location = ft[s].location
                fr[s].rotation_euler = (math.radians(60.0), 0.0, 0.0)
            R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.20, -0.32, 0.045), "R": (-0.20, -0.32, 0.045)})
            for s in "LR":
                R.curl_fingers(arm, s, 40.0, 22.0)
            for frame, breath in P["phases"]:
                scn.frame_set(frame)
                dz = 0.002 if breath == "inhale" else 0.0
                R.reset_pose_root(arm, (0.0, 0.22, 0.28 + dz), pitch_deg=86.0)
                R.key_arm_pose(arm, frame)
    elif mode == "crunch":
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ft[s].location = (sx * 0.16, -0.56, 0.08)
            fr[s].location = ft[s].location
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, knee_poles={"L": (0.20, -0.45, 0.65), "R": (-0.20, -0.45, 0.65)})
        for s in "LR":
            R.curl_fingers(arm, s, 22.0, 14.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, (0.0, 0.0, 0.11), pitch_deg=-88.0)
            curl = 34.0 if phase == "peak" else 4.0
            R.pose_spine(arm, pitch_deg=-curl, head_pitch_deg=-10.0)
            bpy.context.view_layer.update()
            head_c = (arm.matrix_world @ arm.pose.bones["head"].head).copy()
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = head_c + Vector((sx * 0.12, -0.02, 0.02))
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, -1, 0))
            R.key_objects([ht["L"], ht["R"], hr["L"], hr["R"]], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([ht["L"], ht["R"], arm])
    elif mode == "dead_bug":
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, knee_poles={"L": (0.18, -0.40, 0.68), "R": (-0.18, -0.40, 0.68)})
        for s in "LR":
            R.curl_fingers(arm, s, 18.0, 12.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, (0.0, 0.0, 0.11), pitch_deg=-89.0)
            if phase == "ext_LR":
                # Bal kar hátra (+Y), jobb láb előre (-Y)
                ht["L"].location, ht["R"].location = (0.20, 0.18, 0.18), (-0.20, -0.40, 0.62)
                ft["L"].location, ft["R"].location = (0.16, -0.38, 0.44), (-0.16, -0.82, 0.18)
            elif phase == "ext_RL":
                ht["R"].location, ht["L"].location = (-0.20, 0.18, 0.18), (0.20, -0.40, 0.62)
                ft["R"].location, ft["L"].location = (-0.16, -0.38, 0.44), (0.16, -0.82, 0.18)
            else:
                ht["L"].location, ht["R"].location = (0.20, -0.40, 0.62), (-0.20, -0.40, 0.62)
                ft["L"].location, ft["R"].location = (0.16, -0.38, 0.44), (-0.16, -0.38, 0.44)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, 1), (-sx, 0, 0))
                fr[s].location = ft[s].location
            R.key_objects([ht["L"], ht["R"], ft["L"], ft["R"], hr["L"], hr["R"], fr["L"], fr["R"]], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([ht["L"], ht["R"], ft["L"], ft["R"], arm])
    else:
        # bird_dog: négykézláb ellentétes kar-láb nyújtás
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.28, -0.10, 0.35), "R": (-0.28, -0.10, 0.35)},
                        knee_poles={"L": (0.18, 0.25, 0.08), "R": (-0.18, 0.25, 0.08)})
        for s in "LR":
            R.curl_fingers(arm, s, 10.0, 12.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, (0.0, 0.22, 0.56), pitch_deg=86.0)
            # Alapértelmezett támasz: kezek (-0.36, z=0.045), térdek/bokák hátul (0.72, z=0.08)
            ht["L"].location, ht["R"].location = (0.18, -0.36, 0.045), (-0.18, -0.36, 0.045)
            ft["L"].location, ft["R"].location = (0.16, 0.78, 0.08), (-0.16, 0.78, 0.08)
            if phase == "ext_LR":
                ht["L"].location = (0.18, -0.92, 0.62)
                ft["R"].location = (-0.16, 1.04, 0.56)
            elif phase == "ext_RL":
                ht["R"].location = (-0.18, -0.92, 0.62)
                ft["L"].location = (0.16, 1.04, 0.56)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
                fr[s].location = ft[s].location
            R.key_objects([ht["L"], ht["R"], ft["L"], ft["R"], hr["L"], hr["R"], fr["L"], fr["R"]], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([ht["L"], ht["R"], ft["L"], ft["R"], arm])

    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 42))
    R.save_scene(scn, ex_id, P, OUT)


def build_plyo_cardio(spec, scn, arm, col, STUDIO_SRC, OUT):
    """plyo-pushup, squat-jump, lunge-jump, box-jump, jumping-jacks, mountain-climber,
    bear-crawl, running, jogging, walking, hiking, inline-skating."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "squat_jump")
    ht, hr = _hand_targets(col)
    ft, fr = _foot_targets(arm, col)
    aw = arm.matrix_world
    bones = arm.data.bones
    ankle_z = (aw @ bones["lowerleg02.L"].tail_local).z
    hip0 = (aw @ bones["root"].matrix_local).to_translation()
    cam_cfg = spec["camera"]
    cam = R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 42))

    skates = None
    if mode == "box_jump":
        E.make_plyo_box(col, sx=0.62, sy=0.52, sz=0.45, loc=(0.0, -0.56, 0.0))
    elif mode == "hiking":
        E.make_incline_ramp(col, slope_deg=9.0, length=5.2, width=2.4)
    elif mode == "inline_skating":
        skates = E.make_inline_skates(col)

    R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.36, 0.35, 1.02), "R": (-0.36, 0.35, 1.02)})
    for s in "LR":
        R.curl_fingers(arm, s, 26.0, 16.0)

    def set_arms_neutral(hip_v, swing_l=0.0, swing_r=0.0):
        for s, sx, sw in (("L", 1.0, swing_l), ("R", -1.0, swing_r)):
            ht[s].location = (hip_v.x + sx * 0.25, hip_v.y - 0.16 * sw, hip_v.z - 0.02 + 0.08 * abs(sw))
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, -1), (0, -1, 0))

    extra_objs = [ht["L"], ht["R"], ft["L"], ft["R"], hr["L"], hr["R"], fr["L"], fr["R"], cam]

    if mode == "plyo_pushup":
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ft[s].location = (sx * 0.14, 0.72, 0.09)
            fr[s].location = ft[s].location
            fr[s].rotation_euler = (math.radians(52.0), 0.0, 0.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            if phase == "air":
                hz, pitch, hand_z = 0.50, 62.0, 0.20
            elif phase == "bottom":
                hz, pitch, hand_z = 0.18, 89.0, 0.045
            else:
                hz, pitch, hand_z = 0.36, 76.0, 0.045
            R.reset_pose_root(arm, (0.0, 0.26, hz), pitch_deg=pitch)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sx * 0.30, -0.52, hand_z)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
            R.key_objects(extra_objs, frame)
            R.key_arm_pose(arm, frame)
    elif mode in ("squat_jump", "lunge_jump", "jumping_jacks"):
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            if mode == "squat_jump":
                if phase == "air":
                    hv = Vector((0.0, 0.0, hip0.z + 0.34))
                    R.reset_pose_root(arm, hv)
                    for s, sx in (("L", 1.0), ("R", -1.0)):
                        ft[s].location = (sx * 0.18, 0.0, ankle_z + 0.32)
                        ht[s].location = (sx * 0.24, -0.18, hv.z + 0.58)
                elif phase == "crouch":
                    hv = Vector((0.0, 0.10, hip0.z - 0.32))
                    R.reset_pose_root(arm, hv, pitch_deg=20.0)
                    for s, sx in (("L", 1.0), ("R", -1.0)):
                        ft[s].location = (sx * 0.19, 0.0, ankle_z)
                        ht[s].location = (sx * 0.26, 0.20, hv.z - 0.04)
                else:
                    hv = Vector((0.0, 0.0, hip0.z))
                    R.reset_pose_root(arm, hv)
                    for s, sx in (("L", 1.0), ("R", -1.0)):
                        ft[s].location = (sx * 0.18, 0.0, ankle_z)
                        ht[s].location = (sx * 0.25, -0.06, hv.z - 0.04)
            elif mode == "lunge_jump":
                if phase == "air":
                    hv = Vector((0.0, 0.0, hip0.z + 0.28))
                    R.reset_pose_root(arm, hv)
                    ft["L"].location = (0.16, 0.0, ankle_z + 0.26)
                    ft["R"].location = (-0.16, 0.0, ankle_z + 0.26)
                    set_arms_neutral(hv, 0.8, 0.8)
                elif phase == "split_LR":
                    hv = Vector((0.0, 0.0, hip0.z - 0.26))
                    R.reset_pose_root(arm, hv, pitch_deg=6.0)
                    ft["L"].location = (0.16, -0.34, ankle_z)
                    ft["R"].location = (-0.16, 0.38, ankle_z + 0.03)
                    set_arms_neutral(hv, -0.8, 0.8)
                else:
                    hv = Vector((0.0, 0.0, hip0.z - 0.26))
                    R.reset_pose_root(arm, hv, pitch_deg=6.0)
                    ft["L"].location = (0.16, 0.38, ankle_z + 0.03)
                    ft["R"].location = (-0.16, -0.34, ankle_z)
                    set_arms_neutral(hv, 0.8, -0.8)
            else:
                # jumping_jacks
                if phase == "open":
                    hv = Vector((0.0, 0.0, hip0.z + 0.08))
                    R.reset_pose_root(arm, hv)
                    for s, sx in (("L", 1.0), ("R", -1.0)):
                        ft[s].location = (sx * 0.36, 0.0, ankle_z + 0.03)
                        ht[s].location = (sx * 0.22, -0.04, hv.z + 0.88)
                else:
                    hv = Vector((0.0, 0.0, hip0.z))
                    R.reset_pose_root(arm, hv)
                    for s, sx in (("L", 1.0), ("R", -1.0)):
                        ft[s].location = (sx * 0.12, 0.0, ankle_z)
                        ht[s].location = (sx * 0.24, -0.02, hv.z - 0.04)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, -1, 0))
                fr[s].location = ft[s].location
            R.key_objects(extra_objs, frame)
            R.key_arm_pose(arm, frame)
    elif mode == "box_jump":
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            if phase == "crouch":
                hv = Vector((0.0, 0.0, hip0.z - 0.28))
                R.reset_pose_root(arm, hv, pitch_deg=18.0)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    ft[s].location = (sx * 0.17, 0.0, ankle_z)
                    ht[s].location = (sx * 0.24, 0.18, hv.z)
            elif phase == "air":
                hv = Vector((0.0, -0.28, hip0.z + 0.38))
                R.reset_pose_root(arm, hv, pitch_deg=10.0)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    ft[s].location = (sx * 0.17, -0.32, ankle_z + 0.56)
                    ht[s].location = (sx * 0.24, -0.52, hv.z + 0.42)
            elif phase == "land_box":
                hv = Vector((0.0, -0.56, hip0.z + 0.28))
                R.reset_pose_root(arm, hv, pitch_deg=14.0)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    ft[s].location = (sx * 0.17, -0.56, 0.45 + ankle_z)
                    ht[s].location = (sx * 0.24, -0.78, hv.z + 0.18)
            elif phase == "stand_box":
                hv = Vector((0.0, -0.56, hip0.z + 0.45))
                R.reset_pose_root(arm, hv)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    ft[s].location = (sx * 0.17, -0.56, 0.45 + ankle_z)
                    ht[s].location = (sx * 0.24, -0.60, hv.z - 0.02)
            elif phase == "step_down":
                hv = Vector((0.0, -0.22, hip0.z + 0.12))
                R.reset_pose_root(arm, hv)
                ft["L"].location = (0.17, -0.56, 0.45 + ankle_z)
                ft["R"].location = (-0.17, 0.0, ankle_z)
                set_arms_neutral(hv, 0.0, 0.0)
            else:
                hv = Vector((0.0, 0.0, hip0.z))
                R.reset_pose_root(arm, hv)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    ft[s].location = (sx * 0.17, 0.0, ankle_z)
                    ht[s].location = (sx * 0.24, -0.04, hv.z - 0.02)
            for s in "LR":
                hr[s].location = ht[s].location
                fr[s].location = ft[s].location
            R.key_objects(extra_objs, frame)
            R.key_arm_pose(arm, frame)
    elif mode == "mountain_climber":
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.24, -0.52, 0.045)
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, (0.0, 0.24, 0.34), pitch_deg=78.0)
            if phase == "drive_L":
                ft["L"].location = (0.15, -0.08, 0.16)
                ft["R"].location = (-0.15, 0.72, 0.09)
            else:
                ft["R"].location = (-0.15, -0.08, 0.16)
                ft["L"].location = (0.15, 0.72, 0.09)
            for s in "LR":
                fr[s].location = ft[s].location
                fr[s].rotation_euler = (math.radians(52.0), 0.0, 0.0)
            R.key_objects(extra_objs, frame)
            R.key_arm_pose(arm, frame)
    elif mode == "bear_crawl":
        # Térdek lebegnek a talaj felett (~0.08m), ellentétes kéz-láb haladás előre (-Y)
        steps = [
            (1, 0.0, (0.20, -0.36, 0.045), (-0.20, -0.36, 0.045), (0.18, 0.42, 0.09), (-0.18, 0.42, 0.09)),
            (24, -0.30, (0.20, -0.66, 0.10), (-0.20, -0.36, 0.045), (0.18, 0.42, 0.09), (-0.18, 0.12, 0.14)),
            (48, -0.60, (0.20, -0.82, 0.045), (-0.20, -0.66, 0.10), (0.18, 0.02, 0.14), (-0.18, -0.04, 0.09)),
            (72, -0.90, (0.20, -1.12, 0.10), (-0.20, -0.82, 0.045), (0.18, 0.02, 0.09), (-0.18, -0.32, 0.14)),
            (96, -1.20, (0.20, -1.42, 0.045), (-0.20, -1.42, 0.045), (0.18, -0.64, 0.09), (-0.18, -0.64, 0.09)),
        ]
        for frame, hy, hl, hr_loc, fl, fr_loc in steps:
            scn.frame_set(frame)
            R.reset_pose_root(arm, (0.0, hy + 0.18, 0.48), pitch_deg=86.0)
            ht["L"].location, ht["R"].location = hl, hr_loc
            ft["L"].location, ft["R"].location = fl, fr_loc
            for s, sx in (("L", 1.0), ("R", -1.0)):
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
                fr[s].location = ft[s].location
                fr[s].rotation_euler = (math.radians(52.0), 0.0, 0.0)
            cam.location = Vector(cam_cfg["location"]) + Vector((0.0, hy * 0.65, 0.0))
            cam.rotation_euler = (Vector(cam_cfg["aim"]) + Vector((0.0, hy * 0.65, 0.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
            R.key_objects(extra_objs, frame)
            R.key_arm_pose(arm, frame)
    else:
        # running | jogging | walking | hiking | inline_skating
        stride = {"running": 0.95, "jogging": 0.72, "walking": 0.56, "hiking": 0.54, "inline_skating": 0.85}[mode]
        flight = {"running": 0.08, "jogging": 0.045, "walking": 0.0, "hiking": 0.0, "inline_skating": 0.0}[mode]
        lean = {"running": 12.0, "jogging": 8.0, "walking": 3.0, "hiking": 9.0, "inline_skating": 18.0}[mode]
        lat_push = 0.22 if mode == "inline_skating" else 0.0
        slope_rad = math.radians(9.0) if mode == "hiking" else 0.0

        n_steps = 8
        for i in range(n_steps + 1):
            frame = 1 + round(i * (P["frames"] - 1) / n_steps)
            scn.frame_set(frame)
            prog = i / n_steps
            y_pos = -stride * 3.0 * prog
            z_base = -y_pos * math.sin(slope_rad)
            # Fázis 2 teljes ciklushoz (0 -> 2*pi*2)
            ph = prog * 2.0 * math.pi * 2.0
            bob = flight * abs(math.sin(ph))
            hv = Vector((0.0, y_pos, hip0.z + z_base + bob - (0.12 if mode == "inline_skating" else 0.02)))
            R.reset_pose_root(arm, hv, pitch_deg=lean)
            l_off = math.sin(ph) * (stride * 0.42)
            r_off = -math.sin(ph) * (stride * 0.42)
            l_lift = max(0.0, math.cos(ph)) * (0.16 if mode == "running" else (0.10 if mode == "jogging" else 0.05))
            r_lift = max(0.0, -math.cos(ph)) * (0.16 if mode == "running" else (0.10 if mode == "jogging" else 0.05))
            lx = 0.16 + lat_push * max(0.0, math.sin(ph))
            rx = -0.16 - lat_push * max(0.0, -math.sin(ph))
            ft["L"].location = (lx, y_pos - l_off, ankle_z + z_base + l_lift)
            ft["R"].location = (rx, y_pos - r_off, ankle_z + z_base + r_lift)
            fr["L"].location, fr["R"].location = ft["L"].location, ft["R"].location
            set_arms_neutral(hv, math.sin(ph + math.pi), math.sin(ph))
            if skates:
                for s in "LR":
                    skates[s].location = (ft[s].location.x, ft[s].location.y, ft[s].location.z - ankle_z)
                    skates[s].rotation_euler = (0.0, 0.0, math.radians(14.0 if s == "L" else -14.0) * (1.0 if mode == "inline_skating" else 0.0))
                R.key_objects([skates["L"], skates["R"]], frame)
            cam.location = Vector(cam_cfg["location"]) + Vector((0.0, y_pos * 0.72, z_base))
            cam.rotation_euler = (Vector(cam_cfg["aim"]) + Vector((0.0, y_pos * 0.72, z_base)) - cam.location).to_track_quat("-Z", "Y").to_euler()
            R.key_objects(extra_objs, frame)
            R.key_arm_pose(arm, frame)

    R.smooth_curves(extra_objs + ([skates["L"], skates["R"]] if skates else []) + [arm])
    R.save_scene(scn, ex_id, P, OUT)
