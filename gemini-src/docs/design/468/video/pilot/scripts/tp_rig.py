"""TrainPilot #468 – Közös karakter-rig, IK, fogásorientáció és fázis-kulcskockázó.

Használat: a build_exercise_scene.py és a tp_templates.py modulok hívják.
Kompatibilis a shared/character.blend (TP_Athlete, 163 csont, 1.80 m) és
shared/studio.blend (Stúdió világ, Stúdiópadló, 3 Area fény) jelenetekkel.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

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

    def keyframe_all(self, frame, extra_objects=()):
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
