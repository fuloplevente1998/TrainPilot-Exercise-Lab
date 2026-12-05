"""TrainPilot #468 – Alkartámasz és négykézláb támasz (edzői átnézés 2. csomag), a tp_floor_support.py alappózaira.

(b) alkartámasz: plank – alkar a padlón, könyök a váll alatt (függőleges felkar), egyenes test váll–csípő–boka
    vonalban; side plank – jobb alkar a padlón a váll alatt, oldalra fordult test, egymásra tett lábak, csípő fent
    (a test egyenese a vállaktól a bokákig), a felső kar a plafon felé nyújtva.
Magas tenyértámasz: mountain climber – a fekvőtámasz felső helyzete, váltott térdhúzás a mellkashoz, a másik láb
    hátra nyújtva lábujjon.
Négykézláb: bear crawl – térd a csípő alatt, végig látható kis térdréssel, átlósan váltott kéz–láb lépés (előre,
    majd vissza: a hurok zárt); bird-dog – tenyér lapos a váll alatt, térd a csípő alatt, mindkét oldalon teljes
    kar- és lábnyújtás azonos medencemagassággal.
"""
import math

from mathutils import Vector

import tp_floor_support as fs
from tp_templates import _alternate_timeline, _lerp

ELBOW_Z = 0.052  # könyökízület-közép a padló fölött alkartámaszban (a könyök bőre a padlón)
KNEE_Z = 0.056  # térdízület-közép térdelésnél (térdkalács a padlón)
HOVER_KNEE_Z = 0.115  # bear crawl: térdízület ~6 cm-es térdréssel


def _hips(rig):
    return {s: rig.aw @ rig.arm.pose.bones[f"upperleg01.{s}"].head for s in "LR"}


