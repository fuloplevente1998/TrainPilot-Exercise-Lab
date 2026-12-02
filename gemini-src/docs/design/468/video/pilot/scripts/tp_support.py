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
