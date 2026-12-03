"""TrainPilot #468 – Javított sablonváltozatok (template + subvariant szinten), a tp_templates.py mellett.

A tp_templates.py 2600 sor fölött van, ezért az ülő/fekvő forma javításai itt élnek. Csak a felsorolt
(template, subvariant) párokat írják felül; a többi változat a tp_templates.py-ból fut, változatlanul.
Közös elv: a test a deklarált támaszon (tp_support.py) a valós testgeometriából (rest_body_on / padló-illesztés),
a kéz/könyök célpontjai a ténylegesen pózolt ízületekből, nem becsült világkoordinátából.
"""
import math

import bpy
from mathutils import Matrix, Vector

from tp_pose_targets import forearm_grip, joint_position
from tp_templates import SEAT_GROUPS, _alternate_timeline, _lerp, _rep_timeline

FLOOR_SEAT = ("pelvis", "upperleg01")


def seat_on_floor(rig, groups=FLOOR_SEAT, gap=0.006):
    """A medence függőleges eltolása, hogy a csoportok legalsó pontja a padló fölött gap-re legyen (z = 0)."""
    pts = rig._body_world(groups)
    if not len(pts):
        return
    dz = gap - float(pts[:, 2].min())
    pb = rig.arm.pose.bones["root"]
    pb.matrix = rig.aw.inverted() @ Matrix.Translation((0.0, 0.0, dz)) @ rig.aw @ pb.matrix
    bpy.context.view_layer.update()


def twist_spine(rig, axis, deg):
    """Gerinc-csavarás a törzs hossztengelye körül (nem a világ Z körül: hátradőlt törzsnél az oldalra billentene)."""
    n = max(1, len(rig.spine_bones))
    ax = Vector(axis).normalized()
    for sb in rig.spine_bones:
        bpy.context.view_layer.update()
        pb = rig.arm.pose.bones[sb]
        m = pb.matrix.copy()
        loc = m.to_translation()
        pb.matrix = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(deg / n), 4, ax) @ Matrix.Translation(-loc) @ m
    bpy.context.view_layer.update()


# ------------------------------------------------------------------------------
# Russian twist: a padlón ülve (far a padlón minden kockán), sarok a padlón, valódi törzscsavarás.
# ------------------------------------------------------------------------------
def build_russian_twist(rig, props, spec):
    P = spec.get("params", {})
    az = rig.ankle_rest_z
    lean = 42.0  # törzs a függőlegeshez képest hátradöntve
    rig.curl_fingers(deg=58.0, thumb_deg=45.0)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.13, -0.50, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.20, -0.40, 0.80)
    up = Vector((0.0, math.sin(math.radians(lean)), math.cos(math.radians(lean))))
    fwd0 = Vector((0.0, -math.cos(math.radians(lean)), math.sin(math.radians(lean))))
    for frame, uL, uR in _alternate_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.06, 0.16), pitch_deg=-lean)
        rig.pose_spine_and_head(spine_pitch_deg=-6.0, head_pitch_deg=-8.0)
        yaw = 52.0 * (uL - uR)
        twist_spine(rig, up, yaw)
        rig.pose_spine_and_head(head_yaw_deg=yaw * 0.35)
        seat_on_floor(rig)
        sh = sum((joint_position(rig, "upperarm01", s) for s in ("L", "R")), Vector()) * 0.5
        f = Matrix.Rotation(math.radians(yaw), 3, up) @ fwd0
        side = f.cross(up).normalized()  # yaw = 0-nál -X (a jobb oldal felé)
        c = sh + f * 0.34 - up * 0.20
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_t[s].location = c - side * (sx * 0.035)
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, f, side * sx)
            rig.pole[f"elbow.{s}"].location = joint_position(rig, "upperarm01", s) - side * (sx * 0.30) + f * 0.05
        rig.keyframe_all(frame)
    rig.smooth_fcurves()
    rig.setup_camera(default_loc=(0.85, -2.25, 1.05), default_aim=(0.0, 0.0, 0.28), default_lens=44)
    return []


