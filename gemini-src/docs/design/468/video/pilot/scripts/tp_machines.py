"""TrainPilot #468 – Gépek és padok (edzői átnézés 3. csomag).

Közös elv: mindkét véghelyzetben látszik (1) a test támaszpontja (a párna/ülés/háttámla a testhez illesztve,
a valós testgeometriából), (2) a gép forgáspontja vagy vezetősíne (látható tengely/agy/sín), (3) a terhelés
iránya (a mozgó gépkar/szán a forgáspont körül, ill. a sín mentén). A gép mozgó része a forgáspontból/sínből
számolt pályán halad, a kéz/láb ehhez a ponthoz igazodik (nem fordítva).

Az egyenes sípcsont/alkar (tp_limbs.py) a teljes láncra érvényes: a végtag-célpontok a térd/könyök helyéből és a
szegmenshosszakból számolódnak, így a megoldónak nem kell a lánc közepén hajlítania.
"""
import math

import bpy
from mathutils import Matrix, Vector

import tp_limbs
from tp_pose_targets import forearm_grip, joint_position
from tp_templates import SEAT_GROUPS, _lerp, _rep_timeline, _seat_and_back


# ------------------------------------------------------------------------------
# Közös segédek
# ------------------------------------------------------------------------------
def seg_len(rig, side, names):
    return sum(rig.bones[f"{n}.{side}"].length for n in names)


def upper_arm(rig, s):
    return seg_len(rig, s, ("upperarm01", "upperarm02"))


def forearm(rig, s):
    return seg_len(rig, s, ("lowerarm01", "lowerarm02"))


def thigh(rig, s):
    return seg_len(rig, s, ("upperleg01", "upperleg02"))


def shin(rig, s):
    return seg_len(rig, s, ("lowerleg01", "lowerleg02"))


def lock_twist(rig, prefixes=("upperarm02", "upperleg02", "lowerarm02", "lowerleg02")):
    """A felkar/comb (és alkar/lábszár) második szegmense csak csavarodik: a hajlítás a valódi ízületben (könyök,
    térd) – így a sablonban számolt könyök/térd-hely a megoldott pózban is ott van (nincs felkar-középi törés)."""
    for pb in rig.arm.pose.bones:
        if pb.name.startswith(prefixes):
            pb.lock_ik_x = True
            pb.lock_ik_z = True
            pb.lock_ik_y = False


def grip_fingers(rig, deg=66.0, thumb_deg=50.0):
    """Zárt fogás mindkét kézen (a rig.curl_fingers a tükrözött jobb kézen nyújtana, l. tp_floor_support)."""
    from tp_floor_support import curl_symmetric
    curl_symmetric(rig, deg, thumb_deg)


def aim_rotation(direction, axis="Z"):
    """Euler-forgatás, amely az objektum helyi axis tengelyét a direction irányba fordítja."""
    d = Vector(direction).normalized()
    return d.to_track_quat(axis, "X" if axis != "X" else "Z").to_euler()


def rod(props, name, p0, p1, radius, mat_key="steel"):
    """Statikus henger két világpont között (keret, sín, oszlop)."""
    p0, p1 = Vector(p0), Vector(p1)
    ob = props.cylinder(name, radius, (p1 - p0).length, axis="Z", loc=(p0 + p1) * 0.5, mat_key=mat_key)
    ob.rotation_euler = aim_rotation(p1 - p0)
    return ob


def lever(props, name, radius, length, mat_key="steel"):
    """Mozgó gépkar: origója a forgásponton, a helyi +Z mentén length hosszú (kulcskockánként célra forgatva)."""
    return props.cylinder(name, radius, length, axis="Z", mat_key=mat_key, center_origin=False)


def stretch_lever(props, name, pivot, target, radius=0.022, mat_key="steel"):
    """Gépkar a forgásponttól egy célpontig (Stretch To kényszer, minden kockán élőben kiértékelve): a kar vége
    mindig a markolaton, a hossz a forgáspont–markolat távolság. A háló a helyi +Y mentén 1 m hosszú."""
    ob = props.cylinder(name, radius, 1.0, axis="Y", loc=pivot, mat_key=mat_key)
    ob.data.transform(Matrix.Translation((0.0, 0.5, 0.0)))
    c = ob.constraints.new("STRETCH_TO")
    c.target = target
    c.rest_length = 1.0
    c.volume = "NO_VOLUME"
    c.keep_axis = "PLANE_Z"
    return ob


def key_lever(ob, pivot, end, frame):
    """A kar a forgáspontból a végpont felé; a hossz a z-skálával (a mért végpontig, kulcskockánként)."""
    pivot, end = Vector(pivot), Vector(end)
    ob.location = pivot
    ob.rotation_euler = aim_rotation(end - pivot)
    L0 = ob.get("tp_len") or ob.dimensions.z
    ob["tp_len"] = L0
    ob.scale = (1.0, 1.0, max(0.05, (end - pivot).length / L0))
    for p in ("location", "rotation_euler", "scale"):
        ob.keyframe_insert(p, frame=frame)


def hub(props, name, center, axis, radius=0.045, length=0.08, mat_key="dark"):
    """Látható forgástengely-agy (a gép forgáspontja)."""
    ob = props.cylinder(name, radius, length, axis="Z", loc=center, mat_key=mat_key)
    ob.rotation_euler = aim_rotation(axis)
    return ob


def dense_timeline(P, sub=2):
    """_rep_timeline sűrítve: két eltérő fázisú kulcs közé sub-1 köztes kulcs (lineáris fázis). Forgó ízület
    körüli pályán (könyök, térd, gépkar) a köztes kockák lineáris kéz/láb-interpolációja különben levágja az ívet."""
    tl = _rep_timeline(P)
    out = []
    for (f0, u0, tag), (f1, u1, _t1) in zip(tl, tl[1:]):
        out.append((f0, u0, tag))
        if abs(u1 - u0) > 1e-6 and tag != "loop_end":
            for k in range(1, sub):
                c = k / sub
                out.append((round(f0 + (f1 - f0) * c), u0 + (u1 - u0) * c, f"{tag}+{k}"))
    out.append(tl[-1])
    return out


def loop_close(rig, objs):
    """A kézzel kulcsozott (keyframe_all-on kívüli) objektumok hurokzárása: frame_end+1 = kezdőkocka."""
    f0, f1 = rig.scn.frame_start, rig.scn.frame_end + 1
    for ob in objs:
        ad = ob.animation_data
        if not ad or not ad.action:
            continue
        for fc in ad.action.fcurves:
            fc.keyframe_points.insert(f1, fc.evaluate(f0), options={"FAST"})
            fc.update()


