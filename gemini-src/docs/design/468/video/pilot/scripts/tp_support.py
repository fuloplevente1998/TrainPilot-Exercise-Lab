"""TrainPilot #468 – Sablonszintű alátámasztás-deklaráció (a strict QA lebegés-kapuja olvassa).

A sablon (template + subvariant) itt deklarálja, hogy a gyakorlat ülő vagy fekvő, és melyik felület
támasztja a testet (EQ_ háló neve, vagy "FLOOR" = stúdiópadló, z = 0). A QA nem találgat: amelyik
sablon nincs a táblában, arra a lebegés-kapu "nem alkalmazható" (a jelentés listázza).

scene["tp_support"] = {"kind", "surfaces", "groups", "frames"}; frames = null → minden kocka.
groups: a test csontcsoport-előtagjai (domináns csontsúly szerint), amelyek közül legalább egy pontnak
a támasz felületén kell lennie (ülés: far/combtő; fekvés: hát/medence/mellkas; csípőpárna: comb/medence).
"""
import json

import bpy
from mathutils import Matrix

SEAT = ("pelvis", "upperleg01", "root")
LYING = ("spine", "pelvis", "breast", "clavicle", "shoulder", "root")
HIP_PAD = ("upperleg", "pelvis", "root")
BENCH = ("EQ_Bench_Pad", "EQ_Bench_BackPad", "EQ_Bench_Seat")

# (template, subvariant) -> (kind, felületek, csoportok); subvariant None = a sablon minden változata.
SUPPORT = {
    ("cycle-bike", None): ("seat", ("EQ_Bike_Saddle",), SEAT),
    ("core-rotation", None): ("seat", ("FLOOR",), SEAT),
    ("curl-supported", "preacher"): ("seat", ("EQ_Preacher_Seat",), SEAT),
    ("curl-supported", "concentration"): ("seat", ("EQ_Bench_Pad",), SEAT),
    ("machine-calf", "seated"): ("seat", ("EQ_Bench_Pad",), SEAT),
    ("cable-high", "lat_pulldown"): ("seat", ("EQ_Bench_Pad",), SEAT),
    ("cable-low", "seated_row"): ("seat", ("EQ_Bench_Pad",), SEAT),
    ("machine-pivot", None): ("seat", ("EQ_Bench_Seat",), SEAT),
    ("machine-hip", None): ("seat", ("EQ_Bench_Seat",), SEAT),
    ("machine-knee", "leg_extension"): ("seat", ("EQ_Bench_Seat",), SEAT),
    ("machine-knee", "seated_leg_curl"): ("seat", ("EQ_Bench_Seat",), SEAT),
    ("machine-knee", "single_seated_curl"): ("seat", ("EQ_Bench_Seat",), SEAT),
    ("machine-knee", "lying_curl"): ("lying", ("EQ_Bench_Pad",), LYING),
    ("machine-linear", "leg_press"): ("seat", ("EQ_Bench_Seat", "EQ_Bench_BackPad"), SEAT),
    ("machine-linear", "leg_press_calf"): ("seat", ("EQ_Bench_Seat", "EQ_Bench_BackPad"), SEAT),
    ("machine-linear", "single_leg_press"): ("seat", ("EQ_Bench_Seat", "EQ_Bench_BackPad"), SEAT),
    ("press-bench", None): ("lying", BENCH, LYING),
    ("fly-bench", None): ("lying", BENCH, LYING),
    ("pullover", None): ("lying", BENCH, LYING),
    ("extension-lying", None): ("lying", BENCH, LYING),
    ("press-floor", None): ("lying", ("FLOOR",), LYING),
    ("core-floor", None): ("lying", ("FLOOR",), LYING),
    ("hold-floor", "hollow_hold"): ("lying", ("FLOOR",), LYING),
    ("hold-floor", "superman_hold"): ("lying", ("FLOOR",), LYING),
    ("bridge", "glute_bridge"): ("lying", ("FLOOR",), LYING),
    ("bridge", "single_leg"): ("lying", ("FLOOR",), LYING),
    ("bridge", "hip_thrust"): ("lying", ("EQ_Bench_Pad",), LYING),
    ("row-supported", "chest_supported"): ("lying", ("EQ_ChestPad",), LYING),
    ("hinge-supported", None): ("hip_pad", ("EQ_Hyper_HipPad",), HIP_PAD),
}


