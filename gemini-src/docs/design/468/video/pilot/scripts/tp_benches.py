"""TrainPilot #468 – Padok, csigás gépek, függés/tolódzkodás és egyéb támaszos gyakorlatok (edzői átnézés 3.
csomag, a tp_machines.py folytatása; közös segédek ott). Elv: a test támaszpontja, a gép forgáspontja/vezetése és a
terhelés iránya mindkét véghelyzetben látható; a végtag-célpontok a szegmenshosszakból (egyenes alkar/sípcsont).
"""
import math

import bpy
from mathutils import Matrix, Vector

import tp_limbs
from tp_machines import (ANKLE_H, BALL_F, SHIN_R, dense_timeline, forearm, grip_fingers, hub, lock_twist, rod,
                         shin, stretch_lever, thigh, upper_arm)
from tp_pose_targets import forearm_grip, joint_position
from tp_templates import SEAT_GROUPS, _lerp


# ------------------------------------------------------------------------------
# Közös: a medence eltolása, hogy a vállak közepe egy célpontba kerüljön (a póz többi része változatlan).
# ------------------------------------------------------------------------------
def shift_root_to(rig, bone_pair, target, iters=3):
    pb = rig.arm.pose.bones["root"]
    for _ in range(iters):
        bpy.context.view_layer.update()
        c = (joint_position(rig, bone_pair, "L") + joint_position(rig, bone_pair, "R")) * 0.5
        d = Vector(target) - c
        if d.length < 1e-4:
            break
        pb.matrix = rig.aw.inverted() @ Matrix.Translation(d) @ rig.aw @ pb.matrix
    bpy.context.view_layer.update()


# ------------------------------------------------------------------------------
# Padon tolódzkodás (bench dip): lapos tenyér a pad elülső élén (ujjak előre), a csípő közvetlenül a pad előtt
# süllyed, a könyök hátrafelé hajlik (~90°-ig). A vállak helye a kéz fölött a karhosszból (nyújtott fent, a váll a
# csukló fölött), így az egyenes alkar mellett sincs elérési hiba. Láb a padlón, térd ~90°.
# ------------------------------------------------------------------------------
def build_bench_dip(rig, props, spec):
    from tp_floor_support import curl_symmetric, flat_hand, wrist_of, FINGER_DEG, THUMB_DEG
    P = spec.get("params", {})
    az = rig.ankle_rest_z
    extra = []
    lock_twist(rig)
    bench_h = 0.45
    props.build_bench(incline_deg=0.0, center_y=0.72, bench_h=bench_h)
    pad = bpy.data.objects["EQ_Bench_Pad"]
    bpy.context.view_layer.update()  # a szülő (EQ_Bench) eltolása a világmátrixba
    edge_y = pad.matrix_world.to_translation().y - pad.dimensions.y * 0.5
    curl_symmetric(rig, FINGER_DEG, THUMB_DEG)
    grips = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        grips[s] = flat_hand(rig, s, fdir=(0.0, -1.0, 0.0), surface_z=bench_h, xy=(sx * 0.21, edge_y + 0.085))
    reach = rig.reach[("hand", "L")]
    W = {s: wrist_of(rig, s) for s in ("L", "R")}
    Wm = (W["L"] + W["R"]) * 0.5
    up_len, fo_len = upper_arm(rig, "L"), forearm(rig, "L")

    def shoulder_target(u):
        # fent: a váll ~a csukló fölött (0,965·kar); lent: könyök ~90° → váll–csukló = sqrt(U² + F²)
        top = reach * 0.965
        bot = math.sqrt(up_len ** 2 + fo_len ** 2) * 1.02
        dd = _lerp(top, bot, u)
        dy = _lerp(-0.12, -0.15, u)  # a váll a kéz előtt (a far a pad éle előtt, nem a padban)
        return Wm + Vector((0.0, dy, math.sqrt(max(0.0, dd * dd - dy * dy))))

    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.15, edge_y - 0.78, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.18, edge_y - 0.80, 0.70)

    for frame, u, _ in dense_timeline(P, 3):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, edge_y - 0.16, 0.50), pitch_deg=10.0)
        rig.pose_spine_and_head(head_pitch_deg=-6.0)
        st = shoulder_target(u)
        shift_root_to(rig, "upperarm01", st)
        # a far/hát a pad éle előtt (rés >= 1,5 cm): ha nem, a váll előrébb (a kar enyhén hátrafelé dől)
        for _ in range(6):
            m = rig.signed_gap([pad, bpy.data.objects["EQ_Bench_FrontLeg"]], ("pelvis", "spine", "upperleg"))
            if m >= 0.015:
                break
            st = st + Vector((0.0, -(0.015 - m) - 0.004, 0.0))
            shift_root_to(rig, "upperarm01", st)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_t[s].location = grips[s]
            rig.pole[f"elbow.{s}"].location = joint_position(rig, "upperarm01", s) + Vector((sx * 0.06, 0.50, -0.15))
        tp_limbs.keyframe_tracked(rig, frame, extra, elbows={"L": Vector((0.15, 1.0, 0.0)), "R": Vector((-0.15, 1.0, 0.0))})
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.35, -1.75, 1.15), default_aim=(0.0, 0.0, 0.72), default_lens=40)
    return extra