# ------------------------------------------------------------------------------
# Scott-pados bicepszhajlítás: a felkar VÉGIG a párnán (hónalj a párna felső élén, könyök a párna alsó részén),
# a hajlítás csak a könyökben. A párna a már ültetett testhez kerül (dőlésszög fix 48°): a felületét a felkar
# alá toljuk (normálisa mentén), a felső élét a mellkashoz (a lejtő mentén) – az ülés nem mozdul.
# ------------------------------------------------------------------------------
ARM_ABOVE_PAD = 0.062
TOP_BEHIND = 0.07  # a párna felső éle legfeljebb ennyivel a váll alatt (a lejtő mentén)  # a felkar-középvonal a párnafelszín fölött (felkar-sugár + bőr; a QA átfedés-kapuja méri)


def build_preacher(rig, props, spec):
    P = spec.get("params", {})
    az = rig.ankle_rest_z
    extra = []
    props.build_preacher_bench()
    bar = props.build_barbell("EQ_Barbell", bar_len=1.40, plate_radius=0.12, ez_bar=True)
    rig.hold(bar)
    extra.append(bar)
    grip_fingers(rig, 68.0, 52.0)
    lock_twist(rig)
    pad = bpy.data.objects["EQ_Preacher_Pad"]
    post = bpy.data.objects["EQ_Preacher_PadPost"]
    seat = bpy.data.objects["EQ_Preacher_Seat"]
    R3 = pad.matrix_world.to_3x3()
    n = (R3 @ Vector((0.0, 0.0, 1.0))).normalized()  # a párna felszíne (előre-fel)
    t = (R3 @ Vector((0.0, -1.0, 0.0))).normalized()  # a lejtőn lefelé, a testtől el
    half_t = pad.dimensions.y * 0.5
    up_len = {s: upper_arm(rig, s) for s in ("L", "R")}

    lean = {"root": 18.0, "spine": 10.0}

    def pose_seated():
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.30, 0.62), pitch_deg=lean["root"])
        rig.pose_spine_and_head(spine_pitch_deg=lean["spine"], head_pitch_deg=-8.0 - lean["root"] * 0.3)
        rig.rest_body_on([seat], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)

    base = bpy.data.objects["EQ_Preacher_Base"]
    fz = az + base.dimensions.z + 0.004  # a talp a gép talplemezén (nem a lemezben)

    def place_legs():
        # Térd a csípő előtt, sípcsont függőleges: a boka-cél a térd alatt (a lánc egyenes sípcsonttal is elér).
        for s, sx in (("L", 1.0), ("R", -1.0)):
            hip = joint_position(rig, "upperleg01", s)
            th, sh = thigh(rig, s), shin(rig, s)
            kz = fz + sh * 0.97
            dz = hip.z - kz
            dy = math.sqrt(max(0.0, (th * 0.97) ** 2 - dz * dz))
            knee = Vector((sx * 0.20, hip.y - dy, kz))
            rig.foot_t[s].location = (knee.x + sx * 0.02, knee.y - 0.03, fz)
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (sx * 0.05, -1.0, 0.0), (0.0, 0.0, 1.0))
            rig.pole[f"knee.{s}"].location = knee + Vector((sx * 0.03, -0.40, 0.05))

    # 1) Ültetés, majd a párna a testhez: felülete a felkar alá, felső éle a mellkashoz. A törzs dőlése a
    # legkisebb, amelynél a párna felső éle a váll alatt legfeljebb TOP_BEHIND-dal a lejtőn lefelé van (hónalj a
    # párna élén); nagyobb lejtő-távolságnál a felkar felső része a párna éle fölött a levegőben lenne.
    rig.scn.frame_set(1)
    pad0 = pad.location.copy()
    best = None
    for root_deg in (18.0, 24.0, 30.0, 36.0, 42.0):
        lean["root"], lean["spine"] = root_deg, 10.0
        pad.location = pad0
        bpy.context.view_layer.update()
        pose_seated()
        place_legs()
        S = {s: joint_position(rig, "upperarm01", s) for s in ("L", "R")}
        Sm = (S["L"] + S["R"]) * 0.5
        p0 = pad.matrix_world @ Vector((0.0, 0.0, pad.dimensions.z * 0.5))
        pad.location = pad.location + n * (n.dot(Sm - p0) - ARM_ABOVE_PAD)
        bpy.context.view_layer.update()
        rig.fit_equipment(pad, [pad], -t, gap=0.012, groups=("breast", "spine"))
        p_top = pad.matrix_world @ Vector((0.0, half_t, pad.dimensions.z * 0.5))
        off = t.dot(p_top - Sm)
        print(f"[PREACHER] lean={root_deg} top_edge_down_slope={off:.3f} pad={tuple(round(x, 3) for x in pad.location)}")
        if best is None or off < best[1]:
            best = (root_deg, off, pad.location.copy())
        if off <= TOP_BEHIND:
            break
    lean["root"] = best[0]
    pad.location = best[2]
    bpy.context.view_layer.update()
    pose_seated()
    place_legs()
    def set_arms(u):
        p0 = pad.matrix_world @ Vector((0.0, 0.0, pad.dimensions.z * 0.5))
        # Könyökszög a lejtőhöz: alul 22° (közel nyújtott), fent 104° (az alkar a lejtőn túl, a súly az áll előtt).
        a = math.radians(_lerp(22.0, 104.0, u))
        grips = {}
        for s, sx in (("L", 1.0), ("R", -1.0)):
            Sj = joint_position(rig, "upperarm01", s)
            hs = n.dot(Sj - p0)
            # A felkar a párnával párhuzamos (a váll a felszín fölött ARM_ABOVE_PAD-ra): a könyök a lejtőn.
            sphi = max(-0.25, min(0.6, (hs - ARM_ABOVE_PAD) / up_len[s]))
            E = Sj + up_len[s] * (math.sqrt(1.0 - sphi * sphi) * t - sphi * n)
            E.x = sx * 0.17
            if s == "L":
                set_arms.E = E.copy()
            d = (math.cos(a) * t + math.sin(a) * n).normalized()
            palm = (math.cos(a) * n - math.sin(a) * t).normalized()
            g, rot = forearm_grip(rig, s, E, d, palm)
            grips[s] = g
            rig.hand_t[s].location = g
            rig.hand_rot[s].rotation_euler = rot
            rig.pole[f"elbow.{s}"].location = E + t * 0.25 - n * 0.10
        bar.location = (0.0, (grips["L"].y + grips["R"].y) * 0.5, (grips["L"].z + grips["R"].z) * 0.5)
        bpy.context.view_layer.update()

    # A megoldó a törzs (váll/kulcscsont/mellkas) és a párna átfedésénél a medencét tolná el (a könyök a párna
    # fölé kerülne): a párna előre a pózolt karral mindkét véghelyzetben átfedésmentes.
    TR = ("breast", "spine", "clavicle", "shoulder", "neck", "upperleg", "lowerleg01")
    for _ in range(4):
        moved = False
        for uu in (0.0, 1.0):
            set_arms(uu)
            m = rig.signed_gap([pad], TR)
            if m < 0.010:
                pad.location = pad.location + t * (0.010 - m + 0.002)
                bpy.context.view_layer.update()
                moved = True
        if not moved:
            break
    # Párnaoszlop: a párna alsó középpontja alatt, a talpig.
    pc = pad.matrix_world.to_translation()
    under = pc - n * (pad.dimensions.z * 0.5)
    h = under.z - 0.05
    post.location = (0.0, under.y, 0.05 + h * 0.5)
    post.scale = (1.0, 1.0, h / post.dimensions.z * post.scale.z)
    if not (base.location.y - base.dimensions.y * 0.5 + 0.04 <= under.y):
        props.box("EQ_Preacher_PostFoot", (0.40, 0.12, 0.04), loc=(0.0, under.y, 0.02), mat_key="dark")
    bpy.context.view_layer.update()
    print(f"[PREACHER] pad_center={tuple(round(x, 3) for x in pad.matrix_world.to_translation())} shoulder={tuple(round(x, 3) for x in Sm)}")

    for frame, u, _ in dense_timeline(P, 6):
        rig.scn.frame_set(frame)
        pose_seated()
        place_legs()
        set_arms(u)
        # A 4 csontos lánc pólusszöge pontatlan: a könyök a párna felé (-n), a térd a lábfej irányába követve.
        tp_limbs.keyframe_tracked(rig, frame, extra, elbows={"L": -n, "R": -n})
        if __import__("os").environ.get("TP_DEBUG_M"):
            Ea = joint_position(rig, "lowerarm01", "L")
            print(f"[PREACHER] f{frame} u={u:.2f} E={tuple(round(x, 3) for x in set_arms.E)} act={tuple(round(x, 3) for x in Ea)} "
                  f"S={tuple(round(x, 3) for x in joint_position(rig, 'upperarm01', 'L'))} hand={tuple(round(x, 3) for x in rig.hand_rot['L'].location)} tgt={tuple(round(x, 3) for x in rig.hand_t['L'].location)}")
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.35, -1.25, 1.05), default_aim=(0.0, -0.05, 0.80), default_lens=44)
    return extra


