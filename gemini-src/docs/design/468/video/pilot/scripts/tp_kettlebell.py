"""Kettlebell-sablonok az edzői átnézés 4. csomagjához."""

import math

from mathutils import Matrix, Vector

import tp_limbs
from tp_floor_support import curl_symmetric
from tp_hand_pose import curl_bar_grip
from tp_pose_targets import joint_position
from tp_squat import BOTTOM, TURN
from tp_templates import _lerp, _rep_timeline

SIDES = (("L", 1.0), ("R", -1.0))
UP = Vector((0.0, 0.0, 1.0))
TOP_BAR_GRIP_HALF_WIDTH = 0.044


def _stance(rig, width, degrees):
    angle = math.radians(degrees)
    for side, sign in SIDES:
        toe = Vector((sign * math.sin(angle), -math.cos(angle), 0.0))
        rig.foot_t[side].location = (sign * width, 0.0, rig.ankle_rest_z)
        rig.foot_t[side].rotation_euler = rig.foot_euler_for_dirs(side, toe, UP)
        rig.pole[f"knee.{side}"].location = (sign * width + toe.x * 0.8, toe.y * 0.8, 0.46)


def _hand(rig, side, grip, finger, back, elbow):
    rig.hand_t[side].location = grip
    rig.hand_rot[side].rotation_euler = rig.wrist_euler_for_dirs(side, finger, back)
    rig.pole[f"elbow.{side}"].location = elbow


def _free_right_hand(rig):
    shoulder = joint_position(rig, "upperarm01", "R")
    _hand(rig, "R", shoulder + Vector((-0.15, -0.02, -0.48)),
          (0.0, 0.0, -1.0), (-1.0, 0.0, 0.0), shoulder + Vector((-0.14, 0.17, -0.22)))


def _rack_bell(rig, props, name):
    # A fogás a CT_HandRot követője, a golyó átfordulása külön forgatás. A markolat és a golyó
    # a közvetlen gyermek teljes hierarchiájában marad a kézhez rendelt, ellenőrzött eszköz.
    pivot = rig.empty("GripPivot.Kettlebell", parent=rig.hand_rot["L"], size=0.025)
    props.build_kettlebell(name, parent=pivot)
    return pivot


def _rack_rotation(rig, pivot, angle):
    # A markolat keresztirányú tengelye marad a fogásban. Húzáskor lóg a golyó;
    # rackben az ujjak mögé, a kézhát–alkar oldalára kerül.
    handle_axis = rig.grip_rot_kb["L"].to_matrix().col[0].copy()
    finger = rig.finger_local["L"]
    back = -rig.palm_local["L"]
    toward_ball = finger * math.cos(angle) + back * math.sin(angle)
    local_z = -toward_ball.normalized()
    local_y = local_z.cross(handle_axis).normalized()
    pivot.rotation_euler = Matrix((handle_axis, local_y, local_z)).transposed().to_euler(
        "XYZ", pivot.rotation_euler
    )


def _finish(rig, extra, location, aim, lens=42):
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=location, default_aim=aim, default_lens=lens)
    return extra


def build_press(rig, props, spec):
    pivot = _rack_bell(rig, props, "EQ_Kettlebell.L")
    curl_symmetric(rig, deg=56.0, thumb_deg=39.0)
    _stance(rig, 0.17, 7.0)
    rack_angle = math.radians(113.0)
    for frame, u, _ in _rep_timeline(spec["params"]):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.0, 0.96), pitch_deg=1.0)
        rig.pose_spine_and_head(spine_pitch_deg=-3.0, head_pitch_deg=4.0)
        grip = Vector((_lerp(0.27, 0.21, u), _lerp(-0.15, -0.055, u), _lerp(1.48, 1.98, u)))
        back = Vector((-0.94, _lerp(-0.34, -0.15, u), 0.0))
        _hand(rig, "L", grip, (0.0, 0.0, 1.0), back,
              (0.36, -0.13, _lerp(1.23, 1.67, u)))
        _free_right_hand(rig)
        _rack_rotation(rig, pivot, rack_angle)
        rig.keyframe_all(frame, [pivot])
    return _finish(rig, [pivot], (2.1, -2.35, 1.38), (0.0, 0.0, 1.10))


def _ballistic_timeline(params):
    # A súly mindkét irányban folyamatosan halad, a felfelé tartó szakasz rövidebb.
    frames = int(params["frames"])
    for frame in range(1, frames + 1, 3):
        phase = (frame - 1) / frames
        travel = min(phase / 0.4, (1.0 - phase) / 0.6)
        yield frame, (1.0 - math.cos(math.pi * travel)) / 2.0
    yield frames + 1, 0.0


