"""TrainPilot #468 – Klipenkénti automatikus kamera-keretezés (minden sablonra közös, a build végén fut).

Determinisztikus: a jelenet geometriájából (TP_Body pózolt csúcsai minden kockán + az equipment gyűjtemény
hálói) számol, véletlen nélkül. A sablon setup_camera() hívása adja a kiinduló irányt (azimut, emelkedés)
és a lencsét; ez a modul
  1. ha az eszköz a kamera és a test közé kerül (sugárvetés a test mintapontjaira, a fej súlyozottan),
     az irányt oldalirányba / 3/4 nézet felé forgatja (+-15..60 fok, a sportoló mögé nem kerül),
  2. a kamerát úgy helyezi el (távolság + oldal/magasság eltolás, a nézésirány változatlan), hogy a teljes
     test az animáció teljes tartományán a kép ~70 %-át töltse (a szűkebb képméret szerint), az eszközzel
     együtt 6 % margón belül legyen; ha az eszköz ehhez túl nagy, a test legfeljebb 55 %-ig kicsinyedik,
     és a test 6 % margója minden esetben kötelező (a strict QA teljes-alak kapuja 3 %-ot mér).
A kamera mozdulatlan (egy beállítás az egész klipre), a vetítés a Blender AUTO szenzorillesztését követi.
scene["tp_camera"]: a választás naplója (azimut-eltolás, takarás, kitöltés).
"""
import json
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

FILL = 0.70  # a test kiterjedése a kép szűkebb tengelyén (a cél 60–75 %)
FILL_MAX = 0.75  # a test kitöltésének felső korlátja
FILL_MIN = 0.55  # nagy eszköznél ennyiig engedjük a testet kisebbre
MARGIN = 0.06  # a kép széleitől (a QA-kapu 3 %-ot követel)
AZ_STEPS = (0.0, 15.0, -15.0, 30.0, -30.0, 45.0, -45.0, 60.0, -60.0)
OCC_KEEP = 0.06  # e takarási pontszám alatt a sablon iránya marad
AZ_COST = 0.002  # pontszám-büntetés fokonként (a sablon irányához közelebbi a jobb)
THIN = ("EQ_Cable.", "EQ_Band.")
HEAD = ("head", "neck", "jaw", "eye")


def _held_names(scn):
    names = set()
    for s in ("L", "R"):
        hr = bpy.data.objects.get(f"CT_HandRot.{s}")
        if hr is not None:
            for ch in hr.children_recursive:
                names.add(ch.name)
    try:
        for n in json.loads(scn.get("tp_held", "{}")):
            ob = bpy.data.objects.get(n)
            if ob is not None:
                names.add(n)
                names.update(c.name for c in ob.children_recursive)
    except (ValueError, TypeError):
        pass
    return names


def _world_verts(ob, dg):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    co = co.reshape(-1, 3)
    m = np.array(ob.matrix_world, dtype=np.float64)
    return co @ m[:3, :3].T + m[:3, 3]


def _dirs(n=1000):
    i = np.arange(n) + 0.5
    phi = np.arccos(1.0 - 2.0 * i / n)
    th = math.pi * (1.0 + 5.0 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], axis=1)


DIRS = _dirs()


def _hull_pts(P):
    """A ponthalmaz konvex burkának közelítő csúcsai (1000 irány szélső pontja): a perspektív vetület
    szélsőértéke (lineáris-tört függvény) a konvex burok csúcsán van, így a keretezéshez ennyi elég."""
    if len(P) <= len(DIRS):
        return P
    out = np.unique(np.argmax(P @ DIRS.T, axis=0))
    return P[out]


def _eq_bvh(objs, dg):
    bm = bmesh.new()
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        tmp = bmesh.new()
        tmp.from_mesh(me)
        tmp.transform(ob.matrix_world)
        me2 = bpy.data.meshes.new("_tp_cam_tmp")
        tmp.to_mesh(me2)
        tmp.free()
        bm.from_mesh(me2)
        bpy.data.meshes.remove(me2)
        ev.to_mesh_clear()
    tree = BVHTree.FromBMesh(bm) if bm.faces else None
    bm.free()
    return tree


