"""TrainPilot #468 – Mind az 52 sablon (és 140 gyakorlat) mozgás- és eszközépítője.

Minden sablonfüggvény egységes aláírást követ:
  build_<family>(rig: AthleteRig, props: PropFactory, spec: dict) -> list[bpy.types.Object]
és visszaadja az extra kulcskockázott eszköz-objektumok listáját (a görbesimításhoz).
"""
import math
import bpy
from mathutils import Euler, Matrix, Vector

from tp_pose_targets import forearm_grip, joint_position
import tp_support
import tp_band
import tp_cables
from tp_hand_pose import curl_bar_grip, keyframe_bar_curl


def _rep_timeline(P):
    """Visszaadja a (frame, phase_u, extra_tag) listát 1 teljes ismétléshez.
    phase_u: 0.0 = kiinduló helyzet, 1.0 = csúcspont (peak).
    """
    frames = int(P.get("frames", 108))
    if frames == 108:
        return [
            (1, 0.0, "start"),
            (13, 0.0, "start_hold"),
            (28, 0.5, "concentric_mid"),
            (43, 1.0, "peak"),
            (55, 1.0, "peak_hold"),
            (79, 0.5, "eccentric_mid"),
            (103, 0.0, "eccentric_end"),
            (109, 0.0, "loop_end"),
        ]
    # Általános skálázás tetszőleges frames értékre
    f1 = 1
    f2 = max(2, round(frames * 0.12))
    f3 = max(f2 + 2, round(frames * 0.40))
    f4 = max(f3 + 1, round(frames * 0.51))
    f5 = max(f4 + 2, round(frames * 0.95))
    return [
        (f1, 0.0, "start"),
        (f2, 0.0, "start_hold"),
        ((f2 + f3) // 2, 0.5, "concentric_mid"),
        (f3, 1.0, "peak"),
        (f4, 1.0, "peak_hold"),
        ((f4 + f5) // 2, 0.5, "eccentric_mid"),
        (f5, 0.0, "eccentric_end"),
        (frames + 1, 0.0, "loop_end"),
    ]


def _lerp(a, b, u):
    return a + (b - a) * u


def _lerp_vec(va, vb, u):
    return Vector(va).lerp(Vector(vb), u)


def _side_u(u, side, mode="bilateral"):
    """Visszaadja az adott oldal (L/R) mozgásfázisát [0..1] bilaterális, egyoldalas vagy váltott módhoz."""
    if mode == "bilateral":
        return u
    if mode == "single_left":
        return u if side == "L" else 0.0
    if mode == "single_right":
        return u if side == "R" else 0.0
    if mode == "alternating":
        # Első félidőben L, másodikban R
        return u if side == "L" else 0.0
    return u


def _alternate_timeline(P):
    """Kétoldali váltott gyakorlatokhoz (pl. archer pushup, dead bug, bird dog, russian twist)."""
    frames = int(P.get("frames", 120))
    q = frames // 4
    return [
        (1, 0.0, 0.0),
        (max(2, q // 2), 0.0, 0.0),
        (q + 4, 1.0, 0.0),
        (q + 10, 1.0, 0.0),
        (2 * q, 0.0, 0.0),
        (2 * q + 6, 0.0, 0.0),
        (3 * q + 4, 0.0, 1.0),
        (3 * q + 10, 0.0, 1.0),
        (frames - 4, 0.0, 0.0),
        (frames + 1, 0.0, 0.0),
    ]


# ==============================================================================
# 1. FEKVŐTÁMASZ CSALÁD: pushup (9 gyakorlat)
# ==============================================================================
def build_pushup(rig, props, spec):
    P = spec.get("params", {})
    sub = P.get("subvariant", "standard")
    az = rig.ankle_rest_z
    hand_half_x = float(P.get("hand_x", 0.24))
    hand_y = float(P.get("hand_y", -0.58))
    hand_z = 0.035
    foot_x = float(P.get("foot_x", 0.13))
    # Csukló–lábujj távolság a karakter méretéhez (váll–csukló 0,49 m + törzs + láb): 0,72 m-nél a
    # lábak összecsuklottak, a test nem került deszka-helyzetbe.
    foot_y = float(P.get("foot_y", 1.02))
    foot_z = az

    if sub == "incline":
        props.build_bench(incline_deg=0.0, center_y=-0.62, bench_h=0.45)
        hand_z = 0.48
        foot_y = 0.68
    elif sub == "decline":
        # Csak a lábfej van a pad végén (a comb/lábszár ne menjen át a pad elején és lábán).
        props.build_bench(incline_deg=0.0, center_y=1.26, bench_h=0.45)
        foot_z = 0.45 + az
        foot_y = 0.74
    elif sub == "modified":
        # Térdelős fekvőtámasz: térd a padlón z=0.06, boka mögötte
        foot_y = 0.78
        foot_z = 0.24
    elif sub == "pike":
        hand_y = -0.42
        foot_y = 0.42
    elif sub == "diamond":
        hand_half_x = 0.055
    elif sub == "close":
        hand_half_x = 0.13
    elif sub == "archer":
        hand_half_x = 0.44
    elif sub == "pseudo_planche":
        hand_y = -0.34

    rig.curl_fingers(deg=4.0, thumb_deg=8.0)

    # Tenyér a talajon/padon, ujjak előre (-Y)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        hx = sx * hand_half_x
        if sub == "diamond":
            fdir = (-sx * 0.45, -0.89, 0.0)
        elif sub == "pseudo_planche":
            fdir = (sx * 0.35, 0.93, 0.0)
        elif sub == "archer":
            fdir = (sx * 0.55, -0.83, 0.0)
        else:
            fdir = (0.0, -1.0, 0.0)
        rig.hand_t[s].location = (hx, hand_y, hand_z)
        rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, fdir, (0.0, 0.0, -1.0))

        rig.foot_t[s].location = (sx * foot_x, foot_y, foot_z)
        # Fekvőtámaszban a lábujj a talajon van, talp hátrafelé (+Y) néz
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))
        rig.ground_foot(s, surface_z=0.45 if sub == "decline" else 0.0)  # lábujjon álló láb: boka a talp-padló érintés magasságában
        rig.pole[f"knee.{s}"].location = (
            sx * foot_x,
            0.28 if sub == "modified" else 0.22,
            0.06 if sub == "modified" else 0.22,
        )

    if sub == "archer":
        tl = _alternate_timeline(P)
        for frame, uL, uR in tl:
            rig.scn.frame_set(frame)
            rig.reset_pose()
            drop = 0.24 * max(uL, uR)
            shift_x = 0.18 * (uL - uR)
            hip_z = 0.48 - drop * 0.55
            pitch = 83.0 + drop * 28.0
            rig.set_root_transform((shift_x, 0.14, hip_z), pitch_deg=pitch)
            rig.pose_spine_and_head(spine_pitch_deg=-4.0, head_pitch_deg=-35.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.pole[f"elbow.{s}"].location = (sx * 0.58, hand_y + 0.24, hand_z + 0.22)
            rig.keyframe_all(frame)
    else:
        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            if sub == "incline":
                hip_z = _lerp(0.66, 0.44, u)
                pitch = _lerp(66.0, 82.0, u)
                hip_y = _lerp(0.10, 0.06, u)
            elif sub == "decline":
                hip_z = _lerp(0.62, 0.34, u)
                pitch = _lerp(94.0, 106.0, u)
                hip_y = 0.12
            elif sub == "modified":
                hip_z = _lerp(0.42, 0.20, u)
                pitch = _lerp(72.0, 86.0, u)
                hip_y = 0.06
            elif sub == "pike":
                hip_z = _lerp(0.84, 0.72, u)
                pitch = _lerp(122.0, 134.0, u)
                hip_y = _lerp(0.06, -0.04, u)
            else:
                hip_z = _lerp(0.48, 0.24, u)
                pitch = _lerp(82.0, 93.0, u)
                hip_y = 0.12

            rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=pitch)
            rig.pose_spine_and_head(spine_pitch_deg=-3.0, head_pitch_deg=-38.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                flare = 0.22 if sub in ("close", "diamond", "pseudo_planche") else 0.38
                rig.pole[f"elbow.{s}"].location = (sx * flare, hand_y + 0.35, hand_z + 0.26)
            rig.keyframe_all(frame)

    rig.smooth_fcurves()
    rig.setup_camera(
        default_loc=(2.35, -1.75, 0.85) if sub not in ("diamond", "archer") else (0.95, -2.15, 0.72),
        default_aim=(0.0, 0.05, 0.36),
        default_lens=42,
    )
    return []


# ==============================================================================
# 2. STATIKUS TALAJTARTÁSOK: hold-floor (4 gyakorlat – mesterséges ismétlés nélkül)
# ==============================================================================
def build_hold_floor(rig, props, spec):
    P = spec.get("params", {})
    sub = P.get("subvariant", "plank")
    P.setdefault("frames", 96)
    rig.scn.frame_end = int(P["frames"])
    az = rig.ankle_rest_z

    # Finom izometrikus légzés-mikromozgás (nincs hamis rep-ciklus)
    frames = int(P["frames"])
    sample_frames = [1, frames // 4, frames // 2, (3 * frames) // 4, frames + 1]

    if sub == "plank":
        # Laza, lapos tenyér a padlón (mint a fekvőtámasz-családban); az élére állított ököl és a félig
        # hajlított ujj is karomszerűnek látszott.
        rig.curl_fingers(deg=4.0, thumb_deg=8.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_t[s].location = (sx * 0.16, -0.60, 0.035)
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
            rig.foot_t[s].location = (sx * 0.13, 0.88, az)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))
            rig.ground_foot(s)  # lábujjon álló láb: boka a talp-padló érintés magasságában
            rig.pole[f"elbow.{s}"].location = (sx * 0.22, -0.36, 0.04)
            rig.pole[f"knee.{s}"].location = (sx * 0.15, 0.25, 0.25)

        for f in sample_frames:
            breath = 0.003 * math.sin(2.0 * math.pi * (f - 1) / frames)
            rig.scn.frame_set(f)
            rig.reset_pose()
            rig.set_root_transform((0.0, 0.02, 0.38 + breath), pitch_deg=86.0)
            rig.pose_spine_and_head(spine_pitch_deg=-2.0, head_pitch_deg=-42.0)
            rig.keyframe_all(f)

    elif sub == "side_plank":
        rig.curl_fingers(deg=30.0, thumb_deg=20.0)
        # Jobb alkaron támaszkodik (roll = -90 fok)
        rig.hand_t["R"].location = (0.0, -0.58, 0.045)
        rig.hand_rot["R"].rotation_euler = rig.wrist_euler_for_dirs("R", (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0))
        rig.pole["elbow.R"].location = (0.0, -0.28, 0.04)

        rig.hand_t["L"].location = (0.0, 0.08, 0.56)
        rig.hand_rot["L"].rotation_euler = rig.wrist_euler_for_dirs("L", (0.0, 1.0, 0.0), (0.0, 0.0, -1.0))
        rig.pole["elbow.L"].location = (-0.18, 0.05, 0.62)

        for s, z_off in (("R", 0.0), ("L", 0.09)):
            rig.foot_t[s].location = (0.0, 0.78, az + z_off)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
            rig.pole[f"knee.{s}"].location = (-0.30, 0.32, 0.28 + z_off)

        for f in sample_frames:
            breath = 0.003 * math.sin(2.0 * math.pi * (f - 1) / frames)
            rig.scn.frame_set(f)
            rig.reset_pose()
            rig.set_root_transform((0.0, 0.12, 0.38 + breath), pitch_deg=86.0, roll_deg=-86.0)
            rig.pose_spine_and_head(head_pitch_deg=-10.0)
            rig.keyframe_all(f)

    elif sub == "hollow_hold":
        rig.curl_fingers(deg=12.0, thumb_deg=15.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_t[s].location = (sx * 0.16, 0.76, 0.36)
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 1.0, 0.35), (-sx, 0.0, 0.0))
            rig.pole[f"elbow.{s}"].location = (sx * 0.24, 0.45, 0.22)
            rig.foot_t[s].location = (sx * 0.12, -0.78, 0.34)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -0.85, 0.52), (0.0, 0.52, 0.85))
            rig.pole[f"knee.{s}"].location = (sx * 0.14, -0.35, 0.24)

        for f in sample_frames:
            breath = 0.003 * math.sin(2.0 * math.pi * (f - 1) / frames)
            rig.scn.frame_set(f)
            rig.reset_pose()
            rig.set_root_transform((0.0, 0.0, 0.11 + breath), pitch_deg=-86.0)
            # Hanyatt fekvésben a pozitív X-forgatás emeli a vállat/fejet (mint a crunchnál); a korábbi negatív
            # érték homorú ívbe vitte a törzset, a fej a padlón, a derék ~11 cm-rel a padló fölött volt.
            rig.pose_spine_and_head(spine_pitch_deg=20.0, head_pitch_deg=12.0)
            rig.keyframe_all(f)

    elif sub == "superman_hold":
        rig.curl_fingers(deg=12.0, thumb_deg=15.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.18), (0.0, 0.0, -1.0))
            rig.foot_t[s].location = (sx * 0.14, 0.82, 0.30)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, 0.3, -0.95), (0.0, 0.95, 0.3))
            rig.pole[f"knee.{s}"].location = (sx * 0.15, 0.42, 0.14)

        for f in sample_frames:
            breath = 0.003 * math.sin(2.0 * math.pi * (f - 1) / frames)
            rig.scn.frame_set(f)
            rig.reset_pose()
            rig.set_root_transform((0.0, 0.0, 0.11 + breath), pitch_deg=92.0)
            rig.pose_spine_and_head(spine_pitch_deg=-24.0, head_pitch_deg=-20.0)
            # Karok a fej elé nyújtva (a vállízülettől egy karhossznyira), a kéz nem takarja az arcot.
            for s, sx in (("L", 1.0), ("R", -1.0)):
                sh = joint_position(rig, "upperarm01", s)
                rig.hand_t[s].location = sh + Vector((sx * 0.07, -0.56, 0.10))
                rig.pole[f"elbow.{s}"].location = sh + Vector((sx * 0.28, -0.28, 0.30))
            rig.keyframe_all(f)

    rig.smooth_fcurves()
    rig.setup_camera(default_loc=(2.35, -1.75, 0.72), default_aim=(0.0, 0.0, 0.26), default_lens=42)
    return []


