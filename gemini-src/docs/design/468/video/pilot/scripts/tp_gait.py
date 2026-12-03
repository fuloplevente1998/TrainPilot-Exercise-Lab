"""Járás, futás és görkorcsolya fázisokra bontott, helyben hurkolt ciklusai."""

import math

from mathutils import Vector

from tp_floor_support import curl_symmetric
from tp_pose_targets import forearm_grip, joint_position


def _mix(a, b, t):
    return a + (b - a) * t


def _ease(t):
    return t * t * (3.0 - 2.0 * t)


def _track(phase, keys):
    """Egy cikluson belüli szakaszos, sima átmenet a névvel megadott kulcspózok közt."""
    for (a, v), (b, w) in zip(keys, keys[1:]):
        if phase <= b:
            return _mix(v, w, _ease((phase - a) / (b - a)))
    return keys[-1][1]


def _foot_pose(rig, side, x, y, lift, pitch, yaw=0.0, sole_z=None):
    pitch, yaw = map(math.radians, (pitch, yaw))
    horizontal = Vector((math.sin(yaw), -math.cos(yaw), 0.0))
    toe = math.cos(pitch) * horizontal + Vector((0.0, 0.0, -math.sin(pitch)))
    up = math.sin(pitch) * horizontal + Vector((0.0, 0.0, math.cos(pitch)))
    target = rig.foot_t[side]
    target.rotation_euler = rig.foot_euler_for_dirs(side, toe, up)
    if sole_z is None:
        rot = target.rotation_euler.to_matrix()
        sole_z = min((rot @ p).z for p in rig.foot_rest[side])
    target.location = (x, y, rig.FLOOR_CLEAR - sole_z + lift)
    rig.pole[f"knee.{side}"].location = target.location + horizontal * 0.7 + Vector((0.0, 0.0, 0.25))


def _arm_pose(rig, side, sign, swing, spread, bend):
    upper = Vector((sign * spread, -math.sin(swing), -math.cos(swing))).normalized()
    forearm = Vector((-sign * 0.05, -math.sin(swing + bend), -math.cos(swing + bend))).normalized()
    shoulder = joint_position(rig, "upperarm01", side)
    length = sum(rig.bones[f"upperarm0{i}.{side}"].length for i in (1, 2))
    elbow = shoulder + upper * length
    grip, rotation = forearm_grip(rig, side, elbow, forearm, (sign, 0.0, 0.0))
    rig.hand_t[side].location = grip
    rig.hand_rot[side].rotation_euler = rotation
    rig.pole[f"elbow.{side}"].location = elbow + (upper - forearm).normalized() * 0.24


def _step(phase, stance, stride, lift, running):
    if phase < stance:
        u = phase / stance
        pitch = _track(u, ((0.0, -15.0), (0.25, 0.0), (0.56, 0.0), (1.0, 39.0)))
        if running:
            pitch = _track(u, ((0.0, -4.0), (0.32, 0.0), (0.56, 0.0), (1.0, 53.0)))
        return _mix(-stride, stride, u), 0.0, pitch
    u = (phase - stance) / (1.0 - stance)
    if running:
        elevation = _track(u, ((0.0, 0.0), (0.36, lift), (0.62, lift * 0.82), (1.0, 0.0)))
        pitch = _track(u, ((0.0, 53.0), (0.34, 41.0), (0.75, -16.0), (1.0, -4.0)))
    else:
        elevation = math.sin(math.pi * u) ** 2 * lift
        pitch = _track(u, ((0.0, 39.0), (0.24, 15.0), (0.73, 0.0), (1.0, -15.0)))
    return _mix(stride, -stride, _ease(u)), elevation, pitch


def build_gait(rig, props, spec):
    sub = spec["params"]["subvariant"]
    frames = rig.scn.frame_end
    settings = {
        # ciklusszám, támaszarány, féllépés, lábemelés, törzsdőlés, medence, karlendítés, könyökszög
        "walking": (2, 0.60, 0.24, 0.077, 3.0, 0.893, 0.33, 0.23),
        "hiking": (2, 0.64, 0.22, 0.122, 11.0, 0.876, 0.48, 0.55),
        "jogging": (3, 0.41, 0.23, 0.199, 8.0, 0.896, 0.41, 1.18),
        "running": (3, 0.38, 0.34, 0.347, 13.0, 0.907, 0.67, 1.33),
    }
    repeats, stance, stride, lift, lean, hip, swing, bend = settings[sub]
    running = stance < 0.5
    curl_symmetric(rig, 17.0, 11.0)
    for k in range(frames + 1):
        f = k + 1
        phase = (repeats * k / frames + (0.021 if running else 0.0)) % 1.0
        theta = 2.0 * math.pi * phase
        rig.scn.frame_set(f)
        rig.reset_pose()
        if running:
            # Süllyedés a terhelés felvételekor, majd emelkedés az elrugaszkodásig.
            u = phase % 0.5
            height = _track(u, ((0.0, 0.0), (stance * 0.36, -0.043),
                               (stance, 0.028), ((stance + 0.5) * 0.5, 0.040), (0.5, 0.0)))
        else:
            height = -0.014 * math.cos(2.0 * theta)
        sway = math.sin(theta)
        rig.set_root_transform((0.018 * sway, 0.0, hip + height),
                               pitch_deg=lean, yaw_deg=-4.5 * sway)
        rig.pose_spine_and_head(spine_yaw_deg=9.0 * sway, head_pitch_deg=-lean * 0.65)
        for side, sign, offset in (("L", 1.0, 0.0), ("R", -1.0, 0.5)):
            t = (phase + offset) % 1.0
            y, z, pitch = _step(t, stance, stride, lift, running)
            _foot_pose(rig, side, sign * 0.103, y, z, pitch, yaw=4.0 * sign)
            opposite_arm = -math.cos(2.0 * math.pi * t)
            _arm_pose(rig, side, sign, swing * opposite_arm, 0.10, bend)
        rig.keyframe_all(f)
    rig.smooth_fcurves()
    rig.setup_camera(default_loc=(3.25, -0.95, 1.26), default_aim=(0.0, 0.0, 0.85), default_lens=44)
    return []