# ------------------------------------------------------------------------------
# Scott-pados bicepszhajlítás: far az ülésen, mellkas a párna felső élén, felkar a párnán, könyök a párna
# alsó részén; a fogás a könyökből és az alkarhosszból (nem rögzített világpontból).
# ------------------------------------------------------------------------------
UPPER_ARM_R = 0.085  # felkar-középvonal a párnafelszín fölött (mért: 72 mm-nél a könyök felőli felkar 11 mm-t ért a párnába)


def build_preacher(rig, props, spec):
    P = spec.get("params", {})
    az = rig.ankle_rest_z
    extra = []
    props.build_preacher_bench()
    bar = props.build_barbell("EQ_Barbell", bar_len=1.40, plate_radius=0.12, ez_bar=True)
    rig.hold(bar)
    extra.append(bar)
    rig.curl_fingers(deg=68.0, thumb_deg=52.0)
    pad = bpy.data.objects["EQ_Preacher_Pad"]
    post = bpy.data.objects["EQ_Preacher_PadPost"]
    seat = bpy.data.objects["EQ_Preacher_Seat"]
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.24, -0.22, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.28, -0.42, 0.50)
    up_len = {s: rig.bones[f"upperarm01.{s}"].length + rig.bones[f"upperarm02.{s}"].length for s in ("L", "R")}

    def pose_seated():
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.30, 0.62), pitch_deg=26.0)
        rig.pose_spine_and_head(spine_pitch_deg=6.0, head_pitch_deg=-12.0)
        rig.rest_body_on([seat], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)

    def shoulder_height():
        R3 = pad.matrix_world.to_3x3()
        n = (R3 @ Vector((0.0, 0.0, 1.0))).normalized()
        p0 = pad.matrix_world @ Vector((0.0, 0.0, 0.035))
        return min(n.dot(joint_position(rig, "upperarm01", s) - p0) for s in ("L", "R")), n

    # Illesztés az 1. kocka előtt: a párna vízszintesen a mellkashoz; ha a váll a párna síkja alatt marad (a
    # felkar nem fekhet rá, a könyök a párnába hajlik), az ülés feljebb kerül (állítható ülésoszlop, mint a
    # valós Scott-padon), amíg a vállízület a felkar-rés + 4 cm-rel a párna síkja fölött van.
    rig.scn.frame_set(1)
    target = UPPER_ARM_R + 0.04
    for _it in range(4):
        pose_seated()
        tot = rig.fit_equipment(pad, [pad], (0.0, 1.0, 0.0), gap=0.02, groups=("breast", "spine"))
        post.location = post.location + tot
        bpy.context.view_layer.update()
        hs, n = shoulder_height()
        if hs >= target - 0.005:
            break
        seat.location.z += min(0.12, (target - hs) / max(0.3, n.z))
        bpy.context.view_layer.update()
    seat_post = bpy.data.objects["EQ_Preacher_SeatPost"]
    gap_z = (seat.location.z - 0.0325) - (seat_post.location.z + 0.23)
    if gap_z > 0.004:
        props.box("EQ_Preacher_SeatPostInner", (0.05, 0.05, gap_z + 0.02),
                  loc=(0.0, seat.location.y, seat_post.location.z + 0.23 + gap_z / 2.0 - 0.01), mat_key="steel")
    print(f"[PREACHER] seat_raise={seat.location.z - 0.49:.3f} shoulder_above_pad={hs:.3f}")
    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        pose_seated()
        R3 = pad.matrix_world.to_3x3()
        n = (R3 @ Vector((0.0, 0.0, 1.0))).normalized()
        t = (R3 @ Vector((0.0, -1.0, 0.0))).normalized()  # a lejtőn lefelé, a testtől el
        p0 = pad.matrix_world @ Vector((0.0, 0.0, 0.035))
        # 25° alatt a csukló a megoldó hatótáv-határán túl (0,985·kar) → a könyök a párnába hajolt.
        a = math.radians(_lerp(25.0, 115.0, u))
        grips = {}
        for s, sx in (("L", 1.0), ("R", -1.0)):
            S = joint_position(rig, "upperarm01", s)
            hs = n.dot(S - p0)
            # Hajlításkor a könyök feletti tricepsz-felszín a bőrhálón hátrafelé domborodik (mért: ~9 mm a párnában).
            sphi = max(0.0, min(0.95, (hs - (UPPER_ARM_R + 0.016 * u)) / up_len[s]))
            E = S + up_len[s] * (math.sqrt(1.0 - sphi * sphi) * t - sphi * n)
            E.x = sx * 0.19
            d = (math.cos(a) * t + math.sin(a) * n).normalized()
            palm = (math.cos(a) * n - math.sin(a) * t).normalized()
            g, rot = forearm_grip(rig, s, E, d, palm)
            grips[s] = g
            rig.hand_t[s].location = g
            rig.hand_rot[s].rotation_euler = rot
            rig.pole[f"elbow.{s}"].location = E + t * 0.25 - n * 0.06  # a váll–könyök síkjában (nincs oldalra húzás)
        bar.location = (0.0, (grips["L"].y + grips["R"].y) * 0.5, (grips["L"].z + grips["R"].z) * 0.5)
        rig.keyframe_all(frame, extra)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.25, -1.65, 1.05), default_aim=(0.0, -0.05, 0.72), default_lens=44)
    return extra