# ------------------------------------------------------------------------------
# Ülő gép ülés + dönthető háttámla: a háttámla szöge a pózolt hát vonalához illesztve (alsó és felső hát egyaránt
# a támlán), a pad a háthoz tolva; a far az ülésen.
# ------------------------------------------------------------------------------
LOW_BACK = ("spine01", "spine02", "pelvis")
UP_BACK = ("spine04", "spine05", "clavicle", "shoulder")


def fit_backrest(rig, pose, angles, gap=0.006):
    """pose(): a test pózolása (ültetéssel). angles: a háttámla-dőlés jelöltjei (fok, a vízszinteshez). A háttámla a
    zsanér körül forog, a pad (ülés + támla) Y mentén a háthoz kerül. A választott szög: a legkisebb max(alsó, felső
    hát rés). Visszaadja (szög, alsó rés, felső rés)."""
    bench = bpy.data.objects["EQ_Bench"]
    hinge = bpy.data.objects["EQ_Bench_Hinge"]
    back = bpy.data.objects["EQ_Bench_BackPad"]
    y0 = bench.location.y
    best = None
    for a in angles:
        hinge.rotation_euler = (math.radians(a), 0.0, 0.0)
        bench.location.y = y0
        bpy.context.view_layer.update()
        pose()
        rig.fit_equipment(bench, [back], (0.0, -1.0, 0.0), gap=gap, groups=LOW_BACK + UP_BACK)
        pose()
        gl, gu = rig.signed_gap([back], LOW_BACK), rig.signed_gap([back], UP_BACK)
        sc = max(gl, gu)
        if best is None or sc < best[0]:
            best = (sc, a, bench.location.y, gl, gu)
    _, a, y, gl, gu = best
    hinge.rotation_euler = (math.radians(a), 0.0, 0.0)
    bench.location.y = y
    bpy.context.view_layer.update()
    pose()
    return a, gl, gu


def seat_handles(props, rig, seat, sides=("L", "R"), dx=0.25, dy=0.06, dz=0.08):
    """Ülés melletti kapaszkodó (Y irányú markolat egy oszlopon az ülés vázához); visszaadja a fogáspontokat."""
    c = seat.matrix_world.to_translation()
    top = c.z + seat.dimensions.z * 0.5
    g = {}
    for s in sides:
        sx = 1.0 if s == "L" else -1.0
        p = Vector((sx * dx, c.y + dy, top + dz))
        props.cylinder(f"EQ_SeatHandle.{s}", 0.016, 0.16, axis="Y", loc=p, mat_key="steel")
        rod(props, f"EQ_SeatHandlePost.{s}", p - Vector((0.0, 0.0, 0.012)), Vector((sx * dx, c.y + dy, top - 0.16)), 0.014, "dark")
        # vízszintes vázcső a markolat oszlopától az ülés vázáig (strict QA: *Tube = vázcső, nem testtámasz)
        rod(props, f"EQ_SeatHandleTube.{s}",Vector((sx * dx, c.y + dy, top - 0.16)), Vector((sx * 0.10, c.y + dy, top - 0.16)), 0.014, "dark")
        g[s] = p
    return g


def hold_handle(rig, s, p, finger_dir=(0.0, 0.0, -1.0)):
    """Kéz a Y irányú kapaszkodón: ujjak lefelé (a markolat köré), a fogáspont a markolat tengelyén."""
    sx = 1.0 if s == "L" else -1.0
    rig.hand_t[s].location = p
    rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, finger_dir, (sx, 0.0, 0.0))
    rig.pole[f"elbow.{s}"].location = p + Vector((sx * 0.25, 0.30, 0.25))