# ------------------------------------------------------------------------------
# Rásegítéses húzódzkodógép: térdelőpárna a gép függőleges vezetőoszlopán futó szánhoz kötve (a párna nem lebeg),
# lent teljes függés (a váll–csukló távolság a karhossz ~96 %-a), fent az áll a rúd fölött. Térdelés: a comb a
# csípőből lefelé, a lábszár vízszintesen hátra a párnán (egyenes sípcsont).
# ------------------------------------------------------------------------------
def build_assisted_pullup(rig, props, spec):
    P = spec.get("params", {})
    extra = []
    lock_twist(rig, ("upperarm02", "upperleg02", "lowerleg02"))
    bar_z = 2.12
    props.build_rack_and_bar(bar_z=bar_z, width=1.18, y_pos=0.0)
    grip_fingers(rig, 70.0, 55.0)
    gx = 0.38
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.hand_t[s].location = (sx * gx, 0.0, bar_z)
        rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), (0.0, -1.0, 0.0))
    bpy.context.view_layer.update()
    W = {s: rig.hand_t[s].location - rig.hand_rot[s].rotation_euler.to_matrix() @ rig.palm_off[s] for s in ("L", "R")}
    reach = rig.reach[("hand", "L")]
    T, Sh = thigh(rig, "L"), shin(rig, "L")
    knee_ang = math.radians(12.0)  # comb a függőlegestől előre
    col_y = 0.52
    sled = props.empty("EQ_AssistSled", (0.0, 0.0, 0.0))
    padw = props.box("EQ_AssistPad", (0.44, 0.34, 0.07), loc=(0.0, 0.0, 0.0), parent=sled, mat_key="pad", bevel=0.012)
    props.box("EQ_AssistArm", (0.10, col_y - 0.10, 0.05), loc=(0.0, (col_y - 0.10) * 0.5 + 0.10, -0.02), parent=sled, mat_key="dark")
    props.box("EQ_AssistCarriage", (0.14, 0.10, 0.20), loc=(0.0, col_y, -0.02), parent=sled, mat_key="dark")
    rod(props, "EQ_AssistColumnPost", Vector((0.0, col_y + 0.07, 0.03)), Vector((0.0, col_y + 0.07, 1.62)), 0.035, "steel")
    props.box("EQ_AssistColumnBase", (0.40, 0.30, 0.04), loc=(0.0, col_y + 0.07, 0.02), mat_key="dark")
    extra.append(sled)

    def place(u):
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.04, 1.2), pitch_deg=_lerp(4.0, -6.0, u))
        rig.pose_spine_and_head(head_pitch_deg=_lerp(4.0, 14.0, u), scap_retract_deg=10.0 * u)
        # lent: a váll–csukló távolság 0,96·kar; fent: a vállak ~ a rúd magasságában (áll a rúd fölött)
        Wm = (W["L"] + W["R"]) * 0.5
        lo = Wm.z - math.sqrt(max(0.0, (reach * 0.975) ** 2 - (gx - 0.18) ** 2 - 0.10 ** 2))
        hi = bar_z - 0.19  # fent az áll a rúd magasságában, a fej a rúd mögött (nem a rúdban)
        z = _lerp(lo, hi, u)
        shift_root_to(rig, "upperarm01", Vector((0.0, _lerp(0.10, 0.20, u), z)))  # fent a mellkas a rúd alá-mögé
        hips = {s: joint_position(rig, "upperleg01", s) for s in ("L", "R")}
        K = {}
        for s, sx in (("L", 1.0), ("R", -1.0)):
            K[s] = hips[s] + Vector((sx * 0.02, -T * math.sin(knee_ang), -T * math.cos(knee_ang)))
            A = K[s] + Vector((0.0, Sh * 0.985, 0.03))
            rig.foot_t[s].location = A
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, 0.25, -1.0), (0.0, 1.0, 0.25))
            rig.pole[f"knee.{s}"].location = K[s] + Vector((0.0, -0.5, -0.05))
            rig.pole[f"elbow.{s}"].location = (sx * 0.44, 0.18, 1.82)
        Km = (K["L"] + K["R"]) * 0.5
        # a párna a lábszár alatt (térdtől hátra), felszíne a lábszár alatt ~5 cm-rel (lábszár sugara)
        sled.location = Vector((0.0, Km.y + 0.17, Km.z - 0.055 - 0.035))
        bpy.context.view_layer.update()
        m = rig.signed_gap([padw], ("lowerleg", "upperleg"))
        if m < 0.006 or m > 0.02:
            sled.location.z -= 0.010 - m
            bpy.context.view_layer.update()

    for frame, u, _ in dense_timeline(P, 3):
        rig.scn.frame_set(frame)
        place(u)
        tp_limbs.keyframe_tracked(rig, frame, extra, direction={"L": Vector((0.0, -1.0, 0.0)), "R": Vector((0.0, -1.0, 0.0))})
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(1.45, -2.75, 1.48), default_aim=(0.0, 0.0, 1.25), default_lens=40)
    return extra


# ------------------------------------------------------------------------------
# Fej fölötti tricepsznyújtás (két kéz egy súlyzón): a könyök a fej mellett fent marad (felkar ~függőleges), az
# alkar a könyök körül fordul a fej mögé. A fogás a könyökből és az alkarhosszból (egyenes alkar), a súlyzó a
# bal kézben, a jobb kéz mellette zár (mint az eredeti sablonban).
# ------------------------------------------------------------------------------
def build_oh_triceps(rig, props, spec):
    P = spec.get("params", {})
    az = rig.ankle_rest_z
    extra = []
    lock_twist(rig, ("upperarm02", "upperleg02"))
    db = props.build_dumbbell("EQ_Dumbbell.C", parent=rig.hand_rot["L"], head_radius=0.075, handle_len=0.15)
    extra.append(db)
    grip_fingers(rig, 66.0, 52.0)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.17, 0.0, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.19, -0.95, 0.50)
    for frame, u, _ in dense_timeline(P, 3):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.0, 0.96), pitch_deg=1.0)
        rig.pose_spine_and_head(spine_pitch_deg=-3.0, head_pitch_deg=4.0)
        hz = _lerp(1.98, 1.56, u)
        hy = _lerp(-0.02, 0.15, u)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_t[s].location = (sx * 0.055, hy, hz)
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), (-sx, 0.0, 0.0))
            rig.pole[f"elbow.{s}"].location = (sx * 0.16, -0.06, 1.72)
        tp_limbs.keyframe_tracked(rig, frame, extra, elbows={"L": Vector((0.25, -1.0, 0.6)), "R": Vector((-0.25, -1.0, 0.6))})
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.35, -1.75, 1.38), default_aim=(0.0, 0.0, 1.22), default_lens=42)
    return extra


