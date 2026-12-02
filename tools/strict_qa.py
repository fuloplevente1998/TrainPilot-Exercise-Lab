"""Egységes, szigorú geometriai QA bármely Lab-jelenetre (AI Studio és Gemini változat egyaránt).

blender -b <scene.blend> --python tools/strict_qa.py -- <out.json>
Elvárt nevek: TP_Athlete, TP_Body, CT_Hand.L/R, CT_Foot.L/R, EQ_* hálók. Küszöbök nem lazíthatók.
Kéz/láb: lowerarm02/lowerleg02 csontvég a CT célponttól <= 20 mm. Padló: test és eszköz z >= -10 mm.
Test-eszköz: a kéz nélküli test (domináns csontsúly wrist/finger/metacarpal kizárva) és az EQ-háló
háromszög-átfedése 0 minden kockán (EQ_Cable./EQ_Band. vékony vonalak kivételével). Hurok: <= 5 mm.

Additív kapuk (a fentiek változatlanok, ezek csak szigorítanak):
- grip_gap: kézben tartott eszköz (CT_HandRot.L/R gyermek-hálói, ill. scene["tp_held"] szabad súlyai a
  megnevezett kezekkel) – a tenyér-fogáspont és az eszköz felülete <= 30 mm minden kockán
  (markolat sugár ~15 mm + ~15 mm lágyrész/ujjzárás; e fölött a markolat láthatóan nincs a tenyérben).
- support_gap: alátámasztó felület (EQ_ háló, neve Pad/Seat/Sled/Saddle/Roller; PedalPad, *Post, *Base, *Tube (vázcső) nem) – a teljes
  test és a felület legkisebb távolsága <= 40 mm legalább egy kockán (a sablon nem kódolja, melyik kockán
  feltételez támaszt, ezért a "legalább egy kocka" a mérhető forma; ~40 mm = párna-összenyomódás + bőrfelszín
  tűrés, efölött a test a párna fölött lebeg, 784 px-en ~15 px rés).
- solver_deviation: scene["tp_solver_log"] (a megoldó kulcskockánkénti naplója) – a sablon által
  szándékolt és a végső kéz/láb CT-célpont eltérése <= 120 mm (kb. egy tenyérhossz: ennél nagyobb eltérésnél
  a kontaktus más helyre kerül, mint amit a gyakorlat előír), a medence-eltolás <= 150 mm (kb. a medence
  mélységének fele + combvastagság: ennél nagyobb eltolásnál a testhelyzet már más gyakorlat). Hiányzó napló = FAIL.
"""
import json
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT = sys.argv[sys.argv.index("--") + 1]
L = {"contact_m": 0.02, "floor_m": -0.01, "loop_m": 0.005}
LX = {"grip_m": 0.030, "support_m": 0.040, "dev_limb_mm": 120.0, "dev_pelvis_mm": 150.0}
scn = bpy.context.scene
arm = bpy.data.objects["TP_Athlete"]
body = bpy.data.objects["TP_Body"]
gname = {g.index: g.name for g in body.vertex_groups}
hand_v = {v.index for v in body.data.vertices if v.groups
          and gname[max(v.groups, key=lambda x: x.weight).group].startswith(("wrist", "finger", "metacarpal"))}
EQ = [o for o in bpy.data.objects if o.name.startswith("EQ_") and o.type == "MESH"
      and not o.name.startswith(("EQ_Cable.", "EQ_Band."))]
TIPS = (("lowerarm02.L", "CT_Hand.L"), ("lowerarm02.R", "CT_Hand.R"), ("lowerleg02.L", "CT_Foot.L"), ("lowerleg02.R", "CT_Foot.R"))


def mesh(ob, dg, exclude=()):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(ob.matrix_world)
    if exclude:
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in exclude if i < len(bm.verts)], context="VERTS")
    zmin = min((v.co.z for v in bm.verts), default=9.0)
    tree = BVHTree.FromBMesh(bm) if bm.faces else None
    bm.free()
    ev.to_mesh_clear()
    return tree, zmin


HELD = {}  # háló-objektum lista -> fogó oldalak
for s_ in ("L", "R"):
    hr = bpy.data.objects.get(f"CT_HandRot.{s_}")
    if hr is not None:
        for ch in hr.children:
            ms = [o for o in [ch] + list(ch.children_recursive) if o.type == "MESH"]
            if ms:
                HELD[ch.name] = (ms, [s_])
try:
    for n_, sides_ in json.loads(scn.get("tp_held", "{}")).items():
        ob_ = bpy.data.objects.get(n_)
        if ob_ is not None:
            HELD[n_] = ([o for o in [ob_] + list(ob_.children_recursive) if o.type == "MESH"], list(sides_))
except (ValueError, TypeError):
    pass
SUPPORT = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("EQ_")
           and any(k in o.name for k in ("Pad", "Seat", "Sled", "Saddle", "Roller")) and not any(k in o.name for k in ("PedalPad", "Post", "Base", "Tube"))]


def grip_point(s):
    """Tenyér-fogáspont a pózolt csontokból (ugyanaz a definíció, mint a rigben: csukló + 0,8·(középső
    ujjtő − csukló) + 28 mm a tenyér felé)."""
    pb = arm.pose.bones
    mw = arm.matrix_world
    w = mw @ pb[f"wrist.{s}"].head
    k = mw @ pb[f"finger3-1.{s}"].head
    hy = (k - w).normalized()
    th = (mw @ pb[f"finger2-1.{s}"].head) - (mw @ pb[f"finger5-1.{s}"].head)
    th = (th - hy * th.dot(hy)).normalized()
    palm = -hy.cross(th) if s == "L" else hy.cross(th)
    return w + (k - w) * 0.80 + palm * 0.028


