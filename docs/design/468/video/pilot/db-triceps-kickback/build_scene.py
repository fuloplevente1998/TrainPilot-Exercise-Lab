"""P2 db-triceps-kickback – Tricepsznyújtás hátrafelé (B jelölt, Blender 4.3.2).

blender -b docs/design/468/video/pilot/shared/character.blend \
  --python docs/design/468/video/pilot/db-triceps-kickback/build_scene.py -- \
  <studio_or_old_tbar.blend|NONE> <out_scene.blend> [spec.json]
"""
import json
import math
import os
import sys

import bpy
import bmesh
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
        ((-2.8, -2.5, 3.2), 260.0, 2.5),
        ((2.4, -2.2, 2.6), 140.0, 2.2),
        ((0.0, 2.8, 3.0), 180.0, 2.8),
    ]):
        ld = bpy.data.lights.new(f"Area.{idx:03d}" if idx else "Area", "AREA")
        ld.energy = energy
        ld.size = sz
        lo = bpy.data.objects.new(ld.name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0.8)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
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


def make_mat(name, rgb, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m


steel = make_mat("EQ_Steel", (0.58, 0.60, 0.62), metal=1.0, rough=0.30)
frame_mat = make_mat("EQ_FrameDark", (0.04, 0.042, 0.045), metal=0.4, rough=0.50)
pad_mat = make_mat("EQ_BenchPad", (0.025, 0.027, 0.03), metal=0.0, rough=0.65)
rubber = make_mat("EQ_Rubber", (0.015, 0.016, 0.018), metal=0.0, rough=0.72)

# --- 1. Támaszpad (EQ_Bench) ---
bn = P["bench"]
bm = bmesh.new()


def add_box(bm_obj, cx, cy, cz, sx, sy, sz):
    bmesh.ops.create_cube(
        bm_obj, size=1.0,
        matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)),
    )


pad_cz = bn["top_z"] - bn["pad_thick"] * 0.5
add_box(bm, bn["center_x"], bn["center_y"], pad_cz, bn["width_x"], bn["len_y"], bn["pad_thick"])
bench_me = bpy.data.meshes.new("EQ_Bench")
bm.to_mesh(bench_me)
bm.free()
bench = bpy.data.objects.new("EQ_Bench", bench_me)
bench.data.materials.append(pad_mat)
col["equipment"].objects.link(bench)
bev = bench.modifiers.new("Bevel", "BEVEL")
bev.width, bev.segments = 0.008, 2

bm_fr = bmesh.new()
leg_h = bn["top_z"] - bn["pad_thick"]
add_box(bm_fr, bn["center_x"], bn["center_y"], leg_h - 0.025, 0.05, bn["len_y"] - 0.14, 0.05)
for sy in (-1, 1):
    ly = bn["center_y"] + sy * (bn["len_y"] * 0.5 - 0.12)
    add_box(bm_fr, bn["center_x"], ly, leg_h * 0.5, 0.05, 0.05, leg_h)
    add_box(bm_fr, bn["center_x"], ly, 0.02, 0.38, 0.06, 0.04)
frame_me = bpy.data.meshes.new("EQ_BenchFrame")
bm_fr.to_mesh(frame_me)
bm_fr.free()
bench_frame = bpy.data.objects.new("EQ_BenchFrame", frame_me)
bench_frame.data.materials.append(frame_mat)
col["equipment"].objects.link(bench_frame)

# --- 2. Kézisúlyzó (EQ_Dumbbell) ---
db_cfg = P["dumbbell"]
db_root = bpy.data.objects.new("EQ_Dumbbell", None)
db_root.empty_display_type = "ARROWS"
db_root.empty_display_size = 0.05
col["equipment"].objects.link(db_root)


def make_cyl(name, r, depth, axis="Y", mat=steel, loc=(0, 0, 0), parent=None, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth)
    ob = bpy.context.active_object
    for c in ob.users_collection:
        c.objects.unlink(ob)
    col["equipment"].objects.link(ob)
    ob.name = name
    ob.data.name = name
    if axis == "X":
        ob.data.transform(Matrix.Rotation(math.radians(90), 4, "Y"))
    elif axis == "Y":
        ob.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(mat)
    if parent:
        ob.parent = parent
    ob.location = loc
    return ob


