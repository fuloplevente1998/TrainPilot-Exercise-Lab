"""Csigás, erőgépes, gumiszalagos és kerékpáros mozgásépítők a TrainPilot Exercise Labhoz."""
import math
import bpy
from mathutils import Euler, Matrix, Vector

try:
    from . import tp_lab_rig as R
    from . import tp_lab_equip as E
except ImportError:
    import tp_lab_rig as R
    import tp_lab_equip as E


def _foot_targets(arm, col, feet_x=0.18, feet_y=0.0):
    aw = arm.matrix_world
    bones = arm.data.bones
    ankle_z = (aw @ bones["lowerleg02.L"].tail_local).z
    ft, fr = {}, {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        ft[s] = R.make_empty(col, f"CT_Foot.{s}", (sx * feet_x, feet_y, ankle_z))
        fr[s] = R.make_empty(col, f"CT_FootRot.{s}", (sx * feet_x, feet_y, ankle_z), size=0.025)
        fr[s].rotation_euler = (aw @ bones[f"foot.{s}"].matrix_local).to_euler()
    return ft, fr, (aw @ bones["root"].matrix_local).to_translation(), ankle_z


def _hand_targets(col, parents=None):
    parents = parents or {}
    ht, hr = {}, {}
    for s in "LR":
        par = parents.get(s)
        ht[s] = R.make_empty(col, f"CT_Hand.{s}", (0, 0, 0), parent=par)
        hr[s] = R.make_empty(col, f"CT_HandRot.{s}", (0, 0, 0), parent=par, size=0.025)
    return ht, hr


def build_cable(spec, scn, arm, col, STUDIO_SRC, OUT):
    """lat-pulldown, cable-triceps, cable-crunch, seated-cable-row, cable-curl,
    cable-lateral-raise, cable-fly, cable-pallof-press, face-pull."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "lat_pulldown")
    ft, fr, hip0, ankle_z = _foot_targets(arm, col, feet_x=0.18, feet_y=0.0)

    if mode == "cable_fly":
        _, handles, _ = E.make_dual_cable_rig(col, pulley_l=(0.95, -0.10, 1.38), pulley_r=(-0.95, -0.10, 1.38))
        ht, hr = _hand_targets(col, {"L": handles["L"], "R": handles["R"]})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (0, 0, 0)
            hr[s].location = (0, 0, 0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, -0.5, 0), (0, 0, 1))
        ft["L"].location = (0.16, -0.22, ankle_z)
        ft["R"].location = (-0.16, 0.16, ankle_z)
        fr["L"].location, fr["R"].location = ft["L"].location, ft["R"].location
        R.setup_limb_ik(arm, col, ht, hr, ft, fr)
        for s in "LR":
            R.curl_fingers(arm, s, 60.0, 34.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, (0.0, -0.04, hip0.z - 0.02), pitch_deg=10.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                if phase == "open":
                    handles[s].location = (sx * 0.64, -0.22, 1.24)
                else:
                    handles[s].location = (sx * 0.10, -0.56, 1.18)
                handles[s].rotation_euler = (0, 0, math.radians(sx * (35.0 if phase == "open" else 8.0)))
                R.key_objects([handles[s]], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([handles["L"], handles["R"], arm])
    else:
        pulley_loc = tuple(P.get("pulley_loc", [0.0, -0.88, 2.05]))
        htype = P.get("handle_type", "bar")
        _, handle, cable_ob = E.make_cable_rig(col, pulley_loc=pulley_loc, handle_type=htype)
        E.add_cable_hook_driver(cable_ob, handle, pulley_loc)

        if mode in ("lat_pulldown", "seated_row"):
            E.make_bench(col, loc=(0.0, 0.0, 0.0), seat_z=0.45, length=0.65, width=0.34, incline_deg=0.0, axis="Y")
            if mode == "lat_pulldown":
                ft["L"].location, ft["R"].location = (0.18, -0.34, ankle_z), (-0.18, -0.34, ankle_z)
            else:
                ft["L"].location, ft["R"].location = (0.16, -0.78, 0.34), (-0.16, -0.78, 0.34)
            fr["L"].location, fr["R"].location = ft["L"].location, ft["R"].location

        if mode in ("cable_lateral",):
            # Egykezes oldalról
            act = "R"
            ht, hr = _hand_targets(col, {act: handle})
            ht[act].location, hr[act].location = (0, 0, 0), (0, 0, 0)
            hr[act].rotation_euler = R.wrist_rot_for_frame(arm, act, (0, -1, 0), (0, 0, 1))
            ht["L"].location = (0.28, -0.05, 0.94)
            hr["L"].location = ht["L"].location
            hr["L"].rotation_euler = R.wrist_rot_for_frame(arm, "L", (0, 0, -1), (-1, 0, 0))
            R.setup_limb_ik(arm, col, ht, hr, ft, fr)
            R.curl_fingers(arm, act, 64.0, 36.0)
            for frame, phase in P["phases"]:
                scn.frame_set(frame)
                R.reset_pose_root(arm, hip0)
                handle.location = (-0.64, -0.05, 1.38) if phase == "peak" else (-0.18, -0.05, 0.78)
                R.key_objects([handle], frame)
                R.key_arm_pose(arm, frame)
        elif mode == "pallof":
            ht, hr = _hand_targets(col, {"L": handle, "R": handle})
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sx * 0.04, 0.0, 0.0)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, 0, 1))
            R.setup_limb_ik(arm, col, ht, hr, ft, fr)
            for s in "LR":
                R.curl_fingers(arm, s, 60.0, 32.0)
            for frame, phase in P["phases"]:
                scn.frame_set(frame)
                R.reset_pose_root(arm, (0.0, 0.0, hip0.z - 0.04), pitch_deg=6.0)
                handle.location = (0.0, -0.54 if phase == "peak" else -0.22, 1.18)
                R.key_objects([handle], frame)
                R.key_arm_pose(arm, frame)
        elif mode == "cable_crunch":
            # Térdelve a felső csiga előtt, csípő fix, törzs hajlik
            ht, hr = _hand_targets(col, {"L": handle, "R": handle})
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sx * 0.09, 0.0, -0.10)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, 0, 1))
                ft[s].location = (sx * 0.16, 0.42, 0.12)
                fr[s].location = ft[s].location
                fr[s].rotation_euler = (math.radians(52.0), 0.0, 0.0)
            R.setup_limb_ik(arm, col, ht, hr, ft, fr)
            for s in "LR":
                R.curl_fingers(arm, s, 60.0, 34.0)
            for frame, phase in P["phases"]:
                scn.frame_set(frame)
                R.reset_pose_root(arm, (0.0, 0.0, 0.56), pitch_deg=12.0 if phase == "start" else 48.0)
                for s in "LR":
                    R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", 16.0)
                R.pose_spine(arm, pitch_deg=4.0 if phase == "start" else 34.0)
                handle.location = (0.0, -0.24 if phase == "start" else -0.44, 1.38 if phase == "start" else 0.92)
                R.key_objects([handle], frame)
                R.key_arm_pose(arm, frame)
        else:
            # lat_pulldown | cable_triceps | seated_row | cable_curl | face_pull
            ht, hr = _hand_targets(col, {"L": handle, "R": handle})
            gx = 0.34 if mode == "lat_pulldown" else (0.10 if mode in ("cable_triceps", "face_pull") else 0.16)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sx * gx, 0.0, -0.12 if htype == "rope" else 0.0)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
            R.setup_limb_ik(arm, col, ht, hr, ft, fr)
            for s in "LR":
                R.curl_fingers(arm, s, 64.0, 36.0)
            for frame, phase in P["phases"]:
                scn.frame_set(frame)
                if mode == "lat_pulldown":
                    R.reset_pose_root(arm, (0.0, 0.02, 0.50), pitch_deg=-8.0)
                    for s, sx in (("L", 1.0), ("R", -1.0)):
                        R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -78.0)
                    handle.location = (0.0, -0.18, 1.30 if phase == "peak" else 1.88)
                elif mode == "seated_row":
                    R.reset_pose_root(arm, (0.0, 0.02, 0.50), pitch_deg=4.0)
                    for s, sx in (("L", 1.0), ("R", -1.0)):
                        R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -82.0)
                    handle.location = (0.0, -0.22 if phase == "peak" else -0.62, 0.96)
                elif mode == "cable_triceps":
                    R.reset_pose_root(arm, hip0, pitch_deg=6.0)
                    handle.location = (0.0, -0.26, 0.88 if phase == "peak" else 1.24)
                elif mode == "cable_curl":
                    R.reset_pose_root(arm, hip0)
                    handle.location = (0.0, -0.24, 1.32 if phase == "peak" else 0.78)
                else:
                    # face_pull
                    R.reset_pose_root(arm, hip0, pitch_deg=-4.0)
                    handle.location = (0.0, -0.16 if phase == "peak" else -0.64, 1.54 if phase == "peak" else 1.58)
                R.key_objects([handle], frame)
                R.key_arm_pose(arm, frame)
        R.smooth_curves([handle, arm])

    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 42))
    R.save_scene(scn, ex_id, P, OUT)


def build_machine(spec, scn, arm, col, STUDIO_SRC, OUT):
    """leg-curl, seated-leg-curl, single-leg-seated-curl, leg-extension, leg-press,
    single-leg-press, leg-press-calf, hack-squat, assisted-pullup-machine,
    machine-chest-press, machine-shoulder-press, pec-deck, standing-calf-raise,
    seated-calf-raise, hip-abduction-machine, hip-adduction-machine."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "seated_curl")
    ft, fr, hip0, ankle_z = _foot_targets(arm, col, feet_x=0.16, feet_y=0.0)
    ht, hr = _hand_targets(col)
    anim_objs = [arm]

    if mode in ("leg_press", "single_leg_press", "leg_press_calf", "hack_squat"):
        is_hack = mode == "hack_squat"
        _, sled = E.make_machine_linear(col, mode="hack_squat" if is_hack else "leg_press")
        if is_hack:
            ft["L"].location = (0.16, -0.66, 0.28)
            ft["R"].location = (-0.16, -0.66, 0.28)
            fr["L"].location, fr["R"].location = ft["L"].location, ft["R"].location
            fr["L"].rotation_euler = (math.radians(-45.0), 0.0, 0.0)
            fr["R"].rotation_euler = (math.radians(-45.0), 0.0, 0.0)
            ht, hr = _hand_targets(col, {"L": sled, "R": sled})
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sx * 0.22, -0.05, 0.26)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
            R.setup_limb_ik(arm, col, ht, hr, ft, fr)
            for s in "LR":
                R.curl_fingers(arm, s, 60.0, 34.0)
            for frame, phase in P["phases"]:
                scn.frame_set(frame)
                d = 0.0 if phase == "top" else 0.36
                sy, sz = 0.02 - d * 0.707, 1.06 - d * 0.707
                sled.location = (0.0, sy, sz)
                R.reset_pose_root(arm, (0.0, sy + 0.05, sz - 0.14), pitch_deg=45.0)
                R.key_objects([sled], frame)
                R.key_arm_pose(arm, frame)
            anim_objs.append(sled)
        else:
            for s, sx in (("L", 1.0), ("R", -1.0)):
                if mode == "single_leg_press" and s == "L":
                    ft[s].location = (0.28, 0.18, ankle_z)
                else:
                    ft[s].parent = sled
                    ft[s].location = (0.0 if mode == "single_leg_press" else sx * 0.16, -0.04, 0.02 if mode != "leg_press_calf" else -0.06)
                    fr[s].rotation_euler = (math.radians(-45.0), 0.0, 0.0)
                fr[s].parent = ft[s].parent
                fr[s].location = ft[s].location
                ht[s].location = (sx * 0.26, 0.34, 0.44)
                hr[s].location = ht[s].location
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (0, 0, 1))
            R.setup_limb_ik(arm, col, ht, hr, ft, fr)
            for s in "LR":
                R.curl_fingers(arm, s, 60.0, 34.0)
            for frame, phase in P["phases"]:
                scn.frame_set(frame)
                R.reset_pose_root(arm, (0.0, 0.36, 0.50), pitch_deg=-58.0)
                d = 0.06 if (mode == "leg_press_calf" and phase == "peak") else (0.34 if phase == "bottom" else 0.0)
                sled.location = (0.0, -0.45 + d * 0.707, 1.04 - d * 0.707)
                R.key_objects([sled], frame)
                R.key_arm_pose(arm, frame)
            anim_objs.append(sled)
    elif mode in ("seated_curl", "single_seated_curl", "lying_curl", "leg_extension"):
        m_key = "lying_curl" if mode == "lying_curl" else ("leg_extension" if mode == "leg_extension" else "seated_curl")
        _, lever = E.make_machine_knee(col, mode=m_key)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            if mode == "single_seated_curl" and s == "L":
                ft[s].location = (sx * 0.20, -0.24, ankle_z)
            else:
                ft[s].parent = lever
                ft[s].location = (sx * 0.14, 0.0, -0.38)
            fr[s].parent = ft[s].parent
            fr[s].location = ft[s].location
            ht[s].location = (sx * 0.26, 0.02 if mode != "lying_curl" else -0.32, 0.54)
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (0, 0, 1))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr)
        for s in "LR":
            R.curl_fingers(arm, s, 60.0, 34.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            if mode == "lying_curl":
                R.reset_pose_root(arm, (0.0, 0.05, 0.64), pitch_deg=88.0)
                ang = 12.0 if phase == "start" else 98.0
            elif mode == "leg_extension":
                R.reset_pose_root(arm, (0.0, 0.02, 0.58), pitch_deg=-8.0)
                ang = 0.0 if phase == "start" else -76.0
            else:
                R.reset_pose_root(arm, (0.0, 0.02, 0.58), pitch_deg=-8.0)
                ang = -72.0 if phase == "start" else 14.0
            lever.rotation_euler = (math.radians(ang), 0.0, 0.0)
            R.key_objects([lever], frame)
            R.key_arm_pose(arm, frame)
        anim_objs.append(lever)
    elif mode in ("chest_press", "shoulder_press", "pec_deck"):
        _, arms = E.make_machine_pivot(col, mode=mode)
        ht, hr = _hand_targets(col, {"L": arms["L"][1], "R": arms["R"][1]})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (0, 0, 0)
            hr[s].location = (0, 0, 0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, 0, 1))
            ft[s].location = (sx * 0.18, -0.32, ankle_z)
            fr[s].location = ft[s].location
        R.setup_limb_ik(arm, col, ht, hr, ft, fr)
        for s in "LR":
            R.curl_fingers(arm, s, 64.0, 36.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, (0.0, 0.02, 0.50), pitch_deg=-6.0)
            for s in "LR":
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -78.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                piv = arms[s][0]
                if mode == "chest_press":
                    piv.rotation_euler = (math.radians(-42.0 if phase == "peak" else 0.0), 0.0, 0.0)
                elif mode == "shoulder_press":
                    piv.rotation_euler = (math.radians(-58.0 if phase == "peak" else 12.0), 0.0, 0.0)
                else:
                    piv.rotation_euler = (0.0, 0.0, math.radians(-sx * (38.0 if phase == "peak" else -16.0)))
                R.key_objects([piv], frame)
            R.key_arm_pose(arm, frame)
        anim_objs.extend([arms["L"][0], arms["R"][0]])
    elif mode in ("hip_abduction", "hip_adduction"):
        _, arms = E.make_machine_pivot(col, mode=mode)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ft[s].parent = arms[s]
            ft[s].location = (sx * 0.04, -0.38, -0.34)
            fr[s].parent = arms[s]
            fr[s].location = ft[s].location
            ht[s].location = (sx * 0.26, 0.0, 0.52)
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (0, 0, 1))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr)
        for s in "LR":
            R.curl_fingers(arm, s, 56.0, 30.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, (0.0, 0.02, 0.50), pitch_deg=-6.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                if mode == "hip_abduction":
                    ang = 32.0 if phase == "peak" else 4.0
                else:
                    ang = 4.0 if phase == "peak" else 34.0
                arms[s].rotation_euler = (0.0, 0.0, math.radians(sx * ang))
                R.key_objects([arms[s]], frame)
            R.key_arm_pose(arm, frame)
        anim_objs.extend([arms["L"], arms["R"]])
    elif mode in ("standing_calf", "seated_calf"):
        m_key = "seated" if mode == "seated_calf" else "standing"
        _, mover = E.make_machine_calf(col, mode=m_key)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.24, -0.28, 1.38 if m_key == "standing" else 0.64)
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr)
        for s in "LR":
            R.curl_fingers(arm, s, 60.0, 34.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            rise = 0.085 if phase == "peak" else 0.0
            if m_key == "seated":
                R.reset_pose_root(arm, (0.0, 0.34, 0.50))
                for s in "LR":
                    R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -82.0)
            else:
                R.reset_pose_root(arm, (0.0, 0.0, hip0.z + 0.12 + rise))
            mover.location = (0.0, 0.0, rise)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ft[s].location = (sx * 0.16, -0.02, 0.12 + ankle_z + rise)
                fr[s].location = ft[s].location
                fr[s].rotation_euler = (math.radians(-24.0 if phase == "peak" else 4.0), 0.0, 0.0)
            R.key_objects([mover, ft["L"], ft["R"], fr["L"], fr["R"]], frame)
            R.key_arm_pose(arm, frame)
        anim_objs.extend([mover, ft["L"], ft["R"]])
    else:
        # assisted_pullup
        bar_z = 2.16
        _, pad = E.make_assisted_pullup_machine(col, bar_z=bar_z)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.36, -0.04, bar_z)
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr)
        for s in "LR":
            R.curl_fingers(arm, s, 66.0, 38.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            hz = 1.54 if phase == "top" else 1.16
            R.reset_pose_root(arm, (0.0, 0.0, hz))
            pad.location = (0.0, -0.10, hz - 0.56)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ft[s].location = (sx * 0.14, 0.24, hz - 0.52)
                fr[s].location = ft[s].location
            R.key_objects([pad, ft["L"], ft["R"], fr["L"], fr["R"]], frame)
            R.key_arm_pose(arm, frame)
        anim_objs.extend([pad, ft["L"], ft["R"]])

    R.smooth_curves(anim_objs)
    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 42))
    R.save_scene(scn, ex_id, P, OUT)


