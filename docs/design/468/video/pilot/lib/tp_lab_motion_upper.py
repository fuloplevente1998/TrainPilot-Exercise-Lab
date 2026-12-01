"""Felsőtest- és fekvő/ülő/álló nyomás-, húzás-, kar- és vállmozgások a TrainPilot Exercise Labhoz."""
import math
import bpy
from mathutils import Euler, Matrix, Vector

try:
    from . import tp_lab_rig as R
    from . import tp_lab_equip as E
except ImportError:
    import tp_lab_rig as R
    import tp_lab_equip as E


def _standing_feet(arm, col, feet_x=0.16, feet_y=0.0):
    aw = arm.matrix_world
    bones = arm.data.bones
    ankle_z = (aw @ bones["lowerleg02.L"].tail_local).z
    ft, fr = {}, {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        ft[s] = R.make_empty(col, f"CT_Foot.{s}", (sx * feet_x, feet_y, ankle_z))
        fr[s] = R.make_empty(col, f"CT_FootRot.{s}", (sx * feet_x, feet_y, ankle_z), size=0.025)
        fr[s].rotation_euler = (aw @ bones[f"foot.{s}"].matrix_local).to_euler()
    return ft, fr, (aw @ bones["root"].matrix_local).to_translation()


def _hand_targets(col, parents=None):
    parents = parents or {}
    ht, hr = {}, {}
    for s in "LR":
        par = parents.get(s)
        ht[s] = R.make_empty(col, f"CT_Hand.{s}", (0, 0, 0), parent=par)
        hr[s] = R.make_empty(col, f"CT_HandRot.{s}", (0, 0, 0), parent=par, size=0.025)
    return ht, hr


def _ortho_frame(x_dir, y_dir):
    x = Vector(x_dir).normalized()
    y = Vector(y_dir)
    y = (y - x * y.dot(x)).normalized()
    z = x.cross(y).normalized()
    return Matrix((x, y, z)).transposed().to_euler()


def build_curl(spec, scn, arm, col, STUDIO_SRC, OUT):
    """db-curl, hammer-curl, barbell-curl, preacher-curl, band-biceps-curl."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "db_curl")  # db_curl | hammer | barbell | preacher | band_curl

    if mode == "preacher":
        E.make_preacher_bench(col, seat_z=0.45, pad_center_y=-0.38, pad_z=0.90)
        bar = E.make_barbell(col, bar_len=1.22, plate_r=0.14, plate_w=0.035, ez=True)
        ft, fr, hip0 = _standing_feet(arm, col, feet_x=0.22, feet_y=-0.32)
        ht, hr = _hand_targets(col, {"L": bar, "R": bar})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.24, -0.02, 0.0)
            hr[s].location = (sx * 0.24, -0.02, 0.0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, 1), (-sx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.28, -0.42, 0.72), "R": (-0.28, -0.42, 0.72)})
        for s in "LR":
            R.curl_fingers(arm, s, 66.0, 38.0)

        def set_pose():
            R.reset_pose_root(arm, (0.0, 0.02, 0.50), pitch_deg=18.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                th = arm.pose.bones[f"upperleg01.{s}"]
                R.rotate_world(arm, th, "X", -78.0 - 18.0)
                R.rotate_world(arm, th, "Z", sx * 12.0)
            R.pose_spine(arm, pitch_deg=10.0, head_pitch_deg=-12.0)

        set_pose()
        bpy.context.view_layer.update()
        el_l = (arm.matrix_world @ arm.pose.bones["upperarm01.L"].head).lerp(Vector((0.24, -0.42, 0.84)), 0.95)
        el_r = (arm.matrix_world @ arm.pose.bones["upperarm01.R"].head).lerp(Vector((-0.24, -0.42, 0.84)), 0.95)
        el_mid = (el_l + el_r) * 0.5
        fore_len = arm.data.bones["lowerarm01.L"].length + arm.data.bones["lowerarm02.L"].length
        pad_dir = Vector((0.0, -math.cos(math.radians(45)), -math.sin(math.radians(45)))).normalized()
        up_norm = Vector((0.0, -math.sin(math.radians(45)), math.cos(math.radians(45)))).normalized()

        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            set_pose()
            ang = P["elbow_bottom_deg"] if phase == "bottom" else P["elbow_peak_deg"]
            fdir = (pad_dir * math.cos(math.radians(ang)) + up_norm * math.sin(math.radians(ang))).normalized()
            bar_pos = el_mid + fdir * (fore_len + 0.03)
            bar.location = bar_pos
            bar.rotation_euler = _ortho_frame((1, 0, 0), fdir)
            R.key_objects([bar], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([bar, arm])
    elif mode == "barbell":
        bar = E.make_barbell(col, bar_len=1.55, plate_r=0.16, plate_w=0.04, ez=False)
        ft, fr, hip0 = _standing_feet(arm, col, feet_x=0.16, feet_y=0.0)
        ht, hr = _hand_targets(col, {"L": bar, "R": bar})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.25, 0.0, 0.0)
            hr[s].location = (sx * 0.25, 0.0, 0.0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (sx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.28, 0.48, 1.05), "R": (-0.28, 0.48, 1.05)})
        for s in "LR":
            R.curl_fingers(arm, s, 66.0, 38.0)

        R.reset_pose_root(arm, hip0)
        bpy.context.view_layer.update()
        sh_l = (arm.matrix_world @ arm.pose.bones["upperarm01.L"].head).copy()
        sh_r = (arm.matrix_world @ arm.pose.bones["upperarm01.R"].head).copy()
        sh_mid = (sh_l + sh_r) * 0.5
        ua_len = arm.data.bones["upperarm01.L"].length + arm.data.bones["upperarm02.L"].length
        fa_len = arm.data.bones["lowerarm01.L"].length + arm.data.bones["lowerarm02.L"].length
        elbow_mid = sh_mid + Vector((0.0, -0.02, -ua_len))

        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, hip0)
            ang = P["elbow_bottom_deg"] if phase == "bottom" else P["elbow_peak_deg"]
            fdir = Vector((0.0, -math.sin(math.radians(ang)), -math.cos(math.radians(ang)))).normalized()
            bar.location = elbow_mid + fdir * (fa_len + 0.03)
            bar.rotation_euler = _ortho_frame((1, 0, 0), fdir)
            R.key_objects([bar], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([bar, arm])
    else:
        # db_curl | hammer | band_curl
        if mode == "band_curl":
            _, _, handles, _ = E.make_underfoot_band_rig(col, foot_span_x=0.32, foot_y=0.0)
            eq_l, eq_r = handles["L"], handles["R"]
        else:
            eq_l = E.make_dumbbell(col, "L", axis="Y")
            eq_r = E.make_dumbbell(col, "R", axis="Y")
        ft, fr, hip0 = _standing_feet(arm, col, feet_x=0.16, feet_y=0.0)
        ht, hr = _hand_targets(col, {"L": eq_l, "R": eq_r})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (0, 0, 0)
            hr[s].location = (0, 0, 0)
            if mode == "hammer":
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, 0, 1))
            else:
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (sx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.28, 0.45, 1.02), "R": (-0.28, 0.45, 1.02)})
        for s in "LR":
            R.curl_fingers(arm, s, 66.0, 38.0)
        R.reset_pose_root(arm, hip0)
        bpy.context.view_layer.update()
        ua_len = arm.data.bones["upperarm01.L"].length + arm.data.bones["upperarm02.L"].length
        fa_len = arm.data.bones["lowerarm01.L"].length + arm.data.bones["lowerarm02.L"].length
        sh = {s: (arm.matrix_world @ arm.pose.bones[f"upperarm01.{s}"].head).copy() for s in "LR"}
        el = {s: sh[s] + Vector(((0.04 if s == "L" else -0.04), -0.02, -ua_len)) for s in "LR"}

        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, hip0)
            for s, sx, eq in (("L", 1.0, eq_l), ("R", -1.0, eq_r)):
                ang = P["elbow_bottom_deg"] if phase == "bottom" else P["elbow_peak_deg"]
                if mode == "db_curl":
                    # Szupináció alulról felfelé
                    sup = 0.0 if phase == "bottom" else 1.0
                    fdir = Vector((0.0, -math.sin(math.radians(ang)), -math.cos(math.radians(ang)))).normalized()
                    eq.location = el[s] + fdir * (fa_len + 0.03)
                    # Lokális tengely orientációja: szupináltan Y előre/felfelé, alul semlegesebb
                    x_ax = Vector((sx * sup, (1.0 - sup) * (-0.35), 0.0))
                    if x_ax.length < 1e-4:
                        x_ax = Vector((0.0, -1.0, 0.0))
                    eq.rotation_euler = _ortho_frame(x_ax, fdir)
                else:
                    fdir = Vector((0.0, -math.sin(math.radians(ang)), -math.cos(math.radians(ang)))).normalized()
                    eq.location = el[s] + fdir * (fa_len + 0.03)
                    eq.rotation_euler = _ortho_frame((-sx, 0, 0), fdir) if mode == "hammer" else _ortho_frame((sx, 0, 0), fdir)
                R.key_objects([eq], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([eq_l, eq_r, arm])

    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)


def build_triceps_oh(spec, scn, arm, col, STUDIO_SRC, OUT):
    """oh-triceps (standing 1 DB overhead behind head) és lying-barbell-triceps-extension (bench + EZ bar)."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "oh_db")

    if mode == "lying_ez":
        E.make_bench(col, seat_z=0.45, length=1.22, width=0.30, incline_deg=0.0, axis="Y")
        bar = E.make_barbell(col, bar_len=1.22, plate_r=0.14, plate_w=0.035, ez=True)
        ft, fr, _ = _standing_feet(arm, col, feet_x=0.22, feet_y=-0.88)
        ht, hr = _hand_targets(col, {"L": bar, "R": bar})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.16, 0.0, 0.0)
            hr[s].location = (sx * 0.16, 0.0, 0.0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, 1), (-sx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.22, 0.40, 0.95), "R": (-0.22, 0.40, 0.95)})
        for s in "LR":
            R.curl_fingers(arm, s, 66.0, 38.0)

        def set_supine():
            R.reset_pose_root(arm, (0.0, -0.34, 0.54), pitch_deg=-90.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -48.0)
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "Z", sx * 10.0)

        set_supine()
        bpy.context.view_layer.update()
        sh_mid = ((arm.matrix_world @ arm.pose.bones["upperarm01.L"].head) + (arm.matrix_world @ arm.pose.bones["upperarm01.R"].head)) * 0.5
        ua_len = arm.data.bones["upperarm01.L"].length + arm.data.bones["upperarm02.L"].length
        fa_len = arm.data.bones["lowerarm01.L"].length + arm.data.bones["lowerarm02.L"].length
        # Felkar enyhén hátradöntve fej felé (+Y/+Z), hogy ne ütközzön homlokkal
        ua_dir = Vector((0.0, 0.28, 0.96)).normalized()
        el_mid = sh_mid + ua_dir * ua_len
        fwd_down = Vector((0.0, 0.96, -0.28)).normalized()

        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            set_supine()
            ang = P["elbow_top_deg"] if phase == "top" else P["elbow_bottom_deg"]
            # 160° -> szinte nyújtott felfelé; 55° -> fej mögé/fölé hajlítva
            fdir = (ua_dir * math.cos(math.radians(180 - ang)) + fwd_down * math.sin(math.radians(180 - ang))).normalized()
            bar.location = el_mid + fdir * (fa_len + 0.025)
            bar.rotation_euler = _ortho_frame((1, 0, 0), fdir)
            R.key_objects([bar], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([bar, arm])
    else:
        db = E.make_dumbbell(col, axis="Z", handle_len=0.14, plate_r=0.085, plate_w=0.045)
        ft, fr, hip0 = _standing_feet(arm, col, feet_x=0.16, feet_y=0.0)
        ht, hr = _hand_targets(col, {"L": db, "R": db})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.04, 0.0, -0.02)
            hr[s].location = (sx * 0.04, 0.0, -0.02)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, -1, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.20, -0.45, 1.72), "R": (-0.20, -0.45, 1.72)})
        for s in "LR":
            R.curl_fingers(arm, s, 54.0, 32.0)

        R.reset_pose_root(arm, hip0)
        bpy.context.view_layer.update()
        sh_mid = ((arm.matrix_world @ arm.pose.bones["upperarm01.L"].head) + (arm.matrix_world @ arm.pose.bones["upperarm01.R"].head)) * 0.5
        ua_len = arm.data.bones["upperarm01.L"].length + arm.data.bones["upperarm02.L"].length
        fa_len = arm.data.bones["lowerarm01.L"].length + arm.data.bones["lowerarm02.L"].length
        el_mid = sh_mid + Vector((0.0, 0.02, ua_len * 0.96))

        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, hip0)
            ang = P["elbow_top_deg"] if phase == "top" else P["elbow_bottom_deg"]
            # Felkar felfelé (+Z); alkar hátul (+Y) csuklik le 55°-ig úgy, hogy tarkót elkerülje
            bend = math.radians(180.0 - ang)
            fdir = Vector((0.0, math.sin(bend), math.cos(bend))).normalized()
            db.location = el_mid + fdir * (fa_len + 0.03) + Vector((0.0, 0.06 * math.sin(bend), 0.0))
            db.rotation_euler = _ortho_frame((1, 0, 0), fdir)
            R.key_objects([db], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([db, arm])

    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)


