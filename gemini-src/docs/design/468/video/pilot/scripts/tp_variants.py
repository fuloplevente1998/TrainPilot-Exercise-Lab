"""Mozaik a katalógusban eltérő erőgyakorlatokhoz és támaszokhoz."""
import math

from mathutils import Vector

from tp_floor_support import curl_symmetric
from tp_limbs import keyframe_tracked
from tp_pose_targets import joint_position
from tp_templates import _lerp, _rep_timeline

SIDES = (("L", 1.0), ("R", -1.0))


def _flat_stance(rig, half_width):
    for side, sign in SIDES:
        rig.foot_t[side].location = (sign * half_width, 0.0, rig.ankle_rest_z)
        rig.foot_t[side].rotation_euler = rig.foot_euler_for_dirs(
            side, (sign * 0.10, -1.0, 0.0), (0.0, 0.0, 1.0)
        )
        rig.pole[f"knee.{side}"].location = (sign * half_width, -0.85, 0.50)


def _finish(rig, extra, camera, aim, lens):
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=camera, default_aim=aim, default_lens=lens)
    return extra


def build_pendlay(rig, props, spec):
    """Vízszintes törzsű evezés, minden ismétlésben letett tárcsákkal."""
    params = spec["params"]
    plate_radius = 0.215
    bar = props.build_barbell("EQ_Barbell", plate_radius=plate_radius)
    rig.hold(bar)
    curl_symmetric(rig, deg=56.0, thumb_deg=34.0)
    _flat_stance(rig, 0.175)

    for frame, u, _ in _rep_timeline(params):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.18, 0.77), pitch_deg=81.0)
        rig.pose_spine_and_head(head_pitch_deg=-28.0, scap_retract_deg=6.0 * u)
        # A tárcsa sugara megszabja a rúd legalacsonyabb magasságát.
        bar.location = (0.0, _lerp(-0.355, -0.245, u), _lerp(plate_radius, 0.633, u))
        elbows = {}
        for side, sign in SIDES:
            rig.hand_t[side].location = (sign * 0.29, bar.location.y, bar.location.z)
            rig.hand_rot[side].rotation_euler = rig.wrist_euler_for_dirs(
                side, (0.0, -0.12 - 1.0 * u, -1.0), (0.0, -1.0, 1.0 * u)
            )
            rig.pole[f"elbow.{side}"].location = (sign * 0.43, 0.30, 0.94)
            elbows[side] = (sign * 0.25, 1.0, 0.40)
        keyframe_tracked(rig, frame, [bar], elbows=elbows)
    return _finish(rig, [bar], (2.60, -1.55, 1.26), (0.0, -0.12, 0.60), 38)


def build_barbell_hinge(rig, props, spec):
    """A merevlábas változat hosszabb térddel és mélyebb csípődöntéssel dolgozik."""
    params = spec["params"]
    stiff = params["subvariant"] == "stiff_leg"
    bar = props.build_barbell("EQ_Barbell", plate_radius=0.19)
    rig.hold(bar)
    curl_symmetric(rig, deg=56.0, thumb_deg=34.0)
    _flat_stance(rig, 0.16)

    for frame, u, _ in _rep_timeline(params):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        pitch = _lerp(3.0, 82.0 if stiff else 59.0, u)
        hip_y = _lerp(0.0, 0.31 if stiff else 0.245, u)
        rig.set_root_transform((0.0, hip_y, 0.95), pitch_deg=pitch)
        # A csípő íve megtartja a két változathoz tartozó külön térdhajlítást.
        hip = joint_position(rig, "upperleg01", "L")
        ankle = rig.foot_t["L"].location
        reach_ratio = _lerp(0.981, 0.981 if stiff else 0.944, u)
        distance = reach_ratio * rig.reach["foot", "L"]
        horizontal_sq = (hip.x - ankle.x)**2 + (hip.y - ankle.y)**2
        hip_z = 0.95 + ankle.z + math.sqrt(distance**2 - horizontal_sq) - hip.z
        rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=pitch)
        rig.pose_spine_and_head(head_pitch_deg=-0.26 * pitch)

        shoulder = joint_position(rig, "upperarm01", "L")
        for side, sign in SIDES:
            rotation = rig.wrist_euler_for_dirs(side, (0.0, -0.19, -1.0), (0.0, -1.0, 0.0))
            arm_length = 0.974 * rig.reach["hand", side]
            # A rúd az egész ismétlésben hosszú karon függ, és a sípcsont előtt halad.
            wrist = shoulder + Vector((0.045, -0.105, -math.sqrt(arm_length**2 - 0.045**2 - 0.105**2)))
            grip = wrist + rotation.to_matrix() @ rig.palm_off[side]
            bar.location = (0.0, grip.y, grip.z)
            rig.hand_t[side].location = (sign * grip.x, grip.y, grip.z)
            rig.hand_rot[side].rotation_euler = rotation
            rig.pole[f"elbow.{side}"].location = (sign * 0.30, shoulder.y + 0.40, shoulder.z - 0.20)
        keyframe_tracked(rig, frame, [bar])
    return _finish(rig, [bar], (2.9, -1.55, 1.35), (0.0, -0.05, 0.87), 42)