def body_points(dg):
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    mw = body.matrix_world
    pts = [mw @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return pts


def min_dist(tree, pts, bb):
    lo, hi = bb
    best = 9.0
    for p in pts:
        if lo.x <= p.x <= hi.x and lo.y <= p.y <= hi.y and lo.z <= p.z <= hi.z:
            r = tree.find_nearest(p)
            if r[0] is not None and r[3] < best:
                best = r[3]
    return best


def tips():
    return {b: arm.matrix_world @ arm.pose.bones[b].tail for b, _ in TIPS if b in arm.pose.bones}


worst_contact, worst_where, floor_min, overlap_frames = 0.0, "", 9.0, {}
grip_worst, grip_where = 0.0, ""
support_best = {o.name: 9.0 for o in SUPPORT}
p0 = None
for f in range(scn.frame_start, scn.frame_end + 1):
    scn.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    t = tips()
    if p0 is None:
        p0 = {k: v.copy() for k, v in t.items()}
    for b, c in TIPS:
        if b in t and c in bpy.data.objects:
            e = (t[b] - bpy.data.objects[c].matrix_world.to_translation()).length
            if e > worst_contact:
                worst_contact, worst_where = e, f"f{f}:{c}"
    bt, bz = mesh(body, dg)
    bnt, _ = mesh(body, dg, hand_v)
    floor_min = min(floor_min, bz)
    for o in EQ:
        et, ez = mesh(o, dg)
        floor_min = min(floor_min, ez)
        if bnt and et and bnt.overlap(et):
            overlap_frames.setdefault(o.name, []).append(f)
    for hn, (ms, sides) in HELD.items():
        trees = [mesh(m, dg)[0] for m in ms]
        for s_ in sides:
            g = grip_point(s_)
            d = min((tr.find_nearest(g)[3] for tr in trees if tr is not None and tr.find_nearest(g)[0] is not None), default=9.0)
            if d > grip_worst:
                grip_worst, grip_where = d, f"f{f}:{hn}:{s_}"
    if SUPPORT:
        pts = body_points(dg)
        for o in SUPPORT:
            if support_best[o.name] <= LX["support_m"]:
                continue
            tr, _ = mesh(o, dg)
            if tr is None:
                continue
            cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
            pad = Vector((0.30,) * 3)  # csak a jelentett távolság pontosságához (a küszöb LX["support_m"])
            lo = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs))) - pad
            hi = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs))) + pad
            support_best[o.name] = min(support_best[o.name], min_dist(tr, pts, (lo, hi)))
scn.frame_set(scn.frame_end + 1)
t = tips()
loop = max(((t[k] - p0[k]).length for k in p0), default=0.0)
checks = {
    "contact": worst_contact <= L["contact_m"],
    "floor": floor_min >= L["floor_m"],
    "no_body_equipment_overlap": not overlap_frames,
    "loop": loop <= L["loop_m"],
}
legacy = all(checks.values())
try:
    slog = json.loads(scn.get("tp_solver_log", ""))
except (ValueError, TypeError):
    slog = None
dev = {"hand_mm": 0.0, "foot_mm": 0.0, "pelvis_mm": 0.0, "hand_at": "", "foot_at": "", "pelvis_at": ""}
if slog:
    for fr, e in slog.items():
        for k in ("hand", "foot"):
            for s_, v in e.get(k, {}).items():
                if v > dev[k + "_mm"]:
                    dev[k + "_mm"], dev[k + "_at"] = v, f"f{fr}:{s_}:{e.get('src')}"
        if e.get("pelvis", 0.0) > dev["pelvis_mm"]:
            dev["pelvis_mm"], dev["pelvis_at"] = e["pelvis"], f"f{fr}:{e.get('src')}"
support_fail = {k: round(v * 1000, 1) for k, v in support_best.items() if v > LX["support_m"]}
checks["grip_gap"] = grip_worst <= LX["grip_m"]
checks["support_gap"] = not support_fail
checks["solver_deviation"] = bool(slog) and dev["hand_mm"] <= LX["dev_limb_mm"] and dev["foot_mm"] <= LX["dev_limb_mm"] \
    and dev["pelvis_mm"] <= LX["dev_pelvis_mm"]
res = {"frames": scn.frame_end - scn.frame_start + 1, "max_contact_mm": round(worst_contact * 1000, 1), "max_contact_at": worst_where,
       "min_floor_mm": round(floor_min * 1000, 1), "overlap": {k: [v[0], len(v)] for k, v in overlap_frames.items()},
       "loop_mm": round(loop * 1000, 1),
       "grip_gap_mm": round(grip_worst * 1000, 1), "grip_gap_at": grip_where, "held": sorted(HELD),
       "support_min_mm": {k: round(v * 1000, 1) for k, v in support_best.items()}, "support_fail": support_fail,
       "solver_log_keys": len(slog) if slog else 0, "solver_dev": dev,
       "checks": checks, "verdict_legacy": "PASS" if legacy else "FAIL",
       "verdict": "PASS" if all(checks.values()) else "FAIL"}
json.dump(res, open(OUT, "w"), indent=1)
print("TP_STRICT", json.dumps(res))