# ------------------------------------------------------------------------------
# 45°-os lábtoló (leg press, egylábas, vádli a lábtolón): két párhuzamos vezetősín, rajtuk szán + talplemez; a lemez
# a sínre merőleges (a láb a sín irányában tol). A far az ülésen, a teljes hát a dönthető támlán. Térdszög alul
# ~85°, fent ~160° (nem zárt). Vádli: a térd ~160°-on áll, az előláb a lemez alsó szélén, a sarok szabadon jár.
# ------------------------------------------------------------------------------
RAIL_DEG = 45.0
RAIL_X = 0.34
ANKLE_H = 0.078  # boka a talp fölött (nyugalmi lábfej)
BALL_F = 0.147  # lábujjtő a boka előtt


def build_leg_press(rig, props, spec):
    P = spec.get("params", {})
    sub = P.get("subvariant", "leg_press")
    single, calf = sub == "single_leg_press", sub == "leg_press_calf"
    az = rig.ankle_rest_z
    extra = []
    lock_twist(rig)
    grip_fingers(rig, 64.0, 50.0)
    props.build_bench(incline_deg=40.0, center_y=0.34, bench_h=0.47)
    seat = bpy.data.objects["EQ_Bench_Seat"]
    ra = math.radians(RAIL_DEG)
    r = Vector((0.0, -math.cos(ra), math.sin(ra)))  # a terhelés iránya: a sín mentén előre-fel
    w = Vector((0.0, math.sin(ra), math.cos(ra)))  # a lemez síkjában felfelé (a lábujjak iránya)
    recline = 50.0

    def pose():
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.10, 0.62), pitch_deg=-recline)
        rig.pose_spine_and_head(head_pitch_deg=26.0)
        rig.rest_body_on([seat], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)

    # Első becslés: lábfej a lemez felé (különben az álló nyugalmi lábcél a combot az ülésbe húzza, és az ültetés
    # a medencét ~12 cm-rel a párna fölé tenné).
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.15, -0.42, 1.02)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, w, -r)
        rig.pole[f"knee.{s}"].location = (sx * 0.25, -0.10, 1.40)
    pose()
    hips = {s: joint_position(rig, "upperleg01", s) for s in ("L", "R")}
    Hm = (hips["L"] + hips["R"]) * 0.5
    T, Sh = thigh(rig, "L"), shin(rig, "L")
    work = ("L",) if single else ("L", "R")
    fx = {"L": 0.15, "R": -0.15}

    def hip_ankle(knee_deg):
        k = math.radians(knee_deg)
        return math.sqrt(T * T + Sh * Sh - 2.0 * T * Sh * math.cos(k))

    def plate_dist_flat(knee_deg, s):
        # boka = H + r·P − r·ANKLE_H + w·KW + dx; |boka − H_s| = d
        d = hip_ankle(knee_deg)
        V = -r * ANKLE_H + w * KW + Vector((fx[s] - hips[s].x, 0.0, 0.0)) + (Hm - hips[s])
        rv = r.dot(V)
        return -rv + math.sqrt(max(0.0, rv * rv - V.length_squared + d * d))

    KW = 0.02  # a boka a lemez közepe fölött (a lábujjak a lemez felső fele felé)

    def foot_calf(phi_deg, s, Pd):
        ph = math.radians(phi_deg)
        f = w * math.cos(ph) + r * math.sin(ph)
        e = -r * math.cos(ph) + w * math.sin(ph)
        B = Hm + r * Pd - w * 0.17 + Vector((fx[s], 0.0, 0.0))
        return B - f * BALL_F + e * ANKLE_H, f, e

    def plate_dist_calf(phi_deg, s, knee_deg=158.0):
        d = hip_ankle(knee_deg)
        A0, _f, _e = foot_calf(phi_deg, s, 0.0)
        V = A0 - hips[s]
        rv = r.dot(V)
        return -rv + math.sqrt(max(0.0, rv * rv - V.length_squared + d * d))

    def plate_at(u):
        if calf:
            return plate_dist_calf(_lerp(-14.0, 24.0, u), "L")
        return plate_dist_flat(_lerp(84.0, 158.0, u), "L")

    def set_legs(u):
        Pd = plate_at(u)
        knee_dir = {}
        for s, sx in (("L", 1.0), ("R", -1.0)):
            if s in work:
                if calf:
                    A, f, e = foot_calf(_lerp(-14.0, 24.0, u), s, Pd)
                else:
                    A = Hm + r * Pd - r * ANKLE_H + w * KW + Vector((fx[s], 0.0, 0.0))
                    f, e = w, -r
                rig.foot_t[s].location = A
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, f, e)
                knee_dir[s] = (w + Vector((sx * 0.25, 0.0, 0.0))).normalized()
                rig.pole[f"knee.{s}"].location = (hips[s] + A) * 0.5 + knee_dir[s] * 0.5
            else:
                # Pihenő láb: talp a padlón a térd alatt (függőleges sípcsont).
                kz = az + shin(rig, s) * 0.97
                dz = hips[s].z - kz
                dy = math.sqrt(max(0.0, (thigh(rig, s) * 0.97) ** 2 - dz * dz))
                rig.foot_t[s].location = (sx * 0.22, hips[s].y - dy - 0.03, az)
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (sx * 0.1, -1.0, 0.0), (0.0, 0.0, 1.0))
                rig.pole[f"knee.{s}"].location = (sx * 0.24, hips[s].y - dy - 0.4, kz + 0.1)
                knee_dir[s] = None
        return Pd, knee_dir

    # Háttámla a lemezen álló lábakkal pózolt háthoz (két kör: a csípő helye a lábak helyétől függ).
    for _ in range(2):
        set_legs(0.0)
        ang, gl, gu = fit_backrest(rig, pose, (34.0, 38.0, 42.0, 46.0, 50.0))
        h2 = {s: joint_position(rig, "upperleg01", s) for s in ("L", "R")}
        hips.update(h2)
        Hm = (hips["L"] + hips["R"]) * 0.5
    print(f"[LEGPRESS] backrest={ang} low_gap={gl:.3f} up_gap={gu:.3f}")
    Pmin, Pmax = plate_at(0.0), plate_at(1.0)
    # Szán + talplemez (kulcsozott), két vezetősín + tartóoszlopok (statikus)
    sled = props.empty("EQ_LegPressSled", Hm + r * Pmin)
    sled.rotation_euler = Matrix((Vector((1.0, 0.0, 0.0)), r, -w)).transposed().to_euler()  # jobbsodrású: x × r = −w
    plate = props.box("EQ_Platform", (0.60, 0.05, 0.50), loc=(0.0, 0.025, 0.0), parent=sled, mat_key="steel", bevel=0.008)
    for sx in (1.0, -1.0):
        props.box(f"EQ_LegPressCarriage.{'L' if sx > 0 else 'R'}", (0.07, 0.22, 0.09), loc=(sx * RAIL_X, 0.06, 0.0), parent=sled, mat_key="dark")
        props.box(f"EQ_LegPressBracket.{'L' if sx > 0 else 'R'}", (RAIL_X - 0.28, 0.04, 0.12), loc=(sx * (RAIL_X + 0.30) * 0.5, 0.045, 0.0), parent=sled, mat_key="dark")
    extra.append(sled)
    rail_off = r * 0.06
    p_lo = Hm + r * (Pmin - 0.10) + rail_off
    p_hi = Hm + r * (Pmax + 0.16) + rail_off
    for s, sx in (("L", 1.0), ("R", -1.0)):
        a = Vector((sx * RAIL_X, p_lo.y, p_lo.z))
        b = Vector((sx * RAIL_X, p_hi.y, p_hi.z))
        rod(props, f"EQ_LegPressRail.{s}", a, b, 0.024)
        rod(props, f"EQ_LegPressRailPost.{s}", b, Vector((b.x, b.y, 0.03)), 0.03, "dark")
        rod(props, f"EQ_LegPressRailFoot.{s}", a, Vector((a.x, a.y, 0.03)), 0.03, "dark")
    props.box("EQ_LegPressBase", (2 * RAIL_X + 0.10, abs(p_hi.y - p_lo.y) + 0.14, 0.04),
              loc=(0.0, (p_hi.y + p_lo.y) * 0.5, 0.02), mat_key="dark")
    # Kapaszkodók az ülés mellett
    # a hátradőlt törzsből a váll messze van: a markolat a csípő mellett (a kar ~85 %-os nyújtásán belül)
    grips = seat_handles(props, rig, seat, dy=Hm.y - seat.matrix_world.to_translation().y + 0.13, dz=0.10)
    print(f"[LEGPRESS] Pmin={Pmin:.3f} Pmax={Pmax:.3f} hip={tuple(round(x, 3) for x in Hm)}")

    for frame, u, _ in dense_timeline(P, 3):
        rig.scn.frame_set(frame)
        Pd, knee_dir = set_legs(u)
        pose()
        sled.location = Hm + r * Pd
        for s in ("L", "R"):
            hold_handle(rig, s, grips[s])
        if __import__("os").environ.get("TP_DEBUG_M"):
            bpy.context.view_layer.update()
            bk = bpy.data.objects["EQ_Bench_BackPad"]
            print(f"[LEGPRESS] f{frame} back_gap_trunk={rig.signed_gap([bk]):.3f} low={rig.signed_gap([bk], LOW_BACK):.3f} "
                  f"seat={rig.signed_gap([seat]):.3f} root={tuple(round(x, 3) for x in joint_position(rig, 'root'))}")
        tp_limbs.keyframe_tracked(rig, frame, extra, direction=knee_dir)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.55, -1.10, 1.25), default_aim=(0.0, -0.20, 0.78), default_lens=40)
    return extra


