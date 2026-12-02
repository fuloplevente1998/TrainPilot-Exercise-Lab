"""TrainPilot #468 – Közös karakter-rig, IK, fogásorientáció és fázis-kulcskockázó.

Használat: a build_exercise_scene.py és a tp_templates.py modulok hívják.
Kompatibilis a shared/character.blend (TP_Athlete, 163 csont, 1.80 m) és
shared/studio.blend (Stúdió világ, Stúdiópadló, 3 Area fény) jelenetekkel.
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(__file__))
import tp_studio  # noqa: E402


def signed_angle(u, v, normal):
    if u.length < 1e-8 or v.length < 1e-8:
        return 0.0
    a = u.angle(v)
    if u.cross(v).angle(normal) < 1.0:
        a = -a
    return a


def rest_pole_angle(arm, base, tip, pole_dir):
    """Pólusszög számítása a nyugalmi pózból (térd előre, könyök hátra)."""
    bb, tb = arm.data.bones[base], arm.data.bones[tip]
    head, tail, end = bb.head_local, bb.tail_local, tb.tail_local
    pole_loc = (head + end) / 2.0 + pole_dir
    pole_normal = (end - head).cross(pole_loc - head)
    projected = pole_normal.cross(tail - head)
    x_axis = bb.matrix_local.to_3x3() @ Vector((1.0, 0.0, 0.0))
    return signed_angle(x_axis, projected, tail - head)


class AthleteRig:
    """Egységes vezérlőréteg a TP_Athlete armatúrához és kontaktus-célpontokhoz."""

    def __init__(self, scene, studio_blend, spec):
        self.scn = scene
        self.spec = spec
        self.P = spec.get("params", {})
        self.arm = bpy.data.objects["TP_Athlete"]
        self.body = bpy.data.objects["TP_Body"]
        self.eyes = bpy.data.objects.get("TP_Eyes")

        for ob in list(self.scn.collection.objects):
            self.scn.collection.objects.unlink(ob)

        self.col = {
            n: tp_studio.collection(self.scn, n)
            for n in ("athlete", "equipment", "contacts", "camera", "lights")
        }
        for ob in (self.arm, self.body, self.eyes):
            if ob is not None:
                self.col["athlete"].objects.link(ob)

        studio, world = tp_studio.append_from(
            studio_blend, tp_studio.STUDIO_OBJECTS, self.col["lights"]
        )
        if world is not None:
            self.scn.world = world
        self.floor = studio.get("Stúdiópadló")

        fps = int(self.P.get("fps", 24))
        frames = int(self.P.get("frames", 108))
        tp_studio.setup_render(
            self.scn,
            res=tuple(spec.get("resolution", [784, 576])),
            fps=fps,
            samples=int(spec.get("samples", 48)),
        )
        self.scn.frame_start = 1
        self.scn.frame_end = frames
        self.scn.render.fps = fps

        self.bones = self.arm.data.bones
        self.aw = self.arm.matrix_world
        self.rest_root = self.aw @ self.bones["root"].matrix_local
        self.ankle_rest_z = (self.aw @ self.bones["lowerleg02.L"].tail_local).z
        self.arm_reach = sum(
            self.bones[f"{n}.L"].length
            for n in ("upperarm01", "upperarm02", "lowerarm01", "lowerarm02")
        )
        self.leg_reach = sum(
            self.bones[f"{n}.L"].length
            for n in ("upperleg01", "upperleg02", "lowerleg01", "lowerleg02")
        )

        # Elérhető gerinc-csontok dinamikus detektálása
        self.spine_bones = [
            b for b in ("spine05", "spine04", "spine03", "spine02", "spine01")
            if b in self.arm.pose.bones
        ]

        for b in self.arm.pose.bones:
            b.rotation_mode = "QUATERNION"

        self.hand_t = {}
        self.hand_rot = {}
        self.foot_t = {}
        self.pole = {}
        self._setup_ik()
        self._setup_solver()

    def empty(self, name, loc=(0.0, 0.0, 0.0), parent=None, size=0.04, display="SPHERE"):
        e = bpy.data.objects.new(name, None)
        e.empty_display_type = display
        e.empty_display_size = size
        self.col["contacts"].objects.link(e)
        if parent is not None:
            e.parent = parent
        e.location = Vector(loc)
        return e

    def _setup_ik(self):
        for s, sx in (("L", 1.0), ("R", -1.0)):
            wrist_rest = self.aw @ self.bones[f"lowerarm02.{s}"].tail_local
            ankle_rest = self.aw @ self.bones[f"lowerleg02.{s}"].tail_local
            foot_rest = self.aw @ self.bones[f"foot.{s}"].matrix_local

            self.hand_t[s] = self.empty(f"CT_Hand.{s}", wrist_rest, size=0.035)
            self.hand_rot[s] = self.empty(f"CT_HandRot.{s}", wrist_rest, size=0.025)
            self.hand_rot[s].rotation_euler = (self.aw @ self.bones[f"wrist.{s}"].matrix_local).to_euler()

            self.foot_t[s] = self.empty(f"CT_Foot.{s}", ankle_rest, size=0.04)
            self.foot_t[s].rotation_euler = foot_rest.to_euler()

            self.pole[f"elbow.{s}"] = self.empty(
                f"CT_Pole.elbow.{s}", (sx * 0.30, 0.85, 1.15), size=0.03
            )
            self.pole[f"knee.{s}"] = self.empty(
                f"CT_Pole.knee.{s}", (sx * 0.22, -0.95, 0.48), size=0.03
            )

            self._add_ik(
                f"lowerarm02.{s}",
                f"upperarm01.{s}",
                self.hand_t[s],
                self.pole[f"elbow.{s}"],
                4,
                Vector((sx * 0.15, 0.6, 0.0)),
            )
            self._add_ik(
                f"lowerleg02.{s}",
                f"upperleg01.{s}",
                self.foot_t[s],
                self.pole[f"knee.{s}"],
                4,
                Vector((sx * 0.08, -0.6, 0.0)),
            )

            cr = self.arm.pose.bones[f"foot.{s}"].constraints.new("COPY_ROTATION")
            cr.target = self.foot_t[s]
            cw = self.arm.pose.bones[f"wrist.{s}"].constraints.new("COPY_ROTATION")
            cw.target = self.hand_rot[s]

    def _add_ik(self, bone, base, target, pole_t, chain, pole_dir):
        pb = self.arm.pose.bones[bone]
        c = pb.constraints.new("IK")
        c.target = target
        c.pole_target = pole_t
        c.pole_angle = rest_pole_angle(self.arm, base, bone, pole_dir)
        c.chain_count = chain
        c.use_tail = True
        c.iterations = 500
        # A karakter végtagjai 01/02 szegmensre osztottak (felkar/alkar, comb/sípcsont); a "02" szegmens a
        # "01" folytatása (csavarás/hosszosztás), nem ízület. Rögzítve nem hajlik el: egyenes sípcsont/alkar,
        # a hajlítás csak a valódi ízületekben (csípő, térd, váll, könyök) keletkezik.
        cur = pb
        for _ in range(chain):
            if cur is None:
                break
            if cur.name.startswith(("upperarm02", "lowerarm02", "upperleg02", "lowerleg02")):
                cur.lock_ik_x = cur.lock_ik_y = cur.lock_ik_z = True
            cur = cur.parent
        return c

    def wrist_euler_for_dirs(self, side, finger_dir, palm_dir):
        """Kiszámítja a CT_HandRot.{side} Euler-forgatását adott ujj- és tenyérirányhoz."""
        f_dir = Vector(finger_dir).normalized()
        p_dir = Vector(palm_dir)
        p_dir = (p_dir - f_dir * p_dir.dot(f_dir))
        if p_dir.length < 1e-6:
            p_dir = Vector((0.0, 0.0, -1.0)) if abs(f_dir.z) < 0.9 else Vector((0.0, -1.0, 0.0))
            p_dir = (p_dir - f_dir * p_dir.dot(f_dir))
        p_dir.normalize()

        b = self.bones
        wrist = b[f"wrist.{side}"].head_local
        hy = (b[f"finger3-1.{side}"].head_local - wrist).normalized()
        th = b[f"finger2-1.{side}"].head_local - b[f"finger5-1.{side}"].head_local
        th = (th - hy * th.dot(hy)).normalized()
        rest = Matrix((hy, th, hy.cross(th))).transposed()

        # L oldalon hy x th a kézhát felé (-palm), R oldalon a tenyér felé (+palm) mutat
        sign = -1.0 if side == "L" else 1.0
        third_des = p_dir * sign
        th_des = third_des.cross(f_dir).normalized()
        des = Matrix((f_dir, th_des, third_des)).transposed()
        R = des @ rest.inverted()
        rot = R.to_4x4() @ b[f"wrist.{side}"].matrix_local
        return rot.to_euler()

    def foot_euler_for_dirs(self, side, toe_dir, up_dir=(0.0, 0.0, 1.0)):
        """A talp (foot.{side}) forgatása úgy, hogy a lábujj toe_dir felé, a talp pedig -up_dir felé nézzen."""
        t_dir = Vector(toe_dir).normalized()
        u_dir = Vector(up_dir)
        u_dir = (u_dir - t_dir * u_dir.dot(t_dir)).normalized()
        right_dir = t_dir.cross(u_dir).normalized()

        # Nyugalmi pózban a lábujj -Y felé, a talp felfelé +Z felé néz
        rest_t = Vector((0.0, -1.0, 0.0))
        rest_u = Vector((0.0, 0.0, 1.0))
        rest_r = rest_t.cross(rest_u)
        rest_m = Matrix((rest_t, rest_u, rest_r)).transposed()
        des_m = Matrix((t_dir, u_dir, right_dir)).transposed()
        R = des_m @ rest_m.inverted()
        rot = R.to_4x4() @ (self.aw @ self.bones[f"foot.{side}"].matrix_local)
        return rot.to_euler()

    def curl_fingers(self, deg=62.0, thumb_deg=45.0):
        for s in "LR":
            for f in range(1, 6):
                for j in range(1, 4):
                    n = f"finger{f}-{j}.{s}"
                    if n in self.arm.pose.bones:
                        pb = self.arm.pose.bones[n]
                        pb.rotation_mode = "XYZ"
                        pb.rotation_euler = (
                            math.radians(thumb_deg if f == 1 else deg),
                            0.0,
                            0.0,
                        )

    def reset_pose(self):
        for pb in self.arm.pose.bones:
            if not pb.name.startswith("finger"):
                pb.rotation_quaternion = Quaternion()
                pb.location = Vector()

    def rotate_bone_world(self, bone_name, axis, angle_deg):
        if bone_name not in self.arm.pose.bones or abs(angle_deg) < 1e-6:
            return
        bpy.context.view_layer.update()
        pb = self.arm.pose.bones[bone_name]
        m = self.aw.inverted() @ (self.aw @ pb.matrix)
        loc = m.to_translation()
        rot = Matrix.Rotation(math.radians(angle_deg), 4, axis)
        pb.matrix = Matrix.Translation(loc) @ rot @ Matrix.Translation(-loc) @ m
        bpy.context.view_layer.update()

    def set_root_transform(self, hip_pos, pitch_deg=0.0, yaw_deg=0.0, roll_deg=0.0):
        """A root (medence) elhelyezése és elforgatása világtérben.
        pitch_deg > 0: előredőlés (-Y felé); pitch_deg = -90: hanyatt fekvés; pitch_deg = +90: hason fekvés.
        """
        rot = (
            Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
            @ Matrix.Rotation(math.radians(roll_deg), 4, "Y")
            @ Matrix.Rotation(math.radians(pitch_deg), 4, "X")
        )
        m = (
            Matrix.Translation(Vector(hip_pos))
            @ rot
            @ Matrix.Translation(-self.rest_root.to_translation())
            @ self.rest_root
        )
        self.arm.pose.bones["root"].matrix = self.aw.inverted() @ m
        bpy.context.view_layer.update()

    def pose_spine_and_head(
        self,
        spine_pitch_deg=0.0,
        spine_yaw_deg=0.0,
        spine_roll_deg=0.0,
        head_pitch_deg=0.0,
        head_yaw_deg=0.0,
        scap_retract_deg=0.0,
        scap_elevate_deg=0.0,
    ):
        n_sp = max(1, len(self.spine_bones))
        for sb in self.spine_bones:
            if abs(spine_pitch_deg) > 1e-5:
                self.rotate_bone_world(sb, "X", spine_pitch_deg / n_sp)
            if abs(spine_yaw_deg) > 1e-5:
                self.rotate_bone_world(sb, "Z", spine_yaw_deg / n_sp)
            if abs(spine_roll_deg) > 1e-5:
                self.rotate_bone_world(sb, "Y", spine_roll_deg / n_sp)

        if abs(head_pitch_deg) > 1e-5:
            self.rotate_bone_world("neck01", "X", head_pitch_deg * 0.55)
            self.rotate_bone_world("head", "X", head_pitch_deg * 0.45)
        if abs(head_yaw_deg) > 1e-5:
            self.rotate_bone_world("neck01", "Z", head_yaw_deg * 0.5)
            self.rotate_bone_world("head", "Z", head_yaw_deg * 0.5)

        for s, sx in (("L", 1.0), ("R", -1.0)):
            if abs(scap_retract_deg) > 1e-5:
                self.rotate_bone_world(f"clavicle.{s}", "Z", -sx * scap_retract_deg)
            if abs(scap_elevate_deg) > 1e-5:
                self.rotate_bone_world(f"clavicle.{s}", "Y", -sx * scap_elevate_deg)

    # ------------------------------------------------------------------
    # Kulcskocka-szintű elérhetőség-, fogás- és padlókorrekció (közös a sablonoknak)
    # ------------------------------------------------------------------
    REACH_MARGIN = 0.985
    WRIST_FLEX = 80.0
    WRIST_DEV = 30.0
    TRUNK_GROUPS = ("spine", "pelvis", "upperleg", "breast", "neck", "head", "jaw", "clavicle", "shoulder", "lowerleg01")
    PUSH_GROUPS = TRUNK_GROUPS + ("foot", "toe", "lowerleg02")
    FLOOR_CLEAR = 0.004

    def _setup_solver(self):
        b = self.bones
        self.chain_base = {}
        self.reach = {}
        for s in ("L", "R"):
            for key, tip, base in (("hand", "lowerarm02", "upperarm01"), ("foot", "lowerleg02", "upperleg01")):
                n, L = f"{tip}.{s}", 0.0
                while True:
                    L += b[n].length
                    if n == f"{base}.{s}":
                        break
                    n = b[n].parent.name
                self.chain_base[(key, s)] = f"{base}.{s}"
                self.reach[(key, s)] = L
        # Fogáspont (tenyérközép) a csukló-célpont keretében: a sablon a fogás helyét adja meg,
        # a CT_Hand (csuklócsont-vég) ebből számolódik, így rúd/markolat a tenyérbe kerül, nem a csuklóba.
        self.palm_off = {}
        self.grip_rot_db, self.grip_rot_kb = {}, {}
        self.finger_local = {}
        self.palm_local = {}
        for s in ("L", "R"):
            wm = b[f"wrist.{s}"].matrix_local
            wrist = b[f"wrist.{s}"].head_local
            knuck = b[f"finger3-1.{s}"].head_local
            hy = (knuck - wrist).normalized()
            th = b[f"finger2-1.{s}"].head_local - b[f"finger5-1.{s}"].head_local
            th = (th - hy * th.dot(hy)).normalized()
            palm = -hy.cross(th) if s == "L" else hy.cross(th)
            grip = wrist + (knuck - wrist) * 0.80 + palm * 0.028
            inv3 = wm.to_3x3().inverted()
            self.palm_off[s] = inv3 @ (grip - wrist)
            self.finger_local[s] = (inv3 @ hy).normalized()
            self.palm_local[s] = (inv3 @ palm).normalized()
            # Kézisúlyzó-markolat a hüvelyk–kisujj tengelyén, kettlebell teste az ujjak irányában.
            yl, zl = (inv3 @ th).normalized(), (inv3 @ hy).normalized()
            xl = yl.cross(zl).normalized()
            self.grip_rot_db[s] = Matrix((xl, yl, xl.cross(yl))).transposed().to_euler()
            xk, zk = yl, -zl
            self.grip_rot_kb[s] = Matrix((xk, zk.cross(xk), zk)).transposed().to_euler()
        # Lábfej-csúcsok a bokához képest nyugalmi helyzetben (talp padlóra igazításához)
        gname = {g.index: g.name for g in self.body.vertex_groups}
        self.foot_pts = {"L": [], "R": []}
        self.hand_vidx = set()
        self.foot_vside = {}
        self.hand_vside = {}
        self.vgroup = {}
        self._idx = None
        for v in self.body.data.vertices:
            if not v.groups:
                continue
            g = gname[max(v.groups, key=lambda x: x.weight).group]
            self.vgroup[v.index] = g
            if g.startswith(("wrist", "finger", "metacarpal")):
                self.hand_vidx.add(v.index)
                self.hand_vside[v.index] = g[-1]
            for s in ("L", "R"):
                if g in (f"foot.{s}",) or (g.startswith("toe") and g.endswith(f".{s}")):
                    self.foot_pts[s].append(v.co.copy())
                    self.foot_vside[v.index] = s
        self.foot_rest = {}
        for s in ("L", "R"):
            fm = self.aw @ b[f"foot.{s}"].matrix_local
            ank = self.aw @ b[f"lowerleg02.{s}"].tail_local
            inv = fm.to_3x3().inverted()
            self.foot_rest[s] = [inv @ ((self.aw @ p) - ank) for p in self.foot_pts[s]]
        self._intent = {}
        self._applied = {}
        self.held = []
        self.held_sides = {}
        self.attached = []
        # Megoldó-napló (QA olvassa): kockánként a sablon szándéka és a végső érték eltérése.
        self.solver_log = {}
        self._refining = False

    def hold(self, ob, sides=("L", "R")):
        """Kézben tartott szabad súly (pl. rúd), amely a kézzel együtt mozdítható.
        A fogó kezek listája a jelenetbe kerül (scene["tp_held"]), a strict QA fogási rés kapuja olvassa."""
        if ob is not None and ob not in self.held:
            self.held.append(ob)
            self.held_sides[ob.name] = list(sides)
            self.scn["tp_held"] = json.dumps(self.held_sides)

    def attach(self, ob):
        """Testhez tartozó eszköz (pl. hip thrust rúd, hack-gép szán/háttámla): a megoldó medence-eltolásával
        együtt mozdul, így a medence nem csúszik el az eszköz nélkül. Világkoordinátás (szülő nélküli) objektum."""
        if ob is not None and ob not in self.attached:
            self.attached.append(ob)

    # ------------------------------------------------------------------
    # Sablon-segédek: test az alátámasztáson, eszköz a testhez (a sablon szándéka, nem utólagos megoldó-korrekció)
    # ------------------------------------------------------------------
    def _body_world(self, groups=None):
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.body.evaluated_get(dg)
        me = ev.to_mesh()
        n = len(me.vertices)
        co = np.empty(n * 3, dtype=np.float64)
        me.vertices.foreach_get("co", co)
        ev.to_mesh_clear()
        co = co.reshape(n, 3)
        mw = np.array(self.body.matrix_world, dtype=np.float64)
        w = co @ mw[:3, :3].T + mw[:3, 3]
        cache = self.__dict__.setdefault("_keep_cache", {})
        key = (groups, n)
        if key not in cache:
            cache[key] = np.array([(i not in self.hand_vidx) and (groups is None or self.vgroup.get(i, "-").startswith(groups))
                                   for i in range(n)], dtype=bool)
        return w[cache[key]]

    def signed_gap(self, objs, groups=None, offset=(0.0, 0.0, 0.0)):
        """A test (kéz nélkül; groups: csak ezek a csontcsoportok) és az objektumok felülete közti legkisebb
        előjeles távolság (negatív = behatolás); offset: az objektumok hipotetikus eltolása."""
        pts = self._body_world(groups)
        off = np.array(offset, dtype=np.float64)
        best = 9.0
        dg = bpy.context.evaluated_depsgraph_get()
        for ob in objs:
            tr = self._mesh_tree(ob)
            if tr is None:
                continue
            # Konvex párna (doboz/henger): belül = minden lapsík mögött; mélység = a legközelebbi lapsík.
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            mw = ob.matrix_world
            nm = mw.inverted().transposed().to_3x3()
            N = np.array([list((nm @ f.normal).normalized()) for f in me.polygons])
            C = np.array([list(mw @ f.center) for f in me.polygons])
            ev.to_mesh_clear()
            cs = np.array([list(mw @ Vector(c)) for c in ob.bound_box]) + off
            lo, hi = cs.min(0) - 0.30, cs.max(0) + 0.30
            sel = pts[np.all((pts >= lo) & (pts <= hi), axis=1)] - off
            if not len(sel) or not len(N):
                continue
            plane = sel @ N.T - (C * N).sum(1)
            inside = np.all(plane < 0.0, axis=1)
            if inside.any():
                best = min(best, float(plane[inside].max(1).min()))
            for p in sel[~inside]:
                loc, _n, _i, d = tr.find_nearest(Vector(p))
                if loc is not None:
                    best = min(best, d)
        return best

    def rest_body_on(self, objs, direction, gap=0.006, groups=None, iters=5):
        """A medence eltolása direction mentén (a felülettől a test felé mutató egységvektor), hogy a test
        a felületen feküdjön/üljön (rés = gap): a sablon így a valós testgeometriából adja a medence helyét."""
        d = Vector(direction).normalized()
        pb_root = self.arm.pose.bones["root"]
        groups = groups or self.TRUNK_GROUPS
        for _ in range(iters):
            m = self.signed_gap(objs, groups)
            if m > 0.5 or abs(m - gap) < 0.002:
                break
            pb_root.matrix = self.aw.inverted() @ Matrix.Translation(d * (gap - m)) @ self.aw @ pb_root.matrix
            bpy.context.view_layer.update()

    def fit_equipment(self, ob, pads, direction, gap=0.006, groups=None, iters=5):
        """Eszköz (szülő nélküli vagy el nem forgatott szülőjű objektum) eltolása direction mentén (a párnától a
        test felé), hogy a párna a testet érintse (rés = gap). Visszaadja az eltolást."""
        d = Vector(direction).normalized()
        tot = Vector()
        for _ in range(iters):
            m = self.signed_gap(pads, groups)
            if m > 0.5 or abs(m - gap) < 0.002:
                break
            ob.location = ob.location + d * (m - gap)
            tot += d * (m - gap)
            bpy.context.view_layer.update()
        return tot

    def _log_solve(self, root_intent, grips, feet_intent):
        """Szándékolt vs. végső CT-célpont és medence-eltolás (mm) naplózása a jelenet custom propertyjébe."""
        bpy.context.view_layer.update()
        r0 = (self.aw @ root_intent).to_translation()
        r1 = (self.aw @ self.arm.pose.bones["root"].matrix).to_translation()
        ent = {"src": "refine" if self._refining else "template",
               "pelvis": round((r1 - r0).length * 1000.0, 1),
               "pelvis_v": [round(x * 1000.0) for x in (r1 - r0)],
               "hand_v": {s: [round(x * 1000.0) for x in (self.hand_rot[s].location - grips[s])] for s in ("L", "R")},
               "hand": {s: round((self.hand_rot[s].location - grips[s]).length * 1000.0, 1) for s in ("L", "R")},
               "foot": {s: round((self.foot_t[s].location - feet_intent[s]).length * 1000.0, 1) for s in ("L", "R")}}
        self.solver_log[str(self.scn.frame_current)] = ent
        self.scn["tp_solver_log"] = json.dumps(self.solver_log)

    def _track(self, key, cur, eq):
        """A sablon szándékolt értéke: ha a sablon nem írta felül az előző korrekciót, a korábbi szándék él."""
        if key in self._applied and eq(cur, self._applied[key]):
            return self._intent[key]
        self._intent[key] = cur
        return cur

    @staticmethod
    def _veq(a, b):
        return (Vector(a) - Vector(b)).length < 1e-6

    @staticmethod
    def _meq(a, b):
        return all(abs(a[i][j] - b[i][j]) < 1e-6 for i in range(4) for j in range(4))

    def _eq_meshes(self, exclude=()):
        ex = set()
        for ob in exclude:
            ex.add(ob)
            ex.update(ob.children_recursive)
        for s in ("L", "R"):
            ex.update(self.hand_rot[s].children_recursive)
        return [o for o in self.col["equipment"].all_objects
                if o.type == "MESH" and o not in ex and not o.name.startswith(("EQ_Cable.", "EQ_Band."))]

    @staticmethod
    def _dist_to_mesh(ob, p):
        mi = ob.matrix_world.inverted()
        ok, loc, _n, _i = ob.closest_point_on_mesh(mi @ p)
        if not ok:
            return 9.0
        return (ob.matrix_world @ loc - p).length

    @staticmethod
    def _zmin_objs(objs):
        z = 9.0
        for ob in objs:
            for o in [ob] + list(ob.children_recursive):
                if o.type == "MESH":
                    z = min(z, min((o.matrix_world @ Vector(c)).z for c in o.bound_box))
        return z

    def ground_foot(self, s, surface_z=0.0):
        """Sablon-segéd: a foot_t[s] már beállított forgatásához tartozó boka-magasság, amelynél a lábfej legalsó
        pontja a felületen (surface_z + FLOOR_CLEAR) van; csak emel (levegőben lévő lábat nem süllyeszt)."""
        loc = self.foot_t[s].location.copy()
        loc.z -= surface_z
        lift = self._foot_floor_lift(s, loc)
        if lift > 0.0:
            self.foot_t[s].location.z += lift

    def _foot_floor_lift(self, s, ankle):
        R = self.foot_t[s].rotation_euler.to_matrix()
        zmin = min((R @ p).z for p in self.foot_rest[s]) if self.foot_rest[s] else 0.0
        return max(0.0, self.FLOOR_CLEAR - (ankle.z + zmin))

    def solve_frame(self, extra_objects=()):
        """Kulcskocka előtt: fogáspont->csukló, talp a padló fölé, rögzített végtagokhoz a test
        eltolása, szabad végtag/kézben tartott súly a hatótávon belülre, kézben tartott súly a
        testből kifelé tolva, test a padló fölé."""
        bpy.context.view_layer.update()
        pb_root = self.arm.pose.bones["root"]
        root_m = self._track("root", pb_root.matrix.copy(), self._meq).copy()
        pb_root.matrix = root_m
        grips, feet = {}, {}
        feet_intent = {}
        for s in ("L", "R"):
            grips[s] = Vector(self._track(("grip", s), self.hand_t[s].location.copy(), self._veq))
            feet[s] = Vector(self._track(("foot", s), self.foot_t[s].location.copy(), self._veq))
            feet_intent[s] = feet[s].copy()
            feet[s].z += self._foot_floor_lift(s, feet[s])
        Rh = {s: self.hand_rot[s].rotation_euler.to_matrix() for s in ("L", "R")}
        for s in ("L", "R"):
            self.hand_rot[s].location = grips[s]
            for ch in self.hand_rot[s].children:
                if ch.name.startswith(("EQ_Dumbbell", "EQ_CamHandle", "EQ_RopeEnd")):
                    ch.location = (0.0, 0.0, 0.0)
                    ch.rotation_euler = self.grip_rot_db[s]
                elif ch.name.startswith("EQ_Kettlebell"):
                    ch.rotation_euler = self.grip_rot_kb[s]
        held = [ob for ob in self.held if ob is not None]
        held_pos0 = {}
        for ob in held:
            held_pos0[ob] = Vector(self._track(("held", ob.name), ob.location.copy(), self._veq))
            ob.location = held_pos0[ob]
        bpy.context.view_layer.update()
        held_grips = {}
        for ob in held:
            for s in ("L", "R"):
                if (Vector((0.0, grips[s].y - held_pos0[ob].y, grips[s].z - held_pos0[ob].z))).length < 0.08:
                    held_grips[s] = ob
        att_free = [ob for ob in self.attached if ob not in held]
        att_pos0 = {}
        for ob in att_free:
            att_pos0[ob] = Vector(self._track(("att", ob.name), ob.location.copy(), self._veq))
            ob.location = att_pos0[ob]
        self._att_pos0 = att_pos0
        eq = self._eq_meshes(list(held) + att_free)

        def meshes_of(objs):
            out = []
            for ob in objs:
                out += [o for o in [ob] + list(ob.children_recursive) if o.type == "MESH"]
            return out

        hand_w = {s: meshes_of(self.hand_rot[s].children) for s in ("L", "R")}

        def fixed_hand(s):
            g = grips[s]
            if g.z < 0.12:
                return True
            ob = held_grips.get(s)
            objs = [ob] if ob is not None else list(self.hand_rot[s].children)
            if objs:
                # Kézben tartott súly: csak akkor rögzített, ha a padlón fekszik (nem egy közeli eszköz miatt).
                return self._zmin_objs(objs) < 0.03
            return any(self._dist_to_mesh(o, g) < 0.06 for o in eq)

        def fixed_foot(s):
            f = feet[s]
            if f.z < 0.16:
                return True
            return any(self._dist_to_mesh(o, f) < 0.10 for o in eq)

        fixed = {("hand", s): fixed_hand(s) for s in ("L", "R")}
        fixed.update({("foot", s): fixed_foot(s) for s in ("L", "R")})
        base = {}
        for s in ("L", "R"):
            base[("hand", s)] = self.aw @ self.arm.pose.bones[self.chain_base[("hand", s)]].head
            base[("foot", s)] = self.aw @ self.arm.pose.bones[self.chain_base[("foot", s)]].head

        push = {"L": Vector(), "R": Vector()}
        hpush = {ob: Vector() for ob in held}
        rbias = Vector()
        fpush = {"L": Vector(), "R": Vector()}
        feet0 = {s: feet[s].copy() for s in ("L", "R")}
        for _it in range(26):
            for s in ("L", "R"):
                feet[s] = feet0[s] + fpush[s]
            wr = {s: grips[s] + push[s] - Rh[s] @ self.palm_off[s] for s in ("L", "R")}
            hp = {ob: held_pos0[ob] + hpush[ob] for ob in held}
            for ob in held:
                for s, o in held_grips.items():
                    if o is ob:
                        wr[s] = wr[s] + hpush[ob]
            self._solve_reach(root_m, base, wr, feet, fixed, held, hp, held_grips, Rh, rbias)
            # Kézben tartott súly ne hatoljon a testbe: kifelé tolás a test felszíni normálisa mentén.
            groups = []
            for s in ("L", "R"):
                if hand_w[s] and not fixed[("hand", s)]:
                    groups.append((("hand", s), hand_w[s]))
            for ob in held:
                if any(o is ob and not fixed[("hand", s)] for s, o in held_grips.items()):
                    groups.append((("held", ob), meshes_of([ob])))
            btree = self._body_tree()
            hit = False
            # Csukló-határ: hajlítás/feszítés legfeljebb WRIST_FLEX, oldalra térés legfeljebb WRIST_DEV fok;
            # a sablon világirányú kézforgatása a hatótáv-korrekció után ettől nagyon eltérhet.
            for s in ("L", "R"):
                pb = self.arm.pose.bones[f"lowerarm02.{s}"]
                fa = (self.aw @ pb.tail) - (self.aw @ pb.head)
                if fa.length < 1e-6:
                    continue
                fa.normalize()
                f = (Rh[s] @ self.finger_local[s]).normalized()
                pv = Rh[s] @ self.palm_local[s]
                pv = (pv - f * pv.dot(f)).normalized()
                tv = f.cross(pv)
                a, b, c = fa.dot(f), fa.dot(pv), fa.dot(tv)
                phi = math.asin(max(-1.0, min(1.0, c)))
                th = math.atan2(b, a)
                lp, lt = math.radians(self.WRIST_DEV), math.radians(self.WRIST_FLEX)
                if abs(phi) > lp + 0.03 or abs(th) > lt + 0.03:
                    phi2 = max(-lp, min(lp, phi))
                    th2 = max(-lt, min(lt, th))
                    lim = f * (math.cos(phi2) * math.cos(th2)) + pv * (math.cos(phi2) * math.sin(th2)) + tv * math.sin(phi2)
                    q = lim.rotation_difference(fa)
                    Rh[s] = q.to_matrix() @ Rh[s]
                    self.hand_rot[s].rotation_euler = Rh[s].to_euler("XYZ", self.hand_rot[s].rotation_euler)
                    hit = True
            # Alátámasztó eszköz (pad, ülés, háttámla, lábtartó) ne hatoljon a testbe:
            # törzs/comb átfedésnél a medence, lábfej átfedésnél a lábfej-cél tolódik az eszköz normálisa mentén.
            rdir, fdir = Vector(), {"L": Vector(), "R": Vector()}
            for o in eq:
                tr = self._mesh_tree(o)
                if tr is None:
                    continue
                prs = btree.overlap(tr)
                if not prs:
                    continue
                mi = o.matrix_world.inverted()
                nm = o.matrix_world.inverted().transposed().to_3x3()
                seen = set()
                for bi, _ei in prs[:200]:
                    if bi in seen:
                        continue
                    seen.add(bi)
                    g, c, _bn = self._bt_faces[bi]
                    ok, loc, n, _i = o.closest_point_on_mesh(mi @ c)
                    if not ok:
                        continue
                    n = (nm @ n).normalized()
                    if g.startswith(("foot", "toe", "lowerleg02")):
                        fdir[g[-1]] += n
                    elif g.startswith(self.TRUNK_GROUPS):
                        rdir += n
            if rdir.length > 1e-6 and rbias.length < 0.28:
                rbias += rdir.normalized() * 0.016
                hit = True
            for s in ("L", "R"):
                if fdir[s].length > 1e-6 and fpush[s].length < 0.16:
                    fpush[s] += fdir[s].normalized() * 0.012
                    hit = True
            for key, ms in groups:
                dirs = Vector()
                for m in ms:
                    tr = self._mesh_tree(m, inflate=0.008)
                    prs = btree.overlap(tr) if tr is not None else []
                    if not prs:
                        continue
                    # a tényleges átfedési zóna testfelszíni normálisainak átlaga (nem a súly középpontja)
                    for bi in {p[0] for p in prs}:
                        dirs += self._bt_faces[bi][2]
                if dirs.length > 1e-6:
                    hit = True
                    step = dirs.normalized() * 0.015
                    if key[0] == "hand":
                        push[key[1]] += step
                    else:
                        if len([1 for o in held_grips.values() if o is key[1]]) == 2:
                            step.x = 0.0
                        hpush[key[1]] += step
            if os.environ.get("TP_DEBUG"):
                print(f"[SOLVE f={self.scn.frame_current} it={_it}] hit={hit} rbias={tuple(round(x,3) for x in rbias)} "
                      f"push={ {k: tuple(round(x,3) for x in v) for k, v in push.items()} } "
                      f"hpush={ {o.name: tuple(round(x,3) for x in v) for o, v in hpush.items()} } "
                      f"fpush={ {k: tuple(round(x,3) for x in v) for k, v in fpush.items()} } fixed={fixed}")
            if not hit:
                break
        bpy.context.view_layer.update()
        self._log_solve(root_m, grips, feet_intent)
        self._applied["root"] = pb_root.matrix.copy()
        for s in ("L", "R"):
            self._applied[("grip", s)] = self.hand_t[s].location.copy()
            self._applied[("foot", s)] = self.foot_t[s].location.copy()
        for ob in held:
            self._applied[("held", ob.name)] = ob.location.copy()
        for ob in att_free:
            self._applied[("att", ob.name)] = ob.location.copy()

    def _body_tree(self):
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.body.evaluated_get(dg)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(self.body.matrix_world)
        bm.verts.ensure_lookup_table()
        lay = bm.faces.layers.int.new("tp_v")
        for fc in bm.faces:
            fc[lay] = fc.verts[0].index
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in self.hand_vidx if i < len(bm.verts)], context="VERTS")
        bm.faces.ensure_lookup_table()
        tree = BVHTree.FromBMesh(bm)
        self._bt_faces = [(self.vgroup.get(fc[lay], "-"), fc.calc_center_median().copy(), fc.normal.copy())
                          for fc in bm.faces]
        bm.free()
        ev.to_mesh_clear()
        return tree

    @staticmethod
    def _mesh_tree(ob, inflate=0.0):
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(ob.matrix_world)
        if inflate > 0.0 and bm.verts:
            c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
            for v in bm.verts:
                d = v.co - c
                if d.length > 1e-9:
                    v.co = c + d * (1.0 + inflate / d.length)
        tree = BVHTree.FromBMesh(bm) if bm.faces else None
        bm.free()
        ev.to_mesh_clear()
        return tree

    def _solve_reach(self, root_m, base, wrist, feet, fixed, held, held_pos, held_grips, Rh, rbias=None):
        pb_root = self.arm.pose.bones["root"]
        tgt0 = {("hand", s): wrist[s] for s in ("L", "R")}
        tgt0.update({("foot", s): feet[s] for s in ("L", "R")})
        r = {k: self.reach[k] * self.REACH_MARGIN for k in self.reach}

        def apply_root(tv):
            pb_root.matrix = self.aw.inverted() @ Matrix.Translation(tv) @ self.aw @ root_m

        floor_tz = None
        foot_lift = {"L": 0.0, "R": 0.0}
        hand_lift = {"L": 0.0, "R": 0.0}
        for _outer in range(5):
            tgt = {k: v.copy() for k, v in tgt0.items()}
            for s in ("L", "R"):
                tgt[("foot", s)].z += foot_lift[s]
                tgt[("hand", s)].z += hand_lift[s]
            # 1) Rögzített végtagok: a medence (root) eltolása, hogy minden rögzített cél elérhető legyen.
            t = rbias.copy() if rbias is not None else Vector()
            for _ in range(80):
                moved = False
                for k, fx in fixed.items():
                    if not fx:
                        continue
                    d = tgt[k] - (base[k] + t)
                    if d.length > r[k] + 1e-5:
                        t += d.normalized() * (d.length - r[k])
                        moved = True
                if floor_tz is not None and t.z < floor_tz:
                    t.z = floor_tz
                    moved = True
                if not moved:
                    break
            # 2) Kézben tartott szabad súly (rúd): a súly a kezekkel együtt a hatótávon belülre kerül.
            for ob in held:
                sides = [s for s, o in held_grips.items() if o is ob and not fixed[("hand", s)]]
                # testhez kötött kézben tartott súly (attach): a medence-eltolással együtt indul
                shift = t.copy() if ob in self.attached else Vector()
                for _ in range(60):
                    moved = False
                    for s in sides:
                        k = ("hand", s)
                        d = (tgt[k] + shift) - (base[k] + t)
                        if d.length > r[k]:
                            shift -= d.normalized() * (d.length - r[k])
                            moved = True
                    if not moved:
                        break
                if len(sides) == 2:
                    shift.x = 0.0
                ob.location = held_pos[ob] + shift
                for s in sides:
                    tgt[("hand", s)] = tgt[("hand", s)] + shift
            # 3) Szabad végtag (levegőben lévő kéz/láb, kézben tartott kézisúlyzó): hatótávon belülre.
            for k, fx in fixed.items():
                if fx or (k[0] == "hand" and held_grips.get(k[1]) is not None):
                    continue
                d = tgt[k] - (base[k] + t)
                if d.length > r[k]:
                    tgt[k] = base[k] + t + d.normalized() * r[k]
            for s in ("L", "R"):
                self.hand_t[s].location = tgt[("hand", s)]
                self.hand_rot[s].location = tgt[("hand", s)] + Rh[s] @ self.palm_off[s]
                self.foot_t[s].location = tgt[("foot", s)]
            apply_root(t)
            for ob, p0 in getattr(self, "_att_pos0", {}).items():
                ob.location = p0 + t
            # 4) Padló: test (kéz és lábfej nélkül) a padló fölé a medence emelésével; lábfej a cél emelésével.
            zb, zf, zh = self._eval_floor()
            ok = True
            for s in ("L", "R"):
                if zh[s] < self.FLOOR_CLEAR:
                    hand_lift[s] += self.FLOOR_CLEAR - zh[s] + 0.002
                    ok = False
            if zb < self.FLOOR_CLEAR:
                floor_tz = t.z + (self.FLOOR_CLEAR - zb) + 0.002
                ok = False
            for s in ("L", "R"):
                if zf[s] < self.FLOOR_CLEAR:
                    foot_lift[s] += self.FLOOR_CLEAR - zf[s] + 0.002
                    ok = False
            if ok:
                break

    def _eval_floor(self):
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.body.evaluated_get(dg)
        me = ev.to_mesh()
        n = len(me.vertices)
        co = np.empty(n * 3, dtype=np.float64)
        me.vertices.foreach_get("co", co)
        ev.to_mesh_clear()
        co = co.reshape(n, 3)
        mw = np.array(self.body.matrix_world, dtype=np.float64)
        z = co @ mw[2, :3] + mw[2, 3]
        if self._idx is None or len(self._idx["body"]) + sum(len(v) for k, v in self._idx.items() if k != "body") != n:
            hand = {"L": [], "R": []}
            foot = {"L": [], "R": []}
            body = []
            for i in range(n):
                fs = self.foot_vside.get(i)
                if fs:
                    foot[fs].append(i)
                elif i in self.hand_vidx:
                    hand[self.hand_vside[i]].append(i)
                else:
                    body.append(i)
            self._idx = {"body": np.array(body), "fL": np.array(foot["L"]), "fR": np.array(foot["R"]),
                         "hL": np.array(hand["L"]), "hR": np.array(hand["R"])}
        I = self._idx

        def mn(k):
            return float(z[I[k]].min()) if len(I[k]) else 9.0

        return mn("body"), {"L": mn("fL"), "R": mn("fR")}, {"L": mn("hL"), "R": mn("hR")}

    def frame_problems(self):
        """Gyors önellenőrzés egy kockán: kontaktus-hiba, padló, kézben tartott súly a testben."""
        bpy.context.view_layer.update()
        for s in ("L", "R"):
            for tip, ct in (("lowerarm02", self.hand_t[s]), ("lowerleg02", self.foot_t[s])):
                if (self.aw @ self.arm.pose.bones[f"{tip}.{s}"].tail - ct.matrix_world.to_translation()).length > 0.012:
                    return True
        zb, zf, zh = self._eval_floor()
        if min([zb] + list(zf.values()) + list(zh.values())) < 0.0:
            return True
        ws = []
        for s in ("L", "R"):
            ws += [o for o in self.hand_rot[s].children_recursive if o.type == "MESH"]
        for ob in self.held:
            ws += [o for o in [ob] + list(ob.children_recursive) if o.type == "MESH"]
        bt = self._body_tree()
        for m in ws:
            tr = self._mesh_tree(m)
            if tr is not None and bt.overlap(tr):
                return True
        for o in self._eq_meshes(self.held):
            tr = self._mesh_tree(o)
            if tr is None:
                continue
            for bi, _ei in bt.overlap(tr):
                if self._bt_faces[bi][0].startswith(self.PUSH_GROUPS):
                    return True
        return False

    def refine_inbetweens(self, passes=5, budget=40):
        """A sablon kulcskockái közti (interpolált) kockákon is ellenőriz; hiba esetén korrekciós kulcsot tesz."""
        scn = self.scn
        self._refining = True
        for _p in range(passes):
            added = 0
            for f in range(scn.frame_start, scn.frame_end + 1):
                if added >= budget:
                    break
                scn.frame_set(f)
                if not self.frame_problems():
                    continue
                for s in ("L", "R"):
                    self.hand_t[s].location = self.hand_rot[s].location.copy()
                self._applied.clear()
                self._intent.clear()
                self.keyframe_all(f, self.held)
                if f == scn.frame_start:
                    self._copy_loop_key(scn.frame_end + 1, self.held)
                added += 1
                print(f"[REFINE] pass={_p} frame={f}")
            self.smooth_fcurves(self.held)
            if not added:
                break
        self._refining = False
        scn.frame_set(scn.frame_start)

    def _quat_continuity(self, frame):
        """Kvaternió-előjel igazítása a meglévő görbéhez (q és -q azonos forgás, de az interpoláció nem)."""
        ad = self.arm.animation_data
        if not ad or not ad.action:
            return
        fcs = {}
        for fc in ad.action.fcurves:
            if fc.data_path.endswith(".rotation_quaternion"):
                fcs.setdefault(fc.data_path, {})[fc.array_index] = fc
        for pb in self.arm.pose.bones:
            d = fcs.get(f'pose.bones["{pb.name}"].rotation_quaternion')
            if not d or len(d) < 4:
                continue
            prev = Quaternion([d[i].evaluate(frame) for i in range(4)])
            q = pb.rotation_quaternion.copy()
            if prev.dot(q) < 0.0:
                pb.rotation_quaternion = -q

    def _euler_continuity(self, frame, extra_objects=()):
        """Euler-szög igazítása a meglévő görbéhez (a to_euler() ±π-nél ugorhat; két kulcs közt a kézforgatás
        és a kézhez kötött súly így nem tekeredik át a rövidebb út helyett)."""
        for ob in (list(self.hand_t.values()) + list(self.hand_rot.values()) + list(self.foot_t.values())
                   + list(extra_objects)):
            ad = ob.animation_data if ob else None
            if not ad or not ad.action:
                continue
            fcs = {fc.array_index: fc for fc in ad.action.fcurves if fc.data_path == "rotation_euler"}
            if len(fcs) < 3 or not any(kp.co[0] < frame - 0.5 for kp in fcs[0].keyframe_points):
                continue
            prev = Euler([fcs[i].evaluate(frame) for i in range(3)], ob.rotation_euler.order)
            ob.rotation_euler = ob.rotation_euler.to_matrix().to_euler(ob.rotation_euler.order, prev)

    def _loop_objects(self, extra_objects=()):
        return ([self.arm] + list(self.hand_t.values()) + list(self.hand_rot.values()) + list(self.foot_t.values())
                + list(self.pole.values()) + list(self.held) + list(extra_objects))

    def _copy_loop_key(self, frame, extra_objects=()):
        """Hurokzárás: a frame_end+1 kulcs pontosan a kezdőkocka értékeit kapja (nincs új megoldás)."""
        f0 = self.scn.frame_start
        for ob in self._loop_objects(extra_objects):
            ad = ob.animation_data if ob else None
            if not ad or not ad.action:
                continue
            for fc in ad.action.fcurves:
                v = fc.evaluate(f0)
                if fc.data_path.endswith("rotation_euler"):
                    # Forgó kellék (hajtókar, pedál): a kezdőszög +2πn alakja, amely a megelőző kulcshoz
                    # legközelebb esik – különben az utolsó intervallum ~330°-ot visszafelé tekerne.
                    prev = [tuple(kp.co) for kp in fc.keyframe_points if kp.co[0] < frame - 0.5]
                    if prev:
                        v += 2.0 * math.pi * round((max(prev)[1] - v) / (2.0 * math.pi))
                fc.keyframe_points.insert(frame, v, options={"FAST"})
            for fc in ad.action.fcurves:
                fc.update()

    def keyframe_all(self, frame, extra_objects=(), solve=True):
        if frame == self.scn.frame_end + 1 and frame > self.scn.frame_start:
            self._copy_loop_key(frame, extra_objects)
            return
        if solve:
            self.solve_frame(extra_objects)
        self._quat_continuity(frame)
        self._euler_continuity(frame, extra_objects)
        for pb in self.arm.pose.bones:
            if pb.name.startswith("finger"):
                continue
            pb.keyframe_insert("rotation_quaternion", frame=frame)
            pb.keyframe_insert("location", frame=frame)

        for ob in (
            list(self.hand_t.values())
            + list(self.hand_rot.values())
            + list(self.foot_t.values())
            + list(self.pole.values())
            + list(extra_objects)
        ):
            ob.keyframe_insert("location", frame=frame)
            ob.keyframe_insert("rotation_euler", frame=frame)

    def smooth_fcurves(self, extra_objects=()):
        objs = (
            [self.arm]
            + list(self.hand_t.values())
            + list(self.hand_rot.values())
            + list(self.foot_t.values())
            + list(self.pole.values())
            + list(extra_objects)
        )
        for ob in objs:
            if ob and ob.animation_data and ob.animation_data.action:
                for fc in ob.animation_data.action.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "BEZIER"
                        kp.easing = "AUTO"
                        kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"

    def setup_camera(self, default_loc=(2.85, -2.25, 1.35), default_aim=(0.0, 0.0, 0.85), default_lens=45):
        cam_d = bpy.data.cameras.new("Camera")
        cam_d.lens = float(self.spec.get("lens", default_lens))
        cam = bpy.data.objects.new("Camera", cam_d)
        self.col["camera"].objects.link(cam)
        self.scn.camera = cam
        cam.location = Vector(self.spec.get("cam_loc", default_loc))
        aim = Vector(self.spec.get("cam_aim", default_aim))
        cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
        return cam
