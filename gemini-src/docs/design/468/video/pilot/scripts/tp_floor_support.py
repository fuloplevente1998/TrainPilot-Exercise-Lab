"""TrainPilot #468 – Padlótámaszos alappózok (edzői átnézés 2. csomag: fekvőtámasz és plank család).

Közös hiba volt: a tenyér felbillent / élére fordult, az alkar meggörbült, a vállöv rossz helyen volt, a plank nem
alkartámasz. Két alappóz, amelyből a változatok épülnek:
(a) teljes tenyértámasz: tenyér laposan a felületen (ujjak előre), a váll a kéz fölött (a csukló legfeljebb
    ~80°-os feszítésével, ezért a kéz a válltól pár cm-rel előrébb), egyenes test fej–sarok vonalban; a mélyponton
    a mellkas a padló közelében, a könyök ~45°-ban hátra-kifelé.
(b) alkartámasz: alkar a padlón, könyök a váll alatt, egyenes test (plank); oldalsó plank: egy alkar, oldalra
    fordult test, egymásra tett lábak, csípő fent.

Mérésen alapuló konvenció (pushup f1 diagnosztikai render): a rig wrist_euler_for_dirs palm_dir paramétere a kézhát
irányát adja (palm_dir = (0, 0, -1) mellett a tenyér felfelé nézett, a kéz 46 mm-rel a padló fölött lebegett).
A lapos tenyértámasz ezért palm_dir = (0, 0, +1); a kéz magassága a kézháló nyugalmi csúcsaiból számolt (a legalsó
tenyér/ujj pont a felületen), a megoldó padló-emelése csak a bőr-deformáció maradékát veszi fel.

A törzs elhelyezése analitikus: a csípőízületek közepe H-ba, a csípő→váll irány „up”, a mellkas „front” felé
(set_trunk), így a váll, a csípő és a boka egy egyenesre kerül (nincs megtört csípő vagy behajló térd).
"""
import math

import bpy
from mathutils import Matrix, Vector

import tp_limbs
from tp_templates import _alternate_timeline, _lerp, _rep_timeline

FLAT_PALM = (0.0, 0.0, 1.0)  # lásd a modul leírását: ez a tenyér-lefelé helyzet
CLEAR = 0.005  # kéz legalsó pontja a felület fölött (a megoldó FLOOR_CLEAR = 4 mm fölött)
EXT_MAX = 78.0  # tervezett csuklófeszítés (a megoldó WRIST_FLEX = 80° határa alatt, nem billenti a tenyeret)
FINGER_DEG = 10.0  # ujjak a tenyér síkjában (nyugalomban a háló ujjai a tenyérhez képest felfelé állnak)
THUMB_DEG = -20.0  # a hüvelykujj a tenyér síkjába (nyugalomban a tenyér alá lóg)


