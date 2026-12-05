"""TrainPilot #468 – Kitörés/fellépés (lunge-step, lunge-supported) és a láb-plyometria (squat_jump, lunge_jump)
javított sablonja.

Edzői átnézés (review/EDZOI-ATNEZES.md), közös javítás: az első (terhelt) térd a saját lábfeje irányába
(tp_limbs.keyframe_tracked), a hátsó térd lefelé-előre; a két láb külön nyomon (csípőszélesség).
Változatonként:
- walking_lunge: két egymást követő előrelépés váltott elülső lábbal (bal, majd jobb), a mélyponton a hátsó láb
  lábujjon támaszt (sarok fent, lábujjak a padlón). A hurok-kapu (kezdő = záró póz) miatt helyben haladó
  (váltott előrelépéses) forma: a láb előrelép, mélypont, visszalép – a test nem vándorol ki a képből.
- reverse_lunge / kb_reverse_lunge: hátralépés lábujj-támaszra, első térd a talp fölött, szélesebb nyomtáv.
- lateral_lunge: széles oldalkitörés, a terhelt (bal) láb hajlított, a csípő hátra-oldalra a bal láb fölé, a jobb
  láb hosszú (közel nyújtott), mindkét talp a padlón.
- bulgarian / step_up: a szerkezet a régi sablonból, térdkövetéssel.
- squat_jump: guggolás (térd a lábfej irányában) → elrugaszkodás → repülés → külön puha talajfogás (érkezés
  hajlított térddel) → felállás.
- lunge_jump: bal elöl harántterpesz → felugrás, lábcsere a levegőben → jobb elöl érkezés és mélypont → felugrás,
  lábcsere → bal elöl érkezés (két ellentétes harántterpesz, köztük látható lábcsere).
"""
import bpy
from mathutils import Vector

import tp_limbs
from tp_pose_targets import joint_position
from tp_templates import _lerp, _rep_timeline

FWD = Vector((0.0, -1.0, 0.0))
TOE_DOWN = ((0.0, -0.6, -0.8), (0.0, 0.8, -0.6))  # hátsó láb lábujjon: lábujj előre-le, talp hátra-le


def _flat(rig, s, toe=(0.0, -1.0, 0.0)):
    rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, toe, (0.0, 0.0, 1.0))


def _toes(rig, s):
    rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, *TOE_DOWN)
    rig.ground_foot(s)


def _alt_lunge_timeline(frames):
    """(kocka, elöl lévő oldal, fázis u): bal előrelépés → mélypont → vissza; jobb előrelépés → mélypont → vissza."""
    q = frames / 108.0
    k = [(1, "L", 0.0), (10, "L", 0.0), (24, "L", 1.0), (34, "L", 1.0), (50, "L", 0.0),
         (60, "R", 0.0), (76, "R", 1.0), (86, "R", 1.0), (103, "R", 0.0)]
    out = [(max(1, round(f * q)) if f > 1 else 1, s, u) for f, s, u in k]
    out.append((frames + 1, "L", 0.0))
    return out


def _dumbbells_at_sides(rig, s, sx, hip_y, hip_z):
    rig.hand_t[s].location = (sx * 0.24, hip_y - 0.04, hip_z - 0.06)
    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
    rig.pole[f"elbow.{s}"].location = (sx * 0.28, hip_y + 0.25, hip_z + 0.24)