class _Proj:
    def __init__(self, cam, scn):
        r = scn.render
        rx, ry = r.resolution_x * r.pixel_aspect_x, r.resolution_y * r.pixel_aspect_y
        d = cam.data
        fit = d.sensor_fit if d.sensor_fit != "AUTO" else ("HORIZONTAL" if rx >= ry else "VERTICAL")
        if fit == "HORIZONTAL":
            self.tx = d.sensor_width / (2.0 * d.lens)
            self.ty = self.tx * ry / rx
        else:
            self.ty = (d.sensor_height if d.sensor_fit == "VERTICAL" else d.sensor_width) / (2.0 * d.lens)
            self.tx = self.ty * rx / ry

    def ndc(self, P, c, R):
        d = P - c
        X, Y, Z = d @ R[:, 0], d @ R[:, 1], -(d @ R[:, 2])
        Z = np.where(Z > 1e-3, Z, np.nan)
        return 0.5 + X / (2.0 * Z * self.tx), 0.5 + Y / (2.0 * Z * self.ty), Z


def _rot(vdir):
    q = (-Vector(vdir)).to_track_quat("-Z", "Y")
    return np.array(q.to_matrix(), dtype=np.float64), q


def _center(pr, P, T, R, dist, it=30):
    """Kamerahely adott távolságra, a pontfelhő vetületét középre tolva (a nézésirány fix).
    Az oldalirányú eltolás a mélységet nem változtatja: a két szélső pont vetülete akkor szimmetrikus,
    ha s = (X1/Z1 + X2/Z2) / (1/Z1 + 1/Z2); a szélső pontok cserélődése miatt iterálva."""
    c = T + R[:, 2] * dist
    for _ in range(it):
        d = P - c
        X, Y, Z = d @ R[:, 0], d @ R[:, 1], -(d @ R[:, 2])
        if (Z <= 1e-3).any():
            return c, None
        a, b = X / Z, Y / Z
        i0, i1, j0, j1 = int(np.argmin(a)), int(np.argmax(a)), int(np.argmin(b)), int(np.argmax(b))
        sx = (a[i0] + a[i1]) / (1.0 / Z[i0] + 1.0 / Z[i1])
        sy = (b[j0] + b[j1]) / (1.0 / Z[j0] + 1.0 / Z[j1])
        c = c + R[:, 0] * sx + R[:, 1] * sy
        if abs(sx) < 1e-6 and abs(sy) < 1e-6:
            break
    return c, pr.ndc(P, c, R)


def _ext(v):
    nx, ny, _ = v
    return max(float(np.nanmax(nx) - np.nanmin(nx)), float(np.nanmax(ny) - np.nanmin(ny)))


def _solve_dist(pr, P, T, R, limit):
    lo, hi = 0.3, 40.0
    for _ in range(44):
        mid = 0.5 * (lo + hi)
        _, v = _center(pr, P, T, R, mid)
        if v is None or _ext(v) > limit:
            lo = mid
        else:
            hi = mid
    return hi


def _inside(v, m):
    nx, ny, Z = v
    if np.isnan(Z).any():
        return False
    return bool(np.nanmin(nx) >= m and np.nanmax(nx) <= 1 - m and np.nanmin(ny) >= m and np.nanmax(ny) <= 1 - m)