# ==============================================================================
# 3. TALAJOS ÉS NÉGYKÉZLÁB TÖRZSGYAKORLATOK: core-floor, core-quadruped, core-rotation (5)
# ==============================================================================
def build_core(rig, props, spec):
    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "crunch")
    az = rig.ankle_rest_z

    if tpl == "core-floor":
        if sub == "crunch":
            rig.curl_fingers(deg=25.0, thumb_deg=20.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.foot_t[s].location = (sx * 0.16, -0.58, az)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
                rig.pole[f"knee.{s}"].location = (sx * 0.18, -0.38, 0.56)

            for frame, u, _ in _rep_timeline(P):
                rig.scn.frame_set(frame)
                rig.reset_pose()
                rig.set_root_transform((0.0, 0.05, 0.10), pitch_deg=-88.0)
                # Hanyatt fekvésben a pozitív X-forgatás emeli a vállat/fejet; a korábbi negatív előjel a fejet a
                # padlóba fordította, a megoldó ezért ~24 cm-rel megemelte a medencét.
                curl = _lerp(4.0, 30.0, u)
                rig.pose_spine_and_head(spine_pitch_deg=curl, head_pitch_deg=8.0)
                tp_support.settle(rig, spec)  # derék/hát a padlón (a kéz a ténylegesen fekvő fejhez)
                # Kezek a halántéknál / tarkó mellett
                head_pos = rig.aw @ rig.arm.pose.bones["head"].head
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.hand_t[s].location = (sx * 0.13, head_pos.y + 0.02, head_pos.z + 0.06)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 1.0, 0.2), (-sx, 0.0, 0.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.36, head_pos.y, head_pos.z - 0.05)
                rig.keyframe_all(frame)

        elif sub == "reverse_crunch":
            rig.curl_fingers(deg=8.0, thumb_deg=12.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.24, 0.18, 0.03)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.28, 0.22, 0.08)

            for frame, u, _ in _rep_timeline(P):
                rig.scn.frame_set(frame)
                rig.reset_pose()
                rig.set_root_transform((0.0, 0.05, _lerp(0.10, 0.17, u)), pitch_deg=_lerp(-88.0, -104.0, u))
                # A medence felgördül, a hát felső része a padlón marad (korábban a negatív gerinc-hajlítás a vállat a
                # padlóba vitte, a megoldó ~30 cm-rel emelte a medencét).
                rig.pose_spine_and_head(spine_pitch_deg=_lerp(-4.0, 10.0, u), head_pitch_deg=4.0)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.foot_t[s].location = (sx * 0.14, _lerp(-0.48, -0.14, u), _lerp(0.32, 0.62, u))
                    rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -0.7, 0.7), (0.0, 0.7, 0.7))
                    rig.pole[f"knee.{s}"].location = (sx * 0.16, _lerp(-0.34, 0.02, u), _lerp(0.56, 0.76, u))
                rig.keyframe_all(frame)

        elif sub == "dead_bug":
            rig.curl_fingers(deg=12.0, thumb_deg=15.0)
            for frame, uL, uR in _alternate_timeline(P):
                rig.scn.frame_set(frame)
                rig.reset_pose()
                rig.set_root_transform((0.0, 0.05, 0.10), pitch_deg=-88.0)
                # A fej és a hát a padlón (negatív hajlítás homorú hátat és lógó fejet adott).
                rig.pose_spine_and_head(spine_pitch_deg=2.0, head_pitch_deg=6.0)
                # uL > 0: bal kar + jobb láb nyújt; uR > 0: jobb kar + bal láb nyújt
                for s, sx, u_arm, u_leg in (("L", 1.0, uL, uR), ("R", -1.0, uR, uL)):
                    rig.hand_t[s].location = (
                        sx * 0.18,
                        _lerp(0.36, 0.88, u_arm),
                        _lerp(0.68, 0.16, u_arm),
                    )
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(
                        s, (0.0, _lerp(0.0, 1.0, u_arm), _lerp(1.0, 0.0, u_arm)), (-sx, 0.0, 0.0)
                    )
                    rig.pole[f"elbow.{s}"].location = (sx * 0.24, 0.42, 0.34)
                    rig.foot_t[s].location = (
                        sx * 0.15,
                        _lerp(-0.46, -0.84, u_leg),
                        _lerp(0.46, 0.16, u_leg),
                    )
                    rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -0.7, 0.7), (0.0, 0.7, 0.7))
                    rig.pole[f"knee.{s}"].location = (sx * 0.16, -0.22, _lerp(0.52, 0.22, u_leg))
                rig.keyframe_all(frame)

    elif tpl == "core-quadruped":  # bird-dog
        rig.curl_fingers(deg=6.0, thumb_deg=10.0)
        for frame, uL, uR in _alternate_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            rig.set_root_transform((0.0, 0.24, 0.56), pitch_deg=88.0)
            rig.pose_spine_and_head(spine_pitch_deg=-3.0, head_pitch_deg=-35.0)
            for s, sx, u_arm, u_leg in (("L", 1.0, uL, uR), ("R", -1.0, uR, uL)):
                # Támaszkodó vs kinyújtott kar
                rig.hand_t[s].location = (
                    sx * 0.18,
                    _lerp(-0.34, -0.88, u_arm),
                    _lerp(0.035, 0.58, u_arm),
                )
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(
                    s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0) if u_arm < 0.5 else (-sx, 0.0, 0.0)
                )
                rig.pole[f"elbow.{s}"].location = (sx * 0.22, -0.15, 0.32)

                # Támaszkodó térd/láb vs hátranyújtott láb
                rig.foot_t[s].location = (
                    sx * 0.15,
                    _lerp(0.62, 0.98, u_leg),
                    _lerp(az, 0.56, u_leg),
                )
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))
                rig.ground_foot(s)  # lábujjon álló láb: boka a talp-padló érintés magasságában
                rig.pole[f"knee.{s}"].location = (sx * 0.16, _lerp(0.24, 0.62, u_leg), _lerp(0.06, 0.54, u_leg))
            rig.keyframe_all(frame)

    elif tpl == "core-rotation":  # russian-twist
        rig.curl_fingers(deg=55.0, thumb_deg=45.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.foot_t[s].location = (sx * 0.13, -0.56, 0.22)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -0.85, 0.52), (0.0, 0.52, 0.85))
            rig.pole[f"knee.{s}"].location = (sx * 0.16, -0.34, 0.48)

        for frame, uL, uR in _alternate_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            rig.set_root_transform((0.0, 0.05, 0.14), pitch_deg=-36.0)
            yaw = 38.0 * (uL - uR)
            rig.pose_spine_and_head(spine_pitch_deg=-10.0, spine_yaw_deg=yaw, head_yaw_deg=yaw * 0.6)
            rad = math.radians(yaw)
            shoulders = sum((joint_position(rig, "upperarm01", s) for s in ("L", "R")), Vector()) * 0.5
            hx = shoulders.x + 0.24 * math.sin(rad)
            hy = shoulders.y - 0.25 * math.cos(rad)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (hx + sx * 0.04, hy, shoulders.z - 0.10)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (hx + sx * 0.24, hy + 0.16, 0.34)
            rig.keyframe_all(frame)

    rig.smooth_fcurves()
    rig.setup_camera(
        default_loc=(0.85, -2.25, 1.05) if tpl == "core-rotation" else (2.35, -1.75, 0.78),
        default_aim=(0.0, 0.0, 0.28),
        default_lens=44,
    )
    return []


# ==============================================================================
# 4. CSÍPŐHÍD CSALÁD: bridge (3 gyakorlat)
# ==============================================================================
def build_bridge(rig, props, spec):
    P = spec.get("params", {})
    sub = P.get("subvariant", "glute_bridge")
    az = rig.ankle_rest_z
    extra = []

    bar = None
    if sub == "hip_thrust":
        # A pad széle a lapocka alatt (a felkar ne feküdjön a padon).
        props.build_bench(incline_deg=0.0, center_y=0.86, bench_h=0.44)
        bar = props.build_barbell("EQ_Barbell", bar_len=2.05, plate_radius=0.19)
        rig.hold(bar)
        rig.attach(bar)  # a rúd a csípőn: a megoldó medence-eltolásával együtt mozdul
        extra.append(bar)
        rig.curl_fingers(deg=65.0, thumb_deg=50.0)
    else:
        rig.curl_fingers(deg=8.0, thumb_deg=12.0)

    for s, sx in (("L", 1.0), ("R", -1.0)):
        if sub == "single_leg" and s == "L":
            continue
        rig.foot_t[s].location = (sx * 0.18, -0.56, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.20, -0.44, 0.56)

    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        if sub == "hip_thrust":
            hip_z = _lerp(0.22, 0.46, u)
            pitch = _lerp(-58.0, -88.0, u)
            rig.set_root_transform((0.0, 0.02, hip_z), pitch_deg=pitch)
            rig.pose_spine_and_head(spine_pitch_deg=_lerp(-18.0, 0.0, u), head_pitch_deg=-18.0)
            # Rúd a csípőhajlatban: felülről a testfelszínre ültetve (1 cm rés), nem becsült magasságban;
            # fogás a vállszélességnél a rúdon.
            bar.location = (0.0, 0.03, hip_z + 0.30)
            rig.fit_equipment(bar, [bpy.data.objects["EQ_Barbell_Shaft"]], (0.0, 0.0, -1.0), gap=0.01)
            bz = bar.location.z
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.26, 0.03, bz)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.42, 0.24, hip_z + 0.18)
        else:
            hip_z = _lerp(0.11, 0.34, u)
            # Csípőhídban a csípő a váll fölött: a törzs a csípőtől a váll felé lejt (-90°-nál meredekebb);
            # a korábbi -68° a vállat emelte, a kéz nem érte el a padlót és a medence ~16 cm-t süllyedt.
            pitch = _lerp(-88.0, -114.0, u)
            rig.set_root_transform((0.0, 0.02, hip_z), pitch_deg=pitch)
            # Csúcson a törzs ~24°-ban lejt a váll felé: a fej biccentése nélkül a tarkó érne le, a hát lebegne.
            rig.pose_spine_and_head(spine_pitch_deg=_lerp(-4.0, 0.0, u), head_pitch_deg=_lerp(4.0, 32.0, u))
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.25, 0.16, 0.035)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.28, 0.24, 0.08)
            if sub == "single_leg":
                rig.foot_t["L"].location = (0.18, _lerp(-0.56, -0.82, u), _lerp(0.32, 0.64, u))
                rig.foot_t["L"].rotation_euler = rig.foot_euler_for_dirs("L", (0.0, -0.7, 0.7), (0.0, 0.7, 0.7))
                rig.pole["knee.L"].location = (0.19, -0.44, _lerp(0.56, 0.72, u))
        rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.35, -1.75, 0.78), default_aim=(0.0, -0.10, 0.32), default_lens=42)
    return extra


# ==============================================================================
# 5. PADOS / TALAJOS NYOMÁS, TÁROGATÁS, ÁTHÚZÁS, KOPONYATÖRŐ (12 gyakorlat)
# ==============================================================================
def build_bench_work(rig, props, spec):
    from tp_barbell_grip import press_grip

    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "barbell_flat")
    incline_deg = float(P.get("incline_deg", 32.0 if "incline" in sub else 0.0))
    on_floor = tpl == "press-floor"
    az = rig.ankle_rest_z
    extra = []

    bench_h = 0.08 if on_floor else 0.45
    flat = incline_deg <= 2.0
    if not on_floor:
        # Sík padnál a párna eleje a far előtt (korábban a comb feküdt a pad elején, a medence ~9 cm-rel lebegett).
        props.build_bench(incline_deg=incline_deg, center_y=0.14 if not flat else 0.40, bench_h=0.45,
                          seat_drop=0.07 if incline_deg > 2.0 else 0.0)

    use_bar = "barbell" in sub or sub in ("close_grip", "lying_ez")
    ez_bar = sub == "lying_ez"
    single_arm = "single_arm" in sub
    two_hand_single_db = tpl == "pullover"

    bar = None
    dbs = {}
    if use_bar:
        bar = props.build_barbell("EQ_Barbell", bar_len=2.10, plate_radius=0.165, ez_bar=ez_bar)
        rig.hold(bar)
        extra.append(bar)
    elif two_hand_single_db:
        db = props.build_dumbbell("EQ_Dumbbell.C", parent=rig.hand_rot["L"], head_radius=0.075, handle_len=0.15)
        extra.append(db)
    else:
        for s in (("L",) if single_arm else ("L", "R")):
            dbs[s] = props.build_dumbbell(f"EQ_Dumbbell.{s}", parent=rig.hand_rot[s])
            extra.append(dbs[s])

    bar_press = bar is not None and tpl in ("press-bench", "press-floor")
    if bar_press:
        curl_bar_grip(rig)
    else:
        rig.curl_fingers(deg=66.0, thumb_deg=52.0)

    # Lábak a padlón a pad két oldalán
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.24, -0.58 if not on_floor else -0.68, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.26, -0.54, 0.52)

    inc_rad = math.radians(incline_deg)
    hip_y = -0.14
    hip_z = 0.11 if on_floor else 0.50
    pitch = -(90.0 - incline_deg)

    # Váll pozíció becslése a padon
    sh_y = hip_y + 0.44 * math.cos(inc_rad)
    sh_z = hip_z + 0.44 * math.sin(inc_rad) + 0.06

    grip_x = 0.22 if sub == "close_grip" else (0.36 if use_bar else 0.30)

    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=pitch)
        rig.pose_spine_and_head(spine_pitch_deg=4.0, head_pitch_deg=-12.0 if not flat else 2.0, scap_retract_deg=8.0)
        if flat:
            # Hát/medence a padon vagy a padlón (a valós testgeometriából), a rúdpálya a pózolt vállhoz.
            tp_support.settle(rig, spec)
            _sh = (joint_position(rig, "upperarm01", "L") + joint_position(rig, "upperarm01", "R")) * 0.5
            sh_y, sh_z = _sh.y, _sh.z
        if not on_floor and incline_deg > 2.0:
            # Hát a döntött háttámlán (a párna normálisa mentén), nem 10 cm-rel fölötte.
            rig.rest_body_on([bpy.data.objects["EQ_Bench_BackPad"]], (0.0, -math.sin(inc_rad), math.cos(inc_rad)))

        if tpl in ("press-bench", "press-floor"):
            # u=0: lent a mellkasnál; u=1: kinyomva felfelé
            z_bot = sh_z + (0.14 if on_floor else 0.16)
            z_top = sh_z + 0.50
            y_bot = sh_y - 0.02
            y_top = sh_y - 0.06
            cur_z = _lerp(z_bot, z_top, u)
            cur_y = _lerp(y_bot, y_top, u)

            if bar is not None:
                bar.location = (0.0, cur_y, cur_z)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                us = 0.0 if (single_arm and s == "R") else u
                if single_arm and s == "R":
                    rig.hand_t[s].location = (sx * 0.24, hip_y + 0.05, hip_z + 0.06)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.28, hip_y + 0.15, hip_z + 0.08)
                else:
                    gx = _lerp(grip_x, grip_x * (0.72 if not use_bar else 1.0), us)
                    rig.hand_t[s].location = (sx * gx, cur_y, cur_z)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.44, cur_y - 0.12, sh_z - 0.06)
            if bar_press:
                press_grip(rig)

        elif tpl == "fly-bench":
            # Tárogatás széles köríven (u=0: nyitott ív oldalt; u=1: zárt mellkas fölött)
            ang = _lerp(math.radians(72.0), math.radians(10.0), u)
            arm_l = 0.54
            for s, sx in (("L", 1.0), ("R", -1.0)):
                hx = sx * (0.14 + arm_l * math.sin(ang))
                hz = sh_z + arm_l * math.cos(ang)
                rig.hand_t[s].location = (hx, sh_y - 0.02, hz)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 1.0, 0.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (hx + sx * 0.08, sh_y - 0.06, hz - 0.12)

        elif tpl == "pullover":
            # Áthúzás fej mögé (u=0: mellkas fölött; u=1: fej mögé leengedve)
            ang = _lerp(math.radians(5.0), math.radians(78.0), u)
            arm_l = 0.54
            hy = sh_y + arm_l * math.sin(ang)
            hz = sh_z + arm_l * math.cos(ang)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.055, hy, hz)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.22, hy - 0.06, hz - 0.10)

        elif tpl == "extension-lying":
            # Koponyatörő: felkar enyhén hátradöntve fixen, alkar hajlik homlok/fej mögé (u=0: fenn, u=1: lent)
            el_y = sh_y + 0.08
            el_z = sh_z + 0.30
            hy = _lerp(sh_y + 0.04, sh_y + 0.34, u)
            hz = _lerp(sh_z + 0.56, sh_z + 0.16, u)
            if bar is not None:
                bar.location = (0.0, hy, hz)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.16, hy, hz)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.19, el_y + 0.18, el_z)

        rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    cam_loc = (1.65, -2.25, 1.15) if tpl == "fly-bench" else (2.45, -1.65, 1.18)
    rig.setup_camera(default_loc=cam_loc, default_aim=(0.0, 0.10, 0.62), default_lens=44)
    return extra


# ==============================================================================
# 6. FEJ FÖLÉ NYOMÁS ÉS FEJ MÖGÖTTI TRICEPSZ (6 gyakorlat)
# ==============================================================================
def build_overhead(rig, props, spec):
    from tp_barbell_grip import press_grip

    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "db_ohp")
    az = rig.ankle_rest_z
    extra = []

    bar = None
    if sub == "barbell_ohp":
        bar = props.build_barbell("EQ_Barbell", bar_len=2.10, plate_radius=0.165)
        rig.hold(bar)
        extra.append(bar)
    elif sub == "kb_press":
        kb = props.build_kettlebell("EQ_Kettlebell.L", parent=rig.hand_rot["L"])
        extra.append(kb)
    elif sub == "single_db_ohp":
        db = props.build_dumbbell("EQ_Dumbbell.L", parent=rig.hand_rot["L"])
        extra.append(db)
    elif tpl == "extension-overhead":
        db = props.build_dumbbell("EQ_Dumbbell.C", parent=rig.hand_rot["L"], head_radius=0.075, handle_len=0.15)
        extra.append(db)
    else:
        for s in ("L", "R"):
            extra.append(props.build_dumbbell(f"EQ_Dumbbell.{s}", parent=rig.hand_rot[s]))

    if bar is not None:
        curl_bar_grip(rig)
    else:
        rig.curl_fingers(deg=66.0, thumb_deg=52.0)

    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.17, 0.0, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.19, -0.95, 0.50)

    single_arm = sub in ("kb_press", "single_db_ohp")
    arnold = sub == "arnold"

    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.0, 0.96), pitch_deg=1.0)
        rig.pose_spine_and_head(spine_pitch_deg=-3.0, head_pitch_deg=4.0)

        if tpl == "press-overhead":
            hz = _lerp(1.48, 2.02, u)
            if bar is not None:
                # A rúd és a két tenyér ugyanazt a függőleges pályát követi.
                hz = _lerp(1.47, 1.94, u)
                bar.location = (0.0, _lerp(-0.15, -0.07, u), hz)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                if single_arm and s == "R":
                    rig.hand_t[s].location = (sx * 0.26, -0.02, 0.90)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.30, 0.25, 1.15)
                else:
                    if arnold:
                        # Arnold press: lent áll előtt tenyér befelé, fent tenyér előre
                        hx = sx * _lerp(0.14, 0.26, u)
                        hy = _lerp(-0.22, -0.08, u)
                        p_dir = (
                            -sx * math.cos(u * math.pi / 2.0),
                            -math.sin(u * math.pi / 2.0),
                            0.0,
                        )
                        el_loc = (sx * _lerp(0.16, 0.38, u), _lerp(-0.28, 0.06, u), _lerp(1.22, 1.66, u))
                    else:
                        gx = 0.34 if bar is not None else 0.27
                        hx = sx * _lerp(gx, gx * (0.78 if bar is None else 1.0), u)
                        hy = bar.location.y if bar is not None else _lerp(-0.14, -0.07, u)
                        p_dir = (0.0, -1.0, 0.0) if sub != "kb_press" else (-sx * 0.6, -0.8, 0.0)
                        el_loc = (sx * 0.36, -0.12, _lerp(1.22, 1.66, u))

                    rig.hand_t[s].location = (hx, hy, hz)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), p_dir)
                    rig.pole[f"elbow.{s}"].location = el_loc
            if bar is not None:
                press_grip(rig)

        elif tpl == "extension-overhead":
            # Fej mögötti tricepsznyújtás: u=0 fent, u=1 fej mögött lent
            hz = _lerp(1.98, 1.54, u)
            hy = _lerp(-0.02, 0.16, u)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.055, hy, hz)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.16, -0.06, 1.72)

        rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    cam_loc = (2.35, -1.75, 1.38) if tpl == "extension-overhead" else (1.35, -2.55, 1.42)
    rig.setup_camera(default_loc=cam_loc, default_aim=(0.0, 0.0, 1.22), default_lens=42)
    return extra


