"""Közös Blender 4.3.2 rig-, stúdió-, IK- és kulcskocka-segédek a TrainPilot Exercise Labhoz.

Nem módosítja a meglévő scripts/tp_character.py és scripts/tp_studio.py fájlokat;
azokat használja és egészíti ki a 140 gyakorlatos gyártási csővezetékhez.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

SCRIPTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts"))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)
import tp_studio  # noqa: E402


def prepare_scene(studio_src, res=(784, 576), fps=24, frames=96, samples=48):
    scn = bpy.context.scene
    arm = bpy.data.objects["TP_Athlete"]
    body = bpy.data.objects["TP_Body"]
    eyes = bpy.data.objects["TP_Eyes"]
    for ob in list(scn.collection.objects):
        scn.collection.objects.unlink(ob)
    col = {n: tp_studio.collection(scn, n) for n in ("athlete", "equipment", "contacts", "camera", "lights")}
    for ob in (arm, body, eyes):
        col["athlete"].objects.link(ob)

    if studio_src and studio_src != "NONE" and os.path.isfile(studio_src):
        _, world = tp_studio.append_from(studio_src, tp_studio.STUDIO_OBJECTS, col["lights"])
        if world:
            scn.world = world
    else:
        _setup_fallback_studio(scn, col)

    tp_studio.setup_render(scn, res=tuple(res), fps=fps, samples=samples)
    scn.frame_start = 1
    scn.frame_end = frames
    scn.render.fps = fps
    for b in arm.pose.bones:
        b.rotation_mode = "QUATERNION"
    return scn, arm, body, col


def _setup_fallback_studio(scn, col):
    world = bpy.data.worlds.new("Stúdió")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.15, 0.17, 1.0)
        bg.inputs["Strength"].default_value = 0.8
    scn.world = world
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.name = "Stúdiópadló"
    for c in fl.users_collection:
        c.objects.unlink(fl)
    col["lights"].objects.link(fl)
    for idx, (loc, energy, sz) in enumerate([
        ((2.8, -3.2, 3.3), 260.0, 2.8),
        ((-2.6, -2.4, 2.7), 150.0, 2.4),
        ((0.0, 3.0, 3.1), 180.0, 2.8),
    ]):
        ld = bpy.data.lights.new(f"Area.{idx:03d}" if idx else "Area", "AREA")
        ld.energy = energy
        ld.size = sz
        lo = bpy.data.objects.new(ld.name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0.8)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col["lights"].objects.link(lo)


def make_empty(col, name, loc, parent=None, size=0.035):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "SPHERE"
    e.empty_display_size = size
    col["contacts"].objects.link(e)
    if parent:
        e.parent = parent
    e.location = loc
    return e


def spine_chain(arm):
    chain = []
    b = arm.data.bones.get("neck01")
    if b:
        cur = b.parent
        while cur and cur.name != "root":
            chain.append(cur.name)
            cur = cur.parent
    chain.reverse()
    return chain


def signed_angle(u, v, normal):
    a = u.angle(v)
    if u.cross(v).angle(normal) < 1.0:
        a = -a
    return a


def rest_pole_angle(arm, base, tip, pole_dir):
    bb, tb = arm.data.bones[base], arm.data.bones[tip]
    head, tail, end = bb.head_local, bb.tail_local, tb.tail_local
    pole_loc = (head + end) / 2.0 + pole_dir
    pole_normal = (end - head).cross(pole_loc - head)
    projected = pole_normal.cross(tail - head)
    x_axis = bb.matrix_local.to_3x3() @ Vector((1, 0, 0))
    return signed_angle(x_axis, projected, tail - head)


def add_ik(arm, bone, base, target, pole_t, chain, pole_dir):
    pb = arm.pose.bones[bone]
    c = pb.constraints.new("IK")
    c.target = target
    c.pole_target = pole_t
    c.pole_angle = rest_pole_angle(arm, base, bone, pole_dir)
    c.chain_count = chain
    c.use_tail = True
    c.iterations = 500
    return c


def rotate_world(arm, pb, axis, angle_deg):
    aw = arm.matrix_world
    bpy.context.view_layer.update()
    m = aw.inverted() @ (aw @ pb.matrix)
    loc = m.to_translation()
    if isinstance(axis, str):
        rot = Matrix.Rotation(math.radians(angle_deg), 4, axis)
    else:
        rot = Matrix.Rotation(math.radians(angle_deg), 4, axis.normalized())
    pb.matrix = Matrix.Translation(loc) @ rot @ Matrix.Translation(-loc) @ m
    bpy.context.view_layer.update()


def curl_fingers(arm, side, deg=64.0, thumb=36.0):
    for f in range(1, 6):
        for j in range(1, 4):
            n = f"finger{f}-{j}.{side}"
            if n in arm.pose.bones:
                b = arm.pose.bones[n]
                b.rotation_mode = "XYZ"
                b.rotation_euler = (math.radians(thumb if f == 1 else deg), 0.0, 0.0)


def setup_limb_ik(arm, col, hand_targets, hand_rots, foot_targets, foot_rots, elbow_poles=None, knee_poles=None):
    elbow_poles = elbow_poles or {}
    knee_poles = knee_poles or {}
    pole = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        ep_loc = elbow_poles.get(s, (sx * 0.35, 0.65, 1.0))
        kp_loc = knee_poles.get(s, (sx * 0.22, -0.85, 0.45))
        pole[f"elbow.{s}"] = make_empty(col, f"CT_Pole.elbow.{s}", ep_loc)
        pole[f"knee.{s}"] = make_empty(col, f"CT_Pole.knee.{s}", kp_loc)
        add_ik(arm, f"lowerarm02.{s}", f"upperarm01.{s}", hand_targets[s], pole[f"elbow.{s}"], 4, Vector((sx * 0.15, 0.6, 0)))
        add_ik(arm, f"lowerleg02.{s}", f"upperleg01.{s}", foot_targets[s], pole[f"knee.{s}"], 4, Vector((sx * 0.08, -0.6, 0)))
        cw = arm.pose.bones[f"wrist.{s}"].constraints.new("COPY_ROTATION")
        cw.target = hand_rots[s]
        cf = arm.pose.bones[f"foot.{s}"].constraints.new("COPY_ROTATION")
        cf.target = foot_rots[s]
    return pole


def wrist_rot_for_frame(arm, side, finger_dir, thumb_dir):
    """Kiszámítja a wrist.<side> célpont rotációját kívánt ujj- és hüvelykujj-irányra."""
    wb = arm.data.bones[f"wrist.{side}"]
    hy = (arm.data.bones[f"finger3-1.{side}"].head_local - wb.head_local).normalized()
    th = arm.data.bones[f"finger2-1.{side}"].head_local - arm.data.bones[f"finger5-1.{side}"].head_local
    th = (th - hy * th.dot(hy)).normalized()
    rest_h = Matrix((hy, th, hy.cross(th))).transposed()
    f_d = Vector(finger_dir).normalized()
    t_d = (Vector(thumb_dir) - f_d * Vector(thumb_dir).dot(f_d)).normalized()
    des_h = Matrix((f_d, t_d, f_d.cross(t_d))).transposed()
    return ((des_h @ rest_h.inverted()).to_4x4() @ wb.matrix_local).to_euler()


def reset_pose_root(arm, hip_loc, pitch_deg=0.0, yaw_deg=0.0, roll_deg=0.0):
    aw = arm.matrix_world
    rest_root = aw @ arm.data.bones["root"].matrix_local
    for b in arm.pose.bones:
        if not b.name.startswith("finger"):
            b.rotation_quaternion = Quaternion()
            b.location = Vector()
    bpy.context.view_layer.update()
    rot_m = Euler((math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
    m = Matrix.Translation(Vector(hip_loc)) @ rot_m @ Matrix.Translation(-rest_root.to_translation()) @ rest_root
    arm.pose.bones["root"].matrix = aw.inverted() @ m
    bpy.context.view_layer.update()


def pose_spine(arm, pitch_deg=0.0, yaw_deg=0.0, roll_deg=0.0, head_pitch_deg=0.0):
    chain = spine_chain(arm)
    n = max(len(chain), 1)
    for bname in chain:
        pb = arm.pose.bones[bname]
        if abs(pitch_deg) > 1e-4:
            rotate_world(arm, pb, "X", pitch_deg / n)
        if abs(roll_deg) > 1e-4:
            rotate_world(arm, pb, "Y", roll_deg / n)
        if abs(yaw_deg) > 1e-4:
            rotate_world(arm, pb, "Z", yaw_deg / n)
    if abs(head_pitch_deg) > 1e-4:
        for hn, w in (("neck01", 0.55), ("head", 0.45)):
            if hn in arm.pose.bones:
                rotate_world(arm, arm.pose.bones[hn], "X", head_pitch_deg * w)


def key_arm_pose(arm, frame):
    for b in arm.pose.bones:
        if b.name.startswith("finger"):
            continue
        b.keyframe_insert("rotation_quaternion", frame=frame)
        b.keyframe_insert("location", frame=frame)


def key_objects(objs, frame, loc=True, rot=True):
    for ob in objs:
        if ob is None:
            continue
        if loc:
            ob.keyframe_insert("location", frame=frame)
        if rot:
            ob.keyframe_insert("rotation_euler", frame=frame)


def smooth_curves(objs, linear_objs=()):
    lin_set = set(linear_objs)
    for ob in objs:
        if ob and ob.animation_data and ob.animation_data.action:
            is_lin = ob in lin_set
            for fc in ob.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    if is_lin:
                        kp.interpolation = "LINEAR"
                    else:
                        kp.interpolation = "BEZIER"
                        kp.easing = "AUTO"
                        kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def setup_camera(scn, col, cam_loc, cam_aim, lens_mm=44):
    cam_d = bpy.data.cameras.new("Camera")
    cam_d.lens = lens_mm
    cam = bpy.data.objects.new("Camera", cam_d)
    col["camera"].objects.link(cam)
    scn.camera = cam
    cam.location = Vector(cam_loc)
    cam.rotation_euler = (Vector(cam_aim) - cam.location).to_track_quat("-Z", "Y").to_euler()
    return cam


def save_scene(scn, ex_id, params, out_path):
    scn["tp_exercise_id"] = ex_id
    scn["tp_params"] = json.dumps(params, ensure_ascii=False)
    scn.frame_set(1)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