def build_raise(spec, scn, arm, col, STUDIO_SRC, OUT):
    """lateral-raise, db-reverse-fly, db-pullover, db-chest-fly."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "lateral")

    if mode in ("pullover", "chest_fly"):
        E.make_bench(col, seat_z=0.45, length=1.22, width=0.30, incline_deg=0.0, axis="Y")
        ft, fr, _ = _standing_feet(arm, col, feet_x=0.22, feet_y=-0.88)

        def set_supine():
            R.reset_pose_root(arm, (0.0, -0.34, 0.54), pitch_deg=-90.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -48.0)
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "Z", sx * 10.0)

        if mode == "pullover":
            db = E.make_dumbbell(col, axis="Z", handle_len=0.14, plate_r=0.082, plate_w=0.045)
            ht, hr = _hand_targets(col, {"L": db, "R": db})
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (sx * 0.035, 0.0, -0.04)
                hr[s].location = (sx * 0.035, 0.0, -0.04)
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, -1, 0))
            R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.28, 0.35, 0.90), "R": (-0.28, 0.35, 0.90)})
            for s in "LR":
                R.curl_fingers(arm, s, 45.0, 26.0)
            set_supine()
            bpy.context.view_layer.update()
            sh_mid = ((arm.matrix_world @ arm.pose.bones["upperarm01.L"].head) + (arm.matrix_world @ arm.pose.bones["upperarm01.R"].head)) * 0.5
            reach = arm.data.bones["upperarm01.L"].length + arm.data.bones["upperarm02.L"].length + arm.data.bones["lowerarm01.L"].length + arm.data.bones["lowerarm02.L"].length - 0.06
            for frame, phase in P["phases"]:
                scn.frame_set(frame)
                set_supine()
                ang = P["arm_top_deg"] if phase == "top" else P["arm_back_deg"]
                rad = math.radians(ang)
                arm_dir = Vector((0.0, -math.cos(rad), math.sin(rad))).normalized()
                db.location = sh_mid + arm_dir * reach
                db.rotation_euler = _ortho_frame((1, 0, 0), arm_dir)
                R.key_objects([db], frame)
                R.key_arm_pose(arm, frame)
            R.smooth_curves([db, arm])
        else:
            db_l = E.make_dumbbell(col, "L", axis="Y")
            db_r = E.make_dumbbell(col, "R", axis="Y")
            ht, hr = _hand_targets(col, {"L": db_l, "R": db_r})
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ht[s].location = (0, 0, 0)
                hr[s].location = (0, 0, 0)
                hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, -1, 0))
            R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.45, -0.10, 0.42), "R": (-0.45, -0.10, 0.42)})
            for s in "LR":
                R.curl_fingers(arm, s, 64.0, 36.0)
            set_supine()
            bpy.context.view_layer.update()
            sh = {s: (arm.matrix_world @ arm.pose.bones[f"upperarm01.{s}"].head).copy() for s in "LR"}
            reach = 0.54
            for frame, phase in P["phases"]:
                scn.frame_set(frame)
                set_supine()
                elev_deg = P["arc_top_deg"] if phase == "top" else P["arc_open_deg"]
                rad = math.radians(elev_deg)
                for s, sx, db in (("L", 1.0, db_l), ("R", -1.0, db_r)):
                    vdir = Vector((sx * math.cos(rad), -0.05, math.sin(rad))).normalized()
                    db.location = sh[s] + vdir * reach
                    db.rotation_euler = _ortho_frame((0, 1, 0), vdir)
                    R.key_objects([db], frame)
                R.key_arm_pose(arm, frame)
            R.smooth_curves([db_l, db_r, arm])
    else:
        # lateral | reverse_fly
        db_l = E.make_dumbbell(col, "L", axis="Y")
        db_r = E.make_dumbbell(col, "R", axis="Y")
        ft, fr, hip0 = _standing_feet(arm, col, feet_x=0.18, feet_y=0.0)
        ht, hr = _hand_targets(col, {"L": db_l, "R": db_r})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (0, 0, 0)
            hr[s].location = (0, 0, 0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, -1, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.38, 0.35, 1.15), "R": (-0.38, 0.35, 1.15)})
        for s in "LR":
            R.curl_fingers(arm, s, 64.0, 36.0)
        lean = P.get("torso_lean_deg", 0.0 if mode == "lateral" else 46.0)

        def pose_stand():
            R.reset_pose_root(arm, (0.0, 0.04 if lean > 20 else 0.0, hip0.z - (0.04 if lean > 20 else 0.0)), pitch_deg=lean)
            if lean > 20:
                for s in "LR":
                    R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -14.0)

        pose_stand()
        bpy.context.view_layer.update()
        sh = {s: (arm.matrix_world @ arm.pose.bones[f"upperarm01.{s}"].head).copy() for s in "LR"}
        reach = 0.54
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            pose_stand()
            ang = P["peak_deg"] if phase == "peak" else P["bottom_deg"]
            rad = math.radians(ang)
            for s, sx, db in (("L", 1.0, db_l), ("R", -1.0, db_r)):
                if mode == "reverse_fly":
                    vdir = Vector((sx * math.sin(rad), -0.18 * math.cos(rad), -math.cos(rad) + 0.10 * math.sin(rad))).normalized()
                else:
                    vdir = Vector((sx * math.sin(rad), -0.18 * math.sin(rad), -math.cos(rad))).normalized()
                db.location = sh[s] + vdir * reach
                db.rotation_euler = _ortho_frame((0, 1, 0), vdir)
                R.key_objects([db], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([db_l, db_r, arm])

    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)


def build_overhead_press(spec, scn, arm, col, STUDIO_SRC, OUT):
    """db-ohp, kb-press, barbell-overhead-press, arnold-press, band-overhead-press."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "db_ohp")
    ft, fr, hip0 = _standing_feet(arm, col, feet_x=0.18, feet_y=0.0)

    if mode == "barbell":
        bar = E.make_barbell(col, bar_len=2.0, plate_r=0.18, plate_w=0.042, ez=False)
        ht, hr = _hand_targets(col, {"L": bar, "R": bar})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.30, 0.0, 0.0)
            hr[s].location = (sx * 0.30, 0.0, 0.0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.34, -0.35, 1.32), "R": (-0.34, -0.35, 1.32)})
        for s in "LR":
            R.curl_fingers(arm, s, 66.0, 38.0)
        R.reset_pose_root(arm, hip0)
        bpy.context.view_layer.update()
        sh_z = (arm.matrix_world @ arm.pose.bones["upperarm01.L"].head).z
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, hip0)
            if phase == "bottom":
                bar.location = (0.0, -0.18, sh_z + 0.04)
                R.pose_spine(arm, pitch_deg=-3.0, head_pitch_deg=-6.0)
            else:
                bar.location = (0.0, -0.04, sh_z + 0.56)
                R.pose_spine(arm, pitch_deg=1.0, head_pitch_deg=0.0)
            bar.rotation_euler = (0.0, 0.0, 0.0)
            R.key_objects([bar], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([bar, arm])
    elif mode == "kb_single":
        act = P.get("active_side", "R")
        sup = "L" if act == "R" else "R"
        asx = -1.0 if act == "R" else 1.0
        kb = E.make_kettlebell(col, body_r=0.088)
        ht, hr = _hand_targets(col, {act: kb})
        ht[act].location = (0.0, 0.0, 0.14)
        hr[act].location = (0.0, 0.0, 0.14)
        hr[act].rotation_euler = R.wrist_rot_for_frame(arm, act, (0, 0, 1), (-asx, 0, 0))
        ht[sup].location = (-asx * 0.34, -0.06, 0.96)
        hr[sup].location = (-asx * 0.34, -0.06, 0.96)
        hr[sup].rotation_euler = R.wrist_rot_for_frame(arm, sup, (0, 0, -1), (asx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.34, -0.25, 1.32), "R": (-0.34, -0.25, 1.32)})
        R.curl_fingers(arm, act, 64.0, 36.0)
        R.curl_fingers(arm, sup, 38.0, 22.0)
        R.reset_pose_root(arm, hip0)
        bpy.context.view_layer.update()
        sh_z = (arm.matrix_world @ arm.pose.bones[f"upperarm01.{act}"].head).z
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, hip0)
            if phase == "bottom":
                kb.location = (asx * 0.20, -0.14, sh_z - 0.12)
                kb.rotation_euler = (math.radians(-12.0), math.radians(asx * 16.0), 0.0)
            else:
                kb.location = (asx * 0.18, -0.04, sh_z + 0.42)
                kb.rotation_euler = (math.radians(-8.0), 0.0, 0.0)
            R.key_objects([kb], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([kb, arm])
    else:
        # db_ohp | arnold | band_ohp
        if mode == "band_ohp":
            _, _, handles, _ = E.make_underfoot_band_rig(col, foot_span_x=0.34, foot_y=0.0)
            eq_l, eq_r = handles["L"], handles["R"]
        else:
            eq_l = E.make_dumbbell(col, "L", axis="X")
            eq_r = E.make_dumbbell(col, "R", axis="X")
        ht, hr = _hand_targets(col, {"L": eq_l, "R": eq_r})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (0, 0, 0)
            hr[s].location = (0, 0, 0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.36, -0.25, 1.32), "R": (-0.36, -0.25, 1.32)})
        for s in "LR":
            R.curl_fingers(arm, s, 64.0, 36.0)
        R.reset_pose_root(arm, hip0)
        bpy.context.view_layer.update()
        sh_z = (arm.matrix_world @ arm.pose.bones["upperarm01.L"].head).z

        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            R.reset_pose_root(arm, hip0)
            for s, sx, eq in (("L", 1.0, eq_l), ("R", -1.0, eq_r)):
                if mode == "arnold":
                    if phase == "bottom":
                        eq.location = (sx * 0.14, -0.24, sh_z + 0.04)
                        # Tenyér az arc felé (+Y), hüvelykujj kifelé (+X/-X) -> Z 180 fokos rotáció
                        eq.rotation_euler = (0.0, 0.0, math.radians(sx * 165.0))
                    elif phase == "mid":
                        eq.location = (sx * 0.25, -0.14, sh_z + 0.28)
                        eq.rotation_euler = (0.0, 0.0, math.radians(sx * 75.0))
                    else:
                        eq.location = (sx * 0.22, -0.05, sh_z + 0.56)
                        eq.rotation_euler = (0.0, 0.0, math.radians(-sx * 8.0))
                else:
                    if phase == "bottom":
                        eq.location = (sx * 0.28, -0.10, sh_z + 0.04)
                        eq.rotation_euler = (0.0, 0.0, math.radians(-sx * 14.0))
                    else:
                        eq.location = (sx * 0.20, -0.04, sh_z + 0.56)
                        eq.rotation_euler = (0.0, 0.0, math.radians(-sx * 6.0))
                R.key_objects([eq], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([eq_l, eq_r, arm])

    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)