# ==============================================================================
# 7. OLDAL-/ELŐREEMELÉS ÉS VÁLLVONOGATÁS (4 gyakorlat)
# ==============================================================================
def build_raise_shrug(rig, props, spec):
    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "lateral")
    az = rig.ankle_rest_z
    extra = []

    for s in ("L", "R"):
        extra.append(props.build_dumbbell(f"EQ_Dumbbell.{s}", parent=rig.hand_rot[s]))

    rig.curl_fingers(deg=65.0, thumb_deg=50.0)
    hinge_deg = 52.0 if tpl == "raise-hinge" else 2.0

    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.17, 0.0, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.19, -0.95, 0.48)

    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.0, 0.94 if hinge_deg > 10 else 0.96), pitch_deg=hinge_deg)
        rig.pose_spine_and_head(
            spine_pitch_deg=0.0,
            head_pitch_deg=-18.0 if hinge_deg > 10 else 0.0,
            scap_elevate_deg=14.0 * u if tpl == "shrug" else 0.0,
        )

        for s, sx in (("L", 1.0), ("R", -1.0)):
            if tpl == "raise-free":
                if sub == "front":
                    ang = _lerp(math.radians(8.0), math.radians(88.0), u)
                    hx = sx * 0.22
                    hy = -0.06 - 0.52 * math.sin(ang)
                    hz = 1.44 - 0.52 * math.cos(ang)
                    fdir = (0.0, -math.sin(ang), -math.cos(ang))
                    pdir = (-sx, 0.0, 0.0)
                    el = (sx * 0.26, hy + 0.18, hz + 0.05)
                else:
                    ang = _lerp(math.radians(10.0), math.radians(84.0), u)
                    hx = sx * (0.20 + 0.52 * math.sin(ang))
                    hy = -0.08
                    hz = 1.44 - 0.52 * math.cos(ang)
                    fdir = (sx * math.sin(ang), 0.0, -math.cos(ang))
                    pdir = (-sx * math.cos(ang), 0.0, -math.sin(ang))
                    el = (hx, 0.12, hz + 0.06)
            elif tpl == "raise-hinge":
                ang = _lerp(math.radians(10.0), math.radians(82.0), u)
                hx = sx * (0.18 + 0.50 * math.sin(ang))
                hy = -0.34
                hz = 1.16 - 0.50 * math.cos(ang)
                fdir = (sx * math.sin(ang), 0.0, -math.cos(ang))
                pdir = (-sx * math.cos(ang), 0.0, -math.sin(ang))
                el = (hx, -0.14, hz + 0.08)
            else:  # shrug
                hx = sx * 0.25
                hy = -0.04
                hz = _lerp(0.88, 0.95, u)
                fdir = (0.0, 0.0, -1.0)
                pdir = (-sx, 0.0, 0.0)
                el = (sx * 0.30, 0.25, 1.18)

            rig.hand_t[s].location = (hx, hy, hz)
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, fdir, pdir)
            rig.pole[f"elbow.{s}"].location = el

        rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    if tpl == "raise-hinge":
        cam_loc = (-1.65, 2.25, 1.38)
    elif sub == "front":
        cam_loc = (2.35, -1.65, 1.25)
    else:
        cam_loc = (1.35, -2.45, 1.28)
    rig.setup_camera(default_loc=cam_loc, default_aim=(0.0, 0.0, 1.05), default_lens=44)
    return extra


# ==============================================================================
# 8. BICEPSZHAJLÍTÁSOK: curl-free, curl-supported (6 gyakorlat)
# ==============================================================================
def build_curl(rig, props, spec):
    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "db_curl")
    az = rig.ankle_rest_z
    extra = []

    bar = None
    if sub == "barbell":
        bar = props.build_barbell("EQ_Barbell", bar_len=1.50, plate_radius=0.13)
        rig.hold(bar)
        extra.append(bar)
    elif sub == "preacher":
        props.build_preacher_bench()
        bar = props.build_barbell("EQ_Barbell", bar_len=1.40, plate_radius=0.12, ez_bar=True)
        rig.hold(bar)
        extra.append(bar)
    elif sub == "concentration":
        # A pad elülső széle a térd mögött (a lábszár ne menjen át a padon): ülés a pad végén.
        props.build_bench(incline_deg=0.0, center_y=0.60, bench_h=0.45)
        extra.append(props.build_dumbbell("EQ_Dumbbell.L", parent=rig.hand_rot["L"]))
    else:
        for s in ("L", "R"):
            extra.append(props.build_dumbbell(f"EQ_Dumbbell.{s}", parent=rig.hand_rot[s]))

    if sub == "barbell":
        curl_bar_grip(rig)
    else:
        rig.curl_fingers(deg=68.0, thumb_deg=52.0)

    if tpl == "curl-free":
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.foot_t[s].location = (sx * 0.16, 0.0, az)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole[f"knee.{s}"].location = (sx * 0.18, -0.95, 0.50)

        timeline = _alternate_timeline(P) if sub == "cross_hammer" else _rep_timeline(P)
        for frame, u, u_right in timeline:
            rig.scn.frame_set(frame)
            rig.reset_pose()
            rig.set_root_transform((0.0, 0.0, 0.96), pitch_deg=1.0)
            rig.pose_spine_and_head()

            # Könyök a törzs mellett: y=-0.03, z=1.14, alkar hossza ~0.27 m
            ang = _lerp(math.radians(12.0), math.radians(138.0), u)
            fa_l = 0.27
            hy = -0.03 - fa_l * math.sin(ang)
            hz = 1.14 - fa_l * math.cos(ang)
            if bar is not None:
                bar.location = (0.0, hy, hz)

            for s, sx in (("L", 1.0), ("R", -1.0)):
                if sub == "cross_hammer":
                    # Az egyik kéz a másik mellizom felé hajlít, a másik lent marad.
                    flex = u if s == "L" else u_right
                    a = _lerp(math.radians(12), math.radians(125), flex)
                    elbow = joint_position(rig, "upperarm01", s) + Vector((sx * 0.055, 0.0, -0.22))
                    fdir = Vector((-sx * 0.55 * flex, -math.sin(a), -math.cos(a))).normalized()
                    fg = forearm_grip(rig, s, elbow, fdir, (-sx, 0, 0))
                    rig.pole[f"elbow.{s}"].location = elbow + Vector((sx * 0.06, 0.10, 0))
                    rig.hand_t[s].location, rig.hand_rot[s].rotation_euler = fg
                    continue
                elif sub == "barbell":
                    # Supinált fogás, a rúd végig a törzs előtt marad.
                    hx = sx * 0.22
                    hy = -0.12 - 0.21 * math.sin(ang)
                    hz = 1.17 - 0.23 * math.cos(ang)
                    bar.location = (0.0, hy, hz)
                    fdir = (0.0, -math.sin(ang), -math.cos(ang))
                    pdir = (0.0, -math.cos(ang), math.sin(ang))
                elif sub == "hammer":
                    hx = sx * 0.24
                    fdir = (0.0, -math.sin(ang), -math.cos(ang))
                    pdir = (-sx, 0.0, 0.0)
                else:
                    hx = sx * 0.25
                    fdir = (0.0, -math.sin(ang), -math.cos(ang))
                    pdir = (0.0, -math.cos(ang), math.sin(ang))

                rig.hand_t[s].location = (hx, hy, hz)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, fdir, pdir)
                rig.pole[f"elbow.{s}"].location = (sx * 0.26, 0.24, 1.14)
            if sub == "barbell":
                keyframe_bar_curl(rig, frame, extra)
            else:
                rig.keyframe_all(frame, extra)

    else:  # curl-supported (concentration, preacher)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.foot_t[s].location = (sx * (0.34 if sub == "concentration" else 0.24), -0.36 if sub == "concentration" else -0.22, az)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole[f"knee.{s}"].location = (sx * 0.28, -0.42, 0.50)

        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            if sub == "concentration":
                # Erősebb előredőlés: a váll a térd fölé kerül, a kar a combon támasztott könyöktől lóg (a kéz elérhető).
                rig.set_root_transform((0.0, 0.14, 0.52), pitch_deg=38.0)
                rig.pose_spine_and_head(spine_pitch_deg=10.0, head_pitch_deg=-18.0)
                rig.rest_body_on([bpy.data.objects["EQ_Bench_Pad"]], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)
                ang = _lerp(math.radians(15.0), math.radians(110.0), u)
                # A közel függőleges alkar a bal belső combnál támasztott könyöktől indul.
                hy = -0.31 - 0.15 * math.sin(ang)
                hz = 0.72 - 0.21 * math.cos(ang)
                rig.hand_t["L"].location = (0.02, hy, hz)
                rig.hand_rot["L"].rotation_euler = rig.wrist_euler_for_dirs(
                    "L", (0.0, -math.sin(ang), -math.cos(ang)), (0.0, -math.cos(ang), math.sin(ang))
                )
                rig.pole["elbow.L"].location = (0.20, -0.24, 0.66)
                # Jobb kéz a jobb combon támaszkodik
                rig.hand_t["R"].location = (-0.24, -0.32, 0.52)
                rig.hand_rot["R"].rotation_euler = rig.wrist_euler_for_dirs("R", (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
                rig.pole["elbow.R"].location = (-0.34, -0.14, 0.72)
            else:  # preacher curl
                # Medence az ülés fölött, könyök a Scott-pad felszínén (korábban mindkettő az eszközben).
                rig.set_root_transform((0.0, 0.30, 0.62), pitch_deg=24.0)
                rig.pose_spine_and_head(spine_pitch_deg=4.0, head_pitch_deg=-10.0)
                rig.rest_body_on([bpy.data.objects["EQ_Preacher_Seat"]], (0.0, 0.0, 1.0))
                # Könyök a pad alsó-elülső végénél a párna fölött (felkar a párnán); alkar -25° (majdnem nyújtott,
                # a pad lejtése -48°) és +85° között – korábban 125°-ig, a könyök a padba hajolt.
                ang = _lerp(math.radians(-25.0), math.radians(85.0), u)
                fa_l = 0.27
                hy = -0.24 - fa_l * math.cos(ang)
                hz = 0.80 + fa_l * math.sin(ang)
                bar.location = (0.0, hy, hz)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.hand_t[s].location = (sx * 0.19, hy, hz)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(
                        s, (0.0, -math.cos(ang), math.sin(ang)), (0.0, math.sin(ang), math.cos(ang))
                    )
                    rig.pole[f"elbow.{s}"].location = (sx * 0.22, -0.40, 0.64)
            rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    cam_loc = (2.25, -1.65, 1.05) if tpl == "curl-supported" else (1.35, -2.35, 1.18)
    rig.setup_camera(default_loc=cam_loc, default_aim=(0.0, -0.05, 0.98 if tpl == "curl-free" else 0.72), default_lens=44)
    return extra


# ==============================================================================
# 9. EVEZÉSEK + TRICEPSZ LÓRÚGÁS (8 gyakorlat: row-free, row-supported, row-inverted, row-landmine, extension-hinge)
# ==============================================================================
def build_rows_and_kickback(rig, props, spec):
    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "barbell_row")
    az = rig.ankle_rest_z
    extra = []

    if tpl == "row-landmine":
        # T-rúd / landmine evezés (P0-01 kompatibilis)
        r_h = float(P.get("handle_r", 1.85))
        drop = float(P.get("handle_drop", 0.06))
        pz = float(P.get("pivot_z", 0.06))
        bar_len = float(P.get("bar_len", 2.32))
        plate_r = float(P.get("plate_r", 2.19))
        gy0 = -0.36
        gz0 = 0.62
        s0 = (gz0 + drop - pz) / r_h
        th0 = math.asin(s0)
        pivot_y = gy0 + r_h * math.cos(th0)
        th1 = math.asin((gz0 + float(P.get("top_rise", 0.16)) + drop - pz) / r_h)

        pivot = props.empty("EQ_Pivot", (0.0, pivot_y, pz))
        bar = props.cylinder("EQ_Bar", 0.0145, bar_len, axis="Y", parent=pivot, mat_key="steel", center_origin=False)
        sleeve = props.cylinder("EQ_Sleeve", 0.025, 0.28, axis="Y", loc=(0.0, -(bar_len - 0.28), 0.0), parent=pivot, mat_key="steel", center_origin=False)
        plate = props.cylinder("EQ_Plate", 0.165, 0.045, axis="Y", loc=(0.0, -(plate_r - 0.0225), 0.0), parent=pivot, mat_key="rubber", verts=64, center_origin=False)
        hinge = props.empty("EQ_HandleHinge", (0.0, -r_h, 0.0), parent=pivot, size=0.04)
        props.box("EQ_Handle", (0.20, 0.05, 0.016), loc=(0.0, 0.0, -drop), parent=hinge, mat_key="dark")
        for s, sx in (("L", 1.0), ("R", -1.0)):
            props.cylinder(f"EQ_Grip.{s}", 0.016, 0.13, axis="Y", loc=(sx * 0.085, 0.0, -drop), parent=hinge, mat_key="rubber", verts=20)
        extra.extend([pivot, hinge])

        rig.curl_fingers(deg=64.0, thumb_deg=60.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.foot_t[s].location = (sx * 0.26, -0.10, az)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole[f"knee.{s}"].location = (sx * 0.40, -1.10, 0.45)

        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            th = _lerp(th0, th1, u)
            pivot.rotation_euler = (-th, 0.0, 0.0)
            hinge.rotation_euler = (th, 0.0, 0.0)
            rig.set_root_transform((0.0, 0.0, 0.96), pitch_deg=60.0)
            rig.pose_spine_and_head(head_pitch_deg=-22.0, scap_retract_deg=10.0 * u)
            bpy.context.view_layer.update()
            for s, sx in (("L", 1.0), ("R", -1.0)):
                g_world = hinge.matrix_world @ Vector((sx * 0.085, 0.0, -drop))
                rig.hand_t[s].location = g_world + Vector((sx * 0.025, 0.02, 0.08))
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -0.3, -1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.30, 0.85, 1.05)
            rig.keyframe_all(frame, extra)

    elif tpl == "row-free":
        bar = None
        if sub in ("barbell", "pendlay"):
            bar = props.build_barbell("EQ_Barbell", bar_len=2.10, plate_radius=0.215 if sub == "pendlay" else 0.165)
            rig.hold(bar)
            extra.append(bar)
        else:
            kb = props.build_kettlebell("EQ_Kettlebell.L", parent=rig.hand_rot["L"])
            extra.append(kb)

        rig.curl_fingers(deg=66.0, thumb_deg=52.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.foot_t[s].location = (sx * 0.18, 0.0, az)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole[f"knee.{s}"].location = (sx * 0.22, -0.95, 0.45)

        pitch = 76.0 if sub == "pendlay" else 54.0
        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            hip_y = 0.18 if sub == "pendlay" else 0.14
            hip_z = 0.72 if sub == "pendlay" else 0.84
            rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=pitch)
            rig.pose_spine_and_head(head_pitch_deg=-24.0, scap_retract_deg=10.0 * u)

            z_bot = 0.29 if sub == "pendlay" else 0.58
            z_top = 0.64 if sub == "pendlay" else 0.84
            hy = -0.34
            hz = _lerp(z_bot, z_top, u)
            if bar is not None:
                bar.location = (0.0, hy, hz)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                if sub == "kb_row" and s == "R":
                    rig.hand_t[s].location = (sx * 0.22, -0.26, 0.56)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.28, 0.05, 0.78)
                else:
                    gx = 0.32 if bar is not None else 0.20
                    rig.hand_t[s].location = (sx * gx, hy, hz)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(
                        s, (0.0, 0.0, -1.0), (0.0, 1.0, 0.0) if bar is not None else (-sx, 0.0, 0.0)
                    )
                    rig.pole[f"elbow.{s}"].location = (sx * 0.34, 0.35, 1.08)
            rig.keyframe_all(frame, extra)

    elif tpl in ("row-supported", "extension-hinge"):
        if sub == "chest_supported":
            # Ferde mellkaspárna a törzs elülső síkja alatt (35°, előre emelkedő) oszlopon; a
            # hátrafelé emelkedő ferdepad háttámlája a törzsön át állt.
            props.box("EQ_ChestPad_Base", (0.40, 0.50, 0.04), loc=(0.0, -0.25, 0.02), mat_key="dark")
            props.box("EQ_ChestPad_Post", (0.06, 0.06, 0.40), loc=(0.0, -0.25, 0.20), mat_key="dark")
            cpad = props.box("EQ_ChestPad", (0.30, 0.60, 0.065), loc=(0.0, -0.294, 0.490), mat_key="pad", bevel=0.012)
            cpad.rotation_euler = (math.radians(-34.8), 0.0, 0.0)
            for s in ("L", "R"):
                extra.append(props.build_dumbbell(f"EQ_Dumbbell.{s}", parent=rig.hand_rot[s]))
            rig.curl_fingers(deg=65.0, thumb_deg=50.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.foot_t[s].location = (sx * 0.24, 0.42, az)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
                rig.pole[f"knee.{s}"].location = (sx * 0.26, 0.14, 0.48)

            for frame, u, _ in _rep_timeline(P):
                rig.scn.frame_set(frame)
                rig.reset_pose()
                rig.set_root_transform((0.0, 0.12, 0.56), pitch_deg=55.0)
                rig.pose_spine_and_head(head_pitch_deg=-22.0, scap_retract_deg=10.0 * u)
                hz = _lerp(0.36, 0.66, u)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.hand_t[s].location = (sx * 0.24, -0.34, hz)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.30, 0.05, 0.96)
                rig.keyframe_all(frame, extra)
        else:
            # Két talp a padlón, az ellenoldali tenyér a padon. A pad a térdek mozgásterén kívül áll.
            from tp_floor_support import bench_hand

            bench = props.build_bench(incline_deg=0.0, center_y=-0.15, bench_h=0.45)
            bench.location.x = -0.25
            extra.append(props.build_dumbbell("EQ_Dumbbell.L", parent=rig.hand_rot["L"]))
            rig.curl_fingers(deg=65.0, thumb_deg=50.0)

            rig.foot_t["L"].location = (0.37, 0.23, az)
            rig.foot_t["L"].rotation_euler = rig.foot_euler_for_dirs("L", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole["knee.L"].location = (0.38, -0.55, 0.48)
            rig.foot_t["R"].location = (0.04, 0.16, az)
            rig.foot_t["R"].rotation_euler = rig.foot_euler_for_dirs("R", (0, -1, 0), (0, 0, 1))
            rig.pole["knee.R"].location = (0.05, -0.55, 0.48)
            bench_hand(rig, "R", (-0.20, -0.44), 0.45)
            rig.pole["elbow.R"].location = (-0.20, -0.24, 0.76)

            for frame, u, _ in _rep_timeline(P):
                rig.scn.frame_set(frame)
                rig.reset_pose()
                rig.set_root_transform((0.15, 0.18, 0.75), pitch_deg=75.0)
                rig.pose_spine_and_head(head_pitch_deg=-26.0, scap_retract_deg=8.0 * u if tpl == "row-supported" else 0.0)
                shoulder = joint_position(rig, "upperarm01", "L")
                if tpl == "extension-hinge":
                    # Kickback: felkar vízszintesen hátul, alkar hátranyúlik
                    ang = _lerp(math.radians(8.0), math.radians(86.0), u)
                    elbow = shoulder + Vector((0.085, 0.205, -0.035))
                    fdir = Vector((0.0, math.sin(ang), -math.cos(ang)))
                    grip, rot = forearm_grip(rig, "L", elbow, fdir, (-1, 0, 0))
                    rig.hand_t["L"].location, rig.hand_rot["L"].rotation_euler = grip, rot
                    rig.pole["elbow.L"].location = elbow + Vector((0.08, 0.15, 0.10))
                else:
                    rig.hand_t["L"].location = shoulder + Vector((0.09, _lerp(0.02, 0.23, u), _lerp(-0.45, -0.19, u)))
                    rig.hand_rot["L"].rotation_euler = rig.wrist_euler_for_dirs("L", (0.0, 0.0, -1.0), (-1.0, 0.0, 0.0))
                    rig.pole["elbow.L"].location = shoulder + Vector((0.08, 0.42, 0.07))
                rig.keyframe_all(frame, extra)

    elif tpl == "row-inverted":
        heel_y = -1.16
        bar_y, bar_z = -0.095, 0.90
        heel_to_hip = 0.92
        props.build_rack_and_bar(bar_z=bar_z, width=1.18, y_pos=bar_y)
        rig.curl_fingers(deg=68.0, thumb_deg=55.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_t[s].location = (sx * 0.28, bar_y, bar_z)
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.foot_t[s].location = (sx * 0.14, heel_y, az)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -0.5, 0.86), (0.0, 0.86, 0.5))
            rig.pole[f"knee.{s}"].location = (sx * 0.14, -0.72, 0.8)

        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            # A nyújtott test a rögzített saroktámasz körül fordul.
            angle = _lerp(10.0, 26.0, u)
            slope = math.radians(angle)
            hip_z = az + heel_to_hip * math.sin(slope)
            rig.set_root_transform(
                (0.0, heel_y + heel_to_hip * math.cos(slope), hip_z), pitch_deg=angle - 90.0
            )
            rig.pose_spine_and_head(head_pitch_deg=-6.0, scap_retract_deg=8.0 * u)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.pole[f"elbow.{s}"].location = (sx * 0.34, -0.34, hip_z + 0.16)
            rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.45, -1.75, 1.15), default_aim=(0.0, -0.10, 0.68), default_lens=44)
    return extra


