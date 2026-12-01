"""P2 reverse-crunch – Fordított hasprés (B jelölt, Blender 4.3.2).

blender -b docs/design/468/video/pilot/shared/character.blend \
  --python docs/design/468/video/pilot/reverse-crunch/build_scene.py -- \
  <studio_or_old_tbar.blend|NONE> <out_scene.blend> [spec.json]
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SHARED_SCRIPTS = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "scripts"))
if SHARED_SCRIPTS not in sys.path:
    sys.path.insert(0, SHARED_SCRIPTS)
import tp_studio  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STUDIO_SRC = argv[0] if len(argv) > 0 else "NONE"
OUT = argv[1] if len(argv) > 1 else os.path.join(SCRIPT_DIR, "blender", "scene.blend")
SPEC_PATH = argv[2] if len(argv) > 2 else os.path.join(SCRIPT_DIR, "spec.json")
SPEC = json.load(open(SPEC_PATH, encoding="utf-8"))
P = SPEC["params"]

scn = bpy.context.scene
arm = bpy.data.objects["TP_Athlete"]
body = bpy.data.objects["TP_Body"]
eyes = bpy.data.objects["TP_Eyes"]
for ob in list(scn.collection.objects):
    scn.collection.objects.unlink(ob)

col = {n: tp_studio.collection(scn, n) for n in ("athlete", "equipment", "contacts", "camera", "lights")}
for ob in (arm, body, eyes):
    col["athlete"].objects.link(ob)


def setup_fallback_studio():
    world = bpy.data.worlds.new("Stúdió")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.15, 0.17, 1.0)
        bg.inputs["Strength"].default_value = 0.8
    scn.world = world
    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.name = "Stúdiópadló"
    for c in fl.users_collection:
        c.objects.unlink(fl)
    col["lights"].objects.link(fl)
    for idx, (loc, energy, sz) in enumerate([
        ((2.6, -2.2, 2.6), 240.0, 2.5),
        ((-2.4, -1.8, 2.4), 140.0, 2.2),
        ((0.0, 2.5, 2.8), 160.0, 2.8),
    ]):
        ld = bpy.data.lights.new(f"Area.{idx:03d}" if idx else "Area", "AREA")
        ld.energy = energy
        ld.size = sz
        lo = bpy.data.objects.new(ld.name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0.3)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col["lights"].objects.link(lo)


if STUDIO_SRC and STUDIO_SRC != "NONE" and os.path.isfile(STUDIO_SRC):
    _, world = tp_studio.append_from(STUDIO_SRC, tp_studio.STUDIO_OBJECTS, col["lights"])
    if world:
        scn.world = world
else:
    setup_fallback_studio()

out_spec = SPEC["output_spec"]
tp_studio.setup_render(scn, res=(out_spec["width"], out_spec["height"]), fps=P["fps"], samples=SPEC.get("samples", 48))
scn.frame_start, scn.frame_end = 1, P["frames"]
scn.render.fps = P["fps"]

bones = arm.data.bones
aw = arm.matrix_world


def pbm(name):
    return arm.pose.bones[name]


def empty(name, loc, parent=None, size=0.035):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "SPHERE"
    e.empty_display_size = size
    col["contacts"].objects.link(e)
    if parent:
        e.parent = parent
    e.location = loc
    return e


def spine_chain():
    chain = []
    b = bones.get("neck01")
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


def rest_pole_angle(base, tip, pole_dir):
    bb, tb = bones[base], bones[tip]
    head, tail, end = bb.head_local, bb.tail_local, tb.tail_local
    pole_loc = (head + end) / 2.0 + pole_dir
    pole_normal = (end - head).cross(pole_loc - head)
    projected = pole_normal.cross(tail - head)
    x_axis = bb.matrix_local.to_3x3() @ Vector((1, 0, 0))
    return signed_angle(x_axis, projected, tail - head)


def add_ik(bone, base, target, pole_t, chain, pole_dir):
    pb = pbm(bone)
    c = pb.constraints.new("IK")
    c.target = target
    c.pole_target = pole_t
    c.pole_angle = rest_pole_angle(base, bone, pole_dir)
    c.chain_count = chain
    c.use_tail = True
    c.iterations = 500
    return c


def rotate_world(pb, axis, angle_deg):
    bpy.context.view_layer.update()
    m = aw.inverted() @ (aw @ pb.matrix)
    loc = m.to_translation()
    rot = Matrix.Rotation(math.radians(angle_deg), 4, axis)
    pb.matrix = Matrix.Translation(loc) @ rot @ Matrix.Translation(-loc) @ m
    bpy.context.view_layer.update()


for b in arm.pose.bones:
    b.rotation_mode = "QUATERNION"

SPINE = spine_chain()
rest_root = aw @ bones["root"].matrix_local
thigh_len = bones["upperleg01.L"].length + bones["upperleg02.L"].length
shin_len = bones["lowerleg01.L"].length + bones["lowerleg02.L"].length

hand_t, hand_rot, foot_t, pole = {}, {}, {}, {}
for s, sx in (("L", 1.0), ("R", -1.0)):
    # Kezek a test mellett stabilan a padlón támaszkodnak (tenyér lefelé)
    hand_t[s] = empty(f"CT_Hand.{s}", (sx * P["hand_floor_x"], P["hand_floor_y"], 0.032))
    hand_rot[s] = empty(f"CT_HandRot.{s}", (sx * P["hand_floor_x"], P["hand_floor_y"], 0.032), size=0.025)
    hand_rot[s].rotation_euler = Euler((math.radians(-85.0), 0.0, math.radians(sx * 12.0)))
    pole[f"elbow.{s}"] = empty(f"CT_Pole.elbow.{s}", (sx * 0.45, 0.35, -0.45))
    add_ik(f"lowerarm02.{s}", f"upperarm01.{s}", hand_t[s], pole[f"elbow.{s}"], 4, Vector((sx * 0.15, 0.6, 0)))
    pbm(f"wrist.{s}").constraints.new("COPY_ROTATION").target = hand_rot[s]

    foot_t[s] = empty(f"CT_Foot.{s}", (sx * P["feet_x"], -0.35, 0.55))
    pole[f"knee.{s}"] = empty(f"CT_Pole.knee.{s}", (sx * P["feet_x"], 0.25, 1.25))
    add_ik(f"lowerleg02.{s}", f"upperleg01.{s}", foot_t[s], pole[f"knee.{s}"], 4, Vector((sx * 0.08, -0.6, 0)))
    pbm(f"foot.{s}").constraints.new("COPY_ROTATION").target = foot_t[s]


def set_supine_pose(curl_frac):
    for b in arm.pose.bones:
        if not b.name.startswith("finger"):
            b.rotation_quaternion = Quaternion()
            b.location = Vector()
    bpy.context.view_layer.update()

    hip_pos = Vector(P["hip_start_loc"]) + Vector(P["hip_peak_lift"]) * curl_frac
    pelvis_deg = P["pelvis_start_deg"] + (P["pelvis_peak_curl_deg"] - P["pelvis_start_deg"]) * curl_frac
    m = (
        Matrix.Translation(hip_pos)
        @ Matrix.Rotation(math.radians(pelvis_deg), 4, "X")
        @ Matrix.Translation(-rest_root.to_translation())
        @ rest_root
    )
    pbm("root").matrix = aw.inverted() @ m
    bpy.context.view_layer.update()

    # Gerinc kompenzáció + alsó-has felgördítés: a felső hát a padlón marad, csak az alsó medence gördül!
    # A pelvis_deg=-90 -> -122 (-32° változás) ellensúlyozása a középső/felső gerincen (+28° visszahajlítás a padlóra)
    if SPINE:
        comp_per_bone = ((P["pelvis_start_deg"] - pelvis_deg) * 0.88) / len(SPINE)
        for bn in SPINE:
            rotate_world(pbm(bn), "X", comp_per_bone)

    # Térdek hajlítva (csípő 90°, térd 92°), lábfejek felhúzva a mellkas felé a medencegördítéssel
    th_ang = math.radians(P["thigh_start_deg"] + (P["thigh_peak_deg"] - P["thigh_start_deg"]) * curl_frac)
    sh_ang = th_ang + math.radians(P["knee_bend_deg"])
    for s, sx in (("L", 1.0), ("R", -1.0)):
        hip_j = aw @ pbm(f"upperleg01.{s}").head
        # Comb iránya: függőleges +Z és enyhén +Y (mellkas felé)
        thigh_dir = Vector((0.0, math.sin(th_ang), math.cos(th_ang))).normalized()
        knee_w = hip_j + thigh_dir * thigh_len
        shin_dir = Vector((0.0, -math.sin(sh_ang), math.cos(sh_ang))).normalized()
        ankle_w = knee_w + shin_dir * shin_len
        foot_t[s].location = ankle_w
        foot_t[s].rotation_euler = Euler((math.radians(15.0) + sh_ang, 0.0, 0.0))
        pole[f"knee.{s}"].location = knee_w + Vector((0.0, 0.25, 0.50))


def key_all(frame):
    for s in "LR":
        foot_t[s].keyframe_insert("location", frame=frame)
        foot_t[s].keyframe_insert("rotation_euler", frame=frame)
        pole[f"knee.{s}"].keyframe_insert("location", frame=frame)
    for b in arm.pose.bones:
        if b.name.startswith("finger"):
            continue
        b.keyframe_insert("rotation_quaternion", frame=frame)
        b.keyframe_insert("location", frame=frame)


for frame, phase in P["phases"]:
    scn.frame_set(frame)
    set_supine_pose(1.0 if phase == "peak" else 0.0)
    key_all(frame)

for ob in [arm, *foot_t.values(), *pole.values()]:
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.easing = "AUTO"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"

cam_cfg = SPEC["camera"]
cam_d = bpy.data.cameras.new("Camera")
cam_d.lens = cam_cfg["lens_mm"]
cam = bpy.data.objects.new("Camera", cam_d)
col["camera"].objects.link(cam)
scn.camera = cam
cam.location = Vector(cam_cfg["location"])
cam.rotation_euler = (Vector(cam_cfg["aim"]) - cam.location).to_track_quat("-Z", "Y").to_euler()

scn["tp_exercise_id"] = SPEC["exercise_id"]
scn["tp_params"] = json.dumps(P)
scn.frame_set(1)
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("TP_SCENE_OK", SPEC["exercise_id"], "frames", P["frames"])
