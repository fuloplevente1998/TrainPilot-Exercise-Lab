"""TrainPilot #468 – Egyenes végtagszegmensek (sípcsont, alkar) a 4 csontos IK-láncban.

A karakter alsó végtagszegmensei két csontra osztottak (lowerleg01/02, lowerarm01/02): nyugalomban egy
egyenesbe esnek, a "02" csak a hossz második fele (csavarás-segédcsont), nem ízület. A szabad 4 csontos IK a
hajlítást szétosztotta, ezért a sípcsont/alkar a közepén megtört (mért: bodyweight-squat mélypontján ~60°).
Itt a 02 szegmens IK-ban csak a saját hossztengelye körül foroghat (csavarás), hajlítani nem: a hajlítás a valódi
ízületben (térd, könyök) keletkezik. A hossz nem változik, így a megoldó hatótáv-számítása (a lánc csonthosszainak
összege) érvényes marad; a csavarás szabadsága miatt a lánc mozgástere nem szűkül a teljes rögzítéshez képest.
"""
import os

STRAIGHT = ("lowerleg02", "lowerarm02")


def configure(rig):
    if os.environ.get("TP_LIMBS_OFF"):
        return
    for pb in rig.arm.pose.bones:
        if pb.name.startswith(STRAIGHT):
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


def knee_error(rig, s, direction=None, out_deg=0.0):
    """Előjeles szög (rad) a csípő–boka tengely körül: a jelenlegi térd és a kívánt irány (lábujj-irány,
    out_deg fokkal kifelé fordítva) között. Visszaadja (hiba, tengely, csípő)."""
    import math
    import bpy
    from mathutils import Matrix, Vector
    bpy.context.view_layer.update()
    pb = rig.arm.pose.bones
    H = rig.aw @ pb[f"upperleg01.{s}"].head
    K = rig.aw @ pb[f"lowerleg01.{s}"].head
    A = rig.aw @ pb[f"lowerleg02.{s}"].tail
    ax = A - H
    if ax.length < 1e-6:
        return 0.0, None, H
    ax.normalize()
    d = Vector(direction) if direction is not None else toe_dir(rig, s)
    if abs(out_deg) > 1e-6:
        sx = 1.0 if s == "L" else -1.0
        d = Matrix.Rotation(math.radians(sx * out_deg), 3, "Z") @ d
    d = d - ax * d.dot(ax)
    k = (K - H) - ax * (K - H).dot(ax)
    if d.length < 1e-6 or k.length < 0.02:  # nyújtott láb: a térdirány nem értelmezett
        return 0.0, None, H
    d.normalize()
    k.normalize()
    ang = math.atan2(k.cross(d).dot(ax), k.dot(d))
    return ang, ax, H


def track_knees(rig, sides=("L", "R"), direction=None, out_deg=0.0, iters=6):
    """A térd(ek) pólus-célpontját a csípő–boka tengely körül forgatja, amíg a térd a lábfej irányába mutat.
    direction: oldalanként megadható vízszintes irány (dict) – alapból a foot_t lábujj-iránya."""
    import math
    for s in sides:
        dd = direction.get(s) if isinstance(direction, dict) else direction
        for _ in range(iters):
            err, ax, H = knee_error(rig, s, dd, out_deg)
            if ax is None or abs(err) < math.radians(0.5):
                break
            p = rig.pole[f"knee.{s}"]
            p.location = _rot_about(p.location.copy(), H, ax, err)


def keyframe_tracked(rig, frame, extra=(), sides=("L", "R"), direction=None, out_deg=0.0):
    """Kulcskocka a megoldó UTÁN igazított térdpályával (a megoldó medence-eltolása után is a lábfej irányában)."""
    if frame == rig.scn.frame_end + 1 and frame > rig.scn.frame_start:
        rig.keyframe_all(frame, extra)
        return
    track_knees(rig, sides, direction, out_deg)
    rig.solve_frame(extra)
    track_knees(rig, sides, direction, out_deg)
    rig.keyframe_all(frame, extra, solve=False)