def _hold_frames(frames):
    return [1, frames // 4, frames // 2, (3 * frames) // 4, frames + 1]


def _forearm_hand(rig, s, E, d, c):
    """Alkar a padlón: a csukló a könyöktől alkarhossznyira d irányban, a tenyér laposan (ujjak d irányban)."""
    W = E + d * c["fore_len"]
    eul = rig.wrist_euler_for_dirs(s, d, fs.FLAT_PALM)
    off = eul.to_matrix() @ rig.palm_off[s]
    fs.flat_hand(rig, s, d, 0.0, (W.x + off.x, W.y + off.y))
    return fs.wrist_of(rig, s)


# ------------------------------------------------------------------------------
# Plank (alkartámasz)
# ------------------------------------------------------------------------------
def build_plank(rig, props, spec):
    P = spec.get("params", {})
    P.setdefault("frames", 96)
    frames = int(P["frames"])
    rig.scn.frame_end = frames
    c = fs._rest(rig)
    fs.prep(rig)
    ey = -0.42
    for s, sx in (("L", 1.0), ("R", -1.0)):
        E = Vector((sx * abs(c["sh"]["L"].x), ey, ELBOW_Z))
        d = Vector((-sx * 0.12, -1.0, 0.0)).normalized()  # alkar előre, kissé befelé
        _forearm_hand(rig, s, E, d, c)
        rig.foot_t[s].location = (sx * 0.12, 0.9, 0.2)
        fs.toes_down(rig, s, 10.0)
    az = rig.foot_t["L"].location.z
    Sz = ELBOW_Z + c["up_len"] * 0.99
    Lb = c["dsh"] + c["leg"] * 0.975
    a = math.asin((Sz - az) / Lb)
    Ay = ey + Lb * math.cos(a)
    A = Vector((0.0, Ay, az))
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location.y = Ay
        rig.pole[f"knee.{s}"].location = (sx * 0.12, Ay - 0.4, -0.3)
        rig.pole[f"elbow.{s}"].location = (sx * 0.2, ey + 0.4, -0.3)
    for f in _hold_frames(frames):
        breath = 0.003 * math.sin(2.0 * math.pi * (f - 1) / frames)
        rig.scn.frame_set(f)
        rig.reset_pose()
        S = Vector((0.0, ey, Sz + breath))
        H, up = fs._line_body(c, S, A)
        fs.set_trunk(rig, H, up, (0.0, 0.0, -1.0), head_deg=-15.0)
        elbows = {s: Vector((0.0, 0.7, -0.7)) for s in "LR"}  # könyök a váll alatt, hátra-lefelé
        fs.key(rig, f, elbows=elbows)
    rig.smooth_fcurves()
    rig.setup_camera(default_loc=(2.35, -1.75, 0.72), default_aim=(0.0, 0.0, 0.26), default_lens=42)
    return []


# ------------------------------------------------------------------------------
# Side plank (jobb alkar)
# ------------------------------------------------------------------------------
def build_side_plank(rig, props, spec):
    P = spec.get("params", {})
    P.setdefault("frames", 96)
    frames = int(P["frames"])
    rig.scn.frame_end = frames
    c = fs._rest(rig)
    fs.prep(rig)
    ey = -0.45
    shw = abs(c["sh"]["L"].x - c["sh"]["R"].x)
    E = Vector((0.0, ey, ELBOW_Z))
    _forearm_hand(rig, "R", E, Vector((1.0, -0.12, 0.0)).normalized(), c)
    S_R = Vector((0.0, ey, ELBOW_Z + c["up_len"] * 0.99))
    S_mid = S_R + Vector((0.0, 0.0, shw * 0.5))  # pontosítva lent (a döntött test oldaltengelye nem pont +Z)
    # lábak egymáson: a jobb lábfej külső élén a padlón, a bal rajta
    toe = (1.0, 0.0, 0.0)
    for s in "LR":
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, toe, (0.0, 1.0, 0.0))
    rig.foot_t["R"].location = (0.0, 0.9, 0.2)
    rig.ground_foot("R")
    rig.foot_t["R"].location.z = 0.0
    rig.ground_foot("R")
    azR = rig.foot_t["R"].location.z
    stack = 0.088
    A_mid = Vector((0.0, 0.0, azR + stack * 0.5))
    Lb = c["dsh"] + c["leg"] * 0.975
    for _ in range(3):
        a = math.asin((S_mid.z - A_mid.z) / Lb)
        left = Vector((0.0, math.sin(a), math.cos(a)))  # up × front, up = (0, -cos a, sin a), front = +X
        S_mid = S_R + left * (shw * 0.5)
    Ay = S_mid.y + Lb * math.cos(a)
    A_mid.y = Ay
    rig.foot_t["R"].location = (0.0, Ay, azR)
    rig.foot_t["L"].location = (0.0, Ay, azR + stack)
    for s, dz in (("L", 0.12), ("R", -0.12)):
        rig.pole[f"knee.{s}"].location = (0.6, Ay - 0.4, A_mid.z + dz)
    rig.pole["elbow.R"].location = (0.0, ey + 0.4, -0.3)
    for f in _hold_frames(frames):
        breath = 0.003 * math.sin(2.0 * math.pi * (f - 1) / frames)
        rig.scn.frame_set(f)
        rig.reset_pose()
        S = S_mid + Vector((0.0, 0.0, breath))
        H, up = fs._line_body(c, S, A_mid)
        Sw, left = fs.set_trunk(rig, H, up, (1.0, 0.0, 0.0), head_deg=0.0)
        # felső (bal) kar nyújtva a plafon felé, tenyér előre
        hl = Sw["L"] + Vector((0.0, 0.0, c["arm"] * 0.97))
        rig.hand_rot["L"].rotation_euler = rig.wrist_euler_for_dirs("L", (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0))
        rig.hand_t["L"].location = hl + rig.hand_rot["L"].rotation_euler.to_matrix() @ rig.palm_off["L"]
        rig.pole["elbow.L"].location = Sw["L"] + Vector((0.0, 0.3, 0.2))
        knees = {"L": Vector((1.0, 0.0, 0.0)), "R": Vector((1.0, 0.0, 0.0))}
        fs.key(rig, f, elbows={"R": Vector((-0.7, 0.0, -0.7))}, knees=knees)  # könyök a váll alatt
    rig.smooth_fcurves()
    rig.setup_camera(default_loc=(2.35, -1.75, 0.72), default_aim=(0.0, 0.0, 0.26), default_lens=42)
    return []