def build_bench_press(spec, scn, arm, col, STUDIO_SRC, OUT):
    """db-bench-press, incline-db-press, single-arm-db-press, single-arm-incline-press,
    close-grip-bench, incline-bench-press, bench-press, db-floor-press, barbell-floor-press."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "db_flat")  # db_flat | db_incline | db_single_flat | db_single_inc | bar_flat | bar_incline | db_floor | bar_floor
    inc_deg = 32.0 if "incline" in mode or "inc" in mode else 0.0
    is_floor = "floor" in mode
    is_bar = "bar" in mode
    is_single = "single" in mode

    if not is_floor:
        E.make_bench(col, seat_z=0.45, length=1.24, width=0.30, incline_deg=inc_deg, axis="Y")
        if is_bar:
            E.make_rack(col, width=1.18, height=1.85, jhook_z=1.08, y=0.14)
        ft, fr, _ = _standing_feet(arm, col, feet_x=0.22, feet_y=-0.92 if inc_deg == 0 else -0.68)
    else:
        ft, fr, _ = _standing_feet(arm, col, feet_x=0.22, feet_y=-0.95)

    if is_bar:
        eq_main = E.make_barbell(col, bar_len=2.0, plate_r=0.20, plate_w=0.045, ez=False)
        grip_x = P.get("grip_half_x", 0.18 if "close" in ex_id else 0.34)
        ht, hr = _hand_targets(col, {"L": eq_main, "R": eq_main})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * grip_x, 0.0, 0.0)
            hr[s].location = (sx * grip_x, 0.0, 0.0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, 1), (-sx, 0, 0))
        eq_objs = [eq_main]
    elif is_single:
        eq_r = E.make_dumbbell(col, "R", axis="X")
        ht, hr = _hand_targets(col, {"R": eq_r})
        ht["R"].location = (0, 0, 0)
        hr["R"].location = (0, 0, 0)
        hr["R"].rotation_euler = R.wrist_rot_for_frame(arm, "R", (0, 0, 1), (1, 0, 0))
        # Bal kéz stabilizál a csípőn / oldalán
        ht["L"].location = (0.28, -0.30, 0.56 if not inc_deg else 0.64)
        hr["L"].location = ht["L"].location
        hr["L"].rotation_euler = R.wrist_rot_for_frame(arm, "L", (0, -1, 0), (0, 0, 1))
        eq_objs = [eq_r]
    else:
        eq_l = E.make_dumbbell(col, "L", axis="X")
        eq_r = E.make_dumbbell(col, "R", axis="X")
        ht, hr = _hand_targets(col, {"L": eq_l, "R": eq_r})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (0, 0, 0)
            hr[s].location = (0, 0, 0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, 1), (-sx, 0, 0))
        eq_objs = [eq_l, eq_r]

    R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.48, -0.25, 0.18 if is_floor else 0.50), "R": (-0.48, -0.25, 0.18 if is_floor else 0.50)})
    for s in "LR":
        R.curl_fingers(arm, s, 66.0 if (not is_single or s == "R") else 24.0, 36.0)

    def pose_body():
        if is_floor:
            R.reset_pose_root(arm, (0.0, -0.35, 0.12), pitch_deg=-90.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -48.0)
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "Z", sx * 10.0)
        elif inc_deg > 1.0:
            R.reset_pose_root(arm, (0.0, -0.26, 0.52), pitch_deg=-(90.0 - inc_deg))
            for s, sx in (("L", 1.0), ("R", -1.0)):
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -22.0)
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "Z", sx * 12.0)
        else:
            R.reset_pose_root(arm, (0.0, -0.34, 0.54), pitch_deg=-90.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -48.0)
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "Z", sx * 10.0)

    pose_body()
    bpy.context.view_layer.update()
    sh_l = (arm.matrix_world @ arm.pose.bones["upperarm01.L"].head).copy()
    sh_r = (arm.matrix_world @ arm.pose.bones["upperarm01.R"].head).copy()
    sh_mid = (sh_l + sh_r) * 0.5
    press_dir = Vector((0.0, -math.sin(math.radians(inc_deg)), math.cos(math.radians(inc_deg)))).normalized()
    # Földön nyomásnál a felkar a talajig (0.08m) süllyed, padon a mellkas szintjéig (0.20m)
    bot_d = 0.22 if not is_floor else 0.24
    top_d = 0.56 if not is_floor else 0.54

    for frame, phase in P["phases"]:
        scn.frame_set(frame)
        pose_body()
        d = top_d if phase == "top" else bot_d
        if is_bar:
            eq_main.location = sh_mid + press_dir * d + Vector((0.0, -0.04, 0.0))
            eq_main.rotation_euler = (math.radians(-inc_deg), 0.0, 0.0)
            R.key_objects([eq_main], frame)
        elif is_single:
            lat = -0.22 if phase == "bottom" else -0.14
            eq_r.location = Vector((lat, sh_r.y - 0.04, sh_r.z)) + press_dir * d
            eq_r.rotation_euler = (math.radians(-inc_deg), 0.0, 0.0)
            R.key_objects([eq_r], frame)
        else:
            lat = 0.25 if phase == "bottom" else 0.16
            for s, sx, db in (("L", 1.0, eq_l), ("R", -1.0, eq_r)):
                db.location = Vector((sx * lat, sh_mid.y - 0.04, sh_mid.z)) + press_dir * d
                db.rotation_euler = (math.radians(-inc_deg), 0.0, math.radians(-sx * 8.0))
                R.key_objects([db], frame)
        R.key_arm_pose(arm, frame)

    R.smooth_curves(eq_objs + [arm])
    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)


def build_row(spec, scn, arm, col, STUDIO_SRC, OUT):
    """barbell-row, pendlay-row, kb-row, chest-supported-db-row, one-arm-row, t-bar-row, inverted-row."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "barbell")  # barbell | pendlay | kb | chest_supported | one_arm | t_bar | inverted

    if mode == "inverted":
        E.make_pullup_rig(col, bar_z=0.92, width=1.18, y=-0.10)
        bar_loc = Vector((0.0, -0.10, 0.92))
        ft, fr, _ = _standing_feet(arm, col, feet_x=0.16, feet_y=-0.95)
        ht, hr = _hand_targets(col)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.26, -0.10, 0.92)
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.40, -0.20, 0.45), "R": (-0.40, -0.20, 0.45)})
        for s in "LR":
            R.curl_fingers(arm, s, 66.0, 38.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            if phase == "bottom":
                R.reset_pose_root(arm, (0.0, -0.38, 0.24), pitch_deg=-108.0)
            else:
                R.reset_pose_root(arm, (0.0, -0.34, 0.62), pitch_deg=-124.0)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([arm])
    elif mode == "t_bar":
        _, pivot, handle = E.make_landmine_rig(col, pivot_loc=(0.0, 1.38, 0.05), bar_len=2.15)
        ft, fr, _ = _standing_feet(arm, col, feet_x=0.22, feet_y=-0.56)
        ht, hr = _hand_targets(col, {"L": handle, "R": handle})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.11, 0.0, 0.05)
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, 1), (0, 1, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.34, 0.30, 1.15), "R": (-0.34, 0.30, 1.15)})
        for s in "LR":
            R.curl_fingers(arm, s, 66.0, 38.0)

        def pose_tbar():
            R.reset_pose_root(arm, (0.0, -0.38, 0.86), pitch_deg=44.0)
            for s in "LR":
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -24.0)
            R.pose_spine(arm, pitch_deg=4.0, head_pitch_deg=-16.0)

        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            pose_tbar()
            # Hátsó forgáspont fix, kar/rúd egyetlen függőleges köríven emelkedik!
            ang_deg = P.get("bar_top_deg", -22.0) if phase == "top" else P.get("bar_bottom_deg", -10.5)
            pivot.rotation_euler = (math.radians(ang_deg), 0.0, 0.0)
            R.key_objects([pivot], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([pivot, arm])
    elif mode == "chest_supported":
        E.make_bench(col, seat_z=0.45, length=1.20, width=0.30, incline_deg=34.0, axis="Y")
        db_l = E.make_dumbbell(col, "L", axis="Y")
        db_r = E.make_dumbbell(col, "R", axis="Y")
        ft, fr, _ = _standing_feet(arm, col, feet_x=0.22, feet_y=-0.65)
        ht, hr = _hand_targets(col, {"L": db_l, "R": db_r})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (0, 0, 0)
            hr[s].location = (0, 0, 0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, 1, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.40, 0.42, 0.90), "R": (-0.40, 0.42, 0.90)})
        for s in "LR":
            R.curl_fingers(arm, s, 64.0, 36.0)

        def pose_prone_inc():
            R.reset_pose_root(arm, (0.0, -0.34, 0.56), pitch_deg=56.0)
            for s in "LR":
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -28.0)

        pose_prone_inc()
        bpy.context.view_layer.update()
        sh = {s: (arm.matrix_world @ arm.pose.bones[f"upperarm01.{s}"].head).copy() for s in "LR"}
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            pose_prone_inc()
            for s, sx, db in (("L", 1.0, db_l), ("R", -1.0, db_r)):
                if phase == "bottom":
                    db.location = (sh[s].x + sx * 0.04, sh[s].y - 0.06, 0.34)
                else:
                    db.location = (sh[s].x + sx * 0.08, sh[s].y + 0.16, 0.72)
                db.rotation_euler = (0, 0, 0)
                R.key_objects([db], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([db_l, db_r, arm])
    elif mode == "one_arm":
        act = P.get("active_side", "R")
        sup = "L" if act == "R" else "R"
        asx = -1.0 if act == "R" else 1.0
        E.make_bench(col, loc=(-asx * 0.18, -0.15, 0.0), seat_z=0.45, length=1.18, width=0.30, incline_deg=0.0, axis="Y")
        db = E.make_dumbbell(col, act, axis="Y")
        ft, fr, _ = _standing_feet(arm, col, feet_x=0.22, feet_y=0.28)
        ht, hr = _hand_targets(col, {act: db})
        ht[act].location = (0, 0, 0)
        hr[act].location = (0, 0, 0)
        hr[act].rotation_euler = R.wrist_rot_for_frame(arm, act, (-asx, 0, 0), (0, 1, 0))
        ht[sup].location = (-asx * 0.16, -0.34, 0.46)
        hr[sup].location = ht[sup].location
        hr[sup].rotation_euler = R.wrist_rot_for_frame(arm, sup, (0, -1, 0), (asx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={act: (asx * 0.36, 0.38, 1.02), sup: (-asx * 0.25, 0.30, 0.85)})
        R.curl_fingers(arm, act, 66.0, 36.0)
        R.curl_fingers(arm, sup, 18.0, 14.0)

        def pose_oar():
            R.reset_pose_root(arm, (0.04, 0.14, 0.84), pitch_deg=68.0)
            for s in "LR":
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -18.0)
            R.pose_spine(arm, head_pitch_deg=-18.0)

        pose_oar()
        bpy.context.view_layer.update()
        sh_a = (arm.matrix_world @ arm.pose.bones[f"upperarm01.{act}"].head).copy()
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            pose_oar()
            if phase == "bottom":
                db.location = (sh_a.x + asx * 0.04, sh_a.y - 0.04, 0.26)
            else:
                db.location = (sh_a.x + asx * 0.08, sh_a.y + 0.16, 0.72)
            db.rotation_euler = (0, 0, 0)
            R.key_objects([db], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([db, arm])
    elif mode == "kb":
        kb = E.make_kettlebell(col, body_r=0.09)
        act = P.get("active_side", "R")
        sup = "L" if act == "R" else "R"
        asx = -1.0 if act == "R" else 1.0
        ft, fr, _ = _standing_feet(arm, col, feet_x=0.22, feet_y=0.14)
        ht, hr = _hand_targets(col, {act: kb})
        ht[act].location = (0, 0, 0.16)
        hr[act].location = (0, 0, 0.16)
        hr[act].rotation_euler = R.wrist_rot_for_frame(arm, act, (-asx, 0, 0), (0, 1, 0))
        ht[sup].location = (-asx * 0.24, -0.22, 0.60)
        hr[sup].location = ht[sup].location
        hr[sup].rotation_euler = R.wrist_rot_for_frame(arm, sup, (0, -1, 0), (asx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={act: (asx * 0.36, 0.38, 1.05), sup: (-asx * 0.28, 0.20, 0.85)})
        R.curl_fingers(arm, act, 64.0, 36.0)

        def pose_kbr():
            R.reset_pose_root(arm, (0.0, 0.10, 0.84), pitch_deg=56.0)
            for s in "LR":
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -22.0)

        pose_kbr()
        bpy.context.view_layer.update()
        sh_a = (arm.matrix_world @ arm.pose.bones[f"upperarm01.{act}"].head).copy()
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            pose_kbr()
            kb.location = (sh_a.x + asx * 0.04, sh_a.y + (0.14 if phase == "top" else -0.02), (0.64 if phase == "top" else 0.22))
            kb.rotation_euler = (0, 0, 0)
            R.key_objects([kb], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([kb, arm])
    else:
        # barbell | pendlay
        plate_r = 0.20
        bar = E.make_barbell(col, bar_len=2.0, plate_r=plate_r, plate_w=0.045, ez=False)
        ft, fr, _ = _standing_feet(arm, col, feet_x=0.18, feet_y=0.06)
        ht, hr = _hand_targets(col, {"L": bar, "R": bar})
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.32, 0.0, 0.0)
            hr[s].location = (sx * 0.32, 0.0, 0.0)
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, 0, -1), (-sx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.36, 0.35, 1.08), "R": (-0.36, 0.35, 1.08)})
        for s in "LR":
            R.curl_fingers(arm, s, 66.0, 38.0)
        lean = 78.0 if mode == "pendlay" else 54.0

        def pose_br():
            R.reset_pose_root(arm, (0.0, 0.14, 0.84), pitch_deg=lean)
            for s in "LR":
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -22.0)
            R.pose_spine(arm, head_pitch_deg=-18.0)

        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            pose_br()
            if phase == "bottom":
                bar.location = (0.0, -0.22, plate_r if mode == "pendlay" else 0.34)
            else:
                bar.location = (0.0, -0.14, 0.68 if mode == "pendlay" else 0.72)
            bar.rotation_euler = (0, 0, 0)
            R.key_objects([bar], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([bar, arm])

    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)