def build_clean(rig, props, spec):
    pivot = _rack_bell(rig, props, "EQ_Kettlebell.C")
    curl_symmetric(rig, deg=56.0, thumb_deg=39.0)
    _stance(rig, 0.23, 12.0)
    params = spec["params"]
    for frame, u, _ in _rep_timeline(params):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        extend = math.sin(math.pi / 2.0 * u)
        pitch = _lerp(45.0, 2.0, extend)
        rig.set_root_transform((0.0, _lerp(0.19, 0.0, extend), _lerp(0.81, 0.96, extend)), pitch_deg=pitch)
        rig.pose_spine_and_head(head_pitch_deg=-pitch * 0.35)
        # A golyó a combok közül indul. A csípő nyitása után az alkar felgördül a váll elé.
        grip = Vector((_lerp(0.05, 0.25, u), _lerp(0.0, -0.20, extend), _lerp(0.66, 1.43, u)))
        hand_arc = math.pi * u
        fingers = Vector((0.0, -math.sin(hand_arc), -math.cos(hand_arc)))
        back = Vector((-0.94, 0.34 * math.cos(hand_arc), -0.34 * math.sin(hand_arc)))
        _hand(rig, "L", grip, fingers, back,
              (_lerp(0.28, 0.30, u), _lerp(0.13, -0.09, u), _lerp(0.94, 1.20, u)))
        _free_right_hand(rig)
        _rack_rotation(rig, pivot, math.radians(113.0) * u)
        tp_limbs.keyframe_tracked(rig, frame, [pivot])
    return _finish(rig, [pivot], (2.35, -1.70, 1.30), (0.0, -0.10, 0.98))


def _two_hand_bell(props, rig):
    bell = props.build_kettlebell("EQ_Kettlebell.C")
    rig.hold(bell, ("L", "R"))
    return bell


def _bar_grip(rig, bell, fingers):
    for side, sign in SIDES:
        grip = bell.location + Vector((sign * TOP_BAR_GRIP_HALF_WIDTH, 0.0, 0.0))
        back = Vector((0.0, fingers.z, -fingers.y))
        _hand(rig, side, grip, fingers, back,
              grip + Vector((sign * 0.22, 0.14, 0.24)))


def build_halo(rig, props, spec):
    bell = _two_hand_bell(props, rig)
    curl_bar_grip(rig)
    _stance(rig, 0.17, 7.0)
    frames = int(spec["params"]["frames"])
    rig.scn.frame_end = frames
    # Az utolsó képkocka külön megoldást kap, hogy a hurok előtt is zárt maradjon a fogás.
    for frame in (*range(1, frames, 2), frames):
        angle = math.tau * (frame - 1) / frames
        outward = Vector((math.sin(angle), -math.cos(angle), 0.0))
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.0, 0.96))
        # A súly oldalt és hátul haladva teret kap az átellenes felkar mellett.
        turn = -16.0 * outward.x * math.exp(-((math.cos(angle) + 0.18) / 0.46) ** 2)
        rig.pose_spine_and_head(spine_yaw_deg=turn, head_yaw_deg=-turn)

        # A golyó felfelé és a fejtől kifelé billen. A két fogantyúszár
        # így végig ugyanannak a kéznek az oldalán marad.
        around_side = outward.x ** 4
        height = 1.57 - 0.04 * math.cos(angle) - 0.045 * around_side
        # Az arc előtt nagyobb a távolság, oldalt lejjebb kerül a kétkezes fogás.
        front_clearance = 0.065 * max(0.0, math.cos(angle)) ** 6
        bell.location = (
            0.18 * outward.x,
            -0.035 + 0.20 * outward.y - front_clearance - 0.038 * around_side,
            height,
        )
        local_z = -(UP + 1.15 * outward).normalized()
        local_x = (Vector((1.0, 0.0, 0.0)) - local_z.x * local_z).normalized()
        local_y = local_z.cross(local_x)
        rotation = Matrix((local_x, local_y, local_z)).transposed()
        bell.rotation_euler = rotation.to_euler("XYZ", bell.rotation_euler)
        # A gömb kijjebb kerül, miközben az eredeti kézpálya megmarad.
        bell.location -= 0.031 * local_z
        for side, sign in SIDES:
            # A kéz a szár felső részét fogja, távolabb a gömbtől.
            horn = Vector((sign * 0.072, 0.0, -0.014))
            grip = bell.location + rotation @ horn
            # Az átellenes könyök a súly elölről oldalra fordulásakor kerülje a mellkast.
            approach = max(0.0, -sign * outward.x) * math.exp(-((math.cos(angle) - 0.36) / 0.27) ** 2)
            pole = grip + Vector((sign * 0.25, 0.04 - 0.28 * approach, -0.16 + 0.06 * approach))
            crossing = max(0.0, -sign * outward.x) ** 4
            if crossing > 0.0001:
                shoulder = joint_position(rig, "upperarm01", side)
                axis = (grip - shoulder).normalized()
                elbow_turn = Matrix.Rotation(math.radians(sign * 25 * crossing), 3, axis)
                pole = shoulder + elbow_turn @ (pole - shoulder)
            _hand(rig, side, grip, local_y, -sign * local_x, pole)
        # A csukló a megoldott alkar irányát követi a szárra merőleges síkban.
        rig.solve_frame([bell])
        for side, sign in SIDES:
            forearm = rig.arm.pose.bones[f"lowerarm02.{side}"]
            direction = rig.aw.to_3x3() @ (forearm.tail - forearm.head)
            fingers = direction - local_z * direction.dot(local_z)
            if fingers.length > 1e-6:
                rig.hand_rot[side].rotation_euler = rig.wrist_euler_for_dirs(
                    side, fingers, sign * local_z.cross(fingers)
                )
        tp_limbs.keyframe_tracked(rig, frame, [bell])
    rig.keyframe_all(frames + 1, [bell])
    return _finish(rig, [bell], (2.05, -2.35, 1.42), (0.0, 0.0, 1.0))