def build_band(spec, scn, arm, col, STUDIO_SRC, OUT):
    """band-row, band-lat-pulldown, band-chest-press, band-face-pull, band-triceps-pushdown, band-pallof-press."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "row")
    anchor_loc = tuple(P.get("anchor_loc", [0.0, -0.95, 1.0]))
    _, handle, _ = E.make_band_rig(col, anchor_loc=anchor_loc)
    ft, fr, hip0, ankle_z = _foot_targets(arm, col, feet_x=0.18, feet_y=0.0)
    ht, hr = _hand_targets(col, {"L": handle, "R": handle})
    for s, sx in (("L", 1.0), ("R", -1.0)):
        ht[s].location = (sx * 0.08, 0.0, 0.0)
        hr[s].location = ht[s].location
        hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
    if mode == "chest_press":
        ft["L"].location = (0.16, -0.22, ankle_z)
        ft["R"].location = (-0.16, 0.18, ankle_z)
        fr["L"].location, fr["R"].location = ft["L"].location, ft["R"].location
    R.setup_limb_ik(arm, col, ht, hr, ft, fr)
    for s in "LR":
        R.curl_fingers(arm, s, 64.0, 36.0)

    for frame, phase in P["phases"]:
        scn.frame_set(frame)
        R.reset_pose_root(arm, hip0, pitch_deg=6.0 if mode in ("row", "chest_press") else 0.0)
        if mode == "row":
            handle.location = (0.0, -0.18 if phase == "peak" else -0.58, 0.96)
        elif mode == "lat_pulldown":
            handle.location = (0.0, -0.22, 1.18 if phase == "peak" else 1.72)
        elif mode == "chest_press":
            handle.location = (0.0, -0.56 if phase == "peak" else -0.22, 1.18)
        elif mode == "face_pull":
            handle.location = (0.0, -0.16 if phase == "peak" else -0.58, 1.54)
        elif mode == "triceps":
            handle.location = (0.0, -0.24, 0.88 if phase == "peak" else 1.24)
        else:
            # pallof
            handle.location = (0.0, -0.56 if phase == "peak" else -0.22, 1.16)
        R.key_objects([handle], frame)
        R.key_arm_pose(arm, frame)

    R.smooth_curves([handle, arm])
    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)


def build_bike(spec, scn, arm, col, STUDIO_SRC, OUT):
    """cycling (szobakerékpár 2 teljes 360°-os pedálciklussal, nyereg/kormány/pedál IK)."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    _, crank, pedals = E.make_stationary_bike(col)
    ht, hr = _hand_targets(col)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        ht[s].location = (sx * 0.20, -0.44, 0.99)
        hr[s].location = ht[s].location
        hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
    ft, fr = {}, {}
    for s in "LR":
        ft[s] = R.make_empty(col, f"CT_Foot.{s}", (0.0, 0.0, 0.06), parent=pedals[s])
        fr[s] = R.make_empty(col, f"CT_FootRot.{s}", (0.0, 0.0, 0.06), parent=pedals[s], size=0.025)
    R.setup_limb_ik(arm, col, ht, hr, ft, fr)
    for s in "LR":
        R.curl_fingers(arm, s, 60.0, 34.0)

    n_keys = 16
    for i in range(n_keys + 1):
        frame = 1 + round(i * (P["frames"] - 1) / n_keys)
        scn.frame_set(frame)
        ang = 2.0 * math.pi * 2.0 * (i / n_keys)
        R.reset_pose_root(arm, (0.0, 0.26, 0.94), pitch_deg=26.0)
        crank.rotation_euler = (-ang, 0.0, 0.0)
        for s in "LR":
            pedals[s].rotation_euler = (ang, 0.0, 0.0)
        R.key_objects([crank, pedals["L"], pedals["R"]], frame)
        R.key_arm_pose(arm, frame)

    R.smooth_curves([crank, pedals["L"], pedals["R"], arm], linear_objs=[crank, pedals["L"], pedals["R"]])
    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 42))
    R.save_scene(scn, ex_id, P, OUT)