half_h = db_cfg["handle_len"] * 0.5
make_cyl("EQ_DumbbellHandle", db_cfg["handle_r"], db_cfg["handle_len"], axis="Y", mat=steel, parent=db_root)
for end_s, sy in (("F", -1), ("B", 1)):
    make_cyl(
        f"EQ_DumbbellPlate.{end_s}",
        db_cfg["plate_r"], db_cfg["plate_w"],
        axis="Y", mat=rubber,
        loc=(0.0, sy * (half_h + db_cfg["plate_w"] * 0.5), 0.0),
        parent=db_root, verts=40,
    )

# --- 3. Rig és támasz ---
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


def curl_fingers(side, deg, thumb):
    for f in range(1, 6):
        for j in range(1, 4):
            n = f"finger{f}-{j}.{side}"
            if n in arm.pose.bones:
                b = arm.pose.bones[n]
                b.rotation_mode = "XYZ"
                b.rotation_euler = (math.radians(thumb if f == 1 else deg), 0.0, 0.0)


for b in arm.pose.bones:
    b.rotation_mode = "QUATERNION"

ACT = P["active_side"]
SUP = P["support_side"]
rest_root = aw @ bones["root"].matrix_local
hip_loc = Vector(P["hip_loc"])


def set_hinged_torso():
    for b in arm.pose.bones:
        if not b.name.startswith("finger"):
            b.rotation_quaternion = Quaternion()
            b.location = Vector()
    bpy.context.view_layer.update()
    m = (
        Matrix.Translation(hip_loc)
        @ Matrix.Rotation(math.radians(P["hinge_deg"]), 4, "X")
        @ Matrix.Translation(-rest_root.to_translation())
        @ rest_root
    )
    pbm("root").matrix = aw.inverted() @ m
    bpy.context.view_layer.update()
    rotate_world(pbm("neck01"), "X", -P["head_up_deg"] * 0.6)
    rotate_world(pbm("head"), "X", -P["head_up_deg"] * 0.4)


foot_t, pole = {}, {}
ankle_rest_z = (aw @ bones["lowerleg02.L"].tail_local).z
for s, xy, kx in (("L", P["foot_L"], 0.20), ("R", P["foot_R"], -0.20)):
    rest_f = aw @ bones[f"foot.{s}"].matrix_local
    foot_t[s] = empty(f"CT_Foot.{s}", (xy[0], xy[1], ankle_rest_z))
    foot_t[s].rotation_euler = rest_f.to_euler()
    pole[f"knee.{s}"] = empty(f"CT_Pole.knee.{s}", (kx, xy[1] - 0.90, 0.45))
    add_ik(f"lowerleg02.{s}", f"upperleg01.{s}", foot_t[s], pole[f"knee.{s}"], 4, Vector(((1 if s == "L" else -1) * 0.08, -0.6, 0)))
    pbm(f"foot.{s}").constraints.new("COPY_ROTATION").target = foot_t[s]

set_hinged_torso()
bpy.context.view_layer.update()

# Törzs és jobb felkar párhuzamosítása: a felkar hátra (+Y) és kissé kifelé mutat a törzzsel párhuzamosan
sh_act = (aw @ pbm(f"upperarm01.{ACT}").head).copy()
pelvis_c = (aw @ pbm("upperleg01.L").head + aw @ pbm("upperleg01.R").head) / 2.0
sh_c = (aw @ pbm("upperarm01.L").head + aw @ pbm("upperarm01.R").head) / 2.0
trunk_axis = (sh_c - pelvis_c).normalized()  # előre-felfelé a törzs mentén
upper_arm_dir = (-trunk_axis + Vector((-0.06, 0.0, 0.0))).normalized()  # hátrafelé párhuzamos a törzzsel
upper_arm_len = bones[f"upperarm01.{ACT}"].length + bones[f"upperarm02.{ACT}"].length
forearm_len = bones[f"lowerarm01.{ACT}"].length + bones[f"lowerarm02.{ACT}"].length
elbow_world = sh_act + upper_arm_dir * upper_arm_len