# ------------------------------------------------------------------------------
# Közös segédek
# ------------------------------------------------------------------------------
def _rest(rig):
    """Nyugalmi méretek (egyszer): váll/csípő középpontok, törzshossz, végtaghosszak, kézháló-csúcsok."""
    c = rig.__dict__.get("_fs_rest")
    if c is not None:
        return c
    b = rig.bones
    aw = rig.aw

    def h(n):
        return aw @ b[n].head_local

    sh = {s: h(f"upperarm01.{s}") for s in "LR"}
    hp = {s: h(f"upperleg01.{s}") for s in "LR"}
    S0 = (sh["L"] + sh["R"]) * 0.5
    H0 = (hp["L"] + hp["R"]) * 0.5
    # kézháló a csukló helyi keretében a BEÁLLÍTOTT ujjtartással; az IK/forgatás-kényszerek ideiglenesen
    # kikapcsolva (nyugalmi kar), különben a csuklóhoz súlyozott alkar-csúcsok a kezdeti IK-húzással torzulnak
    muted = []
    for pbn in rig.arm.pose.bones:
        for con in pbn.constraints:
            if con.type in ("IK", "COPY_ROTATION") and con.influence > 0.0:
                muted.append((con, con.influence))
                con.influence = 0.0
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = rig.body.evaluated_get(dg)
    me = ev.to_mesh()
    mw = rig.body.matrix_world
    loc = {"L": [], "R": []}
    pw = {s: aw @ rig.arm.pose.bones[f"wrist.{s}"].matrix for s in "LR"}
    inv = {s: pw[s].to_3x3().normalized().inverted() for s in "LR"}
    for i in rig.hand_vidx:
        s = rig.hand_vside[i]
        loc[s].append(inv[s] @ (mw @ me.vertices[i].co - pw[s].to_translation()))
    ev.to_mesh_clear()
    for con, inf in muted:
        con.influence = inf
    bpy.context.view_layer.update()
    c = {
        "sh": sh, "hp": hp, "S0": S0, "H0": H0, "dsh": (S0 - H0).length,
        "up_len": b["upperarm01.L"].length + b["upperarm02.L"].length,
        "fore_len": b["lowerarm01.L"].length + b["lowerarm02.L"].length,
        "thigh": b["upperleg01.L"].length + b["upperleg02.L"].length,
        "shin": b["lowerleg01.L"].length + b["lowerleg02.L"].length,
        "arm": rig.reach[("hand", "L")], "leg": rig.reach[("foot", "L")],
        "hand_local": loc,
    }
    rig._fs_rest = c
    return c


def curl_symmetric(rig, deg, thumb_deg):
    """Ujjhajlítás mindkét kézen azonos irányban. A rig.curl_fingers azonos előjelű X-forgatása a tükrözött jobb
    kézen nyújt (mérve: +20° a bal középső ujjbegyét 38 mm-rel a tenyér felé, a jobbét 28 mm-rel kifelé vitte),
    ezért itt a jobb oldal ellentétes előjelet kap."""
    for s, sg in (("L", 1.0), ("R", -1.0)):
        for f in range(1, 6):
            for j in range(1, 4):
                n = f"finger{f}-{j}.{s}"
                if n in rig.arm.pose.bones:
                    pb = rig.arm.pose.bones[n]
                    pb.rotation_mode = "XYZ"
                    pb.rotation_euler = (math.radians(sg * (thumb_deg if f == 1 else deg)), 0.0, 0.0)


def prep(rig):
    """Sablon-előkészítés: nyújtott ujjak (a lapos tenyér teljes felülete a felületen; a kézháló-alapú magasság
    pontos), és a felkar/comb második (csavarás-) szegmense is egyenes – a hajlítás a könyökben/térdben."""
    curl_symmetric(rig, FINGER_DEG, THUMB_DEG)
    rig.__dict__.pop("_fs_rest", None)
    for pb in rig.arm.pose.bones:
        if pb.name.startswith(("upperarm02", "upperleg02")):
            pb.lock_ik_x = True
            pb.lock_ik_z = True
            pb.lock_ik_y = False


def flat_hand(rig, s, fdir=(0.0, -1.0, 0.0), surface_z=0.0, xy=None):
    """Lapos tenyér a felületen: ujjak fdir felé, a kézháló legalsó pontja a felület fölött CLEAR-rel.
    xy: a fogáspont (tenyérközép) vízszintes helye. Visszaadja a fogáspontot."""
    c = _rest(rig)
    eul = rig.wrist_euler_for_dirs(s, fdir, FLAT_PALM)
    R = eul.to_matrix()
    zmin = min((R @ p).z for p in c["hand_local"][s])
    gz = (R @ rig.palm_off[s]).z
    rig.hand_rot[s].rotation_euler = eul
    if xy is None:
        xy = rig.hand_t[s].location.xy
    g = Vector((xy[0], xy[1], surface_z + CLEAR + gz - zmin))
    rig.hand_t[s].location = g
    return g