def build_dip(spec, scn, arm, col, STUDIO_SRC, OUT):
    """dip (parallel bars) és bench-dip."""
    P = spec["params"]
    ex_id = spec["exercise_id"]
    mode = P.get("mode", "parallel")

    if mode == "bench":
        E.make_bench(col, loc=(0.0, 0.25, 0.0), seat_z=0.45, length=1.18, width=0.30, incline_deg=0.0, axis="X")
        ft, fr, _ = _standing_feet(arm, col, feet_x=0.14, feet_y=-0.76)
        ht, hr = _hand_targets(col)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.22, 0.10, 0.455)
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (0, -1, 0), (-sx, 0, 0))
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.24, 0.45, 0.75), "R": (-0.24, 0.45, 0.75)})
        for s in "LR":
            R.curl_fingers(arm, s, 32.0, 20.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            hip_z = 0.46 if phase == "top" else 0.24
            R.reset_pose_root(arm, (0.0, -0.08, hip_z), pitch_deg=-8.0)
            for s in "LR":
                R.rotate_world(arm, arm.pose.bones[f"upperleg01.{s}"], "X", -74.0 if phase == "top" else -86.0)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([arm])
    else:
        E.make_dip_bars(col, width=0.56, bar_z=1.18, bar_len=0.90, y=0.0)
        ht, hr = _hand_targets(col)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ht[s].location = (sx * 0.28, -0.04, 1.18)
            hr[s].location = ht[s].location
            hr[s].rotation_euler = R.wrist_rot_for_frame(arm, s, (-sx, 0, 0), (0, -1, 0))
        ft = {s: R.make_empty(col, f"CT_Foot.{s}", (sx * 0.12, 0.18, 0.42)) for s, sx in (("L", 1.0), ("R", -1.0))}
        fr = {s: R.make_empty(col, f"CT_FootRot.{s}", (sx * 0.12, 0.18, 0.42), size=0.025) for s, sx in (("L", 1.0), ("R", -1.0))}
        for s in "LR":
            fr[s].rotation_euler = (math.radians(-30.0), 0.0, 0.0)
        R.setup_limb_ik(arm, col, ht, hr, ft, fr, elbow_poles={"L": (0.34, 0.45, 1.12), "R": (-0.34, 0.45, 1.12)})
        for s in "LR":
            R.curl_fingers(arm, s, 66.0, 38.0)
        for frame, phase in P["phases"]:
            scn.frame_set(frame)
            hip_z = 0.88 if phase == "top" else 0.62
            R.reset_pose_root(arm, (0.0, -0.02, hip_z), pitch_deg=14.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                ft[s].location = (sx * 0.12, 0.22, 0.46 if phase == "top" else 0.26)
                fr[s].location = ft[s].location
            R.key_objects([ft["L"], ft["R"], fr["L"], fr["R"]], frame)
            R.key_arm_pose(arm, frame)
        R.smooth_curves([ft["L"], ft["R"], arm])

    cam_cfg = spec["camera"]
    R.setup_camera(scn, col, cam_cfg["location"], cam_cfg["aim"], cam_cfg.get("lens_mm", 44))
    R.save_scene(scn, ex_id, P, OUT)