# ------------------------------------------------------------------------------
# Egykezes evezés padon támaszkodva: lépőtávú (ellenoldali láb hátul) stabil állás, egyenes hát.
# ------------------------------------------------------------------------------
def build_one_arm_row(rig, props, spec):
    P = spec.get("params", {})
    az = rig.ankle_rest_z
    extra = []
    bench = props.build_bench(incline_deg=0.0, center_y=-0.15, bench_h=0.45)
    bench.location.x = -0.25
    extra.append(props.build_dumbbell("EQ_Dumbbell.L", parent=rig.hand_rot["L"]))
    rig.curl_fingers(deg=65.0, thumb_deg=50.0)
    # Jobb láb elöl a pad mellett, bal (a húzó kar oldali) láb hátrébb; térdek a lábfej irányában.
    rig.foot_t["R"].location = (0.00, -0.02, az)
    rig.foot_t["R"].rotation_euler = rig.foot_euler_for_dirs("R", (0.05, -1.0, 0.0), (0.0, 0.0, 1.0))
    rig.pole["knee.R"].location = (0.00, -0.70, 0.50)
    rig.foot_t["L"].location = (0.30, 0.40, az)
    rig.foot_t["L"].rotation_euler = rig.foot_euler_for_dirs("L", (0.12, -1.0, 0.0), (0.0, 0.0, 1.0))
    rig.pole["knee.L"].location = (0.32, -0.30, 0.50)
    rig.hand_t["R"].location = (-0.20, -0.44, 0.48)
    rig.hand_rot["R"].rotation_euler = rig.wrist_euler_for_dirs("R", (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
    rig.pole["elbow.R"].location = (-0.20, -0.24, 0.76)
    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.14, 0.16, 0.80), pitch_deg=72.0)
        rig.pose_spine_and_head(head_pitch_deg=-26.0, scap_retract_deg=8.0 * u)
        shoulder = joint_position(rig, "upperarm01", "L")
        rig.hand_t["L"].location = shoulder + Vector((0.06, _lerp(0.02, 0.23, u), _lerp(-0.45, -0.19, u)))
        rig.hand_rot["L"].rotation_euler = rig.wrist_euler_for_dirs("L", (0.0, 0.0, -1.0), (-1.0, 0.0, 0.0))
        rig.pole["elbow.L"].location = shoulder + Vector((0.08, 0.42, 0.07))
        rig.keyframe_all(frame, extra)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.45, -1.75, 1.15), default_aim=(0.0, -0.10, 0.68), default_lens=44)
    return extra