def wrist_of(rig, s):
    """A csukló (IK-cél) a beállított fogáspontból és kézforgatásból."""
    return rig.hand_t[s].location - rig.hand_rot[s].rotation_euler.to_matrix() @ rig.palm_off[s]


def set_trunk(rig, H, up, front, head_deg=0.0):
    """A csípőízületek közepe H-ba, a csípő→váll tengely up irányba, a mellkas front felé. Visszaadja a két
    vállízület (upperarm01 fej) helyét és az oldaltengelyt. head_deg > 0: a fej a mellkas felé (áll behúzva)."""
    c = _rest(rig)
    up = Vector(up).normalized()
    f = Vector(front)
    f = (f - up * f.dot(up)).normalized()
    left = up.cross(f)
    u0 = (c["S0"] - c["H0"]).normalized()
    f0 = Vector((0.0, -1.0, 0.0))
    f0 = (f0 - u0 * f0.dot(u0)).normalized()
    B0 = Matrix((u0.cross(f0), f0, u0)).transposed()
    B1 = Matrix((left, f, up)).transposed()
    R = B1 @ B0.transposed()
    rr = rig.rest_root
    rt = rr.to_translation()
    p = Vector(H) - R @ (c["H0"] - rt)
    m = Matrix.Translation(p) @ R.to_4x4() @ Matrix.Translation(-rt) @ rr
    rig.arm.pose.bones["root"].matrix = rig.aw.inverted() @ m
    bpy.context.view_layer.update()
    if abs(head_deg) > 1e-6:
        rig.rotate_bone_world("neck01", left, head_deg * 0.55)
        rig.rotate_bone_world("head", left, head_deg * 0.45)
    S = {s: p + R @ (c["sh"][s] - rt) for s in "LR"}
    return S, left


def wrist_angles(rig, s, elbow, wrist):
    """(feszítés/hajlítás, oldalra térés) fokban, a megoldó csukló-határával azonos definícióval."""
    fa = (wrist - elbow).normalized()
    Rh = rig.hand_rot[s].rotation_euler.to_matrix()
    f = (Rh @ rig.finger_local[s]).normalized()
    pv = Rh @ rig.palm_local[s]
    pv = (pv - f * pv.dot(f)).normalized()
    tv = f.cross(pv)
    return math.degrees(math.atan2(fa.dot(pv), fa.dot(f))), math.degrees(math.asin(max(-1.0, min(1.0, fa.dot(tv)))))


def toes_down(rig, s, beta_deg=12.0, surface_z=0.0):
    """Lábujjon támaszkodó láb (sarok fent): a lábujj lefelé, beta fokkal a fej felé döntve."""
    b = math.radians(beta_deg)
    rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -math.sin(b), -math.cos(b)),
                                                          (0.0, math.cos(b), -math.sin(b)))
    rig.ground_foot(s, surface_z=surface_z)


def toe_pivot(rig, s, beta_deg, contact_xy, surface_z=0.0):
    """Lábujjon támaszkodó láb, amely a lábujjhegy körül gördül: a lábfej beta szögben, a legalsó pontja
    (lábujjhegy) a rögzített contact_xy helyen marad (nem csúszik), a boka ehhez igazodik."""
    toes_down(rig, s, beta_deg, surface_z)
    R = rig.foot_t[s].rotation_euler.to_matrix()
    p = min((R @ q for q in rig.foot_rest[s]), key=lambda v: v.z)
    loc = rig.foot_t[s].location
    rig.foot_t[s].location = (contact_xy[0] - p.x, contact_xy[1] - p.y, loc.z)


def toe_contact(rig, s):
    R = rig.foot_t[s].rotation_euler.to_matrix()
    p = min((R @ q for q in rig.foot_rest[s]), key=lambda v: v.z)
    return (rig.foot_t[s].location + p).xy