def build_lunge(rig, props, spec):
    P = spec.get("params", {})
    sub = P.get("subvariant", "reverse_lunge")
    az = rig.ankle_rest_z
    extra = []
    if sub == "bulgarian":
        rear_support_height = 0.45
        # The instep extends onto the pad while the ankle and shin clear its front edge.
        props.build_bench(incline_deg=0.0, center_y=1.14, bench_h=rear_support_height)
    elif sub == "step_up":
        props.build_plyo_box(loc=(0.0, -0.52, 0.0), size_xyz=(0.64, 0.50, 0.42))
    if sub == "kb_reverse_lunge":
        extra.append(props.build_kettlebell("EQ_Kettlebell.C", parent=rig.hand_rot["L"]))
    else:
        for s in ("L", "R"):
            extra.append(props.build_dumbbell(f"EQ_Dumbbell.{s}", parent=rig.hand_rot[s]))
    rig.curl_fingers(deg=65.0, thumb_deg=50.0)

    frames = int(P.get("frames", 108))
    if sub == "walking_lunge":
        timeline = _alt_lunge_timeline(frames)
    else:
        timeline = [(f, "L", u) for f, u, _ in _rep_timeline(P)]

    for frame, front, u in timeline:
        rig.scn.frame_set(frame)
        rig.reset_pose()
        dirs = {"L": FWD, "R": FWD}
        hip_x = 0.0
        if sub == "step_up":
            hip_y = _lerp(0.0, -0.50, u)
            hip_z = _lerp(0.96, 1.38, u)
            rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=6.0)
            rig.pose_spine_and_head()
            rig.foot_t["L"].location = (0.16, -0.48, 0.42 + az)
            _flat(rig, "L")
            rig.pole["knee.L"].location = (0.18, -0.85, _lerp(0.68, 0.90, u))
            rig.foot_t["R"].location = (-0.16, _lerp(0.0, -0.48, u), _lerp(az, 0.42 + az, u))
            _flat(rig, "R")
            rig.pole["knee.R"].location = (-0.18, -0.85, _lerp(0.48, 0.90, u))
        elif sub == "bulgarian":
            hip_y = _lerp(-0.08, -0.06, u)
            hip_z = _lerp(0.93, 0.62, u)
            rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=10.0)
            rig.pose_spine_and_head()
            rig.foot_t["L"].location = (0.20, -0.42, az)
            _flat(rig, "L")
            rig.pole["knee.L"].location = (0.21, -0.85, 0.46)
            rig.foot_t["R"].location = (-0.085, 0.49, rear_support_height)
            rig.foot_t["R"].rotation_euler = rig.foot_euler_for_dirs("R", (0.0, 1.0, 0.0), (0.0, 0.0, -1.0))
            rig.ground_foot("R", surface_z=rear_support_height)
            rig.pole["knee.R"].location = (-0.13, 0.20, _lerp(0.46, 0.19, u))
            dirs["R"] = Vector((0.0, -0.5, -1.0))
        elif sub == "lateral_lunge":
            # széles oldalkitörés balra: bal láb hajlít (lábfej 20°-ban kifelé, térd a lábfej irányában), csípő
            # hátra a bal sarok fölé, jobb láb hosszú, talp a padlón
            hip_x = _lerp(0.0, 0.50, u)
            hip_y = _lerp(0.0, 0.16, u)
            hip_z = _lerp(0.96, 0.64, u)
            rig.set_root_transform((hip_x, hip_y, hip_z), pitch_deg=_lerp(3.0, 30.0, u))
            rig.pose_spine_and_head(head_pitch_deg=-_lerp(3.0, 30.0, u) * 0.5)
            ltoe = Vector((0.34, -0.94, 0.0)).normalized()
            rig.foot_t["L"].location = (_lerp(0.18, 0.84, u), -0.02, az)
            _flat(rig, "L", ltoe)
            rig.pole["knee.L"].location = (_lerp(0.20, 0.95, u), -0.70, 0.46)
            rtoe = Vector((-0.17, -0.985, 0.0)).normalized()
            rig.foot_t["R"].location = (-0.18, 0.0, az)
            _flat(rig, "R", rtoe)
            rig.pole["knee.R"].location = (-0.20, -0.65, 0.46)
            dirs = {"L": ltoe, "R": rtoe}
        else:  # reverse_lunge, kb_reverse_lunge, walking_lunge
            fwd = sub == "walking_lunge"
            back = "R" if front == "L" else "L"
            xs = {"L": 0.18, "R": -0.18} if sub != "kb_reverse_lunge" else {"L": 0.20, "R": -0.20}
            if fwd:
                # előrelépés: az első láb 0,66 m-t lép előre, a hátsó a helyén lábujjra emelkedik
                hip_y = _lerp(0.0, -0.32, u)
                fy, by_ = _lerp(0.0, -0.66, u), 0.0
            else:
                # hátralépés: az első láb a helyén, a hátsó 0,62 m-t lép hátra lábujjra
                hip_y = _lerp(0.0, 0.26, u)
                fy, by_ = 0.0, _lerp(0.0, 0.62, u)
            hip_z = _lerp(0.96, 0.55, u)
            rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=_lerp(3.0, 8.0, u))
            rig.pose_spine_and_head()
            rig.foot_t[front].location = (xs[front], fy, az)
            _flat(rig, front)
            rig.pole[f"knee.{front}"].location = (xs[front], fy - 0.85, 0.46)
            rig.foot_t[back].location = (xs[back], by_, az)
            if u > 0.3:
                _toes(rig, back)
            else:
                _flat(rig, back)
            rig.pole[f"knee.{back}"].location = (xs[back], _lerp(-0.55, by_ - 0.30, u), _lerp(0.46, 0.10, u))
            dirs = {front: FWD, back: Vector((0.0, -0.5, -1.0))}  # hátsó térd lefelé-előre, a padló felé

        for s, sx in (("L", 1.0), ("R", -1.0)):
            if sub == "kb_reverse_lunge":
                chest = joint_position(rig, "spine01")
                rig.hand_t[s].location = (sx * 0.065, chest.y - 0.25, chest.z - 0.13)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -0.5, 0.86), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.18, hip_y - 0.04, hip_z + 0.14)
            elif sub in ("lateral_lunge", "bulgarian"):
                shoulder = joint_position(rig, "upperarm01", s)
                rig.hand_t[s].location = shoulder + Vector((sx * 0.10, -0.05, -0.44))
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (hip_x + sx * 0.28, hip_y + 0.25, hip_z + 0.24)
            else:
                _dumbbells_at_sides(rig, s, sx, hip_y, hip_z)

        tp_limbs.keyframe_tracked(rig, frame, extra, direction=dirs)

    rig.smooth_fcurves(extra)
    camera = (-3.15, -0.78, 1.28) if sub == "bulgarian" else (1.75, -2.55, 1.25)
    rig.setup_camera(default_loc=camera, default_aim=(0.0, -0.05, 0.85), default_lens=40)
    return extra