# ------------------------------------------------------------------------------
# Mountain climber: magas tenyértámasz, váltott térdhúzás
# ------------------------------------------------------------------------------
def build_mountain_climber(rig, props, spec):
    P = spec.get("params", {})
    frames = int(P.get("frames", 48))
    rig.scn.frame_end = frames
    c = fs._rest(rig)
    fs.prep(rig)
    W = {}
    hand_xy = {"L": (0.22, -0.58), "R": (-0.22, -0.58)}
    for s, xy in hand_xy.items():
        fs.flat_hand(rig, s, xy=xy)
        W[s] = fs.wrist_of(rig, s)
    # A váltott térdhúzás alatt is maradjon mozgástér a csuklónak.
    S_top = fs._top_shoulder(rig, c, W, "LR", ext=72.0)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.12, 0.9, 0.2)
        fs.toes_down(rig, s, 12.0)
    az = rig.foot_t["L"].location.z
    Lb = c["dsh"] + c["leg"] * 0.975
    a = math.asin((S_top.z - az) / Lb)
    Ay = S_top.y + Lb * math.cos(a)
    A = Vector((0.0, Ay, az))
    back = {s: rig.foot_t[s].location.copy() for s in "LR"}
    for s in "LR":
        back[s].y = Ay
        rig.foot_t[s].location.y = Ay
    T = (rig.bones["lowerleg01.L"].head_local - rig.bones["upperleg01.L"].head_local).length
    Sh = (rig.bones["lowerleg02.L"].tail_local - rig.bones["lowerleg01.L"].head_local).length
    H0, up0 = fs._line_body(c, S_top, A)
    hip0 = H0 + Vector((0.0, 0.0, 0.0))
    th_b = math.atan2(az - hip0.z, Ay - hip0.y)  # a hátra nyújtott láb szöge (y hátra, z fel)
    # A combnak a csípő alatt át kell lendülnie (a csípőízület ~T magasan van): a csípő enyhén emelkedik és a térd
    # kissé kifelé tér, így a térd ~5 cm-re a padló fölött halad el.
    steps = 24
    for k in range(steps + 1):
        f = 1 + round(k * frames / steps)
        ph = 2.0 * math.pi * k / steps
        rig.scn.frame_set(f)
        rig.reset_pose()
        for s, xy in hand_xy.items():
            fs.flat_hand(rig, s, xy=xy)
        # gyors lendítés (a térd rövid ideig halad el a padló fölött), hosszabb tartás elöl
        uL, uR = max(0.0, math.sin(ph)) ** 0.5, max(0.0, -math.sin(ph)) ** 0.5
        sw = max(math.sin(math.pi * uL), math.sin(math.pi * uR))
        H = H0 + Vector((0.0, 0.0, 0.085 * sw))
        up = (S_top - H).normalized()
        fs.set_trunk(rig, H, up, (0.0, 0.0, -1.0), head_deg=-20.0)
        hips = _hips(rig)
        knees = {}
        for s, sx, u in (("L", 1.0, uL), ("R", -1.0, uR)):
            if u < 1e-4:
                rig.foot_t[s].location = back[s]
                fs.toes_down(rig, s, 12.0)
                knees[s] = Vector((0.0, 0.0, -1.0))
                continue
            hp = hips[s]
            # comb: a hátra nyújtott helyzetből előre (a térd a mellkas alá, ~165°), lábszár: egyenes → hátra-fel → le
            uu = 0.5 - 0.5 * math.cos(math.pi * u)  # a comb gyorsan lendül át a függőlegesen (a térd ott a legalacsonyabb)
            th = _lerp(th_b, math.radians(-166.0), uu)
            ab = 0.11 * math.sin(math.pi * u)
            K = hp + Vector((sx * ab, T * math.cos(th), T * math.sin(th)))
            psi = _lerp(th_b, math.radians(-26.0), uu) + math.radians(55.0) * math.sin(math.pi * uu)
            Af = K + Vector((0.0, Sh * math.cos(psi), Sh * math.sin(psi)))
            Af.x = sx * 0.12 + sx * ab * 0.5
            rig.foot_t[s].location = Af
            b = math.radians(_lerp(12.0, -70.0, u))  # lábujj hátra (talphajlítás), a lábfej a padló fölött
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(
                s, (0.0, -math.sin(b), -math.cos(b)), (0.0, math.cos(b), -math.sin(b)))
            knees[s] = K - (hp + Af) * 0.5
        elbows = {s: fs._elbow_dir(sx, 35.0) for s, sx in (("L", 1.0), ("R", -1.0))}
        fs.key(rig, f, elbows=elbows, knees=knees)
    rig.smooth_fcurves()
    rig.setup_camera(default_loc=(2.45, -1.85, 1.22), default_aim=(0.0, 0.0, 0.85), default_lens=40)
    return []


