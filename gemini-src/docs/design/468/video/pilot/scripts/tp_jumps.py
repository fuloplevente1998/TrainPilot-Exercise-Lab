"""Ugrások jól olvasható kétlábas elrugaszkodással és érkezéssel."""

import math

from mathutils import Vector

import tp_limbs
from tp_pose_targets import joint_position


def build_box_jump(rig, props, spec):
    frames = int(spec["params"].get("frames", 108))
    rig.scn.frame_end = frames
    box_center_y = -0.62
    box_height = 0.45
    props.build_plyo_box(loc=(0.0, box_center_y, 0.0), size_xyz=(0.68, 0.54, box_height))
    rig.curl_fingers(deg=15.0, thumb_deg=15.0)

    ground_y = 0.04
    top_y = -0.55
    # (kocka 108-as időalapon, csípő x/y/z, törzsdőlés, karlendítés,
    #  bal és jobb boka: Y, talp felület fölötti magassága).
    ground = (ground_y, 0.0)
    top = (top_y, box_height)
    standing = (0.0, ground_y, 0.96, 3.0, 0.0, ground, ground)
    poses = (
        (1, *standing),
        (11, 0.0, ground_y + 0.13, 0.73, 28.0, -0.45, ground, ground),
        (16, 0.0, ground_y - 0.02, 0.96, 8.0, 0.65, ground, ground),
        (21, 0.0, -0.14, 1.24, 10.0, 1.0, (ground_y - 0.018, 0.39), (ground_y - 0.018, 0.39)),
        (26, 0.0, -0.40, 1.40, 10.0, 0.90, (-0.39, 0.59), (-0.39, 0.59)),
        (34, 0.0, top_y + 0.03, 1.34, 14.0, 0.45, top, top),
        (43, 0.0, top_y + 0.12, 1.18, 30.0, 0.35, top, top),
        (54, 0.0, top_y, 1.39, 3.0, 0.0, top, top),
        (59, 0.0, top_y, 1.39, 3.0, 0.0, top, top),
        (65, 0.09, top_y + 0.05, 1.31, 10.0, 0.25, top, (-0.26, 0.50)),
        (72, 0.06, -0.35, 1.20, 13.0, 0.30, top, (ground_y + 0.04, 0.35)),
        (79, -0.06, -0.14, 1.00, 13.0, 0.25, top, ground),
        (86, -0.09, ground_y, 0.97, 8.0, 0.20, (-0.10, 0.51), ground),
        (93, -0.06, ground_y, 0.96, 6.0, 0.12, (ground_y, 0.24), ground),
        (101, *standing),
    )

    toes = {s: Vector((sx * 0.15, -1.0, 0.0)).normalized()
            for s, sx in (("L", 1.0), ("R", -1.0))}
    phase_scale = (frames - 1) / 107.0
    for f, hip_x, hip_y, hip_z, pitch, arm, left, right in poses:
        frame = 1 + round((f - 1) * phase_scale)
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((hip_x, hip_y, hip_z), pitch_deg=pitch)
        rig.pose_spine_and_head(head_pitch_deg=-pitch * 0.45)
        for s, sx, (y, z) in (("L", 1.0, left), ("R", -1.0, right)):
            rig.foot_t[s].location = (sx * 0.18, y, rig.ankle_rest_z + z)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, toes[s], (0.0, 0.0, 1.0))
            rig.ground_foot(s, surface_z=z)
            rig.pole[f"knee.{s}"].location = (sx * 0.22, y - 0.85, z + 0.44)
            shoulder = joint_position(rig, "upperarm01", s)
            rig.hand_t[s].location = shoulder + Vector((sx * 0.085, -0.36 * arm, -0.44 + 0.30 * max(0.0, arm)))
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -0.8, -0.6), (sx, 0.0, 0.0))
            rig.pole[f"elbow.{s}"].location = (hip_x + sx * 0.32, hip_y + 0.28, hip_z + 0.23)
        tp_limbs.keyframe_tracked(rig, frame, direction=toes)

    rig.keyframe_all(frames + 1)
    rig.smooth_fcurves()
    rig.setup_camera(default_loc=(2.65, 1.5, 1.45), default_aim=(0.0, -0.30, 0.91), default_lens=41)
    return []


def build_jumping_jacks(rig, props, spec):
    frames = int(spec["params"].get("frames", 48))
    rig.scn.frame_end = frames
    rig.curl_fingers(deg=12.0, thumb_deg=15.0)

    # Két szökdelés: zártból terpeszbe, majd terpeszből zártba.
    # (fázis, nyitás, talp-emelés, csípő-emelés az álló pózhoz képest).
    poses = (
        (0.00, 0.0, 0.00, 0.00),
        (0.10, 0.0, 0.00, -0.07),
        (0.17, 0.0, 0.00, 0.00),
        (0.25, 0.5, 0.10, 0.08),
        (0.34, 1.0, 0.00, -0.015),
        (0.42, 1.0, 0.00, -0.10),
        (0.50, 1.0, 0.00, -0.07),
        (0.61, 1.0, 0.00, -0.015),
        (0.69, 0.5, 0.10, 0.08),
        (0.78, 0.0, 0.00, 0.00),
        (0.85, 0.0, 0.00, -0.07),
        (0.95, 0.0, 0.00, 0.00),
    )
    for phase, spread, lift, hip_lift in poses:
        frame = 1 + round((frames - 1) * phase)
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.02, 0.96 + hip_lift), pitch_deg=3.0 - 50.0 * min(hip_lift, 0.0))
        rig.pose_spine_and_head()

        angle = math.radians(10.0 + 152.0 * spread)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            toe = Vector((sx * (0.06 + 0.14 * spread), -1.0, 0.0)).normalized()
            width = 0.14 + 0.24 * spread
            rig.foot_t[s].location = (sx * width, 0.0, rig.ankle_rest_z + lift)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, toe, (0.0, 0.0, 1.0))
            rig.ground_foot(s, surface_z=lift)
            rig.pole[f"knee.{s}"].location = (sx * (width + 0.12), -0.70, 0.48 + lift)
            side_up = Vector((sx * math.sin(angle), 0.0, -math.cos(angle)))
            shoulder = joint_position(rig, "upperarm01", s)
            rig.hand_t[s].location = shoulder + 0.44 * side_up + Vector((0.0, -0.07, 0.0))
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, side_up, (0.0, 1.0, 0.0))
            rig.pole[f"elbow.{s}"].location = shoulder + 0.28 * side_up + Vector((0.0, 0.34, 0.0))
        tp_limbs.keyframe_tracked(rig, frame)

    rig.keyframe_all(frames + 1)
    rig.smooth_fcurves()
    rig.setup_camera(default_loc=(1.1, -3.2, 1.40), default_aim=(0.0, 0.0, 0.98), default_lens=41)
    return []