def build_leg_plyo(rig, props, spec):
    """squat_jump és lunge_jump (a box_jump és plyo_pushup a tp_templates.build_plyometric-ben marad)."""
    P = spec.get("params", {})
    sub = P.get("subvariant", "squat_jump")
    az = rig.ankle_rest_z
    extra = []
    frames = int(P.get("frames", 108))
    rig.scn.frame_end = frames
    rig.curl_fingers(deg=15.0, thumb_deg=15.0)
    q = frames / 108.0

    def F(f):
        return frames + 1 if f > 108 else max(1, round(f * q))

    if sub == "lunge_jump":
        # (kocka, elöl lévő láb, mélység 0..1, emelés m, lábcsere-fázis 0..1 [0: front elöl, 1: front hátul])
        K = [(1, "L", 1.0, 0.0, 0.0), (10, "L", 1.0, 0.0, 0.0), (17, "L", 0.3, 0.10, 0.15), (24, "L", 0.0, 0.30, 0.5),
             (31, "L", 0.2, 0.08, 0.9), (36, "R", 0.55, 0.0, 0.0), (44, "R", 1.0, 0.0, 0.0), (58, "R", 1.0, 0.0, 0.0),
             (65, "R", 0.3, 0.10, 0.15), (72, "R", 0.0, 0.30, 0.5), (79, "R", 0.2, 0.08, 0.9), (84, "L", 0.55, 0.0, 0.0),
             (92, "L", 1.0, 0.0, 0.0), (109, "L", 1.0, 0.0, 0.0)]
        for f, front, depth, lift, sw in K:
            frame = F(f)
            rig.scn.frame_set(frame)
            rig.reset_pose()
            back = "R" if front == "L" else "L"
            hip_z = 0.96 - 0.40 * depth + lift
            rig.set_root_transform((0.0, 0.04, hip_z), pitch_deg=4.0 + 6.0 * depth)
            rig.pose_spine_and_head()
            # lábcsere: az első láb Y-ja +0.36-ból (elöl, -0.36) a hátsó helyre (+0.36) halad, a hátsó fordítva
            yf = _lerp(-0.36, 0.36, sw) * (0.55 + 0.45 * depth if lift == 0.0 else 1.0)
            yb = -yf
            xs = {"L": 0.18, "R": -0.18}
            air = lift > 0.0
            rig.foot_t[front].location = (xs[front], yf, az + (0.20 * min(1.0, lift / 0.3) if air else 0.0))
            rig.foot_t[back].location = (xs[back], yb, az + (0.20 * min(1.0, lift / 0.3) if air else 0.0))
            _flat(rig, front)
            if air or depth > 0.3:
                rig.foot_t[back].rotation_euler = rig.foot_euler_for_dirs(back, *TOE_DOWN)
                if not air:
                    rig.ground_foot(back)
            else:
                _flat(rig, back)
            for s in ("L", "R"):
                ft = rig.foot_t[s].location
                rig.pole[f"knee.{s}"].location = (ft.x, ft.y - 0.85, ft.z + 0.38)
            dirs = {front: FWD, back: Vector((0.0, -0.5, -1.0)) if depth > 0.3 and not air else FWD}
            for s, sx in (("L", 1.0), ("R", -1.0)):
                shoulder = joint_position(rig, "upperarm01", s)
                a = 1.0 if air else 0.0
                rig.hand_t[s].location = shoulder + Vector((sx * 0.06, 0.10 * depth - 0.22 * a, -0.44 + 0.30 * a))
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -0.5, 0.86 if air else -0.86), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.28, 0.29, hip_z + 0.18)
            tp_limbs.keyframe_tracked(rig, frame, extra, direction=dirs)
    else:  # squat_jump
        toes = {"L": Vector((0.17, -0.985, 0.0)).normalized(), "R": Vector((-0.17, -0.985, 0.0)).normalized()}
        # (kocka, guggolás 0..1, emelés m): állás → guggolás → elrugaszkodás → repülés → talajfogás → puha
        # tompítás (hajlított térd) → felállás
        K = [(1, 0.0, 0.0), (18, 1.0, 0.0), (27, 0.25, 0.06), (36, 0.0, 0.34), (45, 0.12, 0.02),
             (49, 0.35, 0.0), (55, 0.64, 0.0), (64, 0.50, 0.0), (86, 0.0, 0.0), (109, 0.0, 0.0)]
        for f, crouch, lift in K:
            frame = F(f)
            rig.scn.frame_set(frame)
            rig.reset_pose()
            hip_y = 0.20 * crouch
            hip_z = 0.96 - 0.44 * crouch + lift
            rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=4.0 + 30.0 * crouch)
            rig.pose_spine_and_head(head_pitch_deg=-14.0 * crouch)
            air = lift > 0.03
            for s, sx in (("L", 1.0), ("R", -1.0)):
                fz = az + (lift * 0.95 if air else 0.0)
                rig.foot_t[s].location = (sx * 0.19, 0.0, fz)
                if air:
                    rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (toes[s].x, -0.8, -0.6), (0.0, 0.6, 0.8))
                else:
                    _flat(rig, s, toes[s])
                rig.pole[f"knee.{s}"].location = (sx * 0.30, -0.85, fz + 0.38)
                shoulder = joint_position(rig, "upperarm01", s)
                a = 1.0 if air else 0.0
                rig.hand_t[s].location = shoulder + Vector((sx * 0.06, 0.14 * crouch - 0.25 * a, -0.44 + 0.36 * a))
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -0.5, 0.86 if air else -0.86), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.28, hip_y + 0.25, hip_z + 0.18)
            tp_limbs.keyframe_tracked(rig, frame, extra, direction=toes)

    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.65, -1.65, 1.32), default_aim=(0.0, -0.15, 0.92), default_lens=38)
    return extra