def key(rig, frame, elbows=None, knees=None, extra=()):
    """Kulcskocka: megoldás, majd a könyök/térd pólusának irány-követése és újramegoldás."""
    if frame == rig.scn.frame_end + 1 and frame > rig.scn.frame_start:
        rig.keyframe_all(frame, extra)
        return
    rig.solve_frame(extra)
    if elbows or knees:
        for s, d in (elbows or {}).items():
            tp_limbs.track_pole(rig, "elbow", s, d)
        for s, d in (knees or {}).items():
            tp_limbs.track_pole(rig, "knee", s, d)
        rig.solve_frame(extra)
    rig.keyframe_all(frame, extra, solve=False)


def _mid(d):
    return (d["L"] + d["R"]) * 0.5


def _line_body(c, S, A, leg_k=0.975):
    """Egyenes test: a váll-közép S és a boka-közép A egy egyenesen; a csípő ezen D_sh-ra a vállaktól."""
    up = (S - A).normalized()
    H = S - up * c["dsh"]
    return H, up


def _cam(rig, sub=None):
    rig.setup_camera(
        default_loc=(2.35, -1.75, 0.85) if sub not in ("diamond", "archer") else (0.95, -2.15, 0.72),
        default_aim=(0.0, 0.05, 0.36),
        default_lens=42,
    )


def _elbow_dir(sx, flare_deg, up=0.25):
    """Könyök-irány: flare_deg a törzshöz képest (0 = szorosan hátra, 90 = oldalra), kissé felfelé."""
    a = math.radians(flare_deg)
    return Vector((sx * math.sin(a), math.cos(a), up)).normalized()


# ------------------------------------------------------------------------------
# (a) Teljes tenyértámasz: fekvőtámasz-változatok
# ------------------------------------------------------------------------------
PUSH = {
    # hx: fogáspont fél-szélesség; fd: ujjirány (L oldal, x tükrözve); flare: könyökszög a törzshöz;
    # dy: a váll a csuklótól a láb felé (m) a felső helyzetben (negatív: a váll a kéz előtt); zb: váll-magasság lent
    "standard": dict(hx=0.24, fd=(0.0, -1.0), flare=35.0, zb=0.175),
    "close": dict(hx=0.15, fd=(0.0, -1.0), flare=22.0, zb=0.185),
    # diamond: a csukló-határ miatt fent a kéz a váll előtt; lent a test a lábujjhegyen előregördül (roll), így
    # a mellkas (nem az arc) ér a kezek fölé
    "diamond": dict(hx=0.062, fd=(-0.8, -0.6), flare=30.0, zb=0.20, roll=(12.0, -22.0)),
    "pseudo_planche": dict(hx=0.35, fd=(1.0, 0.18), flare=15.0, zb=0.24, lean=0.15),
    "incline": dict(hx=0.24, fd=(0.0, -1.0), flare=45.0),
    "decline": dict(hx=0.24, fd=(0.0, -1.0), flare=35.0, zb=0.255, head=-30.0),  # lefelé dőlő test: az arc ne érjen le
    "modified": dict(hx=0.24, fd=(0.0, -1.0), flare=45.0, zb=0.17),
}


def _fdir(cfg, sx):
    fx, fy = cfg["fd"]
    v = Vector((sx * fx, fy, 0.0))
    return v.normalized()