# ==============================================================================
# 10. GUGGOLÁS ÉS FELHÚZÁS CSALÁD: squat-free, squat-bar, hinge-bar, hinge-free, hinge-supported (18)
# ==============================================================================
def build_squat_and_hinge(rig, props, spec):
    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "bodyweight_squat")
    az = rig.ankle_rest_z
    extra = []

    if tpl == "hinge-supported":  # 45 fokos hátpad
        props.build_hyperextension_bench(45.0)
        rig.curl_fingers(deg=15.0, thumb_deg=15.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            # Stabil talp a láblemezen, a lábszár hátulról a görgőhöz támaszkodik.
            rig.foot_t[s].location = (sx * 0.15, 0.46, 0.12 + az)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0, -1, 0), (0, 0, 1))
            rig.pole[f"knee.{s}"].location = (sx * 0.17, 0.16, 0.40)

        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            # u=0: lent meghajolva; u=1: egyenes 45°-os vonalban
            pitch = _lerp(96.0, 46.0, u)
            rig.set_root_transform((0.0, 0.05, 0.72), pitch_deg=pitch)
            rig.pose_spine_and_head(spine_pitch_deg=_lerp(8.0, 0.0, u), head_pitch_deg=-18.0)
            chest = joint_position(rig, "spine01")
            sh_y, sh_z = chest.y, chest.z
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (-sx * 0.08, sh_y - 0.12, sh_z - 0.06)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (-sx, 0.0, 0.0), (0.0, 1.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.28, sh_y - 0.10, sh_z - 0.12)
            rig.keyframe_all(frame, extra)

        rig.smooth_fcurves(extra)
        rig.setup_camera(default_loc=(2.35, -1.65, 1.08), default_aim=(0.0, 0.05, 0.68), default_lens=44)
        return extra

    bar = None
    goblet_weight = None
    if tpl in ("squat-bar", "hinge-bar"):
        if tpl == "squat-bar" or sub == "good_morning":
            props.build_rack_and_bar(bar_z=1.34, width=1.22, y_pos=0.45, with_safety=True, safety_z=0.78)
        pr = 0.215 if sub in ("conventional", "sumo") else 0.19
        bar = props.build_barbell("EQ_Barbell", bar_len=2.10, plate_radius=pr)
        rig.hold(bar)
        extra.append(bar)
    elif sub == "single_leg_squat":
        props.cylinder("EQ_SupportPost", 0.025, 1.35, axis="Z", loc=(-0.44, -0.18, 0.675), mat_key="steel")
    elif sub == "goblet":
        goblet_weight = props.build_dumbbell("EQ_Dumbbell.C")
        # A felső fej középpontja a két kézzel körbefogott súly forgáspontja.
        head_center = bpy.data.objects["EQ_Dumbbell.C_Head.B"].location.y
        for part in goblet_weight.children:
            part.location.y -= head_center
        goblet_weight.rotation_euler.x = math.pi / 2
        rig.hold(goblet_weight, ("L", "R"))
        extra.append(goblet_weight)
    elif sub in ("kb_goblet", "kb_deadlift"):
        extra.append(props.build_kettlebell("EQ_Kettlebell.C", parent=rig.hand_rot["L"]))
    elif sub in ("db_squat", "db_front_squat", "db_rdl"):
        for s in ("L", "R"):
            extra.append(props.build_dumbbell(f"EQ_Dumbbell.{s}", parent=rig.hand_rot[s]))
    elif sub == "single_leg_rdl":
        extra.append(props.build_dumbbell("EQ_Dumbbell.L", parent=rig.hand_rot["L"]))

    rig.curl_fingers(deg=65.0 if (bar or extra) else 15.0, thumb_deg=50.0)

    stance_x = 0.34 if sub == "sumo" else (0.25 if sub == "goblet" else 0.19)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        if sub == "single_leg_squat" and s == "L":
            continue
        if sub == "single_leg_rdl" and s == "L":
            continue
        rig.foot_t[s].location = (sx * stance_x, 0.0, az)
        toe_dir = (sx * 0.25, -0.97, 0.0) if sub in ("sumo", "goblet") else (sx * 0.10, -0.99, 0.0)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, toe_dir, (0.0, 0.0, 1.0))

    is_squat = tpl.startswith("squat")
    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()

        hip_x = 0.0
        if is_squat:
            # u=0: álló; u=1: mély guggolás
            hip_x = _lerp(-0.08, -0.11, u) if sub == "single_leg_squat" else 0.0
            if sub == "goblet":
                hip_z = _lerp(0.96, 0.65, u)
                hip_y = _lerp(0.0, 0.17, u)
                pitch = _lerp(3.0, 29.0, u)
            else:
                hip_z = _lerp(0.96, 0.54 if sub == "single_leg_squat" else 0.50, u)
                hip_y = _lerp(0.0, 0.20, u)
                pitch = _lerp(3.0, 32.0, u)
        else:
            # Hinge (felhúzás / RDL / good morning): u=0 álló -> u=1 alsó helyzet -> u=0 visszaállás
            if sub in ("conventional", "sumo"):
                hip_z = _lerp(0.96, 0.62, u)
                hip_y = _lerp(0.0, 0.24, u)
                pitch = _lerp(3.0, 56.0, u)
            elif sub == "good_morning":
                hip_z = _lerp(0.96, 0.84, u)
                hip_y = _lerp(0.0, 0.22, u)
                pitch = _lerp(3.0, 64.0, u)
            elif sub == "kb_deadlift":
                hip_z = _lerp(0.96, 0.72, u)
                hip_y = _lerp(0.0, 0.22, u)
                pitch = _lerp(3.0, 54.0, u)
            elif sub == "single_leg_rdl":
                hip_x = -0.15
                hip_z = _lerp(0.956, 0.995, u)
                hip_y = _lerp(0.02, 0.13, u)
                pitch = _lerp(3.0, 76.0, u)
            else:  # rdl, stiff_leg, db_rdl
                hip_z = _lerp(0.96, 0.76, u)
                hip_y = _lerp(0.0, 0.22, u)
                pitch = _lerp(3.0, 62.0, u)

        rig.set_root_transform((hip_x, hip_y, hip_z), pitch_deg=pitch)
        rig.pose_spine_and_head(head_pitch_deg=-pitch * 0.45)

        for s, sx in (("L", 1.0), ("R", -1.0)):
            knee_width = stance_x + (0.20 if sub == "goblet" else 0.05)
            rig.pole[f"knee.{s}"].location = (hip_x + sx * knee_width, _lerp(-0.95, -0.62, u), _lerp(0.48, 0.44, u))

        if sub == "single_leg_squat":
            rig.foot_t["L"].location = (0.12, _lerp(-0.18, -0.52, u), _lerp(0.14, 0.36, u))
            rig.foot_t["L"].rotation_euler = rig.foot_euler_for_dirs("L", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole["knee.L"].location = (0.14, -0.45, _lerp(0.48, 0.44, u))
        elif sub == "single_leg_rdl":
            hip = joint_position(rig, "upperleg01", "L")
            angle = math.radians(_lerp(13.0, pitch, u))
            leg = Vector((0.0, math.sin(angle), -math.cos(angle)))
            knee_forward = Vector((0.0, -math.cos(angle), -math.sin(angle)))
            rig.foot_t["L"].location = hip + leg * (rig.reach[("foot", "L")] * 0.978)
            rig.foot_t["L"].rotation_euler = rig.foot_euler_for_dirs("L", knee_forward, -leg)
            rig.ground_foot("L")
            rig.pole["knee.L"].location = hip + leg * 0.44 + knee_forward * 0.40
            rig.pole["knee.R"].location.x = -0.19

        # Eszköz és kéz elhelyezése
        sh_z = hip_z + 0.46 * math.cos(math.radians(pitch))
        sh_y = hip_y - 0.46 * math.sin(math.radians(pitch))

        if bar is not None and sub in ("back_squat", "good_morning", "front_squat"):
            # A rúd helye a karakter tényleges vállövéből (nem a becsült sh_y/sh_z-ből): mélyponton a
            # becslés eltért, és a hatótáv-korrekció a rudat a fej elé húzta.
            bpy.context.view_layer.update()
            pbn = rig.arm.pose.bones
            aw = rig.arm.matrix_world
            top = aw @ pbn["spine01"].tail
            up = (top - aw @ pbn["spine05"].head).normalized()
            right = (aw @ pbn["upperarm01.L"].head - aw @ pbn["upperarm01.R"].head).normalized()
            back = up.cross(right).normalized()
            if sub == "front_squat":
                bp = top - up * 0.07 - back * 0.115
            else:
                bp = top - up * 0.05 + back * 0.09
            sh_y, sh_z = bp.y - (0.11 if sub != "front_squat" else -0.13), bp.z - 0.02
        if bar is not None:
            if sub in ("back_squat", "good_morning"):
                bz = sh_z + 0.02
                by = sh_y + 0.11
                bar.location = (0.0, by, bz)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.hand_t[s].location = (sx * 0.36, by, bz)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), (0.0, -1.0, 0.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.42, by + 0.32, bz - 0.22)
            elif sub == "front_squat":
                bz = sh_z + 0.02
                by = sh_y - 0.13
                bar.location = (0.0, by, bz)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.hand_t[s].location = (sx * 0.24, by, bz)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.26, by - 0.34, bz - 0.02)
            else:
                # Deadlift / RDL rúd a lábak előtt (arm_reach <= 0.55m)
                bz = _lerp(0.84, 0.34 if sub in ("conventional", "sumo") else 0.44, u)
                by = -0.21 if sub in ("conventional", "sumo") else -0.20  # rúd a comb előtt, nem benne
                bar.location = (0.0, by, bz)
                gx = 0.16 if sub == "sumo" else 0.28
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.hand_t[s].location = (sx * gx, by, bz)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))
                    rig.pole[f"elbow.{s}"].location = (sx * (gx + 0.06), 0.35, bz + 0.28)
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
        elif sub == "kb_deadlift":
            for s, sx in (("L", 1.0), ("R", -1.0)):
                shoulder = joint_position(rig, "upperarm01", s)
                rig.hand_t[s].location = (sx * 0.06, shoulder.y - 0.14, shoulder.z - 0.46)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0, 0, -1), (-sx, 0, 0))
                rig.pole[f"elbow.{s}"].location = shoulder + Vector((sx * 0.04, 0.12, -0.24))
        elif sub == "db_front_squat":
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.22, sh_y - 0.12, sh_z + 0.02)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.24, sh_y - 0.30, sh_z - 0.14)
        elif sub in ("db_squat", "db_rdl", "single_leg_rdl"):
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rotation = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
                rig.hand_rot[s].rotation_euler = rotation
                if sub == "single_leg_rdl":
                    shoulder = joint_position(rig, "upperarm01", s)
                    drop = rig.reach[("hand", s)] * 0.98
                    down = Vector((sx * 0.065, -0.025, -drop)).normalized()
                    palm = rotation.to_matrix() @ rig.palm_off[s]
                    rig.hand_t[s].location = shoulder + down * drop + palm
                    rig.pole[f"elbow.{s}"].location = shoulder + Vector((sx * 0.10, 0.35, -0.23))
                else:
                    rig.hand_t[s].location = (sx * 0.24, sh_y - 0.12, sh_z - 0.50)
                    rig.pole[f"elbow.{s}"].location = (sx * 0.28, sh_y + 0.25, sh_z - 0.24)
        elif sub == "prisoner_squat":
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.12, sh_y + 0.06, sh_z + 0.22)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 1.0, 0.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.38, sh_y + 0.14, sh_z + 0.12)
        elif sub == "single_leg_squat":
            # Jobb kéz a támaszoszlopon, bal kar előre egyensúlyoz
            # Függőleges oszlop fogása: ujjak vízszintesen körbe, tenyér az oszlop felé, markolat az
            # oszlop tengelyén (korábban felfelé álló ujjakkal az oszlop az alkarba ért).
            rig.hand_t["R"].location = (-0.44, -0.18, _lerp(1.06, 0.82, u))
            rig.hand_rot["R"].rotation_euler = rig.wrist_euler_for_dirs("R", (0.0, -1.0, 0.0), (-1.0, 0.0, 0.0))
            rig.pole["elbow.R"].location = (-0.34, 0.06, sh_z - 0.14)
            rig.hand_t["L"].location = (0.14, _lerp(-0.12, sh_y - 0.42, u), _lerp(0.90, sh_z - 0.06, u))
            rig.hand_rot["L"].rotation_euler = rig.wrist_euler_for_dirs("L", (0.0, -1.0, 0.0), (-1.0, 0.0, 0.0))
            rig.pole["elbow.L"].location = (0.22, 0.15, sh_z - 0.20)
        else:
            # Bodyweight squat: kar előre egyensúlyoz
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.20, _lerp(-0.10, sh_y - 0.44, u), _lerp(0.88, sh_z - 0.06, u))
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.26, 0.15, sh_z - 0.20)

        rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    cam_loc = (1.45, -2.55, 1.25) if is_squat else (2.45, -1.75, 1.18)
    rig.setup_camera(default_loc=cam_loc, default_aim=(0.0, 0.05, 0.85), default_lens=42)
    return extra


