"""TrainPilot #468 – Gumiszalag: két rögzítési pont (horgony és kéz) közt feszülő lapos szalag + horgony-objektum.

A szalag lapos, vékony téglatest-szalag (EQ_Band.<i>, a strict QA a régi szabály szerint vékony vonalként
kezeli); a horgonyvége kulcskockázott, a kéz felőli végét Stretch To kényszer köti a fogásponthoz (CT_HandRot),
így minden kockán (a köztes kockákon is) a horgony–kéz távolságra nyúlik, a szélessége keskenyedik. Egy horgonyhoz két szalagág tartozik (bal és jobb kéz).
Horgony: alacsony/közepes horgonynál álló oszlop (EQ_BandPost.<i>), magas (fej feletti) horgonynál ajtókeret
(EQ_BandDoor_*). Láb alatti horgonynál (band-foot) a talp a horgony, ott nincs oszlop.
"""
import math

import bpy
import bmesh
from mathutils import Matrix, Vector

BAND_W = 0.032  # szalagszélesség (m)
BAND_T = 0.0035  # szalagvastagság (m)
POST_W = 0.09
DOOR_Z = 1.85  # e fölötti horgony ajtókeret felső tokjára kerül


def _ribbon(props, name, parent, target):
    """Szalag a lokális +Y mentén 0..1 m (origó a horgonyvégen); a Stretch To kényszer minden kockán a kéz
    fogáspontjáig (CT_HandRot) feszíti és nyújtja, a szélesség térfogat-megtartással keskenyedik."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.5, 0.0)) @ Matrix.Diagonal((BAND_W, 1.0, BAND_T, 1.0)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    props._link(ob, parent, "band")
    if target is not None:
        c = ob.constraints.new("STRETCH_TO")
        c.target = target
        c.rest_length = 1.0
        c.volume = "VOLUME_X"
        c.bulge = 1.0
        c.use_bulge_min, c.bulge_min = True, 0.6
        c.use_bulge_max, c.bulge_max = True, 1.0
        c.keep_axis = "SWING_Y"
    return ob


def build(props, anchors, tpl, targets=None):
    """Horgony(ok) + szalagágak. Vissza: (szalag-objektumok, [(ob, horgony_index, kéz_oldal)])."""
    root = props.empty("EQ_BandSetup", (0.0, 0.0, 0.0))
    foot = tpl == "band-foot"
    segs = []
    for idx, aloc in enumerate(anchors):
        a = Vector(aloc)
        props.cylinder(f"EQ_BandAnchor.{idx}", 0.03, 0.08, axis="X", loc=aloc, parent=root, mat_key="dark", verts=16)
        if not foot:
            h = Vector((a.x, a.y, 0.0))
            out = h.normalized() if h.length > 1e-6 else Vector((0.0, -1.0, 0.0))  # a sportolótól (origó) elfelé
            if a.z > DOOR_Z:
                # Ajtókeret: két függőleges tok + felső szemöldökfa, a horgony a felső tok alján.
                top = a.z + 0.03 + 0.045
                side = Vector((-out.y, out.x, 0.0))
                for k, sg in (("L", 1.0), ("R", -1.0)):
                    c = a + side * (sg * 0.46)
                    props.box(f"EQ_BandDoor_Jamb.{idx}{k}", (0.07, 0.07, top + 0.045),
                              loc=(c.x, c.y, (top + 0.045) / 2.0), parent=root, mat_key="wood", bevel=0.004)
                props.box(f"EQ_BandDoor_Head.{idx}", (0.99, 0.07, 0.09), loc=(a.x, a.y, top), parent=root,
                          mat_key="wood", bevel=0.004).rotation_euler = (0.0, 0.0, math.atan2(side.y, side.x))
            else:
                # Álló oszlop a horgony mögött (a horgonybilincs a sportoló felőli oldalán).
                c = a + out * (0.03 + POST_W / 2.0)
                hz = max(2.05, a.z + 0.30)
                props.box(f"EQ_BandPost.{idx}", (POST_W, POST_W, hz), loc=(c.x, c.y, hz / 2.0), parent=root,
                          mat_key="dark", bevel=0.006)
        sides = ("L", "R") if len(anchors) == 1 else (("L",) if idx == 0 else ("R",))
        for s in sides:
            b = _ribbon(props, f"EQ_Band.{idx}{s}", root, (targets or {}).get(s))
            segs.append((b, idx, s))
    return [b for b, _, _ in segs], segs


def update(ob, p_start, p_end):
    """A szalag horgonyvége p_start-ban; irány, hossz és szélesség a Stretch To kényszerből jön (a kéz felé).
    Kényszer nélkül (célpont híján) a régi, kulcskockázott elhelyezés."""
    p0, p1 = Vector(p_start), Vector(p_end)
    ob.location = p0
    if ob.constraints:
        ob.rotation_euler = (0.0, 0.0, 0.0)
        ob.scale = (1.0, 1.0, 1.0)
        return
    vec = p1 - p0
    ob.scale = (1.0, max(vec.length, 1e-4), 1.0)
    ob.rotation_euler = Vector((0.0, 1.0, 0.0)).rotation_difference(vec.normalized()).to_euler()


def update_all(segs, anchors, hand):
    """Minden szalagág: horgony (kétágú horgonynál kissé szétnyitva) -> az adott kéz fogáspontja."""
    mid = (Vector(hand["L"]) + Vector(hand["R"])) / 2.0
    for ob, idx, s in segs:
        a = Vector(anchors[idx])
        if len(anchors) == 1:
            d = mid - a
            perp = d.cross(Vector((0.0, 0.0, 1.0)))
            if perp.length < 1e-6:
                perp = Vector((1.0, 0.0, 0.0))
            perp.normalize()
            # a perp iránya: a bal kéz felőli oldal
            if perp.dot(Vector(hand["L"]) - Vector(hand["R"])) < 0:
                perp = -perp
            a = a + perp * (0.014 if s == "L" else -0.014)
        update(ob, a, hand[s])