def _top_shoulder(rig, c, W, sides, ext=EXT_MAX, k=0.975, lean=None, dev=28.0):
    """Felső helyzet (nyújtott kar): a váll-közép a csuklók fölött. A váll a lehető legelőrébb (a kéz a mellkas
    alatt), amíg a nyújtott kar mellett a csuklófeszítés <= ext és az oldalra térés <= dev fok (a megoldó csukló-
    határa alatt, így a tenyér nem billen). lean: kötelező vállelőtolás a csukló elé (pseudo planche, m)."""
    r = c["arm"] * k
    Wm = _mid(W)
    hx = abs(W["L"].x - W["R"].x) * 0.5
    sxs = abs(c["sh"]["L"].x)
    dx = hx - sxs

    def shoulder(dy):
        dz = math.sqrt(max(1e-6, r * r - dx * dx - dy * dy))
        return Vector((0.0, Wm.y + dy, Wm.z + dz))

    if lean is not None:
        return shoulder(-lean)
    best = None
    for i in range(0, 61):
        dy = -0.18 + i * 0.006
        S = shoulder(dy)
        ok = True
        for s, sx in (("L", 1.0), ("R", -1.0)):
            Ss = Vector((sx * sxs, S.y, S.z))
            e, d = wrist_angles(rig, s, Ss, W[s])
            if abs(e) > ext or abs(d) > dev:
                ok = False
        if ok:
            best = S
            break
    return best if best is not None else shoulder(r * math.cos(math.radians(ext)))


def build_pushup(rig, props, spec):
    P = spec.get("params", {})
    sub = P.get("subvariant", "standard")
    if sub == "pike":
        return build_pike(rig, props, spec)
    if sub == "archer":
        return build_archer(rig, props, spec)
    c = _rest(rig)
    cfg = PUSH[sub]
    prep(rig)
    surf = 0.0
    hand_y = -0.58
    bench = None
    if sub == "incline":
        bench = props.build_bench(incline_deg=0.0, center_y=hand_y - 0.05, bench_h=0.45)
        bench.rotation_euler = (0.0, 0.0, math.radians(90.0))  # keresztben: mindkét tenyér a párnán
        bpy.context.view_layer.update()
        pad = bpy.data.objects["EQ_Bench_Pad"]
        surf = max((pad.matrix_world @ Vector(v)).z for v in pad.bound_box)
    W, G = {}, {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        G[s] = flat_hand(rig, s, _fdir(cfg, sx), surf, (sx * cfg["hx"], hand_y))
        W[s] = wrist_of(rig, s)
    S_top = _top_shoulder(rig, c, W, "LR", lean=cfg.get("lean"))
    foot_x = 0.12
    knee_mode = sub == "modified"
    # Talp/térd támasz
    if knee_mode:
        kz = 0.055  # térdízület-közép a padló fölött (térdkalácson támaszkodva)
        Lb = c["dsh"] + c["thigh"] * 0.995
    else:
        fsurf = 0.0
        if sub == "decline":
            bench = props.build_bench(incline_deg=0.0, center_y=0.0, bench_h=0.45)
            bpy.context.view_layer.update()
            pad = bpy.data.objects["EQ_Bench_Pad"]
            fsurf = max((pad.matrix_world @ Vector(v)).z for v in pad.bound_box)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.foot_t[s].location = (sx * foot_x, 0.9, fsurf + 0.2)
            toes_down(rig, s, 12.0, surface_z=fsurf)
        az = rig.foot_t["L"].location.z
        Lb = c["dsh"] + c["leg"] * 0.975
    pz = kz if knee_mode else az
    a_top = math.asin(max(-0.99, min(0.99, (S_top.z - pz) / Lb)))
    Ay = S_top.y + Lb * math.cos(a_top)
    if knee_mode:
        A = Vector((0.0, Ay, kz))
    else:
        A = Vector((0.0, Ay, az))
        for s, sx in (("L", 1.0), ("R", -1.0)):
            rig.foot_t[s].location.y = Ay
    if sub == "decline":
        # a lábujj a pad közeli végén (12 cm-re a széltől)
        bench.location.y = Ay + 0.62 - 0.10
        bpy.context.view_layer.update()
    zb = cfg.get("zb")
    if sub == "incline":
        zb = surf + 0.19
    roll = cfg.get("roll")
    TC = {}
    if roll:
        TC = {s: toe_contact(rig, s) for s in "LR"}
        for s in "LR":
            toe_pivot(rig, s, roll[1], TC[s])
        A_bot = _mid({s: rig.foot_t[s].location.copy() for s in "LR"})
        A_bot.x = 0.0
        pz = A_bot.z
        for s in "LR":
            toe_pivot(rig, s, roll[0], TC[s])
    a_bot = math.asin(max(-0.99, min(0.99, (zb - pz) / Lb)))
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.pole[f"knee.{s}"].location = (sx * foot_x, Ay - 0.4, -0.3)
        rig.pole[f"elbow.{s}"].location = (sx * 0.6, hand_y + 0.3, 0.6)

    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        a = _lerp(a_top, a_bot, u)
        if roll:
            for s in "LR":
                toe_pivot(rig, s, _lerp(roll[0], roll[1], u), TC[s])
            A = _mid({s: rig.foot_t[s].location.copy() for s in "LR"})
            A.x = 0.0
        S = A + Vector((0.0, -math.cos(a), math.sin(a))) * Lb
        H, up = _line_body(c, S, A)
        set_trunk(rig, H, up, (0.0, 0.0, -1.0), head_deg=cfg.get("head", -20.0))
        knees = None
        if knee_mode:
            # térd a padlón (A), a lábszár hátra-felfelé ~40°-ban (keresztbe tett boka nélkül, csípőszélesen)
            g = math.radians(40.0)
            for s, sx in (("L", 1.0), ("R", -1.0)):
                rig.foot_t[s].location = (sx * foot_x, A.y + c["shin"] * math.cos(g), A.z + c["shin"] * math.sin(g))
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, 0.6, 0.8), (0.0, -0.8, 0.6))
            knees = {"L": Vector((0.0, 0.0, -1.0)), "R": Vector((0.0, 0.0, -1.0))}
        elbows = {s: _elbow_dir(sx, cfg["flare"]) for s, sx in (("L", 1.0), ("R", -1.0))}
        if sub == "pseudo_planche":
            # ujjak oldalra (kissé hátra), könyök a törzs mellett hátra-felfelé, a csuklótól befelé: így a lapos
            # tenyér mellett a csuklófeszítés és az oldalra térés a megoldó csukló-határán belül marad
            elbows = {s: Vector((-sx * 0.15, 0.6, 0.8)).normalized() for s, sx in (("L", 1.0), ("R", -1.0))}
        key(rig, frame, elbows=elbows, knees=knees)
    rig.smooth_fcurves()
    _cam(rig, sub)
    return []