# ==============================================================================
# 11. KITÖRÉS ÉS FELLÉPÉS CSALÁD: lunge-step, lunge-supported (6 gyakorlat)
# ==============================================================================
def build_lunge(rig, props, spec):
    P = spec.get("params", {})
    sub = P.get("subvariant", "reverse_lunge")
    az = rig.ankle_rest_z
    extra = []

    if sub == "bulgarian":
        props.build_bench(incline_deg=0.0, center_y=0.68, bench_h=0.45)
    elif sub == "step_up":
        props.build_plyo_box(loc=(0.0, -0.52, 0.0), size_xyz=(0.64, 0.50, 0.42))

    if sub == "kb_reverse_lunge":
        extra.append(props.build_kettlebell("EQ_Kettlebell.C", parent=rig.hand_rot["L"]))
    else:
        for s in ("L", "R"):
            extra.append(props.build_dumbbell(f"EQ_Dumbbell.{s}", parent=rig.hand_rot[s]))

    rig.curl_fingers(deg=65.0, thumb_deg=50.0)

    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()

        if sub == "step_up":
            hip_y = _lerp(0.0, -0.50, u)
            hip_z = _lerp(0.96, 1.38, u)
            rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=6.0)
            rig.pose_spine_and_head()
            rig.foot_t["L"].location = (0.16, -0.48, 0.42 + az)
            rig.foot_t["L"].rotation_euler = rig.foot_euler_for_dirs("L", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole["knee.L"].location = (0.18, -0.85, _lerp(0.68, 0.90, u))
            rig.foot_t["R"].location = (-0.16, _lerp(0.0, -0.48, u), _lerp(az, 0.42 + az, u))
            rig.foot_t["R"].rotation_euler = rig.foot_euler_for_dirs("R", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole["knee.R"].location = (-0.18, -0.85, _lerp(0.48, 0.90, u))

        elif sub == "bulgarian":
            hip_y = -0.14
            hip_z = _lerp(0.93, 0.62, u)
            rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=10.0)
            rig.pose_spine_and_head()
            rig.foot_t["L"].location = (0.18, -0.42, az)
            rig.foot_t["L"].rotation_euler = rig.foot_euler_for_dirs("L", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole["knee.L"].location = (0.19, -0.85, 0.46)
            rig.foot_t["R"].location = (-0.18, 0.58, 0.48)
            rig.foot_t["R"].rotation_euler = rig.foot_euler_for_dirs("R", (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))
            rig.ground_foot("R")  # lábujjon álló láb: boka a talp-padló érintés magasságában
            rig.pole["knee.R"].location = (-0.19, 0.35, _lerp(0.48, 0.22, u))

        elif sub == "lateral_lunge":
            hip_x = _lerp(0.0, 0.34, u)
            hip_y = 0.06
            hip_z = _lerp(0.96, 0.62, u)
            rig.set_root_transform((hip_x, hip_y, hip_z), pitch_deg=18.0)
            rig.pose_spine_and_head()
            rig.foot_t["L"].location = (_lerp(0.18, 0.56, u), -0.06, az)
            rig.foot_t["L"].rotation_euler = rig.foot_euler_for_dirs("L", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole["knee.L"].location = (_lerp(0.20, 0.60, u), -0.65, 0.45)
            rig.foot_t["R"].location = (-0.22, 0.0, az)
            rig.foot_t["R"].rotation_euler = rig.foot_euler_for_dirs("R", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole["knee.R"].location = (-0.22, -0.55, 0.46)

        else:  # reverse_lunge, kb_reverse_lunge, walking_lunge
            fwd = sub == "walking_lunge"
            hip_y = _lerp(0.0, -0.34 if fwd else 0.24, u)
            hip_z = _lerp(0.96, 0.56, u)
            rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=8.0)
            rig.pose_spine_and_head()
            rig.foot_t["L"].location = (0.17, _lerp(0.0, -0.56 if fwd else 0.0, u), az)
            rig.foot_t["L"].rotation_euler = rig.foot_euler_for_dirs("L", (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole["knee.L"].location = (0.18, -0.85, 0.46)
            rig.foot_t["R"].location = (-0.17, _lerp(0.0, 0.0 if fwd else 0.58, u), _lerp(az, az + 0.04, u))
            rig.foot_t["R"].rotation_euler = rig.foot_euler_for_dirs("R", (0.0, -0.6, -0.8) if u > 0.3 else (0.0, -1.0, 0.0), (0.0, 0.8, -0.6) if u > 0.3 else (0.0, 0.0, 1.0))
            rig.pole["knee.R"].location = (-0.18, _lerp(-0.55, 0.28, u), _lerp(0.46, 0.16, u))

        # Súlyzók a test mellett vagy gobletben
        for s, sx in (("L", 1.0), ("R", -1.0)):
            if sub == "kb_reverse_lunge":
                chest = joint_position(rig, "spine01")
                rig.hand_t[s].location = (sx * 0.065, chest.y - 0.25, chest.z - 0.13)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -0.5, 0.86), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.18, hip_y - 0.04, hip_z + 0.14)
            else:
                if sub in ("lateral_lunge", "bulgarian"):
                    shoulder = joint_position(rig, "upperarm01", s)
                    rig.hand_t[s].location = shoulder + Vector((sx * 0.10, -0.05, -0.44))
                else:
                    rig.hand_t[s].location = (sx * 0.24, hip_y - 0.04, hip_z - 0.06)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.28, hip_y + 0.25, hip_z + 0.24)

        rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(1.75, -2.55, 1.25), default_aim=(0.0, -0.05, 0.85), default_lens=40)
    return extra


# ==============================================================================
# 12. VÁDLI CSALÁD: calf-free, machine-calf (3 gyakorlat)
# ==============================================================================
def build_calf(rig, props, spec):
    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "free")
    az = rig.ankle_rest_z
    extra = []

    if tpl == "calf-free":
        props.build_rack_and_bar(bar_z=1.10, width=0.80, y_pos=-0.42)
        rig.curl_fingers(deg=62.0, thumb_deg=48.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_t[s].location = (sx * 0.22, -0.42, 1.10)
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
            rig.pole[f"elbow.{s}"].location = (sx * 0.28, -0.18, 1.16)
            rig.pole[f"knee.{s}"].location = (sx * 0.16, -0.95, 0.50)

        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            lift = 0.065 * u
            rig.set_root_transform((0.0, 0.0, 0.96 + lift), pitch_deg=1.0)
            rig.pose_spine_and_head()
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.foot_t[s].location = (sx * 0.15, -0.02 * u, az + lift)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(
                    s, (0.0, -math.cos(0.42 * u), -math.sin(0.42 * u)), (0.0, -math.sin(0.42 * u), math.cos(0.42 * u))
                )
            rig.keyframe_all(frame, extra)

    elif sub == "seated":
        # Ülés a pad elülső végén; a térdpárna a comb tetején (nem a combban).
        props.build_bench(incline_deg=0.0, center_y=0.56, bench_h=0.45)
        knee_pad = props.cylinder("EQ_Calf_KneePad", 0.08, 0.54, axis="X", loc=(0.0, -0.34, 0.70), mat_key="pad")
        extra.append(knee_pad)
        rig.curl_fingers(deg=55.0, thumb_deg=45.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_t[s].location = (sx * 0.24, -0.34, 0.65)
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
            rig.pole[f"elbow.{s}"].location = (sx * 0.30, -0.12, 0.84)
            rig.pole[f"knee.{s}"].location = (sx * 0.18, -0.58, 0.54)

        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            lift = 0.055 * u
            knee_pad.location = (0.0, -0.34, 0.70 + lift)
            rig.set_root_transform((0.0, 0.10, 0.50), pitch_deg=4.0)
            rig.pose_spine_and_head()
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.foot_t[s].location = (sx * 0.16, -0.36, az + lift)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(
                    s, (0.0, -math.cos(0.38 * u), -math.sin(0.38 * u)), (0.0, -math.sin(0.38 * u), math.cos(0.38 * u))
                )
            rig.keyframe_all(frame, extra)

    else:  # standing calf machine
        props.build_rack_and_bar(bar_z=1.52, width=0.72, y_pos=0.0)
        pad_l = props.box("EQ_ShoulderPad.L", (0.14, 0.26, 0.08), loc=(0.18, 0.0, 1.50), mat_key="pad")
        pad_r = props.box("EQ_ShoulderPad.R", (0.14, 0.26, 0.08), loc=(-0.18, 0.0, 1.50), mat_key="pad")
        extra.extend([pad_l, pad_r])
        rig.curl_fingers(deg=65.0, thumb_deg=50.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.pole[f"knee.{s}"].location = (sx * 0.16, -0.95, 0.50)

        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            lift = 0.065 * u
            pad_l.location = (0.18, 0.0, 1.50 + lift)
            pad_r.location = (-0.18, 0.0, 1.50 + lift)
            rig.set_root_transform((0.0, 0.0, 0.96 + lift), pitch_deg=1.0)
            rig.pose_spine_and_head()
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.24, -0.14, 1.46 + lift)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.30, 0.12, 1.24 + lift)
                rig.foot_t[s].location = (sx * 0.15, -0.02 * u, az + lift)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(
                    s, (0.0, -math.cos(0.42 * u), -math.sin(0.42 * u)), (0.0, -math.sin(0.42 * u), math.cos(0.42 * u))
                )
            rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.35, -1.65, 0.92), default_aim=(0.0, 0.0, 0.65), default_lens=44)
    return extra


# ==============================================================================
# 13. FÜGGÉS ÉS TOLÓDZKODÁS: hang, dip, machine-assisted (9 gyakorlat)
# ==============================================================================
def build_hang_and_dip(rig, props, spec):
    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "pullup")
    az = rig.ankle_rest_z
    extra = []

    if tpl == "dip":
        if sub == "bench_dip":
            # A kéz a pad elülső szélén, a medence a pad előtt (korábban a pad fölött süllyedt bele).
            props.build_bench(incline_deg=0.0, center_y=0.72, bench_h=0.45)
            rig.curl_fingers(deg=35.0, thumb_deg=25.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.24, 0.16, 0.47)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
                rig.foot_t[s].location = (sx * 0.14, -0.78, az)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -0.4, 0.91), (0.0, 0.91, 0.4))
                rig.pole[f"knee.{s}"].location = (sx * 0.16, -0.42, 0.30)

            for frame, u, _ in _rep_timeline(P):
                rig.scn.frame_set(frame)
                rig.reset_pose()
                # u=0: fenn nyújtott karral; u=1: lent hajlított könyökkel
                hip_z = _lerp(0.46, 0.24, u)
                rig.set_root_transform((0.0, -0.08, hip_z), pitch_deg=12.0)
                rig.pose_spine_and_head()
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.pole[f"elbow.{s}"].location = (sx * 0.26, 0.45, hip_z + 0.22)
                rig.keyframe_all(frame, extra)
        else:
            props.build_dip_station(bar_z=1.22, width=0.58)
            rig.curl_fingers(deg=68.0, thumb_deg=55.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.29, -0.05, 1.22)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))

            for frame, u, _ in _rep_timeline(P):
                rig.scn.frame_set(frame)
                rig.reset_pose()
                hip_z = _lerp(0.92, 0.64, u)
                rig.set_root_transform((0.0, -0.04, hip_z), pitch_deg=14.0)
                rig.pose_spine_and_head()
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    # könyök hátra-befelé: az alkar nem dől oldalra a korlát fölé
                    rig.pole[f"elbow.{s}"].location = (sx * 0.26, 0.60, hip_z + 0.40)
                    rig.foot_t[s].location = (sx * 0.14, 0.31, hip_z - 0.42)
                    rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -0.5, -0.86), (0.0, 0.86, -0.5))
                    rig.pole[f"knee.{s}"].location = (sx * 0.15, -0.20, hip_z - 0.42)
                rig.keyframe_all(frame, extra)

    else:  # hang + machine-assisted
        bar_z = 2.12
        props.build_rack_and_bar(bar_z=bar_z, width=1.18, y_pos=0.0)
        knee_plat = None
        if tpl == "machine-assisted":
            knee_plat = props.box("EQ_AssistPad", (0.44, 0.32, 0.07), loc=(0.0, 0.12, 0.56), mat_key="pad")
            extra.append(knee_plat)

        rig.curl_fingers(deg=70.0, thumb_deg=55.0)
        supinated = sub == "chinup"
        gx = 0.24 if supinated else 0.38
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_t[s].location = (sx * gx, 0.0, bar_z)
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(
                s, (0.0, 0.0, 1.0), (0.0, 1.0, 0.0) if supinated else (0.0, -1.0, 0.0)
            )

        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            if sub == "scapular":
                hip_z = _lerp(1.12, 1.19, u)
                rig.set_root_transform((0.0, 0.02, hip_z), pitch_deg=2.0)
                rig.pose_spine_and_head(scap_elevate_deg=-12.0 * u)
            elif sub in ("hanging_knee", "hanging_leg"):
                hip_z = 1.12
                rig.set_root_transform((0.0, 0.02, hip_z), pitch_deg=_lerp(2.0, -16.0, u))
                rig.pose_spine_and_head(spine_pitch_deg=-16.0 * u)
            else:
                # pullup, chinup, negative, assisted: u=0 lent függés, u=1 áll a rúd fölött
                u_eff = (1.0 - u) if sub == "negative" else u
                hip_z = _lerp(1.12, 1.52, u_eff)
                rig.set_root_transform((0.0, 0.04, hip_z), pitch_deg=6.0)
                rig.pose_spine_and_head(head_pitch_deg=10.0, scap_retract_deg=10.0 * u_eff)
                if knee_plat is not None:
                    knee_plat.location = (0.0, 0.14, hip_z - 0.56)

            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.pole[f"elbow.{s}"].location = (sx * (0.28 if supinated else 0.44), -0.18 if supinated else 0.18, 1.82)
                if sub == "hanging_knee":
                    rig.foot_t[s].location = (sx * 0.14, _lerp(0.06, -0.32, u), _lerp(0.28, 0.96, u))
                    rig.pole[f"knee.{s}"].location = (sx * 0.16, -0.55, _lerp(0.72, 1.18, u))
                elif sub == "hanging_leg":
                    rig.foot_t[s].location = (sx * 0.14, _lerp(0.06, -0.78, u), _lerp(0.28, 1.16, u))
                    rig.pole[f"knee.{s}"].location = (sx * 0.16, -0.45, _lerp(0.72, 1.16, u))
                elif knee_plat is not None:
                    rig.foot_t[s].location = (sx * 0.14, 0.34, hip_z - 0.50)
                    rig.pole[f"knee.{s}"].location = (sx * 0.15, -0.05, hip_z - 0.50)
                else:
                    rig.foot_t[s].location = (sx * 0.14, 0.14, hip_z - 0.84)
                    rig.pole[f"knee.{s}"].location = (sx * 0.15, -0.25, hip_z - 0.46)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -0.6, -0.8), (0.0, 0.8, -0.6))

            rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    cam_loc = (2.35, -1.75, 1.15) if tpl == "dip" else (1.45, -2.75, 1.48)
    rig.setup_camera(default_loc=cam_loc, default_aim=(0.0, 0.0, 1.25 if tpl != "dip" else 0.72), default_lens=40)
    return extra