# ------------------------------------------------------------------------------
# Négykézláb alap (bear crawl, bird-dog)
# ------------------------------------------------------------------------------
def _quad_base(rig, c, kz, hand_y=-0.56, hip_gap=0.0):
    """Négykézláb: lapos tenyér a váll alatt (a csukló-határ miatt a csukló ~9 cm-rel a váll előtt), térd a csípő
    alatt kz magasságban. Visszaadja (S, H, K_y, W)."""
    W = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        fs.flat_hand(rig, s, (0.0, -1.0, 0.0), 0.0, (sx * 0.20, hand_y))
        W[s] = fs.wrist_of(rig, s)
    S = fs._top_shoulder(rig, c, W, "LR", k=0.965)
    Hz = kz + c["thigh"] * 0.985 + hip_gap
    dz = Hz - S.z
    Hy = S.y + math.sqrt(max(1e-6, c["dsh"] ** 2 - dz * dz))
    return S, Vector((0.0, Hy, Hz)), W


def build_bear_crawl(rig, props, spec):
    P = spec.get("params", {})
    frames = int(P.get("frames", 48))
    rig.scn.frame_end = frames
    c = fs._rest(rig)
    fs.prep(rig)
    S0, H0, W0 = _quad_base(rig, c, HOVER_KNEE_Z, hip_gap=-0.01)
    G0 = {s: rig.hand_t[s].location.copy() for s in "LR"}
    sh = c["shin"] * 0.985
    # lábujjon támaszkodó láb, sarok fent; a boka a térd mögött
    F0 = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.13, H0.y + 0.4, 0.2)
        fs.toes_down(rig, s, 25.0)
        az = rig.foot_t[s].location.z
        F0[s] = Vector((sx * 0.13, H0.y + math.sqrt(max(1e-6, sh * sh - (az - HOVER_KNEE_Z) ** 2)), az))
    step = 0.11
    lift = 0.05
    # (pár, cél-eltolás) lépések: A = bal kéz + jobb láb, B = jobb kéz + bal láb; előre, majd vissza
    seq = [("A", -step), ("B", -step), ("A", 0.0), ("B", 0.0)]
    off = {"L": 0.0, "R": 0.0, "fL": 0.0, "fR": 0.0}
    keys = [(dict(off), None, 0.0)]
    for pair, tgt in seq:
        hand, foot = ("L", "fR") if pair == "A" else ("R", "fL")
        mid = dict(off)
        mid[hand] = (off[hand] + tgt) * 0.5
        mid[foot] = (off[foot] + tgt) * 0.5
        keys.append((mid, (hand, foot), 1.0))
        off[hand] = tgt
        off[foot] = tgt
        keys.append((dict(off), None, 0.0))
    n = len(keys) - 1
    for i, (o, lifted, lf) in enumerate(keys):
        f = 1 + round(i * frames / n)
        rig.scn.frame_set(f)
        rig.reset_pose()
        sh_y = 0.25 * (o["L"] + o["R"] + o["fL"] + o["fR"])
        S = S0 + Vector((0.0, sh_y, 0.0))
        H = H0 + Vector((0.0, sh_y, 0.0))
        fs.set_trunk(rig, H, (S - H).normalized(), (0.0, 0.0, -1.0), head_deg=-25.0)
        for s in "LR":
            g = G0[s] + Vector((0.0, o[s], 0.0))
            if lifted and s in lifted:
                g.z += lift
            rig.hand_t[s].location = g
            fl = F0[s] + Vector((0.0, o["f" + s], 0.0))
            if lifted and ("f" + s) in lifted:
                fl.z += lift
            rig.foot_t[s].location = fl
        hips = _hips(rig)
        knees = {}
        for s in "LR":
            K = Vector((hips[s].x, rig.foot_t[s].location.y - math.sqrt(max(1e-6, sh * sh - (rig.foot_t[s].location.z - HOVER_KNEE_Z) ** 2)), HOVER_KNEE_Z))
            if lifted and ("f" + s) in lifted:
                K.z += lift
            mid = (hips[s] + rig.foot_t[s].location) * 0.5
            knees[s] = K - mid
        elbows = {s: Vector((sx * 0.3, 1.0, 0.2)).normalized() for s, sx in (("L", 1.0), ("R", -1.0))}
        fs.key(rig, f, elbows=elbows, knees=knees)
    rig.smooth_fcurves()
    rig.setup_camera(default_loc=(2.45, -1.85, 1.22), default_aim=(0.0, 0.0, 0.85), default_lens=40)
    return []