def _fit(pr, body, union, R):
    Tb, Tu = body.mean(axis=0), 0.5 * (union.min(axis=0) + union.max(axis=0))
    d_b = _solve_dist(pr, body, Tb, R, FILL)
    d_u = _solve_dist(pr, union, Tu, R, 1.0 - 2.0 * MARGIN)
    d = d_b if d_u <= d_b else min(d_u, d_b * FILL / FILL_MIN)
    for _ in range(8):
        cu, vu = _center(pr, union, Tu, R, d)
        cb, _ = _center(pr, body, Tb, R, d)
        c = cu
        for k in range(11):  # eszköz-központú, de a test margója kötelező: szükség esetén a test felé tolva
            c = cu + (cb - cu) * (k / 10.0)
            if _inside(pr.ndc(body, c, R), MARGIN):
                break
        # Közeli kameránál (mélységben nyúló test) az eszköz-központú eltolás a perspektíva miatt növelheti a
        # test kitöltését: FILL_MAX fölött a kamera hátrébb lép, és az elhelyezés megismétlődik.
        e = _ext(pr.ndc(body, c, R))
        if e <= FILL_MAX:
            break
        d *= e / FILL
    return c, d, d_b, d_u


def _occlusion(scn, R, c, frames, eq, samp, head_mask):
    """Az eszköz által takart, egyébként látható testrész aránya (a test önárnyékolása nem számít):
    sugár a kamerától a test mintacsúcsáig; takart, ha az első találat eszköz-háló, látható, ha semmi sem
    (a testháló első találata = a test saját takarása, ez kimarad a nevezőből). Fej: kétszeres súly."""
    occ, occ_h, n, n_h = 0, 0, 0, 0
    cv = Vector(c)
    for f, (tree, btree, pts) in zip(frames, eq):
        if tree is None:
            continue
        for p, h in zip(pts[samp], head_mask):
            v = Vector(p) - cv
            dist = v.length
            dn = v / dist
            he = tree.ray_cast(cv, dn, dist - 0.01)
            hb = btree.ray_cast(cv, dn, dist - 0.03) if btree is not None else (None, None, None, None)
            if he[0] is not None and (hb[0] is None or he[3] < hb[3]):
                b = 1
            elif hb[0] is not None:
                continue
            else:
                b = 0
            occ += b
            n += 1
            if h:
                occ_h += b
                n_h += 1
    a = occ / n if n else 0.0
    hh = occ_h / n_h if n_h else 0.0
    return a + 2.0 * hh, a, hh