# ==============================================================================
# 14. CSIGÁS ÉS GUMISZALAGOS CSALÁD: cable-*, band-* (17 gyakorlat)
# ==============================================================================
def build_cable_and_band(rig, props, spec):
    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "lat_pulldown")
    az = rig.ankle_rest_z
    is_band = tpl.startswith("band")
    extra = []

    # Horgonypontok meghatározása
    if sub == "face_pull":
        anchors = [(0.0, -0.73, 1.59)]
    elif tpl == "cable-high" or sub in ("band_lat_pulldown", "band_pushdown"):
        anchors = [(0.0, -0.45, 2.15)]
    elif sub == "cable_lateral":
        anchors = [(-0.88, -0.10, 0.25)]
    elif tpl == "cable-low" or sub == "band_row":
        anchors = [(0.0, -0.95, 0.45)]
    elif tpl == "cable-dual":
        anchors = [(0.88, 0.15, 1.45), (-0.88, 0.15, 1.45)]
    elif tpl == "cable-side":
        anchors = [(0.98, 0.0, 1.34)]
    elif sub == "band_pallof":
        anchors = [(0.92, -0.15, 1.12)]
    elif tpl == "band-foot":
        anchors = [(0.16, -0.10, 0.03), (-0.16, -0.10, 0.03)]
    elif sub == "band_chest_press":
        anchors = [(0.0, 0.85, 1.15)]
    else:  # band_face_pull
        anchors = [(0.0, -0.95, 1.52)]

    handle_obj = None
    band_segs = None
    if is_band:
        # Lapos, feszülő szalagágak horgony -> kéz, horgony-objektummal (tp_band.py).
        lines, band_segs = tp_band.build(props, anchors, tpl, rig.hand_rot)
    else:
        bar_w = {"lat_pulldown": 0.84, "seated_row": 0.34, "cable_curl": 0.34, "cable_pallof": 0.20}.get(sub, 0.0)
        use_rope = ("face" in sub or "crunch" in sub or "triceps" in sub)
        tower_y = -1.05 if sub in ("lat_pulldown", "cable_crunch") else None
        root, pulleys, lines, handle_obj = props.build_cable_station(
            anchors, rope_ends=use_rope, bar_width=bar_w, tower_y=tower_y)
        tp_cables.connect(rig, props, root, pulleys, lines, handle_obj, sub)
        if isinstance(handle_obj, list):
            extra.extend(handle_obj)
        elif handle_obj is not None:
            extra.append(handle_obj)
    if is_band:
        extra.extend(lines)

    seated = sub in ("lat_pulldown", "seated_row")
    kneeling = sub == "cable_crunch"
    if seated:
        # Ülés a pad elülső végén (a lábszár ne menjen át a 1,24 m-es padon).
        props.build_bench(incline_deg=0.0, center_y=0.46, bench_h=0.45)

    if sub == "cable_curl":
        curl_bar_grip(rig)
    else:
        rig.curl_fingers(deg=66.0, thumb_deg=52.0)

    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()

        if seated:
            start_pitch = 10.0 if sub == "seated_row" else 4.0
            rig.set_root_transform((0.0, 0.0, 0.56), pitch_deg=_lerp(start_pitch, -4.0, u))
            rig.pose_spine_and_head(scap_retract_deg=10.0 * u)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.foot_t[s].location = (sx * 0.18, -0.48, az)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
                rig.pole[f"knee.{s}"].location = (sx * 0.20, -0.52, 0.52)

            if sub == "lat_pulldown":
                hz = _lerp(1.47, 1.12, u)
                hy = _lerp(-0.19, -0.20, u)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.hand_t[s].location = (sx * 0.36, hy, hz)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), (0.0, -1.0, 0.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.42, 0.08, hz - 0.14)
            else:  # seated_row
                hy = _lerp(-0.52, -0.17, u)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.hand_t[s].location = (sx * 0.12, hy, 0.89)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (-sx, 0.0, 0.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.24, hy + 0.36, 0.84)

        elif kneeling:
            rig.set_root_transform((0.0, 0.08, 0.54), pitch_deg=_lerp(12.0, 58.0, u))
            rig.pose_spine_and_head(spine_pitch_deg=_lerp(4.0, 28.0, u), head_pitch_deg=-24.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.foot_t[s].location = (sx * 0.16, 0.44, az)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))
                rig.ground_foot(s)  # lábujjon álló láb: boka a talp-padló érintés magasságában
                rig.pole[f"knee.{s}"].location = (sx * 0.17, 0.04, 0.06)
                rig.hand_t[s].location = (sx * 0.12, _lerp(-0.18, -0.44, u), _lerp(1.12, 0.72, u))
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -0.5, 0.86), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.22, _lerp(-0.24, -0.48, u), _lerp(0.92, 0.54, u))

        else:
            # Álló csigás és gumiszalagos gyakorlatok
            rig.set_root_transform((0.0, 0.0, 0.96), pitch_deg=2.0)
            rig.pose_spine_and_head(scap_retract_deg=10.0 * u if "face" in sub or "row" in sub else 0.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.foot_t[s].location = (sx * 0.18, 0.0, az)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
                rig.pole[f"knee.{s}"].location = (sx * 0.20, -0.95, 0.50)

            for s, sx in (("L", 1.0), ("R", -1.0)):
                if "face" in sub:
                    hy = _lerp(-0.56, -0.18, u)
                    hx = sx * _lerp(0.10, 0.26, u)
                    hz = _lerp(1.48, 1.54, u)
                    fdir = (0.0, -1.0, 0.0)
                    pdir = (-sx, 0.0, 0.0)
                    el = (sx * 0.42, hy + 0.08, 1.50)
                elif "pushdown" in sub or sub == "cable_triceps":
                    hz = _lerp(1.22, 0.88, u)
                    hy = _lerp(-0.24, -0.16, u)
                    hx = sx * _lerp(0.12, 0.18, u)
                    fdir = (0.0, -0.6, -0.8)
                    pdir = (-sx, 0.0, 0.0)
                    el = (sx * 0.22, 0.18, 1.16)
                elif "pallof" in sub:
                    hy = _lerp(-0.18, -0.54, u)
                    hx = sx * 0.05
                    hz = 1.16 if is_band else 1.34
                    fdir = (0.0, -1.0, 0.0)
                    pdir = (-sx, 0.0, 0.0)
                    el = (sx * 0.24, hy + 0.24, hz - 0.04)
                elif sub == "cable_fly":
                    ang = _lerp(math.radians(65.0), math.radians(10.0), u)
                    hx = sx * (0.05 + 0.55 * math.sin(ang))
                    hy = -0.04 - 0.46 * math.cos(ang)
                    hz = 1.32
                    fdir = (0.0, -1.0, 0.0)
                    pdir = (-sx, 0.0, 0.0)
                    el = (hx + sx * 0.08, hy + 0.18, 1.28)
                elif sub == "cable_curl" or sub == "band_curl":
                    ang = _lerp(math.radians(14.0), math.radians(134.0), u)
                    if sub == "cable_curl":
                        hx = sx * 0.13
                        hy = -0.12 - 0.21 * math.sin(ang)
                        hz = 1.17 - 0.23 * math.cos(ang)
                    else:
                        hx = sx * 0.22
                        hy = -0.06 - 0.27 * math.sin(ang)
                        hz = 1.14 - 0.27 * math.cos(ang)
                    fdir = (0.0, -math.sin(ang), -math.cos(ang))
                    pdir = (0.0, -math.cos(ang), math.sin(ang))
                    el = (sx * 0.24, 0.24, 1.14)
                elif sub == "cable_lateral":
                    us = u if s == "L" else 0.0
                    ang = _lerp(math.radians(10.0), math.radians(82.0), us)
                    hx = sx * (0.20 + 0.50 * math.sin(ang))
                    hy = -0.10
                    hz = 1.44 - 0.50 * math.cos(ang)
                    fdir = (sx * math.sin(ang), 0.0, -math.cos(ang))
                    pdir = (-sx * math.cos(ang), 0.0, -math.sin(ang))
                    el = (hx, 0.12, hz + 0.06)
                elif sub == "band_ohp":
                    hx = sx * 0.26
                    hy = -0.10
                    hz = _lerp(1.48, 1.98, u)
                    fdir = (0.0, 0.0, 1.0)
                    pdir = (0.0, -1.0, 0.0)
                    el = (sx * 0.36, -0.08, _lerp(1.22, 1.64, u))
                elif sub == "band_chest_press":
                    hx = sx * _lerp(0.28, 0.16, u)
                    hy = _lerp(-0.18, -0.54, u)
                    hz = 1.32
                    fdir = (0.0, -1.0, 0.0)
                    pdir = (0.0, 0.0, -1.0)
                    el = (sx * 0.38, hy + 0.26, 1.28)
                else:  # band_row / band_lat_pulldown
                    if sub == "band_lat_pulldown":
                        hz = _lerp(1.86, 1.36, u)
                        hy = -0.22
                        hx = sx * 0.28
                        fdir = (0.0, 0.0, 1.0)
                        pdir = (-sx, 0.0, 0.0)
                        el = (sx * 0.34, 0.06, hz - 0.14)
                    else:
                        hy = _lerp(-0.54, -0.16, u)
                        hx = sx * 0.18
                        hz = 1.12
                        fdir = (0.0, -1.0, 0.0)
                        pdir = (-sx, 0.0, 0.0)
                        el = (sx * 0.28, hy + 0.34, 1.10)

                rig.hand_t[s].location = (hx, hy, hz)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, fdir, pdir)
                rig.pole[f"elbow.{s}"].location = el

        if band_segs:
            bpy.context.view_layer.update()
            tp_band.update_all(band_segs, anchors, {k: rig.hand_t[k].location for k in ("L", "R")})
        elif handle_obj is not None and not isinstance(handle_obj, list):
            handle_obj.location = (rig.hand_t["L"].location + rig.hand_t["R"].location) / 2.0
        if sub == "cable_curl":
            keyframe_bar_curl(rig, frame, extra)
        else:
            rig.keyframe_all(frame, extra)
        if band_segs and frame <= rig.scn.frame_end:
            bpy.context.view_layer.update()
            tp_band.update_all(band_segs, anchors, {k: rig.hand_rot[k].location for k in ("L", "R")})
            for line_ob in lines:
                for dp in ("location", "rotation_euler", "scale"):
                    line_ob.keyframe_insert(dp, frame=frame)

    rig.smooth_fcurves(extra)
    cam_loc = (1.35, -2.55, 1.35) if tpl in ("cable-dual", "cable-side") or "face" in sub else (2.45, -1.75, 1.28)
    rig.setup_camera(default_loc=cam_loc, default_aim=(0.0, -0.15, 1.05), default_lens=42)
    return extra


# ==============================================================================
# 15. BALLISZTIKUS KETTLEBELL ÉS HALO: kb-ballistic, kb-halo (3 gyakorlat)
# ==============================================================================
def build_kettlebell_special(rig, props, spec):
    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "swing")
    az = rig.ankle_rest_z
    extra = []

    kb = props.build_kettlebell("EQ_Kettlebell.C", parent=rig.hand_rot["L"])
    extra.append(kb)
    rig.curl_fingers(deg=68.0, thumb_deg=55.0)

    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.24, 0.0, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.28, -0.95, 0.48)

    if tpl == "kb-halo":
        frames = int(P.get("frames", 96))
        rig.scn.frame_end = frames
        steps = 24
        for k in range(steps + 1):
            f = 1 + round(k * frames / steps)
            ang = 2.0 * math.pi * (k / steps)
            rig.scn.frame_set(f)
            rig.reset_pose()
            rig.set_root_transform((0.0, 0.0, 0.96), pitch_deg=1.0)
            rig.pose_spine_and_head()
            cx = 0.20 * math.sin(ang)
            cy = -0.24 * math.cos(ang)
            # Emelt ovális pálya, hogy a súly előre érve is elférjen a fej mellett.
            cz = 1.77 + 0.05 * math.cos(ang)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (cx + sx * 0.06, cy, cz)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (cx + sx * 0.28, cy - 0.14, cz - 0.10)
            rig.keyframe_all(f, extra)
    else:
        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            if sub == "clean":
                hip_z = _lerp(0.84, 0.96, u)
                pitch = _lerp(42.0, 2.0, u)
                rig.set_root_transform((0.0, _lerp(0.14, 0.0, u), hip_z), pitch_deg=pitch)
                rig.pose_spine_and_head()
                rig.hand_t["L"].location = (0.14, _lerp(-0.26, -0.16, u), _lerp(0.56, 1.38, u))
                rig.hand_rot["L"].rotation_euler = rig.wrist_euler_for_dirs("L", (0.0, 0.0, 1.0 if u > 0.5 else -1.0), (-1.0, 0.0, 0.0))
                rig.pole["elbow.L"].location = (0.22, _lerp(0.18, -0.14, u), _lerp(0.88, 1.14, u))
                rig.hand_t["R"].location = (-0.26, 0.04, 0.92)
                rig.hand_rot["R"].rotation_euler = rig.wrist_euler_for_dirs("R", (0.0, 0.0, -1.0), (1.0, 0.0, 0.0))
                rig.pole["elbow.R"].location = (-0.32, 0.24, 1.15)
            else:  # kb-swing
                hip_z = _lerp(0.82, 0.96, u)
                pitch = _lerp(48.0, 2.0, u)
                rig.set_root_transform((0.0, _lerp(0.18, 0.0, u), hip_z), pitch_deg=pitch)
                rig.pose_spine_and_head()
                hy = _lerp(-0.14, -0.64, u)
                hz = _lerp(0.52, 1.32, u)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.hand_t[s].location = (sx * 0.055, hy, hz)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.16, hy + 0.28, hz + 0.05)
            rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.35, -1.85, 1.18), default_aim=(0.0, -0.10, 0.95), default_lens=42)
    return extra


# ==============================================================================
# 16. EDZŐTERMI GÉPEK: machine-knee, machine-linear, machine-pivot, machine-hip (13)
# ==============================================================================
SEAT_GROUPS = ("pelvis", "upperleg01", "spine01", "spine02")


def _seat_and_back(rig, frame, seat_hands=False):
    """Ülőgépek: medence az ülésen (függőlegesen illesztve), a pad (ülés+háttámla) az első kockán
    vízszintesen a háthoz tolva, utána statikus. seat_hands: a kéz az ülés oldalsó markolatán (az illesztett
    ülésből számolva, nem rögzített világkoordinátán)."""
    seat, back, bench = (bpy.data.objects.get(n) for n in ("EQ_Bench_Seat", "EQ_Bench_BackPad", "EQ_Bench"))
    if seat is None or back is None:
        return
    # Csak a far/comb-tő számít az ülésre (a lábszár/térd az ülés alatt nem "behatolás").
    rig.rest_body_on([seat], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)
    if frame == 1:
        rig.fit_equipment(bench, [back], (0.0, -1.0, 0.0))
        rig.rest_body_on([seat], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)
    if seat_hands:
        c = seat.matrix_world.to_translation()
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_t[s].location = (sx * 0.22, c.y + 0.08, c.z + 0.07)