# ------------------------------------------------------------------------------
# Kerékpár: a nyereg magassága a mért csípő–pedál távolsághoz (alsó holtponton ~0,91 lábhossz, enyhén hajlított
# térd), így a megoldónak nem kell a medencét a nyeregről oldalra/előre tolnia; abroncs + küllős kerék.
# ------------------------------------------------------------------------------
def build_cycling(rig, props, spec):
    import tp_bike
    P = spec.get("params", {})
    frames = int(P.get("frames", 48))
    rig.scn.frame_end = frames
    az = rig.ankle_rest_z
    extra = []
    steps = 12
    root_pos, pitch = (0.0, 0.25, 0.99), 34.0
    # 1) Mérés ideiglenes (nem EQ_) nyergen: a csípőízület magassága a nyereg felszíne fölött.
    tmp = props.box("TMP_SaddleProbe", (0.15, 0.26, 0.05), loc=(0.0, 0.28, 0.88 - 0.025), mat_key="pad", bevel=0.0)
    rig.scn.frame_set(1)
    rig.reset_pose()
    rig.set_root_transform(root_pos, pitch_deg=pitch)
    rig.pose_spine_and_head(head_pitch_deg=-18.0)
    rig.rest_body_on([tmp], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)
    hips = [joint_position(rig, "upperleg01", s) for s in ("L", "R")]
    H = (hips[0] + hips[1]) * 0.5
    h = H.z - 0.88
    hx = 0.5 * (abs(hips[0].x) + abs(hips[1].x))
    bpy.data.objects.remove(tmp, do_unlink=True)
    target = 0.91 * rig.leg_reach
    dx = tp_bike.PEDAL_X - hx
    D = math.sqrt(max(1e-6, target * target - dx * dx)) - tp_bike.CRANK_R
    cz, cy = tp_bike.CRANK.z + az, tp_bike.CRANK.y
    saddle_top = cz - h + math.sqrt(max(1e-6, D * D - (H.y - cy) ** 2))
    print(f"[CYCLING] hip_above_saddle={h:.3f} leg={rig.leg_reach:.3f} saddle_top={saddle_top:.3f}")
    _, crank, pedals, bar_z = tp_bike.build_fitted_bicycle(props, saddle_top)
    saddle = bpy.data.objects["EQ_Bike_Saddle"]
    extra.extend([crank, pedals["L"], pedals["R"]])
    rig.curl_fingers(deg=65.0, thumb_deg=50.0)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.hand_t[s].location = (sx * 0.20, -0.39, bar_z)
        rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
        rig.pole[f"elbow.{s}"].location = (sx * 0.26, -0.22, bar_z - 0.08)
    for k in range(steps + 1):
        f = 1 + round(k * frames / steps)
        ang = 2.0 * math.pi * (k / steps)
        rig.scn.frame_set(f)
        rig.reset_pose()
        crank.rotation_euler = (ang, 0.0, 0.0)
        pedals["L"].rotation_euler = (-ang, 0.0, 0.0)
        pedals["R"].rotation_euler = (-ang, 0.0, 0.0)
        rig.set_root_transform(root_pos, pitch_deg=pitch)
        rig.pose_spine_and_head(head_pitch_deg=-18.0)
        bpy.context.view_layer.update()
        for s, sx in (("L", 1.0), ("R", -1.0)):
            p_w = pedals[s].matrix_world.to_translation()
            rig.foot_t[s].location = p_w + Vector((0.0, 0.0, az))
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole[f"knee.{s}"].location = (sx * 0.21, p_w.y - 0.55, p_w.z + 0.42)
        rig.rest_body_on([saddle], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)
        rig.keyframe_all(f, extra)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.45, -1.85, 1.22), default_aim=(0.0, 0.0, 0.85), default_lens=40)
    return extra