# ------------------------------------------------------------------------------
# 45°-os hátnyújtó pad: a láb egyenes vonalban 45°-ban előredőlve; talp a ferde lábtartón, a sarok fölötti
# lábszár hátul a bokahenger alatt, a comb eleje (a csípőhajlat alatt) a csípőpárnán. A mozgás csak a csípőben:
# a törzs a láb vonalából (egyenes 45°) ~85°-kal előre-lefelé hajlik, majd vissza. A pad a testhez épül (a láb
# vonala, a combpárna, a henger és a lábtartó a valós szegmenshosszakból), vázgerendával összekötve.
# ------------------------------------------------------------------------------
def build_back_extension(rig, props, spec):
    P = spec.get("params", {})
    extra = []
    lock_twist(rig)
    rig.curl_fingers(deg=15.0, thumb_deg=15.0)
    T, Sh = thigh(rig, "L"), shin(rig, "L")
    LL = (T + Sh) * 0.985
    a = math.radians(45.0)
    l = Vector((0.0, -math.sin(a), math.cos(a)))  # a láb tengelye (bokától a csípő felé)
    f = Vector((0.0, -math.cos(a), -math.sin(a)))  # a test eleje (előre-le)
    toe = f.copy()
    ankle_z = 0.30
    A = {s: Vector((sx * 0.13, 0.52, ankle_z)) for s, sx in (("L", 1.0), ("R", -1.0))}
    Hm = Vector((0.0, 0.52, ankle_z)) + l * LL
    # lábtartó: a talp alatt, a lábra merőlegesen (normálisa l)
    sole_c = Vector((0.0, 0.52, ankle_z)) - l * (ANKLE_H + 0.02) + toe * 0.05
    fp = props.box("EQ_Hyper_FootPlate", (0.48, 0.26, 0.04), loc=sole_c, mat_key="steel")
    fp.rotation_euler = Matrix((Vector((1.0, 0.0, 0.0)), -toe, l)).transposed().to_euler()
    # bokahenger: a sarok fölött a lábszár mögött
    rc = Vector((0.0, 0.52, ankle_z)) + l * 0.10 - f * (SHIN_R + 0.065 + 0.004)
    props.cylinder("EQ_Hyper_AnkleRoller", 0.065, 0.50, axis="X", loc=rc, mat_key="pad")
    # csípőpárna: a comb eleje alatt; felső éle ~8 cm-rel a csípőízület alatt (a törzs efölött hajlik át)
    pc = Hm - l * 0.21 + f * (0.085 + 0.05)
    hp = props.box("EQ_Hyper_HipPad", (0.44, 0.10, 0.26), loc=pc, mat_key="pad", bevel=0.015)
    hp.rotation_euler = Matrix((Vector((1.0, 0.0, 0.0)), f, l)).transposed().to_euler()  # helyi Y = f (vastagság)
    # váz: talplemez, a lábtartótól a párnáig futó gerenda, oszlopok
    beam_lo = sole_c + f * 0.10 - l * 0.05
    beam_hi = pc + f * 0.10
    rod(props, "EQ_Hyper_BeamTube", beam_lo, beam_hi, 0.035, "dark")
    rod(props, "EQ_Hyper_RollerPost", rc + Vector((0.27, 0.0, 0.0)), Vector((0.27, rc.y, 0.03)), 0.022, "dark")
    rod(props, "EQ_Hyper_RollerPost2", rc + Vector((-0.27, 0.0, 0.0)), Vector((-0.27, rc.y, 0.03)), 0.022, "dark")
    rod(props, "EQ_Hyper_FrontPost", beam_hi, Vector((0.0, beam_hi.y, 0.03)), 0.035, "dark")
    rod(props, "EQ_Hyper_RearPost", beam_lo, Vector((0.0, beam_lo.y, 0.03)), 0.035, "dark")
    props.box("EQ_Hyper_Base", (0.56, abs(beam_hi.y - rc.y) + 0.30, 0.04), loc=(0.0, (beam_hi.y + rc.y) * 0.5, 0.02), mat_key="dark")
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = A[s]
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, toe, l)
    bpy.context.view_layer.update()
    hp_obj = hp

    def pose(u):
        # u=0: lent (törzs ~85°-kal a láb vonala előtt), u=1: egyenes 45°-os vonal
        bend = _lerp(84.0, 0.0, u)
        rig.reset_pose()
        rig.set_root_transform(Hm, pitch_deg=45.0 + bend * 0.75)
        rig.pose_spine_and_head(spine_pitch_deg=bend * 0.25, head_pitch_deg=-10.0)
        shift_root_to(rig, "upperleg01", Hm)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.pole[f"knee.{s}"].location = (A[s] + Hm) * 0.5 + f * 0.6
        ch = joint_position(rig, "spine03")
        up = (joint_position(rig, "neck01") - joint_position(rig, "spine01")).normalized()
        fwd = Vector((0.0, -up.z, up.y)) if up.y >= -1 else up
        for s, sx in (("L", 1.0), ("R", -1.0)):
            # karok keresztben a mellkason: a kéz az ellenoldali váll elé
            rig.hand_t[s].location = ch + up * 0.10 + fwd * 0.15 + Vector((-sx * 0.10, 0.0, 0.0))
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (-sx, 0.0, 0.0), -fwd)
            rig.pole[f"elbow.{s}"].location = ch + fwd * 0.35 + Vector((sx * 0.35, 0.0, 0.0)) - up * 0.15
        bpy.context.view_layer.update()

    # a párna a combhoz (normálisa -f irányban, a combtól el): rés 6 mm a nyújtott helyzetben
    rig.scn.frame_set(1)
    pose(1.0)
    rig.fit_equipment(hp_obj, [hp_obj], -f, gap=0.006, groups=("upperleg",))
    # lent a has/mellkas a párna felső éle fölött hajlik át: ha átfedne, a párna a comb mentén lejjebb kerül
    pose(0.0)
    for _ in range(8):
        m = rig.signed_gap([hp_obj], ("pelvis", "spine", "breast", "clavicle", "neck", "head"))
        if m >= 0.010:
            break
        hp_obj.location = hp_obj.location - l * (0.012 - min(m, 0.0))
        bpy.context.view_layer.update()
    pose(1.0)
    rig.fit_equipment(hp_obj, [hp_obj], -f, gap=0.006, groups=("upperleg",))
    print(f"[BACKEXT] hip={tuple(round(x, 3) for x in Hm)} pad={tuple(round(x, 3) for x in hp_obj.location)}")
    for frame, u, _ in dense_timeline(P, 3):
        rig.scn.frame_set(frame)
        pose(u)
        tp_limbs.keyframe_tracked(rig, frame, extra, direction={"L": f, "R": f})
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.35, -1.65, 1.08), default_aim=(0.0, 0.05, 0.68), default_lens=44)
    return extra