def _build_skate(rig, props, side):
    # A nyugalmi cipő alá illesztett talplemez, csapágyak és négy, egy vonalban álló kerék.
    # A teljes görkorcsolya látható EQ_ geometria; a rig nem jelöli kézben tartott súlynak.
    target = rig.foot_t[side]
    fm = (rig.aw @ rig.bones[f"foot.{side}"].matrix_local).to_3x3()
    coords = [fm @ p for p in rig.foot_rest[side]]
    low = min(p.z for p in coords)
    y0 = min(p.y for p in coords)
    y1 = max(p.y for p in coords)
    center_y = (y1 + y0) * 0.5
    local = fm.inverted()
    chassis = props.empty(f"EQ_InlineSkate.{side}", parent=target)
    chassis.rotation_euler = local.to_euler()
    base_z = low - 0.010
    axle_z = base_z - 0.036
    radius = 0.032
    parts = [
        props.box(f"EQ_InlineSkateSole.{side}", (0.106, y1 - y0 - 0.03, 0.014),
                  (0.0, center_y, base_z), parent=chassis, mat_key="dark", bevel=0.003),
        props.box(f"EQ_InlineSkateFrame.{side}", (0.041, 0.224, 0.032),
                  (0.0, center_y, base_z - 0.019), parent=chassis, mat_key="steel", bevel=0.003),
    ]
    for i, d in enumerate((-1.5, -0.5, 0.5, 1.5), 1):
        axis = (0.0, center_y + d * 0.069, axle_z)
        parts.append(props.cylinder(f"EQ_InlineSkateWheel{i}.{side}", radius, 0.025, "X",
                                    axis, parent=chassis, mat_key="rubber", verts=24))
        parts.append(props.cylinder(f"EQ_InlineSkateHub{i}.{side}", 0.016, 0.029, "X",
                                    axis, parent=chassis, mat_key="steel", verts=16))
    return parts, axle_z - radius


def build_skate(rig, props, spec):
    frames = rig.scn.frame_end
    curl_symmetric(rig, 16.0, 10.0)
    skates, soles = [], {}
    for side in "LR":
        parts, soles[side] = _build_skate(rig, props, side)
        skates.extend(parts)
    for k in range(frames + 1):
        f = k + 1
        phase = (k / frames + 0.12) % 1.0
        theta = 2.0 * math.pi * phase
        transfer = math.sin(theta)
        rig.scn.frame_set(f)
        rig.reset_pose()
        rig.set_root_transform((0.095 * transfer, 0.055, 0.903 - 0.022 * math.cos(2.0 * theta)),
                               pitch_deg=23.0, yaw_deg=-5.0 * transfer, roll_deg=5.0 * transfer)
        rig.pose_spine_and_head(spine_yaw_deg=10.0 * transfer, head_pitch_deg=-14.0)
        for side, sign, offset in (("L", 1.0, 0.0), ("R", -1.0, 0.5)):
            q = (phase + offset) % 1.0
            x = _track(q, ((0.0, 0.13), (0.29, 0.17), (0.58, 0.42), (1.0, 0.13)))
            y = _track(q, ((0.0, -0.13), (0.28, 0.07), (0.58, 0.33), (1.0, -0.13)))
            z = _track(q, ((0.0, 0.0), (0.58, 0.0), (0.78, 0.112), (1.0, 0.0)))
            yaw = _track(q, ((0.0, 3.0), (0.29, 7.0), (0.58, 27.0), (1.0, 3.0)))
            _foot_pose(rig, side, sign * x, y, z, 0.0, sign * yaw, soles[side])
            _arm_pose(rig, side, sign, -0.5 * math.cos(2.0 * math.pi * q), 0.25, 0.77)
        rig.keyframe_all(f)
    rig.smooth_fcurves()
    rig.setup_camera(default_loc=(2.65, -2.95, 1.24), default_aim=(0.0, 0.0, 0.85), default_lens=44)
    return skates