# ------------------------------------------------------------------------------
# Hason fekvő lábhajlítás: mellkas/medence/comb a párnán, térd a párna végénél a gép forgáspontjában,
# a görgő a boka HÁTSÓ oldalán (Achilles), a lábszár 22°-ról ~105°-ig hajlik; kéz a párna alatti fogantyún.
# ------------------------------------------------------------------------------
LYING_PAD = ("spine", "pelvis", "breast", "clavicle", "shoulder", "root", "upperleg")


def build_lying_leg_curl(rig, props, spec):
    P = spec.get("params", {})
    extra = []
    bench_h = 0.52
    props.build_bench(incline_deg=0.0, center_y=-0.22, bench_h=bench_h)
    pad = bpy.data.objects["EQ_Bench_Pad"]
    shin = {s: rig.bones[f"lowerleg01.{s}"].length + rig.bones[f"lowerleg02.{s}"].length for s in ("L", "R")}
    thigh = rig.bones["upperleg01.L"].length + rig.bones["upperleg02.L"].length
    L_r = 0.5 * (shin["L"] + shin["R"]) - 0.06
    h_r = 0.115  # görgő sugara (0,075) + lábszár/boka hátsó felszíne (~0,04)
    pivot = props.empty("EQ_MachinePivot", (0.0, 0.44, bench_h))
    props.cylinder("EQ_LeverArm", 0.022, L_r, axis="Y", loc=(0.33, L_r / 2.0, 0.0), parent=pivot, mat_key="steel")
    props.cylinder("EQ_LeverLink", 0.018, h_r, axis="Z", loc=(0.33, L_r, h_r / 2.0), parent=pivot, mat_key="steel")
    props.cylinder("EQ_RollerPad", 0.075, 0.54, axis="X", loc=(0.0, L_r, h_r), parent=pivot, mat_key="pad")
    extra.append(pivot)
    rig.curl_fingers(deg=70.0, thumb_deg=55.0)
    hand = {}
    K = None
    # Próba-lábcél (vízszintes lábszár a párna végén túl): az 1. illesztést különben a nyugalmi, álló lábcél
    # torzítja (lefelé húzza a combot, a test ~5 cm-rel a párna fölé kerül).
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.10, 0.84, bench_h + 0.10)
    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.0, 0.62), pitch_deg=90.0)
        rig.pose_spine_and_head(spine_pitch_deg=-3.0, head_pitch_deg=-22.0)
        rig.rest_body_on([pad], (0.0, 0.0, 1.0), groups=LYING_PAD)
        if K is None:
            # Forgáspont a térdízületnél: csípőízület + combhossz a párna mentén (+Y), a combbal egy magasságban.
            hj = (joint_position(rig, "upperleg01", "L") + joint_position(rig, "upperleg01", "R")) * 0.5
            K = Vector((0.0, hj.y + thigh, hj.z))
            sh = (joint_position(rig, "upperarm01", "L") + joint_position(rig, "upperarm01", "R")) * 0.5
            for s, sx in (("L", 1.0), ("R", -1.0)):
                g = Vector((sx * 0.24, sh.y - 0.16, bench_h - 0.10))
                hand[s] = g
                # Fogantyú a párna eleje mellett (Y tengelyű markolat + talpcső a padlóig).
                props.cylinder(f"EQ_CurlHandle.{s}", 0.016, 0.12, axis="Y", loc=g, mat_key="steel")
                props.cylinder(f"EQ_CurlHandlePost.{s}", 0.014, g.z - 0.03, axis="Z",
                               loc=(g.x, g.y - 0.075, (g.z + 0.03) / 2.0), mat_key="dark")
        pivot.location = K
        a = math.radians(_lerp(22.0, 105.0, u))  # 22° alatt a nyújtott láb a megoldó hatótávján túl
        pivot.rotation_euler = (a, 0.0, 0.0)
        bpy.context.view_layer.update()
        d = Vector((0.0, math.cos(a), math.sin(a)))
        p = Vector((0.0, -math.sin(a), math.cos(a)))
        for s, sx in (("L", 1.0), ("R", -1.0)):
            kx = Vector((sx * 0.10, 0.0, 0.0))
            rig.foot_t[s].location = K + kx + d * shin[s]
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, -p, d)
            rig.pole[f"knee.{s}"].location = K + kx + Vector((sx * 0.04, -0.05, -0.40))
            rig.hand_t[s].location = hand[s]
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
            rig.pole[f"elbow.{s}"].location = hand[s] + Vector((sx * 0.20, 0.10, 0.20))
        rig.rest_body_on([pad], (0.0, 0.0, 1.0), groups=LYING_PAD)  # a végső lábcéllal
        rig.keyframe_all(frame, extra)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.45, -1.75, 1.15), default_aim=(0.0, -0.15, 0.72), default_lens=42)
    return extra