# ------------------------------------------------------------------------------
# Forgópontos nyomógépek (mellnyomó, vállnyomó, pec-deck): a markolat a gép nyomókarjának végén, a kar egy látható
# forgástengely-agy körül fordul; a kéz a kar végpontjának ívén halad (nem egyenesen). A forgáspont a kezdő- és
# végpont felező merőlegesén (a kar hossza a két véghelyzetben azonos), a test mellett/fölött – a kar a testen
# kívül fut. Statikus vázoszlop a forgásponttól a padlóig.
# ------------------------------------------------------------------------------
PIVOT = {
    # sub: (kezdő markolat, vég markolat (x>0 = bal oldal), forgáspont-irány a felezőtől, kar hossz, ujj-, tenyér-irány, könyök-pólus)
    "chest_press": ((0.34, -0.16, 0.92), (0.22, -0.52, 0.92), (0.55, 0.45, 1.0), 0.70),
    "shoulder_press": ((0.32, -0.10, 1.06), (0.24, -0.10, 1.54), (0.55, 1.0, 0.25), 0.62),
    "pec_deck": ((0.08 + 0.44 * math.sin(math.radians(65.0)), -0.08 - 0.44 * math.cos(math.radians(65.0)), 0.94),
                 (0.08 + 0.44 * math.sin(math.radians(10.0)), -0.08 - 0.44 * math.cos(math.radians(10.0)), 0.94),
                 (0.0, 0.0, 1.0), 0.80),
}


def _arc(pivot, a, b, u):
    """A pontot a forgáspont körül a-ból b felé u arányban forgatja (a sugár a két végpont átlaga)."""
    va, vb = a - pivot, b - pivot
    ax = va.cross(vb)
    if ax.length < 1e-9:
        return a.lerp(b, u)
    ang = va.angle(vb)
    rr = _lerp(va.length, vb.length, u)
    return pivot + (Matrix.Rotation(ang * u, 3, ax.normalized()) @ va).normalized() * rr


