"""TrainPilot #468 – Guggolás-család (squat-free, squat-bar) javított sablonja.

Edzői átnézés (review/EDZOI-ATNEZES.md): a 40–60 %-os szakaszban a térdek befelé zártak (valgus), a mélypont
sekély volt. Javítás:
- lábfej 15° (goblet 20°) kifordítással, a térd a SAJÁT lábfeje irányába (tp_limbs.keyframe_tracked: a pólust a
  csípő–boka tengely körül a lábujj-irány síkjába forgatja, a megoldó után is);
- mélypont: a csípőízület kb. a térd magasságában (comb ~párhuzamos), a medence hátra, a sípcsont ~35–40°-ban
  előre, a sarok a padlón (a talpcél végig a padlón, vízszintes forgatással);
- semleges gerinc (gerinc-hajlítás nincs, a törzs a medencével együtt dől), fej a horizont felé.
A sablon szerkezete (eszközök, fogások, kamera) a tp_templates.build_squat_and_hinge squat ágából; a hinge
változatok ott futnak, változatlanul.
"""
import math

import bpy
from mathutils import Vector

import tp_limbs
from tp_pose_targets import joint_position
from tp_templates import _lerp, _rep_timeline

# alsó helyzet (u = 1): medence (y, z), törzsdőlés fokban
BOTTOM = {
    "bodyweight_squat": (0.25, 0.47, 40.0),
    "prisoner_squat": (0.25, 0.47, 40.0),
    "db_squat": (0.24, 0.47, 38.0),
    "back_squat": (0.25, 0.48, 42.0),
    "front_squat": (0.17, 0.46, 26.0),
    "db_front_squat": (0.17, 0.46, 26.0),
    "goblet": (0.16, 0.46, 28.0),
    "kb_goblet": (0.16, 0.46, 28.0),
}
TURN = {"goblet": 20.0, "kb_goblet": 20.0}
# Front rack: a rúd 2 cm-rel feljebb a vállövön, mint a régi sablonban (a deltaizmon, nem a mellkas előtt); a
# rövid vállpont–csukló távolság miatt a kar-IK érzékeny: ez a mért (strict QA PASS) beállítás.
FR_UP, FR_FWD, FR_EL = 0.02, 0.115, -0.02


def _toe(sx, deg):
    a = math.radians(deg)
    return Vector((sx * math.sin(a), -math.cos(a), 0.0))