# ------------------------------------------------------------------------------
# Ülő vádligép: far a padon, comb vízszintes, lábszár függőleges; az előláb a megemelt lépcső hátsó élén, a sarok
# szabadon süllyed/emelkedik (bokaszög -14° → +24°). A térd fölötti combpárna a combon fekszik, két oldalsó gépkar
# köti a lábtartó előtti alsó forgásponthoz: a sarokemeléssel a párna a karral együtt fordul fel (terhelés lefelé a
# combon). A kéz a párna tetején.
# ------------------------------------------------------------------------------
def build_seated_calf(rig, props, spec):
    from tp_floor_support import curl_symmetric
    P = spec.get("params", {})
    az = rig.ankle_rest_z
    extra = []
    lock_twist(rig)
    props.build_bench(incline_deg=0.0, center_y=0.56, bench_h=0.45)
    bench_pad = bpy.data.objects["EQ_Bench_Pad"]
    bpy.context.view_layer.update()
    T, Sh = thigh(rig, "L"), shin(rig, "L")
    step_h = 0.10
    hips = {}

    def pose():
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.0, 0.62), pitch_deg=4.0)
        rig.pose_spine_and_head(head_pitch_deg=-6.0)
        rig.rest_body_on([bench_pad], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)

    # a far a pad elején (a pad eleje a térdhajlat mögött)
    front = bench_pad.matrix_world.to_translation().y - bench_pad.dimensions.y * 0.5
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.15, front - 0.40, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.18, front - 0.80, 0.55)
    rig.scn.frame_set(1)
    pose()
    Hm = (joint_position(rig, "upperleg01", "L") + joint_position(rig, "upperleg01", "R")) * 0.5
    # a pad Y mentén eltolva, a test utána újra ültetve
    bench = bpy.data.objects["EQ_Bench"]
    want_front = Hm.y - T + 0.22  # a pad eleje a comb közepe táján: a térd felé lejtő comb nem ér a pad élébe
    bench.location.y += want_front - front
    bpy.context.view_layer.update()
    pose()
    for s in ("L", "R"):
        hips[s] = joint_position(rig, "upperleg01", s)
    Hm = (hips["L"] + hips["R"]) * 0.5
    ball_y = Hm.y - T - 0.02 - BALL_F + 0.03  # az előláb a lépcső hátsó élén
    step_top = az - ANKLE_H + step_h  # a talp síkja a lépcsőn (nyugalmi boka-magasság + lépcső)
    step = props.box("EQ_CalfStep", (0.50, 0.16, step_h), loc=(0.0, ball_y - 0.08 + 0.015, step_h * 0.5), mat_key="steel")

    def foot_at(s, sx, phi_deg):
        ph = math.radians(phi_deg)
        fdir = Vector((0.0, -math.cos(ph), -math.sin(ph)))  # sarok→lábujj; plantárflexió: a lábujj lefelé
        e = Vector((0.0, -math.sin(ph), math.cos(ph)))
        B = Vector((sx * 0.15, ball_y, step_top + 0.004))
        return B - fdir * BALL_F + e * ANKLE_H, fdir, e

    def thigh_pose(s, A):
        # a térd a boka fölött (függőleges lábszár), a comb a csípőtől a térdig
        Kz = A.z + Sh * 0.985
        return Vector((A.x - (0.02 if s == "L" else -0.02), A.y, Kz))

    # combpárna + két oldalsó kar az alsó első forgásponthoz
    piv_y, piv_z = ball_y - 0.30, 0.20
    tpad = props.box("EQ_Calf_KneePad", (0.56, 0.16, 0.08), mat_key="pad", bevel=0.02)
    tips = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        c = Vector((sx * 0.31, piv_y, piv_z))
        hub(props, f"EQ_CalfLeverHub.{s}", c, (1.0, 0.0, 0.0), radius=0.045, length=0.06)
        rod(props, f"EQ_CalfLeverPost.{s}", c, Vector((c.x, c.y, 0.03)), 0.025, "dark")
        props.box(f"EQ_CalfLeverBracket.{s}", (0.04, 0.06, 0.10), loc=(sx * 0.30, 0.0, -0.05), parent=tpad, mat_key="dark")
        tips[s] = props.empty(f"EQ_CalfLeverTip.{s}", (sx * 0.30, 0.0, -0.09), parent=tpad, size=0.02)
        stretch_lever(props, f"EQ_CalfLever.{s}", c, tips[s], radius=0.02)
    extra.append(tpad)
    curl_symmetric(rig, 20.0, 10.0)

    for frame, u, _ in dense_timeline(P, 6):
        rig.scn.frame_set(frame)
        phi = _lerp(-14.0, 24.0, u)
        K = {}
        for s, sx in (("L", 1.0), ("R", -1.0)):
            A, fdir, e = foot_at(s, sx, phi)
            rig.foot_t[s].location = A
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, fdir, e)
            K[s] = thigh_pose(s, A)
            rig.pole[f"knee.{s}"].location = K[s] + Vector((0.0, -0.5, 0.1))
        pose()

        def place_pad(actual):
            if actual:
                Kc = (joint_position(rig, "lowerleg01", "L") + joint_position(rig, "lowerleg01", "R")) * 0.5
                Hc = (joint_position(rig, "upperleg01", "L") + joint_position(rig, "upperleg01", "R")) * 0.5
            else:
                Kc, Hc = (K["L"] + K["R"]) * 0.5, Hm
            td = (Kc - Hc).normalized()  # comb iránya
            nup = Vector((0.0, -td.z, td.y))
            if nup.z < 0:
                nup = -nup
            tpad.location = Hc + td * ((Kc - Hc).length - 0.11) + nup * 0.135
            tpad.rotation_euler = Matrix((Vector((1.0, 0.0, 0.0)), td, nup)).transposed().to_euler()
            bpy.context.view_layer.update()
            m = rig.signed_gap([tpad], ("upperleg", "lowerleg01"))
            tpad.location = tpad.location - nup * (m - 0.020)
            bpy.context.view_layer.update()
            return td, nup

        td, nup = place_pad(False)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            # tenyér a párna tetején, elöl (az alkar felülről-hátulról érkezik, nem a párna hátsó élén át)
            g = tpad.matrix_world @ Vector((sx * 0.17, 0.08, 0.04)) + nup * 0.065
            rig.hand_t[s].location = g
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, td, nup)
            rig.pole[f"elbow.{s}"].location = g + Vector((sx * 0.30, 0.15, 0.45))
        # a párna a megoldott (végső) comb fölé: a párnát a test után kulcsozzuk (a megoldó nem tolja el a medencét)
        tp_limbs.keyframe_tracked(rig, frame, extra, direction={"L": Vector((0.0, -1.0, 0.3)), "R": Vector((0.0, -1.0, 0.3))})
        if frame <= rig.scn.frame_end:
            place_pad(True)
            tpad.keyframe_insert("location", frame=frame)
            tpad.keyframe_insert("rotation_euler", frame=frame)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.35, -1.65, 0.92), default_aim=(0.0, 0.0, 0.65), default_lens=44)
    return extra