def build_dip(rig, props, spec):
    """Fix párhuzamos korláton, lefelé nyúló karból kontrollált ereszkedés."""
    params = spec["params"]
    bar_z = 1.22
    props.build_dip_station(bar_z=bar_z, width=0.58)
    curl_symmetric(rig, deg=57.0, thumb_deg=38.0)

    for frame, u, _ in _rep_timeline(params):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        z = _lerp(1.202, 0.980, u)
        rig.set_root_transform((0.0, _lerp(-0.015, 0.02, u), z), pitch_deg=_lerp(4.0, 14.0, u))
        rig.pose_spine_and_head(head_pitch_deg=-2.0 * u)
        for side, sign in SIDES:
            rig.hand_t[side].location = (sign * 0.29, -0.185, bar_z)
            rig.hand_rot[side].rotation_euler = rig.wrist_euler_for_dirs(
                side, (0.0, -0.55, -0.835), (sign, 0.0, 0.0)
            )
            rig.pole[f"elbow.{side}"].location = (sign * 0.33, 0.36, 1.29)
            rig.foot_t[side].location = (sign * 0.12, 0.21, z - 0.65)
            rig.foot_t[side].rotation_euler = rig.foot_euler_for_dirs(
                side, (0.0, -0.75, -0.66), (0.0, -0.66, 0.75)
            )
            rig.pole[f"knee.{side}"].location = (sign * 0.13, -0.65, z - 0.43)
        keyframe_tracked(rig, frame, elbows={side: (sign * 0.17, 1.0, 0.30) for side, sign in SIDES})
    return _finish(rig, [], (2.9, -1.85, 1.52), (0.0, -0.05, 1.00), 42)


def build_hanging_leg_raise(rig, props, spec):
    """A boka a csípő körül fordul, közel állandóan hosszú térddel."""
    params = spec["params"]
    bar_z = 2.12
    props.build_rack_and_bar(bar_z=bar_z, width=1.18, y_pos=0.0)
    curl_symmetric(rig, deg=64.0, thumb_deg=44.0)

    for frame, u, _ in _rep_timeline(params):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.01, 1.13), pitch_deg=-6.0 * u)
        rig.pose_spine_and_head(head_pitch_deg=3.0 * u)
        angle = math.radians(_lerp(-5.0, 94.0, u))
        leg_dir = Vector((0.0, -math.sin(angle), -math.cos(angle)))
        knee_dir = Vector((0.0, -math.cos(angle), math.sin(angle)))
        for side, sign in SIDES:
            rig.hand_t[side].location = (sign * 0.38, 0.0, bar_z)
            rig.hand_rot[side].rotation_euler = rig.wrist_euler_for_dirs(
                side, (0.0, 0.0, 1.0), (0.0, -1.0, 0.0)
            )
            rig.pole[f"elbow.{side}"].location = (sign * 0.43, 0.20, 1.83)
            hip = joint_position(rig, "upperleg01", side)
            rig.foot_t[side].location = hip + leg_dir * (0.978 * rig.reach["foot", side])
            rig.pole[f"knee.{side}"].location = hip + 0.39 * leg_dir + 0.65 * knee_dir
            rig.foot_t[side].rotation_euler = rig.foot_euler_for_dirs(
                side, 0.86 * leg_dir + 0.50 * knee_dir, knee_dir
            )
        keyframe_tracked(rig, frame, direction=knee_dir)
    return _finish(rig, [], (2.1, -2.35, 1.49), (0.0, -0.15, 1.18), 42)