def build_squat(rig, props, spec):
    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "bodyweight_squat")
    az = rig.ankle_rest_z
    extra = []
    bar = None
    goblet_weight = None
    if tpl == "squat-bar":
        props.build_rack_and_bar(bar_z=1.34, width=1.22, y_pos=0.45, with_safety=True, safety_z=0.78)
        bar = props.build_barbell("EQ_Barbell", bar_len=2.10, plate_radius=0.19)
        rig.hold(bar)
        extra.append(bar)
    elif sub == "single_leg_squat":
        props.cylinder("EQ_SupportPost", 0.025, 1.35, axis="Z", loc=(-0.44, -0.18, 0.675), mat_key="steel")
    elif sub == "goblet":
        goblet_weight = props.build_dumbbell("EQ_Dumbbell.C")
        head_center = bpy.data.objects["EQ_Dumbbell.C_Head.B"].location.y
        for part in goblet_weight.children:
            part.location.y -= head_center
        goblet_weight.rotation_euler.x = math.pi / 2
        rig.hold(goblet_weight, ("L", "R"))
        extra.append(goblet_weight)
    elif sub == "kb_goblet":
        extra.append(props.build_kettlebell("EQ_Kettlebell.C", parent=rig.hand_rot["L"]))
    elif sub in ("db_squat", "db_front_squat"):
        for s in ("L", "R"):
            extra.append(props.build_dumbbell(f"EQ_Dumbbell.{s}", parent=rig.hand_rot[s]))

    rig.curl_fingers(deg=65.0 if (bar or extra) else 15.0, thumb_deg=50.0)

    stance_x = 0.23 if sub in ("goblet", "kb_goblet") else 0.19
    turn = TURN.get(sub, 15.0)
    toes = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        toes[s] = _toe(sx, turn)
        if sub == "single_leg_squat" and s == "L":
            continue
        rig.foot_t[s].location = (sx * stance_x, 0.0, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, toes[s], (0.0, 0.0, 1.0))

    by0, bz0, bp0 = BOTTOM.get(sub, BOTTOM["bodyweight_squat"])
    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        hip_x = 0.0
        if sub == "single_leg_squat":
            hip_x = _lerp(-0.08, -0.11, u)
            hip_z = _lerp(0.96, 0.54, u)
            hip_y = _lerp(0.0, 0.20, u)
            pitch = _lerp(3.0, 32.0, u)
        else:
            hip_z = _lerp(0.96, bz0, u)
            hip_y = _lerp(0.0, by0, u)
            pitch = _lerp(3.0, bp0, u)
        rig.set_root_transform((hip_x, hip_y, hip_z), pitch_deg=pitch)
        rig.pose_spine_and_head(head_pitch_deg=-pitch * 0.55)

        for s, sx in (("L", 1.0), ("R", -1.0)):
            k = rig.foot_t[s].location
            rig.pole[f"knee.{s}"].location = (k.x + toes[s].x * 0.8, k.y + toes[s].y * 0.8, 0.46)

        if sub == "single_leg_squat":
            # szabad láb előre-kifelé nyújtva (nem vetül a terhelt láb elé), térd felfelé
            rig.foot_t["L"].location = (_lerp(0.16, 0.24, u), _lerp(-0.20, -0.64, u), _lerp(0.16, 0.32, u))
            rig.foot_t["L"].rotation_euler = rig.foot_euler_for_dirs("L", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole["knee.L"].location = (0.20, -0.45, _lerp(0.60, 0.70, u))

        elbows = None
        sh_z = hip_z + 0.46 * math.cos(math.radians(pitch))
        sh_y = hip_y - 0.46 * math.sin(math.radians(pitch))
        if bar is not None:
            # A rúd helye a karakter tényleges vállövéből.
            bpy.context.view_layer.update()
            pbn = rig.arm.pose.bones
            aw = rig.arm.matrix_world
            top = aw @ pbn["spine01"].tail
            up = (top - aw @ pbn["spine05"].head).normalized()
            right = (aw @ pbn["upperarm01.L"].head - aw @ pbn["upperarm01.R"].head).normalized()
            back = up.cross(right).normalized()
            if sub == "front_squat":
                # Elülső rúdtartás (front rack): a rúd az elülső deltaizmon, a vállízület fölött és előtte (nem a
                # mellkas előtt lebegve); ujjak a rúd alatt, tenyér felfelé, könyök előre-fel.
                bp = top - up * (0.07 - FR_UP) - back * FR_FWD
                bar.location = (0.0, bp.y, bp.z)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.hand_t[s].location = (sx * 0.24, bp.y, bp.z)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.26, bp.y - 0.34, bp.z + FR_EL)
            else:
                bp = top - up * 0.05 + back * 0.09
                bar.location = (0.0, bp.y, bp.z)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.hand_t[s].location = (sx * 0.36, bp.y, bp.z)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), (0.0, -1.0, 0.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.42, bp.y + 0.32, bp.z - 0.22)
        elif goblet_weight is not None:
            chest = joint_position(rig, "spine01")
            grip_center = chest + Vector((0, -0.25, -0.12))
            goblet_weight.location = grip_center
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = grip_center + Vector((sx * 0.071, 0, 0))
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0, -0.42, 0.91), (-sx, 0, 0))
                rig.pole[f"elbow.{s}"].location = grip_center + Vector((sx * 0.20, 0.11, -0.24))
        elif sub == "kb_goblet":
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.07, sh_y - 0.18, sh_z - 0.14)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -0.5, 0.86), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.18, sh_y - 0.05, sh_z - 0.34)
        elif sub == "db_front_squat":
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.22, sh_y - 0.12, sh_z + 0.02)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.24, sh_y - 0.30, sh_z - 0.14)
        elif sub == "db_squat":
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.24, sh_y - 0.12, sh_z - 0.50)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.28, sh_y + 0.25, sh_z - 0.24)
        elif sub == "prisoner_squat":
            # Ujjak lazán a tarkón: tenyér a fej hátsó felszínén, ujjak befelé (a másik kéz felé), könyök oldalra.
            bpy.context.view_layer.update()
            pbn = rig.arm.pose.bones
            hb = rig.aw @ pbn["head"].head
            hup = ((rig.aw @ pbn["head"].tail) - hb).normalized()
            hc = hb + hup * 0.09
            rgt = Vector((1.0, 0.0, 0.0))
            hback = hup.cross(rgt).normalized()
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = hc + hback * 0.11 + rgt * (sx * 0.06) - hup * 0.03
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, -rgt * sx + hup * 0.1, -hback)
                rig.pole[f"elbow.{s}"].location = hc + rgt * (sx * 0.55) + hback * 0.02 + hup * 0.06
        elif sub == "single_leg_squat":
            rig.hand_t["R"].location = (-0.44, -0.18, _lerp(1.06, 0.82, u))
            rig.hand_rot["R"].rotation_euler = rig.wrist_euler_for_dirs("R", (0.0, -1.0, 0.0), (-1.0, 0.0, 0.0))
            rig.pole["elbow.R"].location = (-0.34, 0.06, sh_z - 0.14)
            rig.hand_t["L"].location = (0.14, _lerp(-0.12, sh_y - 0.42, u), _lerp(0.90, sh_z - 0.06, u))
            rig.hand_rot["L"].rotation_euler = rig.wrist_euler_for_dirs("L", (0.0, -1.0, 0.0), (-1.0, 0.0, 0.0))
            rig.pole["elbow.L"].location = (0.22, 0.15, sh_z - 0.20)
        else:
            # Bodyweight squat: nyújtott kar előre, vállmagasságban egyensúlyoz (a tényleges vállízületből)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                sh = joint_position(rig, "upperarm01", s)
                fwd = Vector((-sx * 0.04, -0.47, -0.03))
                rig.hand_t[s].location = sh + Vector((sx * 0.02, -0.10, -0.50)).lerp(fwd, min(1.0, u * 1.6))
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = sh + Vector((sx * 0.30, 0.0, -0.25))

        dirs = dict(toes)
        if sub == "single_leg_squat":
            dirs["L"] = Vector((0.15, -0.35, 1.0))  # szabad láb: térd fel-előre
        tp_limbs.keyframe_tracked(rig, frame, extra, direction=dirs, elbows=elbows)

    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(1.45, -2.55, 1.25), default_aim=(0.0, 0.05, 0.85), default_lens=42)
    return extra