# Bal támaszkéz fixen a pad tetején
sup_loc = Vector((bn["center_x"], sh_c.y - 0.10, bn["top_z"] + 0.025))
hand_t, hand_rot = {}, {}
hand_t[SUP] = empty(f"CT_Hand.{SUP}", sup_loc)
hand_rot[SUP] = empty(f"CT_HandRot.{SUP}", sup_loc, size=0.025)
hand_rot[SUP].rotation_euler = Euler((math.radians(82.0), 0.0, 0.0))

# Aktív kéz célpont az EQ_Dumbbell gyermekeként (semleges fogás: tenyér befelé a test felé, hüvelyk előre)
wb = bones[f"wrist.{ACT}"]
hy = (bones[f"finger3-1.{ACT}"].head_local - wb.head_local).normalized()
th = bones[f"finger2-1.{ACT}"].head_local - bones[f"finger5-1.{ACT}"].head_local
th = (th - hy * th.dot(hy)).normalized()
rest_h = Matrix((hy, th, hy.cross(th))).transposed()
# Lokális súlyzótérben: rúd tengelye Y, kéz tengelye -Z (vagy mozgásirány), hüvelyk +Y
des_axis = Vector((0.0, 0.0, -1.0))
des_thumb = Vector((0.0, -1.0, 0.0))
des_h = Matrix((des_axis, des_thumb, des_axis.cross(des_thumb))).transposed()
R_h = des_h @ rest_h.inverted()
hand_t[ACT] = empty(f"CT_Hand.{ACT}", (0.025, 0.0, 0.075), parent=db_root)
hand_rot[ACT] = empty(f"CT_HandRot.{ACT}", (0.025, 0.0, 0.075), parent=db_root, size=0.025)
hand_rot[ACT].rotation_euler = (R_h.to_4x4() @ wb.matrix_local).to_euler()

pole[f"elbow.{ACT}"] = empty(f"CT_Pole.elbow.{ACT}", elbow_world + Vector((-0.05, 0.40, 0.55)))
pole[f"elbow.{SUP}"] = empty(f"CT_Pole.elbow.{SUP}", (bn["center_x"] + 0.15, sh_c.y + 0.40, 0.85))

for s, sx in (("L", 1.0), ("R", -1.0)):
    add_ik(f"lowerarm02.{s}", f"upperarm01.{s}", hand_t[s], pole[f"elbow.{s}"], 4, Vector((sx * 0.15, 0.6, 0)))
    pbm(f"wrist.{s}").constraints.new("COPY_ROTATION").target = hand_rot[s]

curl_fingers(ACT, P["finger_curl_deg"], P["thumb_curl_deg"])
curl_fingers(SUP, 12.0, 10.0)


def key_pose(frame):
    for b in arm.pose.bones:
        if b.name.startswith("finger"):
            continue
        b.keyframe_insert("rotation_quaternion", frame=frame)
        b.keyframe_insert("location", frame=frame)


# Az alkar a lefelé mutató (-Z) irányból nyúlik hátrafelé (+Y / upper_arm_dir)
down_dir = (-upper_arm_dir.cross(Vector((1, 0, 0)))).normalized()  # lefelé merőleges a felkarra a szagittális síkban
for frame, phase in P["phases"]:
    scn.frame_set(frame)
    set_hinged_torso()
    flex_deg = P["elbow_start_deg"] if phase == "bottom" else P["elbow_peak_deg"]
    # flex_deg=94° -> lefelé; flex_deg=8° -> majdnem egyenesen hátra upper_arm_dir mentén
    rad = math.radians(flex_deg)
    fore_dir = (upper_arm_dir * math.cos(rad) + down_dir * math.sin(rad)).normalized()
    wrist_w = elbow_world + fore_dir * forearm_len
    db_root.location = wrist_w + fore_dir * 0.075
    # Súlyzó orientációja kövesse az alkar irányát (lokális Y=markolat, lokális -Z=kéz iránya)
    z_ax = -fore_dir
    x_ax = Vector((-1.0, 0.0, 0.0))
    y_ax = z_ax.cross(x_ax).normalized()
    x_ax = y_ax.cross(z_ax).normalized()
    db_root.rotation_euler = Matrix((x_ax, y_ax, z_ax)).transposed().to_euler()
    db_root.keyframe_insert("location", frame=frame)
    db_root.keyframe_insert("rotation_euler", frame=frame)
    key_pose(frame)

for ob in (db_root, arm):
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