def build_machines(rig, props, spec):
    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "seated_leg_curl")
    az = rig.ankle_rest_z
    extra = []

    if tpl == "machine-knee":
        if sub == "lying_curl":
            # Hason fekvő lábhajlító gép (prone leg curl)
            # A párna vége a térdnél (forgáspont y=0,44), a lábszár hajlításkor nem a párnába ér.
            props.build_bench(incline_deg=0.0, center_y=-0.22, bench_h=0.52)
            pivot_y = 0.44
            pivot_z = 0.52
            pivot = props.empty("EQ_MachinePivot", (0.0, pivot_y, pivot_z))
            props.cylinder("EQ_LeverArm", 0.022, 0.42, axis="Y", loc=(0.34, 0.21, 0.0), parent=pivot, mat_key="steel")
            props.cylinder("EQ_RollerPad", 0.075, 0.54, axis="X", loc=(0.0, 0.40, 0.0), parent=pivot, mat_key="pad")
            extra.append(pivot)

            rig.curl_fingers(deg=65.0, thumb_deg=50.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.24, -0.62, 0.42)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.30, -0.42, 0.58)
                rig.pole[f"knee.{s}"].location = (sx * 0.16, 0.44, 0.48)

            for frame, u, _ in _rep_timeline(P):
                rig.scn.frame_set(frame)
                rig.reset_pose()
                rig.set_root_transform((0.0, 0.04, 0.58), pitch_deg=86.0)
                rig.pose_spine_and_head(spine_pitch_deg=-4.0, head_pitch_deg=-26.0)
                rig.rest_body_on([bpy.data.objects["EQ_Bench_Pad"]], (0.0, 0.0, 1.0))  # hason a padon, nem benne
                # u=0: vízszintes (0°); u=1: sarok a farizomhoz hajlítva (-92° X körül)
                ang_deg = _lerp(4.0, 92.0, u)
                rot_x = math.radians(-ang_deg)
                pivot.rotation_euler = (rot_x, 0.0, 0.0)
                bpy.context.view_layer.update()

                for s, sx in (("L", 1.0), ("R", -1.0)):
                    r_w = pivot.matrix_world @ Vector((sx * 0.16, 0.40, 0.0))
                    rig.foot_t[s].location = r_w + Vector((0.0, 0.0, 0.075 * math.cos(rot_x)))
                    rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(
                        s, (0.0, -math.sin(rot_x), -math.cos(rot_x)), (0.0, math.cos(rot_x), -math.sin(rot_x))
                    )
                rig.keyframe_all(frame, extra)
        else:
            is_ext = sub == "leg_extension"
            props.build_bench(incline_deg=78.0, center_y=0.40, bench_h=0.46 if is_ext else 0.52)
            pivot_y = -0.34
            pivot_z = 0.52 if is_ext else 0.60
            pivot = props.empty("EQ_MachinePivot", (0.0, pivot_y, pivot_z))
            props.cylinder("EQ_LeverArm", 0.022, 0.42, axis="Z", loc=(0.34, 0.0, -0.21), parent=pivot, mat_key="steel")  # a comb mellett, nem benne
            props.cylinder("EQ_RollerPad", 0.075, 0.54, axis="X", loc=(0.0, 0.0, -0.40), parent=pivot, mat_key="pad")
            extra.append(pivot)

            rig.curl_fingers(deg=65.0, thumb_deg=50.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.24, -0.05, 0.54)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.30, 0.22, 0.78)
                rig.pole[f"knee.{s}"].location = (sx * 0.16, -0.75, 0.54)

            single = sub == "single_seated_curl"
            if single:
                # A passzív láb tehermentesen a gép oldalsó fellépőjén pihen.
                props.box("EQ_IdleFootPad", (0.18, 0.30, 0.055), loc=(-0.37, -0.46, 0.0875), mat_key="steel")
                props.box("EQ_IdleFootBase", (0.18, 0.27, 0.06), loc=(-0.37, -0.46, 0.03), mat_key="dark")
            for frame, u, _ in _rep_timeline(P):
                rig.scn.frame_set(frame)
                rig.reset_pose()
                rig.set_root_transform((0.0, 0.08, 0.56 if is_ext else 0.64), pitch_deg=-8.0)
                rig.pose_spine_and_head()
                if is_ext:
                    _seat_and_back(rig, frame, seat_hands=True)
                # A gép forgáspontja a térdízületnél (csípőízület + combhossz előre), az illesztett testből számolva.
                if is_ext:
                    hipj = rig.aw @ rig.arm.pose.bones["upperleg01.L"].head
                    thigh = rig.bones["upperleg01.L"].length + rig.bones["upperleg02.L"].length
                    pivot.location = (0.0, hipj.y - thigh * 0.99, hipj.z - 0.02)
                # Ülő hajlításnál a lábszár az előrenyújtott helyzetből a görgővel hátrafelé fordul.
                # Lábnyújtó: a ciklus a hajlított térdből (-17°) indul, csúcsa a nyújtás (-80°).
                angle = _lerp(-17.0, -80.0, u) if is_ext else _lerp(-56.0, 35.0, u)
                rot_x = math.radians(angle)
                pivot.rotation_euler = (rot_x, 0.0, 0.0)
                bpy.context.view_layer.update()

                for s, sx in (("L", 1.0), ("R", -1.0)):
                    if single and s == "R":
                        rig.foot_t[s].location = (sx * 0.37, -0.42, 0.115 + az)
                        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
                    else:
                        # Boka a henger mellett a kar síkjára merőlegesen (henger sugár + lábszár sugár),
                        # a karral együtt forgatva; korábban fix 7 cm-es világ-Y eltolás → a láb a hengerben.
                        off_y = 0.125 if is_ext else -0.125
                        rig.foot_t[s].location = pivot.matrix_world @ Vector((sx * 0.16, off_y, -0.40))
                        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -math.cos(rot_x), math.sin(rot_x)), (0.0, math.sin(rot_x), math.cos(rot_x)))
                if not is_ext:
                    seat = bpy.data.objects["EQ_Bench_Seat"]
                    rig.rest_body_on([seat], (0, 0, 1), groups=SEAT_GROUPS)
                    if frame == 1:
                        back = bpy.data.objects["EQ_Bench_BackPad"]
                        hinge = bpy.data.objects["EQ_Bench_Hinge"]
                        rig.fit_equipment(hinge, [back], (0, -1, 0), groups=("spine", "shoulder"))
                    for s, sx in (("L", 1.0), ("R", -1.0)):
                        rig.hand_t[s].location = (sx * 0.22, 0.05, 0.66)
                rig.keyframe_all(frame, extra)

    elif tpl == "machine-linear":
        if sub == "hack_squat":
            # 45°-os Hack guggoló gép: döntött háttámla + vállpárnás szán + alsó lábtartó platform
            foot_plat = props.box("EQ_FootPlate", (0.58, 0.44, 0.06), loc=(0.0, -0.44, 0.18), mat_key="steel")
            foot_plat.rotation_euler = (math.radians(-45.0), 0.0, 0.0)
            sled = props.empty("EQ_HackSled", (0.0, 0.08, 1.15))
            rig.attach(sled)  # háttámla/vállpárna a testtel együtt mozdul (nincs hát–háttámla rés)
            # Háttámla a hát mögött (a normálisa mentén ~13 cm-rel hátrébb), vállpárnák a váll tetején;
            # korábban a háttámla a medencében, a vállpárnák a mellkasban voltak.
            back_pad = props.box("EQ_HackBackPad", (0.42, 0.07, 0.72), loc=(0.0, 0.152, -0.192), parent=sled, mat_key="pad", bevel=0.012)
            back_pad.rotation_euler = (math.radians(-45.0), 0.0, 0.0)
            sled_pads = {}
            for s, sx in (("L", 1.0), ("R", -1.0)):
                sp_pad = props.box(f"EQ_ShoulderPad.{s}", (0.12, 0.20, 0.07), loc=(sx * 0.20, 0.226, 0.306), parent=sled, mat_key="pad")
                sp_pad.rotation_euler = (math.radians(-38.8), 0.0, 0.0)  # a hátradőlő törzzsel párhuzamos
                sled_pads[s] = sp_pad
            extra.append(sled)

            rig.curl_fingers(deg=65.0, thumb_deg=50.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.foot_t[s].location = (sx * 0.18, -0.42, 0.24)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -0.707, 0.707), (0.0, 0.707, 0.707))

            for frame, u, _ in _rep_timeline(P):
                rig.scn.frame_set(frame)
                rig.reset_pose()
                # u=0: álló (fenn); u=1: mély guggolás (45°-os sínen le-hátra csúszva)
                travel = 0.36 * u
                hip_y = 0.02 + travel * 0.707
                hip_z = 0.94 - travel * 0.707
                sled.location = (0.0, hip_y + 0.06, hip_z + 0.21)
                rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=-38.0)
                rig.pose_spine_and_head(head_pitch_deg=12.0)
                # Háttámla a háton (a párna normálisa mentén illesztve), vállpárnák a váll tetején (törzstengely mentén).
                rig.fit_equipment(sled, [back_pad], (0.0, -0.707, 0.707))
                if frame == 1:
                    for s in ("L", "R"):
                        rig.fit_equipment(sled_pads[s], [sled_pads[s]], (0.0, -0.616, -0.788))
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.pole[f"knee.{s}"].location = (sx * 0.20, -0.78, _lerp(0.56, 0.44, u))
                    rig.hand_t[s].location = (sx * 0.24, hip_y - 0.14, hip_z + 0.36)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, 1.0), (-sx, 0.0, 0.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.30, hip_y + 0.06, hip_z + 0.16)
                rig.keyframe_all(frame, extra)
        else:
            # 45°-os lábtoló sín és platform
            props.build_bench(incline_deg=35.0, center_y=0.22, bench_h=0.45)
            sled = props.box("EQ_Platform", (0.58, 0.06, 0.48), loc=(0.0, -0.78, 0.86), mat_key="steel")
            sled.rotation_euler = (math.radians(45.0), 0.0, 0.0)
            extra.append(sled)
            rig.curl_fingers(deg=65.0, thumb_deg=50.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.24, 0.05, 0.50)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.30, 0.28, 0.74)

            single = sub == "single_leg_press"
            if single:
                # A dönthető háttámla állítása a hát felé, az ülőlap ugyanott marad.
                back = bpy.data.objects["EQ_Bench_BackPad"]
                back.location.z += 0.055
            calf = sub == "leg_press_calf"
            for frame, u, _ in _rep_timeline(P):
                rig.scn.frame_set(frame)
                rig.reset_pose()
                rig.set_root_transform((0.0, 0.08, 0.50), pitch_deg=-35.0)
                rig.pose_spine_and_head()
                travel = 0.05 * u if calf else 0.32 * u
                py = -0.58 - travel * 0.707
                pz = 0.68 + travel * 0.707
                sled.location = (0.0, py - 0.06, pz + 0.06)
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    if single and s == "R":
                        rig.foot_t[s].location = (sx * 0.18, -0.32, az)
                        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
                        rig.pole[f"knee.{s}"].location = (sx * 0.20, -0.45, 0.48)
                    else:
                        # Boka a platform felülete fölött (fél vastagság + bokamagasság a normális mentén);
                        # korábban a boka a lap síkjában volt, a lábfej a platformba ért.
                        rig.foot_t[s].location = (sx * 0.16, py + 0.04 + 0.707 * 0.115, pz - 0.04 + 0.707 * 0.115)
                        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -0.707, 0.707), (0.0, 0.707, 0.707))
                        rig.pole[f"knee.{s}"].location = (sx * 0.18, py - 0.25, pz + 0.35)
                rig.keyframe_all(frame, extra)

    elif tpl == "machine-pivot":
        # Háttámla a medence mögött (korábban a törzsön át állt).
        props.build_bench(incline_deg=80.0, center_y=0.34, bench_h=0.38)
        rig.curl_fingers(deg=66.0, thumb_deg=52.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.foot_t[s].location = (sx * 0.20, -0.46, az)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole[f"knee.{s}"].location = (sx * 0.22, -0.52, 0.50)

        # A markolat a kézben van (a fogásponthoz kötve, tengelye a hüvelyk–kisujj irányú);
        # korábban függőleges hengerként az ujjak irányában átszúrta a kezet és az alkart.
        handles = {
            s: props.cylinder(f"EQ_CamHandle.{s}", 0.018, 0.24, axis="Y", mat_key="steel", parent=rig.hand_rot[s])
            for s in ("L", "R")
        }
        extra.extend(handles.values())

        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            rig.set_root_transform((0.0, 0.02, 0.50), pitch_deg=-8.0)
            rig.pose_spine_and_head()
            _seat_and_back(rig, frame)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                if sub == "pec_deck":
                    ang = _lerp(math.radians(65.0), math.radians(10.0), u)
                    hx = sx * (0.08 + 0.44 * math.sin(ang))
                    hy = -0.08 - 0.44 * math.cos(ang)
                    hz = 0.94
                    fdir = (0.0, 0.0, 1.0)
                    pdir = (-sx, 0.0, 0.0)
                    el = (hx + sx * 0.12, hy + 0.24, 0.90)
                elif sub == "shoulder_press":
                    hx = sx * _lerp(0.32, 0.24, u)
                    hy = -0.10
                    hz = _lerp(1.06, 1.54, u)
                    fdir = (0.0, 0.0, 1.0)
                    pdir = (0.0, -1.0, 0.0)
                    el = (sx * 0.38, -0.05, _lerp(0.84, 1.24, u))
                else:  # chest_press
                    hx = sx * _lerp(0.34, 0.22, u)
                    hy = _lerp(-0.16, -0.52, u)
                    hz = 0.92
                    fdir = (0.0, 0.0, 1.0)
                    pdir = (-sx, 0.0, 0.0)
                    el = (sx * 0.40, hy + 0.26, 0.88)

                rig.hand_t[s].location = (hx, hy, hz)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, fdir, pdir)
                rig.pole[f"elbow.{s}"].location = el
            rig.keyframe_all(frame, extra)

    else:  # machine-hip (abduction / adduction)
        # Háttámla a medence mögött (korábban a törzsön át állt).
        props.build_bench(incline_deg=78.0, center_y=0.34, bench_h=0.38)
        pads = {
            s: props.box(f"EQ_ThighPad.{s}", (0.08, 0.24, 0.16), mat_key="pad")
            for s in ("L", "R")
        }
        extra.extend(pads.values())
        rig.curl_fingers(deg=65.0, thumb_deg=50.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_t[s].location = (sx * 0.24, 0.02, 0.50)
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
            rig.pole[f"elbow.{s}"].location = (sx * 0.30, 0.24, 0.74)

        is_add = sub == "adduction"
        seated_hip = Vector((0, 0.02, 0.50))
        for frame, u, _ in _rep_timeline(P):
            rig.scn.frame_set(frame)
            rig.reset_pose()
            rig.set_root_transform(seated_hip, pitch_deg=-8.0)
            rig.pose_spine_and_head()
            # Záráskor a két teljes méretű párna a középvonal két oldalán marad.
            spread = _lerp(0.56, 0.40, u) if is_add else _lerp(0.14, 0.36, u)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.foot_t[s].location = (sx * spread, -0.44, az)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
                rig.pole[f"knee.{s}"].location = (sx * (spread + 0.04), -0.58, 0.52)
            if not is_add:
                # A lábcélok az ülésre ültetés ELŐTT: az 1. kockán különben a nyugalmi (álló) lábcél húzta le a
                # combot, és a combról mért ülés-illesztés ~6 cm-rel a párna fölé tette a medencét.
                _seat_and_back(rig, frame, seat_hands=True)
            seat = bpy.data.objects["EQ_Bench_Seat"]
            if is_add and frame == 1:
                _seat_and_back(rig, frame, seat_hands=True)
                seated_hip = joint_position(rig, "root")
            seat_center = seat.matrix_world.to_translation()
            seat_z = seat_center.z
            for s, sx in (("L", 1.0), ("R", -1.0)):
                # A közelítőgép párnája az adott comb belső oldalán, a térd felé eső szakaszon van.
                pads[s].location = (sx * (0.045 if is_add else spread + 0.30), -0.37 if is_add else -0.32, seat_z + 0.11)
                if is_add:
                    pads[s].rotation_euler.z = math.radians(sx * _lerp(25.0, 4.0, u))
                    rig.hand_t[s].location = (sx * 0.24, seat_center.y + 0.08, seat_z + 0.14)
            bpy.context.view_layer.update()
            for s, sx in (("L", 1.0), ("R", -1.0)):
                groups = (f"upperleg01.{s}", f"upperleg02.{s}") if is_add else ("upperleg", "lowerleg01")
                rig.fit_equipment(pads[s], [pads[s]], ((-sx if not is_add else sx), 0.0, 0.0),
                                  gap=0.012 if is_add else 0.004, groups=groups)
                if is_add:
                    pads[s].location.x = sx * max(0.052, sx * pads[s].location.x)
            rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    cam_loc = (1.35, -2.45, 1.25) if tpl in ("machine-pivot", "machine-hip") else (2.45, -1.75, 1.15)
    rig.setup_camera(default_loc=cam_loc, default_aim=(0.0, -0.15, 0.72), default_lens=42)
    return extra


# ==============================================================================
# 17. PLIOMETRIKUS GYAKORLATOK: plyometric (4 gyakorlat)
# ==============================================================================
def build_plyometric(rig, props, spec):
    P = spec.get("params", {})
    sub = P.get("subvariant", "squat_jump")
    az = rig.ankle_rest_z
    extra = []

    if sub == "box_jump":
        props.build_plyo_box(loc=(0.0, -0.62, 0.0), size_xyz=(0.68, 0.54, 0.45))

    frames = int(P.get("frames", 108))
    rig.scn.frame_end = frames
    if sub == "plyo_pushup":
        rig.curl_fingers(deg=4.0, thumb_deg=8.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.foot_t[s].location = (sx * 0.13, 0.96, az)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -0.55, -0.84), (0.0, 0.84, -0.55))
            rig.ground_foot(s)  # lábujjon álló láb: boka a talp-padló érintés magasságában
            rig.pole[f"knee.{s}"].location = (sx * 0.15, 0.22, 0.22)
        phases = [
            (1, 0.0, 0.0),
            (max(2, round(frames * 0.15)), 1.0, 0.0),
            (max(4, round(frames * 0.31)), 0.0, 0.12),
            (max(6, round(frames * 0.48)), 0.0, 0.0),
            (max(8, round(frames * 0.81)), 0.0, 0.0),
            (frames + 1, 0.0, 0.0),
        ]
        for frame, down, air in phases:
            rig.scn.frame_set(frame)
            rig.reset_pose()
            hip_z = 0.46 - 0.17 * down + 0.24 * air
            rig.set_root_transform((0.0, 0.01, hip_z), pitch_deg=78.0 + 14.0 * down - 40.0 * air)
            rig.pose_spine_and_head(head_pitch_deg=-36.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.foot_t[s].location.y = 0.94 - 0.30 * air
                rig.hand_t[s].location = (sx * 0.24, -0.58, 0.035 + air)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.36, -0.24, 0.30 + air)
            rig.keyframe_all(frame, extra)
    else:
        rig.curl_fingers(deg=15.0, thumb_deg=15.0)
        phases = [
            (1, 0.0, 0.0),
            (max(2, round(frames * 0.17)), 1.0, 0.0),
            (max(4, round(frames * 0.33)), 0.0, 1.0),
            (max(6, round(frames * 0.50)), 0.35, 0.0),
            (max(8, round(frames * 0.81)), 0.0, 0.0),
            (frames + 1, 0.0, 0.0),
        ]
        if sub == "box_jump":
            # Látható felugrás és leugrás: guggolás -> elrugaszkodás -> repülés a láda éle fölött -> érkezés a
            # ládán guggolva -> állás a ládán -> hátra leugrás (a láda éle mögött) -> érkezés -> állás.
            # (kocka, boka-Y, emelés a padló fölött, guggolás, karlendítés)
            BJ = [(1, 0.0, 0.0, 0.0, 0.0), (16, 0.0, 0.0, 1.0, 0.0), (22, -0.05, 0.42, 0.1, 1.0),
                  (28, -0.42, 0.62, 0.5, 1.0), (38, -0.60, 0.45, 0.6, 0.2), (50, -0.60, 0.45, 0.0, 0.0),
                  (62, -0.05, 0.52, 0.3, 0.6), (72, 0.0, 0.0, 0.6, 0.0), (84, 0.0, 0.0, 0.0, 0.0),
                  (frames + 1, 0.0, 0.0, 0.0, 0.0)]
            sc = frames / 108.0
            # a ciklus "air" helyén a teljes kulcs-adat (boka-Y, emelés, guggolás, karlendítés) halad
            phases = [(max(1, round(f_ * sc)) if f_ <= 108 else frames + 1, c_, (y_, l_, c_, a_)) for f_, y_, l_, c_, a_ in BJ]
        for frame, crouch, air in phases:
            rig.scn.frame_set(frame)
            rig.reset_pose()
            if sub == "box_jump":
                bj_y, bj_lift, crouch, air = air
                hip_y = bj_y
                hip_z = 0.96 - 0.36 * crouch + bj_lift
            else:
                hip_y = 0.14 * crouch
                hip_z = 0.96 - 0.38 * crouch + 0.34 * air

            rig.set_root_transform((0.0, hip_y, hip_z), pitch_deg=4.0 + 24.0 * crouch)
            rig.pose_spine_and_head()
            for s, sx in (("L", 1.0), ("R", -1.0)):
                if sub == "box_jump":
                    fy = bj_y
                    fz = az + bj_lift
                elif sub == "lunge_jump":
                    fy = sx * (-0.34 if air < 0.5 else 0.34) * (crouch + 0.3)
                    fz = az + 0.26 * air
                else:
                    fy = 0.0
                    fz = az + 0.32 * air
                rig.foot_t[s].location = (sx * 0.18, fy, fz)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
                rig.pole[f"knee.{s}"].location = (sx * 0.20, fy - 0.85, fz + 0.38)
                if sub == "box_jump":
                    rig.hand_t[s].location = (sx * 0.22, hip_y - 0.24 * air + 0.18 * crouch, hip_z + 0.32 * air - 0.10 * crouch)
                else:
                    shoulder = joint_position(rig, "upperarm01", s)
                    rig.hand_t[s].location = shoulder + Vector((sx * 0.06, 0.14 * crouch - 0.25 * air, -0.44 + 0.36 * air))
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -0.5, 0.86 if air > 0.3 else -0.86), (-sx, 0.0, 0.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.28, hip_y + 0.25, hip_z + 0.18)
            rig.keyframe_all(frame, extra)

    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(1.65, -2.65, 1.32), default_aim=(0.0, -0.15, 0.92), default_lens=38)
    return extra


