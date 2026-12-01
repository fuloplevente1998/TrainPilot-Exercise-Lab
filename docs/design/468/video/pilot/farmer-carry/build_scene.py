"""P1 farmer-carry – Farmer séta (B jelölt, valódi járási ciklus, Blender 4.3.2).

blender -b docs/design/468/video/pilot/shared/character.blend \
  --python docs/design/468/video/pilot/farmer-carry/build_scene.py -- \
  <studio_or_old_tbar.blend|NONE> <out_scene.blend> [spec.json]

Két teljes járásciklus (-Y irányba, y=+1.00 -> y=-1.00 m), csúszásmentes
talajkontaktus minden támaszfázisban, fix fogás két kézisúlyzón, stabil törzs.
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
    bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.0, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.name = "Stúdiópadló"
    for c in fl.users_collection:
        c.objects.unlink(fl)
    col["lights"].objects.link(fl)
    for idx, (loc, energy, sz) in enumerate([
        ((3.0, -3.2, 3.4), 260.0, 3.0),
        ((-2.8, -2.2, 2.8), 140.0, 2.4),
        ((0.0, 3.0, 3.2), 180.0, 3.0),
    ]):
        ld = bpy.data.lights.new(f"Area.{idx:03d}" if idx else "Area", "AREA")
        ld.energy = energy
        ld.size = sz
        lo = bpy.data.objects.new(ld.name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0.9)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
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
rubber = make_mat("EQ_Rubber", (0.015, 0.016, 0.018), metal=0.0, rough=0.72)


def make_cyl(name, r, depth, axis="Y", mat=steel, loc=(0, 0, 0), parent=None, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth)
    ob = bpy.context.active_object
    for c in ob.users_collection:
        c.objects.unlink(ob)
    col["equipment"].objects.link(ob)
    ob.name = name
    ob.data.name = name
    if axis == "Y":
        ob.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(mat)
    if parent:
        ob.parent = parent
    ob.location = loc
    return ob


db_cfg = P["dumbbell"]
half_h = db_cfg["handle_len"] * 0.5
db_roots = {}
for s in "LR":
    r_ob = bpy.data.objects.new(f"EQ_Dumbbell.{s}", None)
    r_ob.empty_display_type = "ARROWS"
    r_ob.empty_display_size = 0.05
    col["equipment"].objects.link(r_ob)
    make_cyl(f"EQ_DumbbellHandle.{s}", db_cfg["handle_r"], db_cfg["handle_len"], axis="Y", mat=steel, parent=r_ob)
    for end_s, sy in (("F", -1), ("B", 1)):
        make_cyl(
            f"EQ_DumbbellPlate.{s}.{end_s}",
            db_cfg["plate_r"], db_cfg["plate_w"],
            axis="Y", mat=rubber,
            loc=(0.0, sy * (half_h + db_cfg["plate_w"] * 0.5), 0.0),
            parent=r_ob, verts=40,
        )
    db_roots[s] = r_ob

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


def curl_fingers(deg, thumb):
    for s in "LR":
        for f in range(1, 6):
            for j in range(1, 4):
                n = f"finger{f}-{j}.{s}"
                if n in arm.pose.bones:
                    b = arm.pose.bones[n]
                    b.rotation_mode = "XYZ"
                    b.rotation_euler = (math.radians(thumb if f == 1 else deg), 0.0, 0.0)


for b in arm.pose.bones:
    b.rotation_mode = "QUATERNION"

rest_root = aw @ bones["root"].matrix_local
ankle_rest_z = (aw @ bones["lowerleg02.L"].tail_local).z
rest_foot_rot = {s: (aw @ bones[f"foot.{s}"].matrix_local).to_euler() for s in "LR"}

foot_t, hand_t, hand_rot, pole = {}, {}, {}, {}
for s, sx in (("L", 1.0), ("R", -1.0)):
    foot_t[s] = empty(f"CT_Foot.{s}", (sx * P["feet_x"], P["start_y"], ankle_rest_z))
    foot_t[s].rotation_euler = rest_foot_rot[s]
    pole[f"knee.{s}"] = empty(f"CT_Pole.knee.{s}", (sx * (P["feet_x"] + 0.06), P["start_y"] - 0.90, 0.48))
    add_ik(f"lowerleg02.{s}", f"upperleg01.{s}", foot_t[s], pole[f"knee.{s}"], 4, Vector((sx * 0.08, -0.6, 0)))
    pbm(f"foot.{s}").constraints.new("COPY_ROTATION").target = foot_t[s]

# Vállak hátra-le húzása egyszeri referencia-méréshez
def set_packed_torso(hip_pos):
    for b in arm.pose.bones:
        if not b.name.startswith("finger"):
            b.rotation_quaternion = Quaternion()
            b.location = Vector()
    bpy.context.view_layer.update()
    pbm("root").matrix = aw.inverted() @ (Matrix.Translation(hip_pos) @ Matrix.Translation(-rest_root.to_translation()) @ rest_root)
    bpy.context.view_layer.update()
    for s, sx in (("L", 1.0), ("R", -1.0)):
        rotate_world(pbm(f"clavicle.{s}"), "Z", -sx * P["clavicle_pack_back_deg"])
        rotate_world(pbm(f"clavicle.{s}"), "Y", sx * P["clavicle_pack_down_deg"])


set_packed_torso(Vector((0.0, P["start_y"], P["hip_z_base"])))
bpy.context.view_layer.update()

HAND_DOWN = Vector((0.0, -0.05, -1.0)).normalized()
THUMB_FWD = (Vector((0, -1, 0)) - HAND_DOWN * Vector((0, -1, 0)).dot(HAND_DOWN)).normalized()
arm_drop_len = {}
sh_offset_from_hip = {}
for s, sx in (("L", 1.0), ("R", -1.0)):
    sh_p = (aw @ pbm(f"upperarm01.{s}").head).copy()
    sh_offset_from_hip[s] = sh_p - Vector((0.0, P["start_y"], P["hip_z_base"]))
    arm_drop_len[s] = sum(bones[f"{n}.{s}"].length for n in ("upperarm01", "upperarm02", "lowerarm01", "lowerarm02")) * 0.994

    wb = bones[f"wrist.{s}"]
    hy = (bones[f"finger3-1.{s}"].head_local - wb.head_local).normalized()
    th = bones[f"finger2-1.{s}"].head_local - bones[f"finger5-1.{s}"].head_local
    th = (th - hy * th.dot(hy)).normalized()
    rest_h = Matrix((hy, th, hy.cross(th))).transposed()
    des_h = Matrix((HAND_DOWN, THUMB_FWD, HAND_DOWN.cross(THUMB_FWD))).transposed()
    R_h = des_h @ rest_h.inverted()
    palm = HAND_DOWN.cross(THUMB_FWD) * sx
    wrist_local = -HAND_DOWN * 0.075 - palm * 0.024
    hand_t[s] = empty(f"CT_Hand.{s}", wrist_local, parent=db_roots[s])
    hand_rot[s] = empty(f"CT_HandRot.{s}", wrist_local, parent=db_roots[s], size=0.025)
    hand_rot[s].rotation_euler = (R_h.to_4x4() @ wb.matrix_local).to_euler()
    pole[f"elbow.{s}"] = empty(f"CT_Pole.elbow.{s}", (sx * 0.30, P["start_y"] + 0.70, 1.05))
    add_ik(f"lowerarm02.{s}", f"upperarm01.{s}", hand_t[s], pole[f"elbow.{s}"], 4, Vector((sx * 0.15, 0.6, 0)))
    pbm(f"wrist.{s}").constraints.new("COPY_ROTATION").target = hand_rot[s]

curl_fingers(P["finger_curl_deg"], P["thumb_curl_deg"])

# --- Járási ciklus kulcskockázása ---
step = P["step_length_m"]
fpc = P["frames_per_cycle"]
half_c = fpc // 2  # 24 képkocka = 1 lépés (bal vagy jobb)
total_frames = P["frames"]

# Kamera előkészítése kocsi-követéssel
cam_cfg = SPEC["camera"]
cam_d = bpy.data.cameras.new("Camera")
cam_d.lens = cam_cfg["lens_mm"]
cam = bpy.data.objects.new("Camera", cam_d)
col["camera"].objects.link(cam)
scn.camera = cam
cam_off = Vector(cam_cfg["location_offset"])
aim_off = Vector(cam_cfg["aim_offset"])


def foot_y_at(frame, is_left):
    """Darabonkénti konstans támaszfázis + szinuszos előrelendítés (nincs talajcsúszás!)."""
    # Egy ciklus = 48 frame:
    # Bal láb: 0..24 támasz (fix!), 24..48 lendítés (+2*step előre -Y irányba)
    # Jobb láb: 0..24 lendítés, 24..48 támasz (fix!)
    t_f = frame - 1
    cyc = t_f // fpc
    u = t_f % fpc
    if is_left:
        base_y = P["start_y"] - cyc * (2.0 * step)
        if u <= half_c:
            return base_y, 0.0, 0.0
        s = (u - half_c) / float(half_c)
        prog = 0.5 * (1.0 - math.cos(math.pi * s))
        lift = P["foot_lift_m"] * math.sin(math.pi * s)
        pitch = 14.0 * math.sin(2.0 * math.pi * s)
        return base_y - (2.0 * step) * prog, lift, pitch
    else:
        base_y = P["start_y"] + step - cyc * (2.0 * step)
        if u <= half_c:
            s = u / float(half_c)
            prog = 0.5 * (1.0 - math.cos(math.pi * s))
            lift = P["foot_lift_m"] * math.sin(math.pi * s)
            pitch = 14.0 * math.sin(2.0 * math.pi * s)
            return base_y - (2.0 * step) * prog, lift, pitch
        return base_y - 2.0 * step, 0.0, 0.0


# Kulcskocka minden 6. frame-nél (és az átmeneti 24/48/72/96 pontokon) a pontos támaszfázisért
key_frames = list(range(1, total_frames + 2, 6))
if (total_frames + 1) not in key_frames:
    key_frames.append(total_frames + 1)

for frame in key_frames:
    scn.frame_set(frame)
    t_f = frame - 1
    # Egyenletes előrehaladás -Y irányba
    hip_y = P["start_y"] - (t_f / float(half_c)) * step
    bob = P["hip_bob_m"] * abs(math.sin(math.pi * t_f / float(half_c)))
    hip_pos = Vector((0.0, hip_y, P["hip_z_base"] + bob))
    set_packed_torso(hip_pos)

    for s, sx, is_l in (("L", 1.0, True), ("R", -1.0, False)):
        fy, flift, fpitch = foot_y_at(frame, is_l)
        foot_t[s].location = (sx * P["feet_x"], fy, ankle_rest_z + flift)
        foot_t[s].rotation_euler = (Matrix.Rotation(math.radians(fpitch), 4, "X") @ rest_foot_rot[s].to_matrix().to_4x4()).to_euler()
        pole[f"knee.{s}"].location = (sx * (P["feet_x"] + 0.06), fy - 0.90, 0.48 + flift * 0.5)
        foot_t[s].keyframe_insert("location", frame=frame)
        foot_t[s].keyframe_insert("rotation_euler", frame=frame)
        pole[f"knee.{s}"].keyframe_insert("location", frame=frame)

        # Kézisúlyzók stabilan a vállakkal együtt haladnak előre
        sh_now = hip_pos + sh_offset_from_hip[s]
        db_roots[s].location = (sh_now.x + sx * P["side_clearance_x"], sh_now.y - 0.02, sh_now.z - arm_drop_len[s] - 0.075)
        db_roots[s].rotation_euler = (0.0, 0.0, 0.0)
        db_roots[s].keyframe_insert("location", frame=frame)
        db_roots[s].keyframe_insert("rotation_euler", frame=frame)
        pole[f"elbow.{s}"].location = (sh_now.x + sx * 0.16, sh_now.y + 0.70, sh_now.z - 0.30)
        pole[f"elbow.{s}"].keyframe_insert("location", frame=frame)

    for b in arm.pose.bones:
        if b.name.startswith("finger"):
            continue
        b.keyframe_insert("rotation_quaternion", frame=frame)
        b.keyframe_insert("location", frame=frame)

    cam.location = Vector((0.0, hip_y, 0.0)) + cam_off
    aim_pt = Vector((0.0, hip_y, 0.0)) + aim_off
    cam.rotation_euler = (aim_pt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=frame)
    cam.keyframe_insert("rotation_euler", frame=frame)

for ob in [arm, cam, *db_roots.values(), *foot_t.values(), *pole.values()]:
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR" if ob in (cam,) else "BEZIER"
                if kp.interpolation == "BEZIER":
                    kp.easing = "AUTO"
                    kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"

scn["tp_exercise_id"] = SPEC["exercise_id"]
scn["tp_params"] = json.dumps(P)
scn.frame_set(1)
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("TP_SCENE_OK", SPEC["exercise_id"], "frames", P["frames"], "cycles", P["cycles"])
