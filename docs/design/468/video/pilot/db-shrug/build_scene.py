"""P2 db-shrug – Vállvonogatás kézisúlyzóval (B jelölt, Blender 4.3.2).

Futtatás (háttérben, a közös karakterből):
  blender -b docs/design/468/video/pilot/shared/character.blend \
    --python docs/design/468/video/pilot/db-shrug/build_scene.py -- \
    <studio_or_old_tbar.blend|NONE> <out_scene.blend> [spec.json]

Különálló rig-gyűjtemények: athlete, equipment, contacts, camera, lights.
Merev eszközök: EQ_Dumbbell.L és EQ_Dumbbell.R (2 azonos kézisúlyzó a comb mellett).
Mozgás: nyújtott karral tisztán függőleges vállöv-emelés a fül irányába,
rövid felső csúcstartás (33..49), kontrollált visszaengedés; nincs vállkörzés.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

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
        ((2.8, -3.0, 3.2), 260.0, 2.5),
        ((-2.6, -2.2, 2.6), 140.0, 2.2),
        ((0.0, 2.8, 3.0), 180.0, 2.8),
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


def link_eq(ob):
    for c in ob.users_collection:
        c.objects.unlink(ob)
    col["equipment"].objects.link(ob)
    return ob


def make_cyl(name, r, depth, axis="Y", mat=steel, loc=(0, 0, 0), parent=None, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth)
    ob = link_eq(bpy.context.active_object)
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


# --- 1. Két kézisúlyzó (EQ_Dumbbell.L / EQ_Dumbbell.R), rúd tengelye Y (elöl-hátul, semleges fogás) ---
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


# --- 2. Rig segédek ---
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
hip_loc = Vector(P["hip_loc"])


def set_standing_shrug(elev_frac):
    for b in arm.pose.bones:
        if not b.name.startswith("finger"):
            b.rotation_quaternion = Quaternion()
            b.location = Vector()
    bpy.context.view_layer.update()
    m = Matrix.Translation(hip_loc) @ Matrix.Translation(-rest_root.to_translation()) @ rest_root
    pbm("root").matrix = aw.inverted() @ m
    bpy.context.view_layer.update()
    # Vállöv tisztán függőleges emelése (+Z): bal kulcscsont +Y (óramutatóval ellentétes? Ellenőrizzük a világ Y körül:
    # -Y néző sportolónál +X bal oldal! Tehát +X emeléséhez a világ Y tengelye körül NEGATÍV forgatás kell bal oldalon, POZITÍV jobb oldalon!)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        clav_ang = -sx * P["clavicle_lift_deg"] * elev_frac
        sh_ang = -sx * P["shoulder_elevation_deg"] * elev_frac
        rotate_world(pbm(f"clavicle.{s}"), "Y", clav_ang)
        if "shoulder01." + s in arm.pose.bones:
            rotate_world(pbm(f"shoulder01.{s}"), "Y", sh_ang)


# Láb IK célpontok (padlón fix)
foot_t, pole = {}, {}
ankle_rest_z = (aw @ bones["lowerleg02.L"].tail_local).z
for s, sx in (("L", 1.0), ("R", -1.0)):
    rest_f = aw @ bones[f"foot.{s}"].matrix_local
    foot_t[s] = empty(f"CT_Foot.{s}", (sx * P["feet_x"], P["feet_y"], ankle_rest_z))
    foot_t[s].rotation_euler = rest_f.to_euler()
    pole[f"knee.{s}"] = empty(f"CT_Pole.knee.{s}", (sx * (P["feet_x"] + 0.06), P["feet_y"] - 0.90, 0.48))
    add_ik(f"lowerleg02.{s}", f"upperleg01.{s}", foot_t[s], pole[f"knee.{s}"], 4, Vector((sx * 0.08, -0.6, 0)))
    cr = pbm(f"foot.{s}").constraints.new("COPY_ROTATION")
    cr.target = foot_t[s]

# Alsó póz vállpozíciója és karhossz mérése (nyújtott kar + minimális könyökhajlítás a természetes pózért)
set_standing_shrug(0.0)
bpy.context.view_layer.update()

base_shoulder_pos = {}
arm_drop_len = {}
hand_t, hand_rot = {}, {}
HAND_DOWN = Vector((0.0, -0.05, -1.0)).normalized()
THUMB_FWD = (Vector((0, -1, 0)) - HAND_DOWN * Vector((0, -1, 0)).dot(HAND_DOWN)).normalized()

for s, sx in (("L", 1.0), ("R", -1.0)):
    sh_p = (aw @ pbm(f"upperarm01.{s}").head).copy()
    base_shoulder_pos[s] = sh_p
    arm_reach = sum(bones[f"{n}.{s}"].length for n in ("upperarm01", "upperarm02", "lowerarm01", "lowerarm02"))
    # Nyújtott kar: a váll és csukló távolsága cos(elbow_bend_deg / 2) ~ 0.999
    drop_len = arm_reach * math.cos(math.radians(P["elbow_bend_deg"] * 0.5))
    arm_drop_len[s] = drop_len
    # Súlyzó X pozíciója a combon kívül (side_clearance_x)
    db_x = sh_p.x + sx * P["side_clearance_x"]
    db_y = sh_p.y - 0.03
    db_z0 = sh_p.z - drop_len - 0.075
    db_roots[s].location = (db_x, db_y, db_z0)

    # Semleges fogás: tenyér befelé a comb irányába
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

    pole[f"elbow.{s}"] = empty(f"CT_Pole.elbow.{s}", (db_x + sx * 0.12, 0.70, sh_p.z - drop_len * 0.5))
    add_ik(f"lowerarm02.{s}", f"upperarm01.{s}", hand_t[s], pole[f"elbow.{s}"], 4, Vector((sx * 0.15, 0.6, 0)))
    cw = pbm(f"wrist.{s}").constraints.new("COPY_ROTATION")
    cw.target = hand_rot[s]

curl_fingers(P["finger_curl_deg"], P["thumb_curl_deg"])


def key_pose(frame):
    for b in arm.pose.bones:
        if b.name.startswith("finger"):
            continue
        b.keyframe_insert("rotation_quaternion", frame=frame)
        b.keyframe_insert("location", frame=frame)


# --- 3. Kulcskockák: tiszta függőleges vállöv-emelés és pontosan ugyanakkora +ΔZ a két kézisúlyzón ---
for frame, phase in P["phases"]:
    elev = 1.0 if phase == "peak" else 0.0
    scn.frame_set(frame)
    set_standing_shrug(elev)
    bpy.context.view_layer.update()
    for s, sx in (("L", 1.0), ("R", -1.0)):
        sh_now = aw @ pbm(f"upperarm01.{s}").head
        dz = sh_now.z - base_shoulder_pos[s].z
        db_x = base_shoulder_pos[s].x + sx * P["side_clearance_x"]
        db_y = base_shoulder_pos[s].y - 0.03
        db_z = base_shoulder_pos[s].z - arm_drop_len[s] - 0.075 + dz
        db_roots[s].location = (db_x, db_y, db_z)
        db_roots[s].rotation_euler = (0.0, 0.0, 0.0)
        db_roots[s].keyframe_insert("location", frame=frame)
        db_roots[s].keyframe_insert("rotation_euler", frame=frame)
    key_pose(frame)

for ob in (db_roots["L"], db_roots["R"], arm):
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.easing = "AUTO"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"

# --- 4. Kamera ---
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