# ------------------------------------------------------------------------------
# Térdelő kábeles hasprés: térd a padlón, a comb ~függőleges (a csípő a térd fölött rögzített), a kötélvégek a
# fej két oldalán. A mozgás gerinchajlítás: a bordakosár a medence felé gördül (gerinc 6° → 64°, a medence csak
# ~12°-ot billen), a csípő helye nem változik. Kábel a felső csigától a két kéz közé.
# ------------------------------------------------------------------------------
def build_cable_crunch(rig, props, spec):
    P = spec.get("params", {})
    az = rig.ankle_rest_z
    extra = []
    lock_twist(rig)
    anchors = [(0.0, -0.45, 2.15)]
    _, _, lines, ropes = props.build_cable_station(anchors, rope_ends=True, bar_width=0.0, tower_y=-1.05)
    for r_ob, sk in zip(ropes, ("L", "R")):
        r_ob.parent = rig.hand_rot[sk]
        r_ob.location = (0.0, 0.0, 0.0)
    extra.extend(ropes)
    extra.extend(lines)
    grip_fingers(rig, 70.0, 55.0)
    T, Sh = thigh(rig, "L"), shin(rig, "L")
    Ky = 0.10
    Hm = Vector((0.0, Ky + 0.03, 0.065 + T * 0.99))
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.15, Ky + Sh * 0.97, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))
        rig.ground_foot(s)
        rig.pole[f"knee.{s}"].location = (sx * 0.17, Ky - 0.5, 0.10)

    for frame, u, _ in dense_timeline(P, 3):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform(Hm, pitch_deg=_lerp(8.0, 20.0, u))
        rig.pose_spine_and_head(spine_pitch_deg=_lerp(6.0, 64.0, u), head_pitch_deg=_lerp(-8.0, -22.0, u))
        shift_root_to(rig, "upperleg01", Hm)
        hd = joint_position(rig, "head")
        nk = joint_position(rig, "neck01")
        up = (hd - nk).normalized()
        fwd = Vector((0.0, -up.z, up.y))
        for s, sx in (("L", 1.0), ("R", -1.0)):
            g = hd + Vector((sx * 0.115, 0.0, 0.0)) + fwd * 0.05 - up * 0.02
            rig.hand_t[s].location = g
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (up + fwd * 0.4).normalized(), Vector((sx, 0.0, 0.0)))
            rig.pole[f"elbow.{s}"].location = g + Vector((sx * 0.25, 0.0, 0.0)) + fwd * 0.25 - up * 0.35
        bpy.context.view_layer.update()
        props.update_cable_segment(lines[0], anchors[0], (rig.hand_t["L"].location + rig.hand_t["R"].location) / 2.0)
        tp_limbs.keyframe_tracked(rig, frame, extra, direction={"L": Vector((0.0, -1.0, 0.0)), "R": Vector((0.0, -1.0, 0.0))})
        if frame <= rig.scn.frame_end:
            bpy.context.view_layer.update()
            gp = (rig.hand_rot["L"].location + rig.hand_rot["R"].location) / 2.0
            props.update_cable_segment(lines[0], anchors[0], gp)
            for dp in ("location", "rotation_euler", "scale"):
                lines[0].keyframe_insert(dp, frame=frame)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.45, -1.75, 1.28), default_aim=(0.0, -0.15, 1.05), default_lens=42)
    return extra