def build_pike(rig, props, spec):
    """Pike fekvőtámasz: fordított V (nyújtott láb, csípő fent, a kar a törzs vonalában), lent a könyök hátra
    hajlik és a fej a két tenyér elé ereszkedik."""
    P = spec.get("params", {})
    c = _rest(rig)
    prep(rig)
    hand_y = -0.48
    W = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        flat_hand(rig, s, (0.0, -1.0, 0.0), 0.0, (sx * 0.22, hand_y))
        W[s] = wrist_of(rig, s)
    Wm = _mid(W)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.12, 0.5, 0.2)
        toes_down(rig, s, 35.0)
    az = rig.foot_t["L"].location.z
    leg = c["leg"] * 0.983
    hx = 0.22 - abs(c["sh"]["L"].x)
    L1 = math.sqrt(max(1e-6, (c["arm"] * 0.975) ** 2 - hx * hx)) + c["dsh"]
    # felső helyzet: a kar+törzs egyenes (W→H) ~50°-ban a padlóhoz, a láb (H→A) nyújtva
    ang_w = math.radians(50.0)
    H_top = Vector((0.0, Wm.y + L1 * math.cos(ang_w), Wm.z + L1 * math.sin(ang_w)))
    dzh = H_top.z - az
    Ay = H_top.y + math.sqrt(max(1e-6, leg * leg - dzh * dzh))
    A = Vector((0.0, Ay, az))
    for s in "LR":
        rig.foot_t[s].location.y = Ay
        rig.pole[f"knee.{s}"].location = (0.0, Ay - 0.3, -0.5)
    # alsó helyzet: a csípő a boka körül kissé előre-le, a váll a csukló elé-fölé (fej a tenyerek elé)
    a_top = math.atan2(dzh, Ay - H_top.y)
    a_bot = a_top - math.radians(7.0)
    S_bot = Vector((0.0, Wm.y - 0.06, Wm.z + 0.27))
    for frame, u, _ in _rep_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        a = _lerp(a_top, a_bot, u)
        H = A + Vector((0.0, -math.cos(a), math.sin(a))) * leg
        S_top = H + (Wm - H).normalized() * c["dsh"]
        S = S_top.lerp(S_bot, u)
        S = H + (S - H).normalized() * c["dsh"]
        up = (S - H).normalized()
        set_trunk(rig, H, up, (0.0, -up.z, up.y), head_deg=-25.0)
        elbows = {s: Vector((sx * 0.45, 1.0, 0.3)).normalized() for s, sx in (("L", 1.0), ("R", -1.0))}
        key(rig, frame, elbows=elbows, knees={"L": Vector((0.0, -1.0, 0.0)), "R": Vector((0.0, -1.0, 0.0))})
    rig.smooth_fcurves()
    _cam(rig, "pike")
    return []