def build_bird_dog(rig, props, spec):
    P = spec.get("params", {})
    c = fs._rest(rig)
    fs.prep(rig)
    S0, H0, W0 = _quad_base(rig, c, KNEE_Z, hand_y=-0.56)
    G0 = {s: rig.hand_t[s].location.copy() for s in "LR"}
    sh = c["shin"] * 0.985
    # térdelő láb: térd a csípő alatt a padlón, lábszár és lábfejhát a padlón (lábujj hátra)
    K0, F0 = {}, {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        K0[s] = Vector((sx * 0.12, H0.y, KNEE_Z))
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, 1.0, 0.0), (0.0, 0.0, -1.0))
        rig.foot_t[s].location = (sx * 0.12, H0.y + sh, 0.0)
        rig.ground_foot(s)
        F0[s] = rig.foot_t[s].location.copy()
    flat_rot = {s: rig.hand_rot[s].rotation_euler.copy() for s in "LR"}
    reach_rot = {s: rig.wrist_euler_for_dirs(s, (0.0, -1.0, 0.0), (sx, 0.0, 0.0)) for s, sx in (("L", 1.0), ("R", -1.0))}
    foot_flat = {s: rig.foot_t[s].rotation_euler.copy() for s in "LR"}
    # Knee to ankle points back at full reach. Toes point down and the sole faces back.
    foot_ext = {s: rig.foot_euler_for_dirs(s, (0.0, 0.0, -1.0), (0.0, -1.0, 0.0)).to_quaternion() for s in "LR"}
    for frame, uL, uR in _alternate_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        S, H = S0.copy(), H0.copy()
        Sw, _left = fs.set_trunk(rig, H, (S - H).normalized(), (0.0, 0.0, -1.0), head_deg=-20.0)
        hips = _hips(rig)
        knees, elbows = {}, {}
        for s, sx, ua, ul in (("L", 1.0, uL, uR), ("R", -1.0, uR, uL)):
            # kar: lapos tenyér a padlón → nyújtva előre vállmagasságban (hüvelykujj fent)
            ext = Sw[s] + Vector((sx * 0.02, -c["arm"] * 0.97, 0.0))
            ext = ext + reach_rot[s].to_matrix() @ rig.palm_off[s]
            arc = Vector((0.0, 0.0, 0.10 * math.sin(math.pi * ua)))
            rig.hand_t[s].location = G0[s].lerp(ext, ua) + arc
            rig.hand_rot[s].rotation_euler = flat_rot[s] if ua < 0.5 else reach_rot[s]
            elbows[s] = Vector((sx * 0.2, 1.0, 0.3)).normalized() if ua < 0.5 else Vector((sx * 0.3, 0.0, -1.0))
            # láb: térdelés → hátra nyújtva csípőmagasságban
            back = hips[s] + Vector((0.0, c["leg"] * 0.99, 0.0))
            back.x = sx * 0.12
            arcf = Vector((0.0, 0.0, 0.10 * math.sin(math.pi * ul)))
            rig.foot_t[s].location = F0[s].lerp(back, ul) + arcf
            rotation = foot_flat[s].to_quaternion().slerp(foot_ext[s], ul)
            rig.foot_t[s].rotation_euler = rotation.to_euler("XYZ", foot_flat[s])
            if ul < 0.05:
                rig.ground_foot(s)
                knees[s] = K0[s] - (hips[s] + rig.foot_t[s].location) * 0.5
            else:
                knees[s] = Vector((0.0, 0.0, -1.0))
        fs.key(rig, frame, elbows=elbows, knees=knees)
    rig.smooth_fcurves()
    rig.setup_camera(default_loc=(2.35, -1.75, 0.78), default_aim=(0.0, 0.0, 0.28), default_lens=44)
    return []