# ------------------------------------------------------------------------------
# Ülő csigás gépek. Lehúzó: a comb a térdrögzítő párna alatt, fent teljesen nyújtott kar (a rúd a váll fölött a
# karhossz ~93 %-án), lent a rúd a felső mellkas előtt. Evezőgép: az ülés hátrébb, a talp a torony előtti ferde
# lábtámaszon (enyhén hajlított térd), előrenyúlásból (törzs ~16° előre, nyújtott kar) a hasig húz (törzs ~függőleges).
# ------------------------------------------------------------------------------
def build_cable_seated(rig, props, spec):
    P = spec.get("params", {})
    sub = P.get("subvariant", "lat_pulldown")
    lat = sub == "lat_pulldown"
    az = rig.ankle_rest_z
    extra = []
    lock_twist(rig)
    anchors = [(0.0, -0.45, 2.15)] if lat else [(0.0, -1.00, 0.42)]
    _, _, lines, bar = props.build_cable_station(anchors, rope_ends=False, bar_width=0.84 if lat else 0.34,
                                                 tower_y=-1.05 if lat else None)
    rig.hold(bar)
    extra.append(bar)
    extra.extend(lines)
    grip_fingers(rig, 68.0, 52.0)
    props.build_bench(incline_deg=0.0, center_y=0.46 if lat else 0.62, bench_h=0.45)
    pad = bpy.data.objects["EQ_Bench_Pad"]
    bpy.context.view_layer.update()
    T, Sh = thigh(rig, "L"), shin(rig, "L")
    reach = rig.reach[("hand", "L")]
    front = pad.matrix_world.to_translation().y - pad.dimensions.y * 0.5
    hip_y = front + 0.16
    if lat:
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.foot_t[s].location = (sx * 0.18, hip_y - T - 0.04, az)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole[f"knee.{s}"].location = (sx * 0.20, hip_y - T - 0.5, 0.55)
        knee_dir = None
    else:
        # ferde lábtámasz (a talp síkja ~70°-ban), a torony előtt, a vázhoz kötve
        fy = -0.62
        fpn = Vector((0.0, math.cos(math.radians(70.0)), math.sin(math.radians(70.0)) * 0.0 + 0.34)).normalized()
        fpn = Vector((0.0, 0.94, 0.34)).normalized()  # a támasz felülete a test felé-fel
        foot_c = Vector((0.0, fy, 0.24))
        fr = props.box("EQ_RowFootRest", (0.50, 0.04, 0.30), loc=foot_c, mat_key="steel")
        fr.rotation_euler = Matrix((Vector((1.0, 0.0, 0.0)), fpn, Vector((1.0, 0.0, 0.0)).cross(fpn))).transposed().to_euler()
        rod(props, "EQ_RowFootRestTube", foot_c - fpn * 0.03 + Vector((0.0, 0.0, -0.10)), Vector((0.0, fy - 0.05, 0.03)), 0.03, "dark")
        toe_d = Vector((1.0, 0.0, 0.0)).cross(fpn)  # a támasz síkjában felfelé
        if toe_d.z < 0:
            toe_d = -toe_d
        for s, sx in (("L", 1.0), ("R", -1.0)):
            A = foot_c + Vector((sx * 0.14, 0.0, 0.0)) + fpn * (ANKLE_H + 0.022) - toe_d * 0.03
            rig.foot_t[s].location = A
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, toe_d, fpn)
            rig.pole[f"knee.{s}"].location = A + Vector((sx * 0.06, 0.25, 0.55))
        knee_dir = {"L": Vector((0.0, -0.2, 1.0)), "R": Vector((0.0, -0.2, 1.0))}

    def pose(u):
        rig.reset_pose()
        pitch = _lerp(4.0, -4.0, u) if lat else _lerp(16.0, -4.0, u)
        rig.set_root_transform((0.0, hip_y, 0.58), pitch_deg=pitch)
        rig.pose_spine_and_head(head_pitch_deg=8.0 if lat else 0.0, scap_retract_deg=10.0 * u)
        rig.rest_body_on([pad], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)

    thigh_pad = None
    if lat:
        rig.scn.frame_set(1)
        pose(0.0)
        Km = (joint_position(rig, "lowerleg01", "L") + joint_position(rig, "lowerleg01", "R")) * 0.5
        thigh_pad = props.cylinder("EQ_ThighHoldPad", 0.06, 0.50, axis="X", loc=(0.0, Km.y + 0.10, Km.z + 0.20), mat_key="pad")
        bpy.context.view_layer.update()
        rig.fit_equipment(thigh_pad, [thigh_pad], (0.0, 0.0, -1.0), gap=0.012, groups=("upperleg",))
        c = thigh_pad.location
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rod(props, f"EQ_ThighHoldTube.{s}", Vector((sx * 0.25, c.y, c.z)), Vector((sx * 0.31, c.y, c.z)), 0.02, "dark")
            rod(props, f"EQ_ThighHoldPost.{s}", Vector((sx * 0.31, c.y, c.z)), Vector((sx * 0.31, c.y, 0.03)), 0.025, "dark")

    for frame, u, _ in dense_timeline(P, 3):
        rig.scn.frame_set(frame)
        pose(u)
        S = (joint_position(rig, "upperarm01", "L") + joint_position(rig, "upperarm01", "R")) * 0.5
        for s, sx in (("L", 1.0), ("R", -1.0)):
            if lat:
                gx = 0.40
                # a csukló a váll fölött a karhossz 95 %-án, a fogáspont a tenyérközépen (+~6 cm az ujjak felé)
                top = S + Vector((0.0, -0.10, math.sqrt(max(0.0, (reach * 0.95) ** 2 - (gx - 0.18) ** 2 - 0.10 ** 2)) + 0.06))
                bot = S + Vector((0.0, -0.16, -0.06))
                g = top.lerp(bot, u)
                g.x = sx * gx
                fd, pd = (0.0, 0.0, 1.0), (0.0, -1.0, 0.0)
                el = Vector((sx * 0.50, S.y + 0.10, g.z - 0.20))
            else:
                gx = 0.06
                d0 = Vector((0.0, -1.0, -0.22)).normalized()
                start = S + d0 * (reach * 0.93)
                belly = joint_position(rig, "spine03") + Vector((0.0, -0.20, -0.02))
                g = start.lerp(belly, u)
                g.x = sx * gx
                fd, pd = (0.0, -1.0, 0.0), (-sx, 0.0, 0.0)
                el = Vector((sx * 0.26, g.y + 0.40, g.z - 0.05))
            rig.hand_t[s].location = g
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, fd, pd)
            rig.pole[f"elbow.{s}"].location = el
        bar.location = (rig.hand_t["L"].location + rig.hand_t["R"].location) / 2.0
        bpy.context.view_layer.update()
        props.update_cable_segment(lines[0], anchors[0], bar.location)
        tp_limbs.keyframe_tracked(rig, frame, extra, direction=knee_dir, sides=("L", "R") if knee_dir else ())
        if frame <= rig.scn.frame_end:
            bpy.context.view_layer.update()
            props.update_cable_segment(lines[0], anchors[0], bar.location)
            for dp in ("location", "rotation_euler", "scale"):
                lines[0].keyframe_insert(dp, frame=frame)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.45, -1.75, 1.28), default_aim=(0.0, -0.15, 1.05), default_lens=42)
    return extra