def build_archer(rig, props, spec):
    """Íjász fekvőtámasz: széles tenyértámasz, a test az egyik kéz fölé ereszkedik (az a könyök hajlik), a másik
    kar nyújtva oldalra; mindkét tenyér végig laposan a padlón."""
    P = spec.get("params", {})
    c = _rest(rig)
    prep(rig)
    hx = float(P.get("hand_x", 0.44)) + 0.07  # hand_x: a csukló; a fogáspont a kifelé néző ujjak felé esik
    hand_y = -0.58
    W = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        # ujjak ~60°-ban kifelé: a nyújtott (oldalra nyúló) karnál így az oldalra térés a csukló-határon belül
        flat_hand(rig, s, Vector((sx * 0.87, -0.5, 0.0)), 0.0, (sx * hx, hand_y))
        W[s] = wrist_of(rig, s)
    Wm = _mid(W)
    r = c["arm"] * 0.975
    dxs = abs(W["L"].x) - abs(c["sh"]["L"].x)
    dy = 0.10
    S_top = Vector((0.0, Wm.y + dy, Wm.z + math.sqrt(max(1e-6, r * r - dxs * dxs - dy * dy))))
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.16, 0.9, 0.2)
        toes_down(rig, s, 12.0)
    az = rig.foot_t["L"].location.z
    Lb = c["dsh"] + c["leg"] * 0.975
    a_top = math.asin((S_top.z - az) / Lb)
    Ay = S_top.y + Lb * math.cos(a_top)
    A = Vector((0.0, Ay, az))
    for s in "LR":
        rig.foot_t[s].location.y = Ay
        rig.pole[f"knee.{s}"].location = (0.0, Ay - 0.4, -0.3)
    shift_max = 0.21
    for frame, uL, uR in _alternate_timeline(P):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        u = max(uL, uR)
        side = 1.0 if uL >= uR else -1.0
        xs = side * shift_max * u
        far = "R" if side > 0 else "L"  # a nyújtott (túloldali) kar
        # váll-magasság lent: a nyújtott kar még elér (hatótávon belül marad)
        z_lo = 0.215
        Sz = _lerp(S_top.z, z_lo, u)
        a = math.asin((Sz - az) / Lb)
        S = A + Vector((0.0, -math.cos(a), math.sin(a))) * Lb
        S.x = xs
        Af = A.copy()
        H, up = _line_body(c, S, Af)
        set_trunk(rig, H, up, (0.0, 0.0, -1.0), head_deg=-20.0)
        elbows = {}
        for s, sx in (("L", 1.0), ("R", -1.0)):
            if s == far and u > 0.05:
                elbows[s] = Vector((0.0, 0.3, 1.0)).normalized()  # nyújtott kar: könyök felfelé (nyújtva)
            else:
                # terhelt kar: a könyök hátra-befelé (az ujjiránnyal szemben), az alkar az ujjak felé dől
                elbows[s] = Vector((-sx * 0.4, 0.75, 0.55)).normalized()
        key(rig, frame, elbows=elbows)
    rig.smooth_fcurves()
    _cam(rig, "archer")
    return []