def auto_frame(rig, spec):
    scn = rig.scn
    cam = scn.camera
    if cam is None:
        return None
    body_ob = rig.body
    eq_objs = [o for o in rig.col["equipment"].all_objects if o.type == "MESH"]
    held = _held_names(scn)
    occluders = [o for o in eq_objs if not o.name.startswith(THIN) and o.name not in held]

    gname = {g.index: g.name for g in body_ob.vertex_groups}
    head_ix = np.array([v.index for v in body_ob.data.vertices if v.groups
                        and gname[max(v.groups, key=lambda x: x.weight).group].startswith(HEAD)], dtype=np.int64)

    fs, fe = scn.frame_start, scn.frame_end
    body_pts, eq_pts = [], []
    occ_frames = sorted({fs + round((fe - fs) * t) for t in (0.0, 0.2, 0.4, 0.6, 0.8, 0.95)})
    occ_data = []
    for f in range(fs, fe + 1):
        scn.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        bv = _world_verts(body_ob, dg)
        body_pts.append(_hull_pts(bv))
        if (f - fs) % 3 == 0 or f == fe:
            for o in eq_objs:
                eq_pts.append(_hull_pts(_world_verts(o, dg)))
        if f in occ_frames:
            occ_data.append((_eq_bvh(occluders, dg) if occluders else None, _eq_bvh([body_ob], dg), bv))
    body = _hull_pts(np.concatenate(body_pts))
    union = _hull_pts(np.concatenate([body] + eq_pts)) if eq_pts else body

    # Takarás-mintapontok: kb. 360 testcsúcs egyenletes lépéssel + a fejcsúcsok kb. 60 mintája.
    nv = len(occ_data[0][2]) if occ_data else 0
    step = max(1, nv // 360)
    samp = np.arange(0, nv, step)
    if len(head_ix):
        samp = np.concatenate([samp, head_ix[:: max(1, len(head_ix) // 60)]])
    head_mask = np.isin(samp, head_ix)

    pr = _Proj(cam, scn)
    # A sablon setup_camera() kiinduló iránya a kamera forgatásából (lokális +Z = a nézés ellentettje).
    v0 = (cam.rotation_euler.to_quaternion() @ Vector((0.0, 0.0, 1.0))).normalized()
    el = math.asin(max(-1.0, min(1.0, v0.z)))
    az0 = math.atan2(v0.y, v0.x)

    def cand(off):
        a = az0 + math.radians(off)
        v = (math.cos(el) * math.cos(a), math.cos(el) * math.sin(a), math.sin(el))
        R, q = _rot(v)
        c, d, d_b, d_u = _fit(pr, body, union, R)
        return {"off": off, "v": v, "R": R, "q": q, "c": c, "d": d, "d_b": d_b, "d_u": d_u}

    log = []
    best = cand(0.0)
    s0 = _occlusion(scn, best["R"], best["c"], occ_frames, occ_data, samp, head_mask) if occluders else (0.0, 0.0, 0.0)
    best["occ"] = s0
    log.append({"off": 0.0, "score": round(s0[0], 4), "occ": round(s0[1], 4), "occ_head": round(s0[2], 4)})
    if occluders and s0[0] > OCC_KEEP:
        best_cost = s0[0]
        for off in AZ_STEPS[1:]:
            k = cand(off)
            if k["v"][1] > 0.35:  # a sportoló (-Y felé néz) mögé nem kerül a kamera
                continue
            s = _occlusion(scn, k["R"], k["c"], occ_frames, occ_data, samp, head_mask)
            k["occ"] = s
            log.append({"off": off, "score": round(s[0], 4), "occ": round(s[1], 4), "occ_head": round(s[2], 4)})
            cost = s[0] + AZ_COST * abs(off)
            if cost < best_cost - 1e-9:
                best, best_cost = k, cost

    cam.location = Vector(best["c"].tolist())
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = best["q"].to_euler()
    bpy.context.view_layer.update()
    vb = pr.ndc(body, best["c"], best["R"])
    vu = pr.ndc(union, best["c"], best["R"])
    nxb, nyb, _ = vb
    nxu, nyu, _ = vu
    info = {
        "az_offset_deg": best["off"], "elev_deg": round(math.degrees(el), 2), "lens": cam.data.lens,
        "dist_m": round(best["d"], 3), "dist_body_m": round(best["d_b"], 3), "dist_union_m": round(best["d_u"], 3),
        "body_fill_w": round(float(np.nanmax(nxb) - np.nanmin(nxb)), 3),
        "body_fill_h": round(float(np.nanmax(nyb) - np.nanmin(nyb)), 3),
        "body_ndc_min": [round(float(np.nanmin(nxb)), 3), round(float(np.nanmin(nyb)), 3)],
        "body_ndc_max": [round(float(np.nanmax(nxb)), 3), round(float(np.nanmax(nyb)), 3)],
        "union_ndc_min": [round(float(np.nanmin(nxu)), 3), round(float(np.nanmin(nyu)), 3)],
        "union_ndc_max": [round(float(np.nanmax(nxu)), 3), round(float(np.nanmax(nyu)), 3)],
        "occlusion": [round(x, 4) for x in best.get("occ", (0.0, 0.0, 0.0))], "candidates": log,
        "loc": [round(x, 4) for x in cam.location], "n_eq": len(eq_objs), "n_occluders": len(occluders),
    }
    floor = bpy.data.objects.get("Stúdiópadló")
    if floor is not None:
        cs = [floor.matrix_world @ Vector(cc) for cc in floor.bound_box]
        info["floor_bbox"] = [[round(min(p[i] for p in cs), 2) for i in range(3)], [round(max(p[i] for p in cs), 2) for i in range(3)]]
    scn["tp_camera"] = json.dumps(info)
    scn.frame_set(fs)
    print("TP_CAMERA", json.dumps(info))
    return info