def build_swing(rig, props, spec):
    bell = _two_hand_bell(props, rig)
    curl_bar_grip(rig)
    _stance(rig, 0.245, 14.0)
    for frame, u in _ballistic_timeline(spec["params"]):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        # A csípő gyorsabban nyílik, mint amilyen gyorsan a súly mellmagasságig emelkedik.
        extend = math.sin(math.pi / 2.0 * u)
        pitch = _lerp(56.0, 2.0, extend)
        rig.set_root_transform((0.0, _lerp(0.24, 0.0, extend), _lerp(0.87, 0.96, extend)), pitch_deg=pitch)
        rig.pose_spine_and_head(head_pitch_deg=-pitch * 0.44)
        # A vállból induló ív a kiértékelt karhosszhoz igazodik.
        angle = math.radians(_lerp(-38.0, 80.0, u))
        direction = Vector((0.0, -math.sin(angle), -math.cos(angle)))
        shoulder = joint_position(rig, "upperarm01", "L")
        arm_length = rig.reach[("hand", "L")] * 0.982
        reach_yz = math.sqrt(arm_length ** 2 - (shoulder.x - TOP_BAR_GRIP_HALF_WIDTH) ** 2)
        back = Vector((0.0, direction.z, -direction.y))
        rotation = rig.wrist_euler_for_dirs("L", direction, back).to_matrix()
        center = shoulder + reach_yz * direction + rotation @ rig.palm_off["L"]
        bell.location = (0.0, center.y, center.z)
        bell.rotation_euler.x = math.radians(_lerp(56.0, -84.0, u))
        _bar_grip(rig, bell, direction)
        tp_limbs.keyframe_tracked(rig, frame, [bell])
    return _finish(rig, [bell], (2.35, -1.70, 1.18), (0.0, -0.08, 0.89))


def build_deadlift(rig, props, spec):
    bell = _two_hand_bell(props, rig)
    curl_bar_grip(rig)
    _stance(rig, 0.23, 16.0)
    # A meglévő kellék sugara 95 mm, a testközép a fogantyú alatt 170 mm-rel van.
    floor_grip_z = 0.265
    for frame, u, _ in _rep_timeline(spec["params"]):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        pitch = _lerp(74.0, 1.0, u)
        rig.set_root_transform((0.0, _lerp(0.41, 0.0, u), _lerp(0.75, 0.96, u)), pitch_deg=pitch)
        rig.pose_spine_and_head(head_pitch_deg=-pitch * 0.38)
        bell.location = (0.0, _lerp(-0.06, -0.224, u), _lerp(floor_grip_z, 0.93, u))
        _bar_grip(rig, bell, Vector((0.0, 0.0, -1.0)))
        tp_limbs.keyframe_tracked(rig, frame, [bell])
    return _finish(rig, [bell], (2.25, -1.95, 1.10), (0.0, -0.03, 0.83))


def build_goblet(rig, props, spec):
    bell = _two_hand_bell(props, rig)
    curl_symmetric(rig, deg=52.0, thumb_deg=38.0)
    _stance(rig, 0.23, TURN["kb_goblet"])
    bottom_y, bottom_z, bottom_pitch = BOTTOM["kb_goblet"]
    for frame, u, _ in _rep_timeline(spec["params"]):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        pitch = _lerp(3.0, bottom_pitch, u)
        rig.set_root_transform((0.0, bottom_y * u, _lerp(0.96, bottom_z, u)), pitch_deg=pitch)
        rig.pose_spine_and_head(head_pitch_deg=-pitch * 0.55)
        shoulder = joint_position(rig, "upperarm01", "L")
        bell.location = (0.0, shoulder.y - _lerp(0.29, 0.35, u), shoulder.z - 0.015)
        for side, sign in SIDES:
            grip = bell.location + Vector((sign * 0.072, 0.0, -0.045))
            _hand(rig, side, grip, (0.0, -0.45, 0.89), (-sign, 0.0, 0.0),
                  grip + Vector((sign * 0.17, 0.18, -0.24)))
        tp_limbs.keyframe_tracked(rig, frame, [bell])
    return _finish(rig, [bell], (1.45, -2.55, 1.25), (0.0, 0.05, 0.85))