def build_pivot(rig, props, spec):
    P = spec.get("params", {})
    sub = P.get("subvariant", "chest_press")
    az = rig.ankle_rest_z
    extra = []
    lock_twist(rig, ("upperarm02", "upperleg02"))
    props.build_bench(incline_deg=80.0, center_y=0.34, bench_h=0.38)
    grip_fingers(rig, 66.0, 52.0)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.20, -0.46, az)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
        rig.pole[f"knee.{s}"].location = (sx * 0.22, -0.52, 0.50)
    handles = {s: props.cylinder(f"EQ_CamHandle.{s}", 0.018, 0.24, axis="Y", mat_key="steel", parent=rig.hand_rot[s])
               for s in ("L", "R")}
    extra.extend(handles.values())
    a0, b0, vdir, Lp = PIVOT[sub]
    piv, ends, levers = {}, {}, {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        a = Vector((sx * a0[0], a0[1], a0[2]))
        b = Vector((sx * b0[0], b0[1], b0[2]))
        d = b - a
        v = Vector((sx * vdir[0], vdir[1], vdir[2]))
        v = (v - d * (v.dot(d) / d.length_squared)).normalized()
        piv[s] = (a + b) * 0.5 + v * Lp
        if sub == "pec_deck":
            # függőleges tengely a váll fölött: a markolat-ív középpontja fölött (a kar lefelé lóg a markolatig)
            piv[s] = Vector((sx * 0.08, -0.08, 1.62))
        ends[s] = (a, b)
        # a kar vége a markolat külső (forgásponthoz közelebbi) végén: üres a markolathoz kötve
        tip = props.empty(f"EQ_PressLeverTip.{s}", (0.0, 0.0, 0.0), parent=handles[s], size=0.02)
        tip["tp_pivot"] = list(piv[s])
        levers[s] = (tip, None)
        ax = (a - piv[s]).cross(b - piv[s]).normalized()
        hub(props, f"EQ_PressPivotHub.{s}", piv[s], ax, radius=0.05, length=0.10)
        # vázoszlop a forgásponttól a padlóig: oldalt (nyomógépek) vagy a háttámla mögött (pec-deck, a forgáspont
        # a fej fölött van, az oszlop nem mehet át a testen)
        off = Vector((0.0, 0.62 - piv[s].y, 0.0)) if sub == "pec_deck" else Vector((sx * 0.06, 0.0, 0.0))
        top = piv[s] + off
        rod(props, f"EQ_PressFramePost.{s}", top, Vector((top.x, top.y, 0.03)), 0.03, "dark")
        rod(props, f"EQ_PressFrameTube.{s}", piv[s], top, 0.03, "dark")
    by = 0.62 if sub == "pec_deck" else piv["L"].y
    props.box("EQ_PressFrameBase", (2.0 * max(abs(p.x) for p in piv.values()) + 0.22, 0.20, 0.04),
              loc=(0.0, by, 0.02), mat_key="dark")

    # A markolat melyik vége esik a forgásponthoz közelebb (a kezdőpózban): oda kötjük a kart.
    rig.scn.frame_set(1)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.hand_rot[s].location = ends[s][0]
    bpy.context.view_layer.update()

    def hand_dirs(s, sx, u):
        if sub == "pec_deck":
            return (0.0, 0.0, 1.0), (-sx, 0.0, 0.0), None
        if sub == "shoulder_press":
            return (0.0, 0.0, 1.0), (0.0, -1.0, 0.0), None
        return (0.0, 0.0, 1.0), (-sx, 0.0, 0.0), None

    def elbow_pole(s, sx, g, u):
        if sub == "pec_deck":
            return Vector((g.x + sx * 0.12, g.y + 0.24, 0.90))
        if sub == "shoulder_press":
            return Vector((sx * 0.38, -0.05, _lerp(0.84, 1.24, u)))
        return Vector((sx * 0.40, g.y + 0.26, 0.88))

    for s, sx in (("L", 1.0), ("R", -1.0)):
        fd, pd, _ = hand_dirs(s, sx, 0.0)
        R = rig.wrist_euler_for_dirs(s, fd, pd).to_matrix()
        hl = handles[s].matrix_local.to_3x3()
        e = [ends[s][0] + R @ (hl @ Vector((0.0, k, 0.0))) for k in (0.11, -0.11)]
        k = 0.11 if (e[0] - piv[s]).length < (e[1] - piv[s]).length else -0.11
        tip = levers[s][0]
        tip.location = handles[s].matrix_local.inverted() @ (handles[s].matrix_local @ Vector((0.0, k, 0.0)))
        tip.location = Vector((0.0, k, 0.0))
        stretch_lever(props, f"EQ_PressLever.{s}", piv[s], tip)

    for frame, u, _ in dense_timeline(P, 3):
        rig.scn.frame_set(frame)
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.02, 0.50), pitch_deg=-8.0)
        rig.pose_spine_and_head()
        _seat_and_back(rig, frame)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            g = _arc(piv[s], ends[s][0], ends[s][1], u)
            fd, pd, _ = hand_dirs(s, sx, u)
            rig.hand_t[s].location = g
            rig.hand_rot[s].rotation_euler = rig.wrist_euler_for_dirs(s, fd, pd)
            rig.pole[f"elbow.{s}"].location = elbow_pole(s, sx, g, u)
        rig.keyframe_all(frame, extra)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(1.35, -2.45, 1.25), default_aim=(0.0, -0.15, 0.72), default_lens=42)
    return extra


# ------------------------------------------------------------------------------
# Ülő térdgépek (lábnyújtó, ülő lábhajlító, egylábas ülő lábhajlító): a gép forgástengelye a térdízület vonalában
# (látható agy a térd mellett), a kar a forgáspontból a görgőig; a görgő a lábszár elején (nyújtó) ill. a bokája
# mögött (hajlító). Az ülés eleje a térdhajlat mögött, ülő hajlítónál combrögzítő párna a térd fölött. A lábszár a
# forgáspont körüli szögből: boka = térd + sípcsonthossz·irány (egyenes sípcsont), a lábfej természetes szögben.
# ------------------------------------------------------------------------------
ROLLER_R = 0.075
SHIN_R = 0.050  # lábszár/boka sugara a görgő felőli oldalon


def _knee_lever(props, name, hub_x, L, off, sides=("L", "R")):
    """Forgó kar-szerelvény: üres a forgásponton, gyermekei a két oldalsó kar és a görgő (helyi -Z a lábszár
    irányában, helyi -Y a lábszár elülső oldala). off > 0: görgő elöl, < 0: hátul."""
    piv = props.empty(name, (0.0, 0.0, 0.0))
    if len(sides) == 2:
        roll = props.cylinder("EQ_RollerPad", ROLLER_R, 0.54, axis="X", loc=(0.0, -off, -L), parent=piv, mat_key="pad")
    else:  # egylábas: rövid görgő csak a dolgozó láb mögött, a kar is csak azon az oldalon
        sx0 = 1.0 if sides[0] == "L" else -1.0
        roll = props.cylinder("EQ_RollerPad", ROLLER_R, 0.24, axis="X", loc=(sx0 * 0.15, -off, -L), parent=piv, mat_key="pad")
    for s, sx in (("L", 1.0), ("R", -1.0)):
        if s not in sides:
            continue
        a, b = Vector((sx * hub_x, 0.0, 0.0)), Vector((sx * hub_x, -off, -L))
        ob = rod(props, f"EQ_LeverArm.{s}", a, b, 0.020)
        ob.parent = piv
        re = 0.25 if len(sides) == 2 else 0.25 + 0.01
        props.box(f"EQ_LeverEnd.{s}", (hub_x - re, 0.04, 0.04), loc=(sx * (hub_x + re) * 0.5, -off, -L), parent=piv, mat_key="steel")
    return piv, roll