def lookup(spec):
    tpl = spec.get("template")
    sub = spec.get("params", {}).get("subvariant")
    return SUPPORT.get((tpl, sub)) or SUPPORT.get((tpl, None))


def declare(scene, spec):
    """A deklaráció a jelenetbe (a meglévő eszközök közül csak a ténylegesen felépítettek kerülnek bele)."""
    d = lookup(spec)
    if d is None:
        return None
    kind, surfaces, groups = d
    have = [s for s in surfaces if s == "FLOOR" or bpy.data.objects.get(s) is not None]
    decl = {"kind": kind, "surfaces": have, "declared": list(surfaces), "groups": list(groups), "frames": None}
    scene["tp_support"] = json.dumps(decl)
    return decl


# ------------------------------------------------------------------------------
# Közös javítás (rig-segéd): a deklarált támaszra ültetés/fektetés minden megoldott kulcskockán.
# A sablon a medencét becsült magasságba teszi; a valós testgeometriából itt kerül a támaszra
# (a régi kapuk megoldója utána fut, behatolásnál továbbra is ő emel).
# ------------------------------------------------------------------------------
HEAD = ("head", "neck", "jaw")
SETTLE = {
    ("press-bench", "barbell_flat"), ("press-bench", "close_grip"), ("press-bench", "db_flat"),
    ("press-bench", "single_arm_db"), ("fly-bench", None), ("pullover", None), ("extension-lying", None),
    ("press-floor", None), ("core-floor", None), ("hold-floor", "hollow_hold"),
    ("bridge", "glute_bridge"), ("bridge", "single_leg"), ("bridge", "hip_thrust"),
    ("machine-knee", "leg_extension"), ("machine-hip", "abduction"),
}
SETTLE_GAP = 0.006


def _settle_key(spec):
    tpl = spec.get("template")
    sub = spec.get("params", {}).get("subvariant")
    return (tpl, sub) in SETTLE or (tpl, None) in SETTLE


def settle(rig, spec, gap=SETTLE_GAP):
    """A test a deklarált támaszon: padlón a csoportok legalsó pontja gap-re (z = 0), párnán/ülésen
    rest_body_on a felület normálisa mentén. A testhez kötött eszköz (rig.attach) és az azt fogó kéz
    a medencével együtt mozdul."""
    d = lookup(spec)
    if d is None:
        return
    kind, surfaces, groups = d
    groups = tuple(groups) + (HEAD if kind == "lying" else ())
    pb = rig.arm.pose.bones["root"]
    before = (rig.aw @ pb.matrix).to_translation()
    if surfaces == ("FLOOR",):
        pts = rig._body_world(groups)
        if not len(pts):
            return
        dz = gap - float(pts[:, 2].min())
        pb.matrix = rig.aw.inverted() @ Matrix.Translation((0.0, 0.0, dz)) @ rig.aw @ pb.matrix
        bpy.context.view_layer.update()
    else:
        objs = [bpy.data.objects[s] for s in surfaces if bpy.data.objects.get(s) is not None]
        if not objs:
            return
        rig.rest_body_on(objs, (0.0, 0.0, 1.0), gap=gap, groups=groups)
    delta = (rig.aw @ pb.matrix).to_translation() - before
    if delta.length < 1e-6:
        return
    for ob in rig.attached:
        ob.location = ob.location + delta
        for s in rig.held_sides.get(ob.name, []):
            rig.hand_t[s].location = rig.hand_t[s].location + delta
    bpy.context.view_layer.update()


def install_settle(rig, spec):
    """A rig.solve_frame elé köti a támaszra ültetést (sablon-kulcsokon és a köztes javító kulcsokon is)."""
    if lookup(spec) is None or not _settle_key(spec):
        return False
    orig = rig.solve_frame

    def solve_frame(extra_objects=()):
        settle(rig, spec)
        return orig(extra_objects)

    rig.solve_frame = solve_frame
    return True
