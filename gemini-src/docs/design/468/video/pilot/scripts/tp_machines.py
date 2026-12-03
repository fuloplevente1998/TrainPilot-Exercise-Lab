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