# ------------------------------------------------------------------------------
# Mellkastámaszos kézisúlyzós evezés: az eredeti sablon testhelyzete és párnája (a mellkas a párnán), de lent a
# súlyzó a váll alatt nyújtott karral lóg (csukló a karhossz ~95 %-án, a fej a padló fölött), fent a könyök hátra,
# a súlyzó a bordák mellett – hosszú húzóút. Sűrített kulcsok.
# ------------------------------------------------------------------------------
def build_chest_supported_row(rig, props, spec):
    P = spec.get("params", {})
    az = rig.ankle_rest_z
    extra = []
    props.box("EQ_ChestPad_Base", (0.40, 0.50, 0.04), loc=(0.0, -0.25, 0.02), mat_key="dark")
    props.box("EQ_ChestPad_Post", (0.06, 0.06, 0.40), loc=(0.0, -0.25, 0.20), mat_key="dark")
    cpad = props.box("EQ_ChestPad", (0.30, 0.60, 0.065), loc=(0.0, -0.294, 0.490), mat_key="pad", bevel=0.012)
    cpad.rotation_euler = (math.radians(-34.8), 0.0, 0.0)
    for s in ("L", "R"):
        extra.append(props.build_dumbbell(f"EQ_Dumbbell.{s}", parent=rig.hand_rot[s]))
    grip_fingers(rig, 65.0, 50.0)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.24, 0.42, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.26, 0.14, 0.48)
    reach = rig.reach[("hand", "L")]
    for frame, u, _ in dense_timeline(P, 3):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.12, 0.56), pitch_deg=55.0)
        rig.pose_spine_and_head(head_pitch_deg=-22.0, scap_retract_deg=10.0 * u)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            S = joint_position(rig, "upperarm01", s)
            bot = S + Vector((sx * 0.04, -0.03, -(reach * 0.95) - 0.07))
            topp = Vector((sx * 0.24, S.y + 0.10, 0.66))
            g = bot.lerp(topp, u)
            g.z = max(g.z, 0.12)  # a súlyzófej a padló fölött
            rig.hand_t[s].location = g
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
            rig.pole[f"elbow.{s}"].location = (sx * 0.30, 0.05, 0.96)
        rig.keyframe_all(frame, extra)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.35, -1.75, 1.15), default_aim=(0.0, 0.0, 0.72), default_lens=42)
    return extra


# ------------------------------------------------------------------------------
# Koncentrált bicepszhajlítás: ülés a pad végén, terpesz; a bal felkar függőlegesen lóg, a könyök hátsó része a bal
# comb belső oldalán támaszkodik (a comb a könyökhöz igazítva), az alkar ~12°-ról (közel nyújtott) ~125°-ig hajlik.
# A jobb kéz a jobb térden.
# ------------------------------------------------------------------------------
def build_concentration_curl(rig, props, spec):
    P = spec.get("params", {})
    az = rig.ankle_rest_z
    extra = []
    lock_twist(rig)
    props.build_bench(incline_deg=0.0, center_y=0.60, bench_h=0.45)
    pad = bpy.data.objects["EQ_Bench_Pad"]
    extra.append(props.build_dumbbell("EQ_Dumbbell.L", parent=rig.hand_rot["L"]))
    grip_fingers(rig, 68.0, 52.0)
    T, Sh = thigh(rig, "L"), shin(rig, "L")
    U, F = upper_arm(rig, "L"), forearm(rig, "L")
    bpy.context.view_layer.update()

    def pose():
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.12, 0.55), pitch_deg=36.0)
        rig.pose_spine_and_head(spine_pitch_deg=12.0, head_pitch_deg=-20.0)
        rig.rest_body_on([pad], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)

    # becsült láb (terpesz), ültetés, majd a bal comb a könyökhöz
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.36, -0.36, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (sx * 0.3, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.45, -0.70, 0.55)
    rig.scn.frame_set(1)
    pose()
    S = joint_position(rig, "upperarm01", "L")
    E = S + Vector((-0.02, -0.02, -U * 0.99))
    H = joint_position(rig, "upperleg01", "L")
    # a comb belső felszíne a könyök hátsó-külső oldalán: a combtengely ~ 11 cm-rel a könyöktől kifelé-lefelé
    P_th = E + Vector((0.105, 0.03, -0.05))
    td = (P_th - H)
    td.z = min(td.z, 0.0)
    td.normalize()
    K = H + td * T
    feet = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        Ks = K if s == "L" else Vector((-K.x, K.y, K.z))
        feet[s] = Vector((Ks.x + sx * 0.03, Ks.y - 0.03, az))
        rig.foot_t[s].location = feet[s]
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (sx * 0.3, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = Ks + Vector((sx * 0.15, -0.5, 0.15))
    print(f"[CONC] S={tuple(round(x, 3) for x in S)} E={tuple(round(x, 3) for x in E)} K={tuple(round(x, 3) for x in K)}")
    fwd = Vector((-0.30, -1.0, 0.0)).normalized()
    down = Vector((0.0, 0.0, -1.0))
    for frame, u, _ in dense_timeline(P, 3):
        rig.scn.frame_set(frame)
        pose()
        S = joint_position(rig, "upperarm01", "L")
        E = S + Vector((-0.02, -0.02, -U * 0.99))
        a = math.radians(_lerp(12.0, 125.0, u))
        d = (down * math.cos(a) + fwd * math.sin(a)).normalized()
        palm = (-down * math.sin(a) + fwd * math.cos(a)).normalized()
        g, rot = forearm_grip(rig, "L", E, d, palm)
        rig.hand_t["L"].location = g
        rig.hand_rot["L"].rotation_euler = rot
        rig.pole["elbow.L"].location = E + Vector((0.10, 0.20, -0.10))
        KR = joint_position(rig, "lowerleg01", "R")
        rig.hand_t["R"].location = KR + Vector((0.0, 0.0, 0.10))
        rig.hand_rot["R"].rotation_euler = rig.wrist_euler_for_dirs("R", (0.0, -1.0, -0.3), (0.0, 0.0, 1.0))
        rig.pole["elbow.R"].location = KR + Vector((-0.30, 0.20, 0.40))
        tp_limbs.keyframe_tracked(rig, frame, extra, direction={"L": Vector((0.3, -1.0, 0.2)), "R": Vector((-0.3, -1.0, 0.2))},
                                  elbows={"L": Vector((0.3, 1.0, -0.2))})
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.25, -1.65, 1.05), default_aim=(0.0, -0.05, 0.72), default_lens=44)
    return extra


