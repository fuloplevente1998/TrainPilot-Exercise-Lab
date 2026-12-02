"""TrainPilot #468 – Egyenes végtagszegmensek (sípcsont, alkar) a 4 csontos IK-láncban.

A karakter alsó végtagszegmensei két csontra osztottak (lowerleg01/02, lowerarm01/02): nyugalomban egy
egyenesbe esnek, a "02" csak a hossz második fele (csavarás-segédcsont), nem ízület. A szabad 4 csontos IK a
hajlítást szétosztotta, ezért a sípcsont/alkar a közepén megtört (mért: bodyweight-squat mélypontján ~60°).
Itt a 02 szegmens IK-ban csak a saját hossztengelye körül foroghat (csavarás), hajlítani nem: a hajlítás a valódi
ízületben (térd, könyök) keletkezik. A hossz nem változik, így a megoldó hatótáv-számítása (a lánc csonthosszainak
összege) érvényes marad; a csavarás szabadsága miatt a lánc mozgástere nem szűkül a teljes rögzítéshez képest.
"""

STRAIGHT = ("lowerleg02", "lowerarm02")
# Sablonok, amelyek illesztése (párna/ülés/fogás) a régi, középen hajló szegmensre lett hangolva: az egyenes
# szegmens itt mért strict-QA regressziót okozott (CI 46963190696: átfedés / megoldó-eltérés / fogási rés), ezért
# ezekben az adott végtag a régi (szabad) IK-n marad, amíg a sablon illesztése át nem kerül az egyenes láncra.
# Kulcs: (template, subvariant) -> a szabadon hagyott szegmens előtagja.
KEEP_FREE = {
    ("machine-assisted", "assisted"): ("lowerleg02",),
    ("machine-hip", "abduction"): ("lowerleg02",),
    ("machine-linear", "single_leg_press"): ("lowerleg02",),
    ("curl-supported", "preacher"): ("lowerleg02",),
    ("dip", "bench_dip"): ("lowerarm02",),
    ("extension-overhead", "oh_triceps"): ("lowerarm02",),
}


def configure(rig):
    spec = getattr(rig, "spec", {}) or {}
    free = KEEP_FREE.get((spec.get("template"), spec.get("params", {}).get("subvariant")), ())
    for pb in rig.arm.pose.bones:
        if pb.name.startswith(STRAIGHT) and not pb.name.startswith(free):
            pb.lock_ik_x = True
            pb.lock_ik_z = True
            pb.lock_ik_y = False


# ------------------------------------------------------------------------------
# Térdpálya: a térd a saját lábfeje irányába (csípő–boka tengely körül a lábujj-irány síkjába) – nincs valgus.
# A 4 csontos lánc pólusszöge a rövid csípőcsont (upperleg01) nyugalmi törése miatt nem pontos, ezért a
# pólus-célpontot mért hibával forgatjuk a csípő–boka tengely körül, amíg a térd a kívánt síkba kerül.
# ------------------------------------------------------------------------------
def _rot_about(p, origin, axis, ang):
    from mathutils import Matrix
    return origin + Matrix.Rotation(ang, 3, axis) @ (p - origin)


def toe_dir(rig, s):
    """A lábfej vízszintes iránya a foot_t célpont forgatásából (nyugalomban a lábujj -Y)."""
    from mathutils import Vector
    # A foot_t forgatása világtérbeli abszolút forgatás (foot_euler_for_dirs a nyugalmi foot mátrixot is
    # tartalmazza), ezért a nyugalmi lábfej-irányt a csont helyi keretéből vesszük.
    fm = rig.aw @ rig.bones[f"foot.{s}"].matrix_local
    rest_toe = fm.to_3x3().inverted() @ Vector((0.0, -1.0, 0.0))
    d = rig.foot_t[s].rotation_euler.to_matrix() @ rest_toe
    d.z = 0.0
    return d.normalized() if d.length > 1e-6 else Vector((0.0, -1.0, 0.0))


CHAINS = {"knee": ("upperleg01", "lowerleg01", "lowerleg02"), "elbow": ("upperarm01", "lowerarm01", "lowerarm02")}


def joint_error(rig, key, s, direction):
    """Előjeles szög (rad) a lánc gyökér–vég tengelye körül a jelenlegi középízület (térd/könyök) és a kívánt
    irány között. Visszaadja (hiba, tengely, gyökér); nyújtott végtagnál (nincs értelmezett irány) tengely = None."""
    import math
    import bpy
    from mathutils import Vector
    bpy.context.view_layer.update()
    pb = rig.arm.pose.bones
    r, m, t = CHAINS[key]
    H = rig.aw @ pb[f"{r}.{s}"].head
    K = rig.aw @ pb[f"{m}.{s}"].head
    A = rig.aw @ pb[f"{t}.{s}"].tail
    ax = A - H
    if ax.length < 1e-6:
        return 0.0, None, H
    ax.normalize()
    d = Vector(direction)
    d = d - ax * d.dot(ax)
    k = (K - H) - ax * (K - H).dot(ax)
    if d.length < 1e-6 or k.length < 0.02:
        return 0.0, None, H
    d.normalize()
    k.normalize()
    return math.atan2(k.cross(d).dot(ax), k.dot(d)), ax, H


def track_pole(rig, key, s, direction, iters=6):
    """A pólus-célpontot a gyökér–vég tengely körül forgatja, amíg a középízület a kívánt irányba mutat."""
    import math
    for _ in range(iters):
        err, ax, H = joint_error(rig, key, s, direction)
        if ax is None or abs(err) < math.radians(0.5):
            break
        p = rig.pole[f"{key}.{s}"]
        p.location = _rot_about(p.location.copy(), H, ax, err)


def knee_error(rig, s, direction=None, out_deg=0.0):
    import math
    from mathutils import Matrix
    d = direction if direction is not None else toe_dir(rig, s)
    if abs(out_deg) > 1e-6:
        sx = 1.0 if s == "L" else -1.0
        d = Matrix.Rotation(math.radians(sx * out_deg), 3, "Z") @ d
    return joint_error(rig, "knee", s, d)


def track_knees(rig, sides=("L", "R"), direction=None, out_deg=0.0, iters=6):
    """A térd(ek) a lábfej irányába. direction: oldalanként (dict) vagy közös vízszintes irány; alapból a foot_t
    lábujj-iránya."""
    import math
    from mathutils import Matrix
    for s in sides:
        dd = direction.get(s) if isinstance(direction, dict) else direction
        d = dd if dd is not None else toe_dir(rig, s)
        if abs(out_deg) > 1e-6:
            sx = 1.0 if s == "L" else -1.0
            d = Matrix.Rotation(math.radians(sx * out_deg), 3, "Z") @ d
        track_pole(rig, "knee", s, d, iters)


def keyframe_tracked(rig, frame, extra=(), sides=("L", "R"), direction=None, out_deg=0.0, elbows=None):
    """Kulcskocka a megoldó UTÁN igazított térdpályával (a megoldó medence-eltolása után is a lábfej irányában).
    elbows: {oldal: kívánt könyökirány} – ha megadott, a könyök pólusa is követve."""
    if frame == rig.scn.frame_end + 1 and frame > rig.scn.frame_start:
        rig.keyframe_all(frame, extra)
        return
    for _ in range(2):
        track_knees(rig, sides, direction, out_deg)
        for s, d in (elbows or {}).items():
            track_pole(rig, "elbow", s, d)
        if _ == 0:
            rig.solve_frame(extra)
    rig.keyframe_all(frame, extra, solve=False)