def build_plyo_pushup(rig, props, spec):
    """Plyo fekvőtámasz: lenyomott tenyerű indítás a mélypontról → robbanékony tolás, a tenyerek elhagyják a
    padlót (repülés) → érkezés hajlított könyökkel (talajfogás) → csillapítás a mélypontig → felső helyzet."""
    P = spec.get("params", {})
    c = _rest(rig)
    frames = int(P.get("frames", 108))
    rig.scn.frame_end = frames
    prep(rig)
    cfg = PUSH["standard"]
    hand_y = -0.58
    W = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        flat_hand(rig, s, _fdir(cfg, sx), 0.0, (sx * cfg["hx"], hand_y))
        W[s] = wrist_of(rig, s)
    G0 = {s: rig.hand_t[s].location.copy() for s in "LR"}
    S_top = _top_shoulder(rig, c, W, "LR")
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.12, 0.9, 0.2)
        toes_down(rig, s, 12.0)
    az = rig.foot_t["L"].location.z
    Lb = c["dsh"] + c["leg"] * 0.975
    a_top = math.asin((S_top.z - az) / Lb)
    Ay = S_top.y + Lb * math.cos(a_top)
    A = Vector((0.0, Ay, az))
    for s in "LR":
        rig.foot_t[s].location.y = Ay
        rig.pole[f"knee.{s}"].location = (0.0, Ay - 0.4, -0.3)
    a_bot = math.asin((0.17 - az) / Lb)
    q = frames / 108.0
    # (kocka, ereszkedés u, kéz-emelés m, váll-többlet m)
    K = [(1, 0.0, 0.0, 0.0), (12, 0.0, 0.0, 0.0), (32, 1.0, 0.0, 0.0), (38, 1.0, 0.0, 0.0),
         (46, 0.35, 0.0, 0.0), (52, 0.0, 0.10, 0.10), (58, 0.45, 0.0, 0.0), (68, 0.92, 0.0, 0.0),
         (90, 0.0, 0.0, 0.0)]
    tl = [(max(1, round(f * q)) if f > 1 else 1, u, lift, extra) for f, u, lift, extra in K]
    tl.append((frames + 1, 0.0, 0.0, 0.0))
    for frame, u, lift, extra in tl:
        rig.scn.frame_set(frame)
        rig.reset_pose()
        a = _lerp(a_top, a_bot, u)
        S = A + Vector((0.0, -math.cos(a), math.sin(a))) * Lb
        if extra > 0.0:
            a = math.asin(min(0.99, (S_top.z + extra - az) / Lb))
            S = A + Vector((0.0, -math.cos(a), math.sin(a))) * Lb
        H, up = _line_body(c, S, A)
        set_trunk(rig, H, up, (0.0, 0.0, -1.0), head_deg=-20.0)
        for s in "LR":
            g = G0[s].copy()
            g.z += lift
            if lift > 0.0:
                # repülés: a kéz a váll alá-elé emelkedik (a tenyér lefelé, ujjak előre)
                g.y = G0[s].y + 0.02
            rig.hand_t[s].location = g
        elbows = {s: _elbow_dir(sx, cfg["flare"]) for s, sx in (("L", 1.0), ("R", -1.0))}
        key(rig, frame, elbows=elbows)
    rig.smooth_fcurves()
    rig.setup_camera(default_loc=(1.65, -2.65, 1.32), default_aim=(0.0, -0.15, 0.92), default_lens=38)
    return []