# ------------------------------------------------------------------------------
# Hack guggolás gép: a hát a ~40°-ban hátradőlő háttámlán, a vállpárnák a váll tetején; a szán (háttámla +
# vállpárnák) két párhuzamos vezetősínen fut a háttámla síkjában. A talp az alul-elöl lévő ferde lemezen, a térd a
# lábfej irányában; fent közel nyújtott térd, lent ~90°. Oldalsó 3/4 nézet (a szánút és a térd látható).
# ------------------------------------------------------------------------------
def build_hack_squat(rig, props, spec):
    P = spec.get("params", {})
    extra = []
    lock_twist(rig)
    grip_fingers(rig, 64.0, 50.0)
    T, Sh = thigh(rig, "L"), shin(rig, "L")
    al = math.radians(40.0)
    up_t = Vector((0.0, math.sin(al), math.cos(al)))  # a háttámla/sín iránya (felfelé-hátra)
    nrm = Vector((0.0, -math.cos(al), math.sin(al)))  # a háttámla felszíne a test felé
    plate_tilt = math.radians(18.0)
    toe = Vector((0.0, -math.cos(plate_tilt), math.sin(plate_tilt)))
    fup = Vector((0.0, math.sin(plate_tilt), math.cos(plate_tilt)))
    A0 = Vector((0.0, -0.05, 0.12 + ANKLE_H))  # bokák közepe
    d_top = (T + Sh) * 0.965
    d_bot = math.sqrt(T * T + Sh * Sh - 2.0 * T * Sh * math.cos(math.radians(92.0)))
    # a csípő a bokától a sín irányában (kissé hátrébb: a lábfej a csípővonal előtt)
    line_dir = (up_t + Vector((0.0, 0.10, 0.0))).normalized()

    def hip_at(u):
        return A0 + line_dir * _lerp(d_top, d_bot, u)

    # talplemez
    pc = A0 - fup * (ANKLE_H + 0.02) + toe * 0.05
    plate = props.box("EQ_FootPlate", (0.62, 0.40, 0.05), loc=pc, mat_key="steel")
    plate.rotation_euler = Matrix((Vector((1.0, 0.0, 0.0)), -toe, fup)).transposed().to_euler()
    props.box("EQ_HackBase", (0.80, 1.30, 0.05), loc=(0.0, 0.45, 0.025), mat_key="dark")
    rod(props, "EQ_FootPlatePost", pc - fup * 0.03, Vector((0.0, pc.y, 0.05)), 0.03, "dark")
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = A0 + Vector((sx * 0.16, 0.0, 0.0))
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (toe + Vector((sx * 0.12, 0.0, 0.0))).normalized(), fup)

    def pose(u):
        rig.reset_pose()
        H = hip_at(u)
        rig.set_root_transform(H, pitch_deg=-40.0)
        rig.pose_spine_and_head(head_pitch_deg=30.0)
        shift_root_to(rig, "upperleg01", H)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.pole[f"knee.{s}"].location = (H + A0) * 0.5 + Vector((sx * 0.20, -0.6, 0.1))

    # szán: háttámla + vállpárnák, a háthoz/vállhoz illesztve (a medencéhez képest állandó helyzet)
    sled = props.empty("EQ_HackSled", (0.0, 0.0, 0.0))
    back = props.box("EQ_HackBackPad", (0.42, 0.07, 0.78), mat_key="pad", bevel=0.012)
    back.parent = sled
    rot = Matrix((Vector((1.0, 0.0, 0.0)), -nrm, up_t)).transposed()
    back.rotation_euler = rot.to_euler()
    sp = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        sp[s] = props.box(f"EQ_ShoulderPad.{s}", (0.11, 0.20, 0.07), mat_key="pad", bevel=0.01)
        sp[s].parent = sled
        sp[s].rotation_euler = rot.to_euler()
    rig.scn.frame_set(1)
    pose(0.0)
    H0 = hip_at(0.0)
    sled.location = H0
    back.location = up_t * 0.30 - nrm * 0.20
    bpy.context.view_layer.update()
    rig.fit_equipment(back, [back], nrm, gap=0.008, groups=("spine", "pelvis", "clavicle", "shoulder"))
    for s, sx in (("L", 1.0), ("R", -1.0)):
        Sj = joint_position(rig, "upperarm01", s)
        sp[s].location = (Sj - H0) + up_t * 0.20 - nrm * 0.02
        sp[s].location.x = sx * 0.17
        bpy.context.view_layer.update()
        rig.fit_equipment(sp[s], [sp[s]], -up_t, gap=0.010, groups=("clavicle", "shoulder", "spine", "neck"))
    # vezetősínek a háttámla mögött + kar a szántól a sínekig
    bl = back.location.copy()
    for s, sx in (("L", 1.0), ("R", -1.0)):
        r0 = Vector((sx * 0.30, 0.0, 0.0)) + H0 + bl - nrm * 0.09 - up_t * 0.75
        r1 = Vector((sx * 0.30, 0.0, 0.0)) + hip_at(0.0) + bl - nrm * 0.09 + up_t * 0.55
        r0.x = r1.x = sx * 0.30
        rod(props, f"EQ_HackRail.{s}", r0, r1, 0.025)
        rod(props, f"EQ_HackRailPost.{s}", r1, Vector((r1.x, r1.y, 0.05)), 0.03, "dark")
        rod(props, f"EQ_HackRailFoot.{s}", r0, Vector((r0.x, r0.y, 0.05)), 0.03, "dark")
        car = props.box(f"EQ_HackCarriage.{s}", (0.07, 0.10, 0.22), loc=Vector((sx * 0.30, 0.0, 0.0)) + bl - nrm * 0.09 - Vector((0.0, 0.0, 0.0)), parent=sled, mat_key="dark")
        car.location.x = sx * 0.30
        car.rotation_euler = rot.to_euler()
        props.box(f"EQ_HackCarriageArm.{s}", (0.10, 0.04, 0.04), loc=Vector((sx * 0.24, 0.0, 0.0)) + bl - nrm * 0.06, parent=sled, mat_key="dark")
    extra.append(sled)
    for frame, u, _ in dense_timeline(P, 3):
        rig.scn.frame_set(frame)
        pose(u)
        sled.location = hip_at(u)
        bpy.context.view_layer.update()
        for s, sx in (("L", 1.0), ("R", -1.0)):
            g = sp[s].matrix_world @ Vector((0.0, -0.13, 0.0)) + nrm * 0.03
            rig.hand_t[s].location = g
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, up_t, Vector((-sx, 0.0, 0.0)))
            rig.pole[f"elbow.{s}"].location = g + Vector((sx * 0.30, 0.0, -0.30)) + nrm * 0.2
        tp_limbs.keyframe_tracked(rig, frame, extra)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.55, -1.35, 1.25), default_aim=(0.0, 0.10, 0.85), default_lens=40)
    return extra