# ------------------------------------------------------------------------------
# Combközelítő gép: far az ülésen, a comb a csípőből vízszintesen nyílik/zár (40° → 16°), a párna a térd
# belső oldalán a combbal együtt fordul (illesztve), a láb a combbal együtt mozgó lábtartón.
# ------------------------------------------------------------------------------
def build_hip_adduction(rig, props, spec):
    from tp_templates import _seat_and_back
    P = spec.get("params", {})
    az = rig.ankle_rest_z
    extra = []
    props.build_bench(incline_deg=78.0, center_y=0.34, bench_h=0.38)
    pads = {s: props.box(f"EQ_ThighPad.{s}", (0.08, 0.24, 0.16), mat_key="pad") for s in ("L", "R")}
    rests = {s: props.box(f"EQ_FootRest.{s}", (0.11, 0.22, 0.03), mat_key="steel") for s in ("L", "R")}
    extra.extend(list(pads.values()) + list(rests.values()))
    rig.curl_fingers(deg=65.0, thumb_deg=50.0)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
        rig.pole[f"elbow.{s}"].location = (sx * 0.30, 0.24, 0.74)
    thigh = rig.bones["upperleg01.L"].length + rig.bones["upperleg02.L"].length
    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.02, 0.50), pitch_deg=-8.0)
        rig.pose_spine_and_head()
        if frame == 1:
            for s, sx in (("L", 1.0), ("R", -1.0)):  # próba-lábcél az 1. ültetéshez (nem a nyugalmi álló cél)
                rig.foot_t[s].location = (sx * 0.34, -0.50, az + 0.035)
        _seat_and_back(rig, frame, seat_hands=True)
        th = math.radians(_lerp(40.0, 16.0, u))
        for s, sx in (("L", 1.0), ("R", -1.0)):
            Hj = joint_position(rig, "upperleg01", s)
            t = Vector((sx * math.sin(th), -math.cos(th), -0.04)).normalized()
            n_in = Vector((-sx * math.cos(th), -math.sin(th), 0.0))
            K = Hj + t * thigh
            A = Vector((K.x + t.x * 0.10, K.y - 0.14, az + 0.035))
            rig.foot_t[s].location = A
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (t.x, t.y, 0.0), (0.0, 0.0, 1.0))
            rig.pole[f"knee.{s}"].location = K + t * 0.30 + Vector((0.0, 0.0, 0.12))
            rests[s].location = (A.x, A.y - 0.04, A.z - az - 0.019)
            rests[s].rotation_euler = (0.0, 0.0, sx * th)
            pads[s].location = Hj + t * (thigh * 0.88) + n_in * 0.11 + Vector((0.0, 0.0, 0.02))
            pads[s].rotation_euler = (0.0, 0.0, sx * th)
        bpy.context.view_layer.update()
        rig.rest_body_on([bpy.data.objects["EQ_Bench_Seat"]], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)  # a végső lábcéllal
        for s, sx in (("L", 1.0), ("R", -1.0)):
            n_in = Vector((-sx * math.cos(th), -math.sin(th), 0.0))
            rig.fit_equipment(pads[s], [pads[s]], -n_in, gap=0.008, groups=(f"upperleg01.{s}", f"upperleg02.{s}", f"lowerleg01.{s}"))
        rig.keyframe_all(frame, extra)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(1.35, -2.45, 1.25), default_aim=(0.0, -0.15, 0.72), default_lens=42)
    return extra