def build_knee_seated(rig, props, spec):
    P = spec.get("params", {})
    sub = P.get("subvariant", "leg_extension")
    ext = sub == "leg_extension"
    single = sub == "single_seated_curl"
    az = rig.ankle_rest_z
    extra = []
    lock_twist(rig)
    grip_fingers(rig, 64.0, 50.0)
    props.build_bench(incline_deg=80.0, center_y=0.40, bench_h=0.50)
    seat = bpy.data.objects["EQ_Bench_Seat"]
    T, Sh = thigh(rig, "L"), shin(rig, "L")
    HUB_X = 0.29

    def shin_dir(phi):
        # phi: a lábszár szöge a függőlegestől előre (fok); 0 = függőleges (térd ~90°)
        p = math.radians(phi)
        return Vector((0.0, -math.sin(p), -math.cos(p))), Vector((0.0, -math.cos(p), math.sin(p)))

    # nyújtó: -4° → 72°, hajlító: 62° (közel nyújtott) → -6° (térd ~95°, a vádli az ülés eleje előtt)
    phi_of = (lambda u: _lerp(-4.0, 72.0, u)) if ext else (lambda u: _lerp(62.0, -6.0, u))
    hips = {}
    K = {}

    def pose():
        rig.reset_pose()
        rig.set_root_transform((0.0, 0.16, 0.66), pitch_deg=-8.0)
        rig.pose_spine_and_head(head_pitch_deg=4.0)
        rig.rest_body_on([seat], (0.0, 0.0, 1.0), groups=SEAT_GROUPS)

    def set_legs(u, idle_only=False):
        d, fr = shin_dir(phi_of(u))
        for s, sx in (("L", 1.0), ("R", -1.0)):
            if single and s == "R":
                # pihenő láb: függőleges lábszár, talp a váz lábtartóján
                A = K[s] + Vector((sx * 0.03, 0.0, -Sh))
                rig.foot_t[s].location = A
                rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
                rig.pole[f"knee.{s}"].location = K[s] + Vector((0.0, -0.5, 0.1))
                continue
            if idle_only:
                continue
            A = K[s] + d * Sh
            # lábfej ~95°-ra a lábszárhoz (nem merev lefelé lógó lábujj)
            toe = (fr * math.cos(math.radians(5.0)) + d * math.sin(math.radians(5.0))).normalized()
            rig.foot_t[s].location = A
            rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, toe, -d)
            rig.pole[f"knee.{s}"].location = K[s] + fr * 0.4 + Vector((0.0, 0.0, 0.3))

    # Kiinduló becslés: lábszár függőleges a térd alatt, majd ülés + háttámla; a térd helye a pózolt combból.
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rig.foot_t[s].location = (sx * 0.13, -0.32, az + 0.05)
        rig.foot_t[s].rotation_euler = rig.foot_euler_for_dirs(s, (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
    for _ in range(2):
        fit_backrest(rig, pose, (74.0, 78.0, 82.0))
        for s, sx in (("L", 1.0), ("R", -1.0)):
            hips[s] = joint_position(rig, "upperleg01", s)
            K[s] = hips[s] + Vector((sx * 0.035, -T * math.cos(math.radians(4.0)), -T * math.sin(math.radians(4.0))))
        set_legs(0.0)
    Km = (K["L"] + K["R"]) * 0.5
    # Ülés eleje a térdhajlat mögött ~6 cm-rel (rövidebb ülésnél a comb a levegőben lenne, hosszabbnál a térd az
    # ülés élén törne): az ülés hosszát nem változtatjuk, a pad eltolása a háttámlát is vinné, ezért csak ellenőrzés.
    front = seat.matrix_world.to_translation().y - seat.dimensions.y * 0.5
    print(f"[KNEE] knee_y={Km.y:.3f} seat_front={front:.3f} (térd az ülés előtt {front - Km.y:.3f})")
    if front - Km.y > 0.08:
        # combtámasz-hosszabbítás az ülés síkjában a térdhajlat mögött 6 cm-ig (a comb végig alátámasztva)
        sc = seat.matrix_world.to_translation()
        ln = front - (Km.y + (0.06 if ext else 0.09))
        sf = props.box("EQ_Bench_SeatFront", (seat.dimensions.x, ln + 0.01, seat.dimensions.z),
                       loc=(0.0, front - ln * 0.5 + 0.005, sc.z), mat_key="pad", bevel=0.012)
        bpy.context.view_layer.update()
        rig.fit_equipment(sf, [sf], (0.0, 0.0, 1.0), gap=0.008 if ext else 0.022, groups=("upperleg", "lowerleg01"))
        sf.location.z = min(sf.location.z, sc.z)
    off = (ROLLER_R + SHIN_R) * (1.0 if ext else -1.0)
    L = Sh - (0.07 if ext else 0.03)
    piv, roll = _knee_lever(props, "EQ_MachinePivot", HUB_X, L, off, ("L",) if single else ("L", "R"))
    piv.location = Km
    for s, sx in (("L", 1.0), ("R", -1.0)):
        hub(props, f"EQ_KneeAxisHub.{s}", Vector((sx * HUB_X, Km.y, Km.z)), (1.0, 0.0, 0.0), radius=0.05, length=0.07)
        top = Vector((sx * (HUB_X + 0.035), Km.y, Km.z))
        rod(props, f"EQ_KneeAxisPost.{s}", top + Vector((sx * 0.03, 0.0, 0.0)), Vector((sx * (HUB_X + 0.065), Km.y, 0.03)), 0.025, "dark")
    extra.append(piv)
    thigh_pad = None
    if not ext:
        # combrögzítő párna a térd fölött (a combra illesztve), két oszlopon a vázhoz
        c = Km + Vector((0.0, 0.10, 0.0))
        thigh_pad = props.box("EQ_ThighHoldPad", (0.44, 0.12, 0.07), loc=(0.0, c.y, c.z + 0.20), mat_key="pad", bevel=0.015)
        rig.scn.frame_set(1)
        pose()
        set_legs(0.0)
        bpy.context.view_layer.update()
        rig.fit_equipment(thigh_pad, [thigh_pad], (0.0, 0.0, -1.0), gap=0.026, groups=("upperleg",))  # hajlításkor a comb felszíne domborodik
        for s, sx in (("L", 1.0), ("R", -1.0)):
            p = thigh_pad.location
            rod(props, f"EQ_ThighHoldPost.{s}", Vector((sx * 0.22, p.y, p.z)), Vector((sx * HUB_X, p.y, Km.z)), 0.018, "dark")
    if single:
        A = K["R"] + Vector((-0.03, 0.0, -Sh))
        fz = A.z - ANKLE_H - 0.025 - 0.010  # 1 cm rés: a talp a lábtartón, nem benne
        props.box("EQ_IdleFootRest", (0.20, 0.30, 0.05), loc=(A.x, A.y - 0.05, fz), mat_key="steel")
        rod(props, f"EQ_IdleFootRestStrut", Vector((A.x + 0.08, A.y - 0.05, fz)), Vector((-HUB_X - 0.06, A.y - 0.05, fz)), 0.018, "dark")
    hand = seat_handles(props, rig, seat, dy=0.02, dz=0.06)
    knee_dir = {s: Vector((0.0, -0.3, 1.0)).normalized() for s in ("L", "R")}

    for frame, u, _ in dense_timeline(P, 3):
        rig.scn.frame_set(frame)
        set_legs(u)
        pose()
        phi = phi_of(u)
        piv.rotation_euler = (math.radians(-phi), 0.0, 0.0)
        for s in ("L", "R"):
            hold_handle(rig, s, hand[s])
        tp_limbs.keyframe_tracked(rig, frame, extra, direction=knee_dir)
    rig.smooth_fcurves(extra)
    rig.setup_camera(default_loc=(2.45, -1.75, 1.15), default_aim=(0.0, -0.15, 0.72), default_lens=42)
    return extra


# ------------------------------------------------------------------------------
# Hason fekvő lábhajlító: a meglévő sablon (tp_templates_fix.build_lying_leg_curl) mozgása, kiegészítve a térd
# vonalában látható forgástengely-agyakkal és oszloppal, valamint a párna térdig érő combtámaszával (a comb eleje
# nem lóg túl a rövid padon). A térdpárna-szakasz a comb alá illesztve (rés), a térd előtt 5 cm-rel végződik.
# ------------------------------------------------------------------------------
def build_lying_curl(rig, props, spec):
    from tp_templates_fix import build_lying_leg_curl
    lock_twist(rig, ("upperarm02", "upperleg02"))
    extra = build_lying_leg_curl(rig, props, spec)
    piv = bpy.data.objects["EQ_MachinePivot"]
    pad = bpy.data.objects["EQ_Bench_Pad"]
    rig.scn.frame_set(1)
    bpy.context.view_layer.update()
    K = piv.matrix_world.to_translation()
    for s, sx in (("L", 1.0), ("R", -1.0)):
        c = Vector((sx * 0.36, K.y, K.z))
        hub(props, f"EQ_KneeAxisHub.{s}", c, (1.0, 0.0, 0.0), radius=0.05, length=0.06)
        rod(props, f"EQ_KneeAxisPost.{s}", c + Vector((sx * 0.03, 0.0, 0.0)), Vector((sx * 0.39, K.y, 0.03)), 0.025, "dark")
    pe = pad.matrix_world @ Vector((0.0, pad.dimensions.y * 0.5, 0.0))
    ln = (K.y - 0.05) - pe.y
    if ln > 0.02:
        top = pad.matrix_world @ Vector((0.0, 0.0, pad.dimensions.z * 0.5))
        kp = props.box("EQ_Bench_KneePad", (0.30, ln, pad.dimensions.z), loc=(0.0, pe.y + ln * 0.5, pe.z), mat_key="pad", bevel=0.012)
        bpy.context.view_layer.update()
        best = 9.0
        for f in range(rig.scn.frame_start, rig.scn.frame_end + 1, 4):
            rig.scn.frame_set(f)
            best = min(best, rig.signed_gap([kp], ("upperleg", "lowerleg01")))
        kp.location.z -= max(0.0, 0.008 - best)
        print(f"[LYINGCURL] knee pad len={ln:.3f} gap={best:.3f} top={top.z:.3f}")
    rig.scn.frame_set(1)
    return extra


# ------------------------------------------------------------------------------
# Csípőközelítő/-távolító gép: a meglévő mozgás (közelítő: tp_templates_fix.build_hip_adduction, távolító:
# tp_templates.build_machines), kiegészítve a gép függőleges forgástengelyével a csípőízület alatt (agy az ülés
# alatt) és a combpárnát (közelítőnél a lábtartót is) a forgásponthoz kötő karral: a párna és a lábtámasz a
# gépkarral együtt fordul, nem szabadon lebeg. A kar Stretch To kényszerrel a párnához kötött (élő kiértékelés).
# ------------------------------------------------------------------------------
def _tip(props, name, parent, loc):
    return props.empty(name, loc, parent=parent, size=0.02)


def build_hip(rig, props, spec):
    sub = spec.get("params", {}).get("subvariant")
    if sub == "adduction":
        from tp_templates_fix import build_hip_adduction
        extra = build_hip_adduction(rig, props, spec)
    else:
        from tp_templates import build_machines
        extra = build_machines(rig, props, spec)
        # egyenes sípcsonttal a comb külső felszíne a köztes kockákon ~1–2 mm-rel a párnába ért: a párna kulcsai
        # 8 mm-rel kijjebb (a párna továbbra is a combon, a QA támasz-kapuja méri)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            ad = bpy.data.objects[f"EQ_ThighPad.{s}"].animation_data
            for fc in (ad.action.fcurves if ad and ad.action else []):
                if fc.data_path == "location" and fc.array_index == 0:
                    for kp in fc.keyframe_points:
                        kp.co[1] += sx * 0.008
                        kp.handle_left[1] += sx * 0.008
                        kp.handle_right[1] += sx * 0.008
                    fc.update()
    seat = bpy.data.objects["EQ_Bench_Seat"]
    rig.scn.frame_set(1)
    bpy.context.view_layer.update()
    sc = seat.matrix_world.to_translation()
    z_hub = sc.z - seat.dimensions.z * 0.5 - 0.06
    for s, sx in (("L", 1.0), ("R", -1.0)):
        pad = bpy.data.objects[f"EQ_ThighPad.{s}"]
        Hj = joint_position(rig, "upperleg01", s)
        c = Vector((Hj.x, Hj.y, z_hub))
        hub(props, f"EQ_HipAxisHub.{s}", c, (0.0, 0.0, 1.0), radius=0.045, length=0.06)
        # párna alsó éle (helyi -Z) – a kar a forgásponttól ide fut, az ülés alatt
        t1 = _tip(props, f"EQ_HipArmTip.{s}", pad, (0.0, 0.0, -0.09))
        stretch_lever(props, f"EQ_HipArm.{s}", c, t1, radius=0.02)
        rest = bpy.data.objects.get(f"EQ_FootRest.{s}")
        if rest is not None:
            t2 = _tip(props, f"EQ_HipRestTip.{s}", rest, (0.0, 0.04, 0.0))
            st = props.empty(f"EQ_HipStrutRoot.{s}", (0.0, 0.0, -0.09), parent=pad, size=0.02)
            ob = stretch_lever(props, f"EQ_HipStrut.{s}", Vector(), t2, radius=0.016)
            ob.parent = st
            ob.location = (0.0, 0.0, 0.0)
        rod(props, f"EQ_HipAxisPost.{s}", c - Vector((0.0, 0.0, 0.03)), Vector((c.x, c.y, 0.03)), 0.025, "dark")
    return extra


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