# ==============================================================================
# 18. CIKLIKUS KARDIÓ, JÁRÁS, KERÉKPÁR, GÖRKORCSOLYA: cycle-* (10 gyakorlat)
# ==============================================================================
def build_cycles(rig, props, spec):
    P = spec.get("params", {})
    tpl = spec["template"]
    sub = P.get("subvariant", "running")
    frames = int(P.get("frames", 48))
    rig.scn.frame_end = frames
    az = rig.ankle_rest_z
    extra = []

    steps = 12
    if tpl == "cycle-bike":
        _, crank, pedals = props.build_bicycle()
        extra.extend([crank, pedals["L"], pedals["R"]])
        rig.curl_fingers(deg=65.0, thumb_deg=50.0)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.hand_t[s].location = (sx * 0.20, -0.39, 1.13)
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
            rig.pole[f"elbow.{s}"].location = (sx * 0.26, -0.22, 1.05)

        for k in range(steps + 1):
            f = 1 + round(k * frames / steps)
            ang = 2.0 * math.pi * (k / steps)
            rig.scn.frame_set(f)
            rig.reset_pose()
            crank.rotation_euler = (ang, 0.0, 0.0)
            pedals["L"].rotation_euler = (-ang, 0.0, 0.0)
            pedals["R"].rotation_euler = (-ang, 0.0, 0.0)
            rig.set_root_transform((0.0, 0.25, 0.99), pitch_deg=34.0)
            rig.pose_spine_and_head(head_pitch_deg=-18.0)
            bpy.context.view_layer.update()
            for s, sx in (("L", 1.0), ("R", -1.0)):
                p_w = pedals[s].matrix_world.to_translation()
                rig.foot_t[s].location = p_w + Vector((0.0, 0.0, az))
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
                rig.pole[f"knee.{s}"].location = (sx * 0.21, p_w.y - 0.55, p_w.z + 0.42)
            rig.rest_body_on([bpy.data.objects["EQ_Bike_Saddle"]], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)
            rig.keyframe_all(f, extra)

    elif tpl == "cycle-body":
        if sub == "jumping_jacks":
            rig.curl_fingers(deg=12.0, thumb_deg=15.0)
            for k in range(steps + 1):
                f = 1 + round(k * frames / steps)
                u = 0.5 * (1.0 - math.cos(2.0 * math.pi * (k / steps)))
                rig.scn.frame_set(f)
                rig.reset_pose()
                rig.set_root_transform((0.0, 0.0, 0.96 + 0.06 * math.sin(math.pi * u)), pitch_deg=1.0)
                rig.pose_spine_and_head()
                for s, sx in (("L", 1.0), ("R", -1.0)):
                    rig.foot_t[s].location = (sx * _lerp(0.14, 0.42, u), 0.0, az + 0.04 * math.sin(math.pi * u))
                    rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
                    rig.pole[f"knee.{s}"].location = (sx * _lerp(0.16, 0.45, u), -0.95, 0.50)
                    ang = _lerp(math.radians(10.0), math.radians(162.0), u)
                    rig.hand_t[s].location = (sx * (0.16 + 0.54 * math.sin(ang)), -0.04, 1.44 - 0.54 * math.cos(ang))
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (sx * math.sin(ang), 0.0, -math.cos(ang)), (-sx, 0.0, 0.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.36, 0.14, 1.44)
                rig.keyframe_all(f, extra)
        elif sub == "mountain_climber":
            rig.curl_fingers(deg=6.0, thumb_deg=10.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.hand_t[s].location = (sx * 0.22, -0.58, 0.035)
                rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
                rig.pole[f"elbow.{s}"].location = (sx * 0.28, -0.26, 0.34)
            for k in range(steps + 1):
                f = 1 + round(k * frames / steps)
                ph = 2.0 * math.pi * (k / steps)
                rig.scn.frame_set(f)
                rig.reset_pose()
                rig.set_root_transform((0.0, 0.14, 0.48), pitch_deg=82.0)
                rig.pose_spine_and_head(head_pitch_deg=-38.0)
                for s, sx, off in (("L", 1.0, 0.0), ("R", -1.0, math.pi)):
                    u = 0.5 * (1.0 - math.cos(ph + off))
                    rig.foot_t[s].location = (sx * 0.14, _lerp(0.72, -0.14, u), _lerp(az, 0.22, u))
                    rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))
                    rig.ground_foot(s)  # lábujjon álló láb: boka a talp-padló érintés magasságában
                    rig.pole[f"knee.{s}"].location = (sx * 0.15, _lerp(0.24, -0.34, u), _lerp(0.22, 0.36, u))
                rig.keyframe_all(f, extra)
        else:  # bear_crawl
            rig.curl_fingers(deg=6.0, thumb_deg=10.0)
            for k in range(steps + 1):
                f = 1 + round(k * frames / steps)
                ph = 2.0 * math.pi * (k / steps)
                rig.scn.frame_set(f)
                rig.reset_pose()
                rig.set_root_transform((0.0, 0.22, 0.52), pitch_deg=88.0)
                rig.pose_spine_and_head(head_pitch_deg=-36.0)
                for s, sx, off in (("L", 1.0, 0.0), ("R", -1.0, math.pi)):
                    uh = math.sin(ph + off)
                    ul = math.sin(ph + off + math.pi)
                    rig.hand_t[s].location = (sx * 0.20, -0.36 + 0.14 * uh, 0.035 + max(0.0, 0.06 * math.cos(ph + off)))
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, -1.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.24, -0.14, 0.32)
                    rig.foot_t[s].location = (sx * 0.16, 0.58 + 0.14 * ul, az + max(0.0, 0.06 * math.cos(ph + off + math.pi)))
                    rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, 0.0, -1.0), (0.0, 1.0, 0.0))
                    rig.ground_foot(s)  # lábujjon álló láb: boka a talp-padló érintés magasságában
                    rig.pole[f"knee.{s}"].location = (sx * 0.17, 0.22 + 0.14 * ul, 0.14)
                rig.keyframe_all(f, extra)

    else:  # cycle-gait (running, jogging, walking, hiking, farmer-carry) + cycle-skate
        is_farmer = sub == "farmer_carry"
        is_run = sub in ("running", "jogging")
        is_hike = sub == "hiking"
        is_skate = tpl == "cycle-skate"
        if is_farmer:
            for s in ("L", "R"):
                extra.append(props.build_dumbbell(f"EQ_Dumbbell.{s}", parent=rig.hand_rot[s]))
        rig.curl_fingers(deg=66.0 if is_farmer else 28.0, thumb_deg=52.0 if is_farmer else 20.0)

        # Futásnál a két talp egyszerre a padlón 0,84 m-es lépéshosszal elérhetetlen volt (a medence ~16 cm-t süllyedt).
        stride = 0.32 if is_run else (0.34 if (is_skate or is_hike) else 0.28)
        lift_z = 0.16 if is_run else (0.11 if is_hike else 0.06)
        torso_pitch = 11.0 if is_hike else (8.0 if is_run else 3.0)
        for k in range(steps + 1):
            f = 1 + round(k * frames / steps)
            ph = 2.0 * math.pi * (k / steps)
            rig.scn.frame_set(f)
            rig.reset_pose()
            bob = 0.025 * abs(math.sin(ph)) if is_run else (0.018 * abs(math.sin(ph)) if is_hike else 0.012 * abs(math.sin(ph)))
            rig.set_root_transform((0.0, 0.0, 0.95 + bob), pitch_deg=torso_pitch)
            rig.pose_spine_and_head(spine_yaw_deg=6.0 * math.sin(ph))
            for s, sx, off in (("L", 1.0, 0.0), ("R", -1.0, math.pi)):
                st = math.sin(ph + off)
                sw = max(0.0, math.cos(ph + off))
                fx = sx * (0.16 + (0.12 * sw if is_skate else 0.0))
                rig.foot_t[s].location = (fx, -stride * st, az + lift_z * sw)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
                rig.pole[f"knee.{s}"].location = (fx + sx * 0.02, -stride * st - 0.85, 0.48 + lift_z * sw)

                if is_farmer:
                    rig.hand_t[s].location = (sx * 0.25, -0.04, 0.88)
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, 0.0, -1.0), (-sx, 0.0, 0.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.29, 0.25, 1.15)
                else:
                    arm_st = -st
                    rig.hand_t[s].location = (sx * 0.22, -0.22 * arm_st - 0.08, 1.04 + 0.06 * abs(arm_st))
                    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, (0.0, -0.6, -0.8), (-sx, 0.0, 0.0))
                    rig.pole[f"elbow.{s}"].location = (sx * 0.26, 0.28 - 0.16 * arm_st, 1.16)
            rig.keyframe_all(f, extra)

    rig.smooth_fcurves(extra)
    cam_loc = (1.35, -2.55, 1.25) if tpl == "cycle-skate" else (2.45, -1.85, 1.22)
    rig.setup_camera(default_loc=cam_loc, default_aim=(0.0, 0.0, 0.85), default_lens=40)
    return extra


# ==============================================================================
# KÖZPONTI SABLON-DISZPÉCSER (mind az 52 sablon lefedve)
# ==============================================================================
TEMPLATE_BUILDERS = {
    "pushup": build_pushup,
    "hold-floor": build_hold_floor,
    "core-floor": build_core,
    "core-quadruped": build_core,
    "core-rotation": build_core,
    "bridge": build_bridge,
    "press-bench": build_bench_work,
    "press-floor": build_bench_work,
    "fly-bench": build_bench_work,
    "pullover": build_bench_work,
    "extension-lying": build_bench_work,
    "press-overhead": build_overhead,
    "extension-overhead": build_overhead,
    "raise-free": build_raise_shrug,
    "raise-hinge": build_raise_shrug,
    "shrug": build_raise_shrug,
    "curl-free": build_curl,
    "curl-supported": build_curl,
    "row-landmine": build_rows_and_kickback,
    "row-free": build_rows_and_kickback,
    "row-supported": build_rows_and_kickback,
    "row-inverted": build_rows_and_kickback,
    "extension-hinge": build_rows_and_kickback,
    "squat-free": build_squat_and_hinge,
    "squat-bar": build_squat_and_hinge,
    "hinge-bar": build_squat_and_hinge,
    "hinge-free": build_squat_and_hinge,
    "hinge-supported": build_squat_and_hinge,
    "lunge-step": build_lunge,
    "lunge-supported": build_lunge,
    "calf-free": build_calf,
    "machine-calf": build_calf,
    "hang": build_hang_and_dip,
    "dip": build_hang_and_dip,
    "machine-assisted": build_hang_and_dip,
    "cable-high": build_cable_and_band,
    "cable-low": build_cable_and_band,
    "cable-dual": build_cable_and_band,
    "cable-side": build_cable_and_band,
    "band-anchor": build_cable_and_band,
    "band-foot": build_cable_and_band,
    "kb-ballistic": build_kettlebell_special,
    "kb-halo": build_kettlebell_special,
    "machine-knee": build_machines,
    "machine-linear": build_machines,
    "machine-pivot": build_machines,
    "machine-hip": build_machines,
    "plyometric": build_plyometric,
    "cycle-gait": build_cycles,
    "cycle-body": build_cycles,
    "cycle-bike": build_cycles,
    "cycle-skate": build_cycles,
}