OVERRIDES = {
    ("core-rotation", "russian_twist"): build_russian_twist,
    ("curl-supported", "preacher"): build_preacher,
    ("row-supported", "one_arm"): build_one_arm_row,
    ("cycle-bike", "cycling"): build_cycling,
    ("machine-knee", "lying_curl"): build_lying_leg_curl,
    ("machine-hip", "adduction"): build_hip_adduction,
}
# Guggolás-család (edzői átnézés 1. csomag): térd a lábfej irányában, párhuzamos mélység – tp_squat.py
_SQUAT_SUBS = {"squat-free": ("bodyweight_squat", "goblet", "db_squat", "db_front_squat", "kb_goblet",
                              "prisoner_squat", "single_leg_squat"),
               "squat-bar": ("back_squat", "front_squat")}
for _tpl, _subs in _SQUAT_SUBS.items():
    for _sub in _subs:
        OVERRIDES[(_tpl, _sub)] = lambda rig, props, spec: __import__("tp_squat").build_squat(rig, props, spec)
# Kitörés/fellépés és láb-plyometria (edzői átnézés 1. csomag) – tp_lunge.py
for _key in (("lunge-step", "walking_lunge"), ("lunge-step", "reverse_lunge"), ("lunge-step", "kb_reverse_lunge"),
             ("lunge-step", "lateral_lunge"), ("lunge-supported", "bulgarian"), ("lunge-supported", "step_up")):
    OVERRIDES[_key] = lambda rig, props, spec: __import__("tp_lunge").build_lunge(rig, props, spec)
for _key in (("plyometric", "squat_jump"), ("plyometric", "lunge_jump")):
    OVERRIDES[_key] = lambda rig, props, spec: __import__("tp_lunge").build_leg_plyo(rig, props, spec)

# Fekvőtámasz és plank család (edzői átnézés 2. csomag) – tp_floor_support.py
for _sub in ("standard", "incline", "decline", "diamond", "close", "modified", "pseudo_planche", "pike", "archer"):
    OVERRIDES[("pushup", _sub)] = lambda rig, props, spec: __import__("tp_floor_support").build_pushup(rig, props, spec)
for _key, _fn in ((("hold-floor", "plank"), "build_plank"), (("hold-floor", "side_plank"), "build_side_plank"),
                  (("cycle-body", "mountain_climber"), "build_mountain_climber"),
                  (("cycle-body", "bear_crawl"), "build_bear_crawl"), (("core-quadruped", "bird_dog"), "build_bird_dog")):
    OVERRIDES[_key] = (lambda fn: lambda rig, props, spec: getattr(__import__("tp_floor_hold"), fn)(rig, props, spec))(_fn)
# Gépek és padok (edzői átnézés 3. csomag) – tp_machines.py, tp_benches.py
_BENCH_FNS = {"build_bench_dip", "build_assisted_pullup", "build_oh_triceps", "build_back_extension", "build_seated_calf", "build_cable_crunch", "build_cable_seated", "build_chest_supported_row", "build_concentration_curl", "build_hack_squat"}
for _key, _fn in ((("curl-supported", "preacher"), "build_preacher"),
                  (("machine-linear", "leg_press"), "build_leg_press"), (("machine-linear", "leg_press_calf"), "build_leg_press"),
                  (("machine-linear", "single_leg_press"), "build_leg_press"),
                  (("machine-pivot", "chest_press"), "build_pivot"), (("machine-pivot", "shoulder_press"), "build_pivot"),
                  (("machine-pivot", "pec_deck"), "build_pivot"),
                  (("machine-knee", "leg_extension"), "build_knee_seated"), (("machine-knee", "seated_leg_curl"), "build_knee_seated"),
                  (("machine-knee", "single_seated_curl"), "build_knee_seated"), (("machine-knee", "lying_curl"), "build_lying_curl"),
                  (("machine-hip", "adduction"), "build_hip"), (("machine-hip", "abduction"), "build_hip"),
                  (("dip", "bench_dip"), "build_bench_dip"), (("machine-assisted", "assisted"), "build_assisted_pullup"),
                  (("extension-overhead", "oh_triceps"), "build_oh_triceps"),
                  (("hinge-supported", "hyper_45"), "build_back_extension"),
                  (("machine-calf", "seated"), "build_seated_calf"),
                  (("cable-high", "cable_crunch"), "build_cable_crunch"),
                  (("cable-high", "lat_pulldown"), "build_cable_seated"), (("cable-low", "seated_row"), "build_cable_seated"),
                  (("row-supported", "chest_supported"), "build_chest_supported_row"),
                  (("curl-supported", "concentration"), "build_concentration_curl"),
                  (("machine-linear", "hack_squat"), "build_hack_squat")):
    _mod = "tp_benches" if _fn in _BENCH_FNS else "tp_machines"
    OVERRIDES[_key] = (lambda mod, fn: lambda rig, props, spec: getattr(__import__(mod), fn)(rig, props, spec))(_mod, _fn)
OVERRIDES[("plyometric", "plyo_pushup")] = lambda rig, props, spec: __import__("tp_floor_support").build_plyo_pushup(rig, props, spec)

# Kettlebell-fogások és a súly pályája (edzői átnézés 4. csomag).
for _key, _fn in ((("press-overhead", "kb_press"), "build_press"),
                  (("kb-ballistic", "clean"), "build_clean"),
                  (("kb-ballistic", "swing"), "build_swing"),
                  (("hinge-free", "kb_deadlift"), "build_deadlift"),
                  (("squat-free", "kb_goblet"), "build_goblet")):
    OVERRIDES[_key] = (lambda fn: lambda rig, props, spec: getattr(__import__("tp_kettlebell"), fn)(rig, props, spec))(_fn)


# Variánsok, járás és ugrások (edzői átnézés 5. csomag).
for _sub in ("walking", "hiking", "jogging", "running"):
    OVERRIDES[("cycle-gait", _sub)] = lambda rig, props, spec: __import__("tp_gait").build_gait(rig, props, spec)
for _key, _mod, _fn in ((("cycle-skate", "inline_skating"), "tp_gait", "build_skate"),
                        (("plyometric", "box_jump"), "tp_jumps", "build_box_jump"),
                        (("cycle-body", "jumping_jacks"), "tp_jumps", "build_jumping_jacks"),
                        (("row-free", "pendlay"), "tp_variants", "build_pendlay"),
                        (("hinge-bar", "rdl"), "tp_variants", "build_barbell_hinge"),
                        (("hinge-bar", "stiff_leg"), "tp_variants", "build_barbell_hinge"),
                        (("dip", "dip"), "tp_variants", "build_dip"),
                        (("hang", "hanging_leg"), "tp_variants", "build_hanging_leg_raise")):
    OVERRIDES[_key] = (lambda mod, fn: lambda rig, props, spec: getattr(__import__(mod), fn)(rig, props, spec))(_mod, _fn)


def override(spec):
    return OVERRIDES.get((spec.get("template"), spec.get("params", {}).get("subvariant")))
