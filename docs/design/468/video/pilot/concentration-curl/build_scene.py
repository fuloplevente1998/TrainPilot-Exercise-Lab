"""P2 concentration-curl – Koncentrált bicepszhajlítás (B jelölt, Blender 4.3.2).

Futtatás (háttérben, a közös karakterből):
  blender -b docs/design/468/video/pilot/shared/character.blend \
    --python docs/design/468/video/pilot/concentration-curl/build_scene.py -- \
    <studio_or_old_tbar.blend|NONE> <out_scene.blend> [spec.json]

Különálló rig-gyűjtemények: athlete, equipment, contacts, camera, lights.
Merev eszköz: EQ_Bench (ülőpad), EQ_Dumbbell (aktív jobb kéz súlyzója).
Kontaktusok:
  - Ülőmedence a padon (z = seat_top_z)
  - Mindkét talp fixen a padlón (CT_Foot.L/R)
  - Támaszkéz a bal combon (CT_Hand.L)
  - Aktív jobb felkar hátsó felülete a jobb belső comb támaszpárnáján (CT_UpperArmSupport.R)
  - Aktív jobb kéz az EQ_Dumbbell gyermekeként rögzített fogásponton (CT_Hand.R)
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
        ((2.8, -3.0, 3.2), 260.0, 2.5),
        ((-2.6, -2.2, 2.6), 140.0, 2.2),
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


def link_eq(ob):
    for c in ob.users_collection:
        c.objects.unlink(ob)
    col["equipment"].objects.link(ob)
    return ob


# --- 1. Edzőpad (EQ_Bench) ---
bn = P["bench"]
bm = bmesh.new()


def add_box(bm_obj, cx, cy, cz, sx, sy, sz):
    bmesh.ops.create_cube(
        bm_obj, size=1.0,
        matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)),
    )


pad_cz = bn["seat_top_z"] - bn["pad_thick"] * 0.5
add_box(bm, 0.0, bn["seat_center_y"], pad_cz, bn["seat_len_x"], bn["seat_w_y"], bn["pad_thick"])
bench_me = bpy.data.meshes.new("EQ_Bench")
bm.to_mesh(bench_me)
bm.free()
bench = bpy.data.objects.new("EQ_Bench", bench_me)
bench.data.materials.append(pad_mat)
col["equipment"].objects.link(bench)
bev = bench.modifiers.new("Bevel", "BEVEL")
bev.width, bev.segments = 0.008, 2

bm_fr = bmesh.new()
leg_h = bn["seat_top_z"] - bn["pad_thick"]
add_box(bm_fr, 0.0, bn["seat_center_y"], leg_h - 0.025, bn["seat_len_x"] - 0.14, 0.05, 0.05)
for sx in (-1, 1):
    lx = sx * (bn["seat_len_x"] * 0.5 - 0.12)
    add_box(bm_fr, lx, bn["seat_center_y"], leg_h * 0.5, 0.05, 0.05, leg_h)
    add_box(bm_fr, lx, bn["seat_center_y"], 0.02, 0.06, 0.42, 0.04)
frame_me = bpy.data.meshes.new("EQ_BenchFrame")
bm_fr.to_mesh(frame_me)
bm_fr.free()
bench_frame = bpy.data.objects.new("EQ_BenchFrame", frame_me)
bench_frame.data.materials.append(frame_mat)
col["equipment"].objects.link(bench_frame)


# --- 2. Kézisúlyzó (EQ_Dumbbell) ---
db = P["dumbbell"]
db_root = bpy.data.objects.new("EQ_Dumbbell", None)
db_root.empty_display_type = "ARROWS"
db_root.empty_display_size = 0.06
col["equipment"].objects.link(db_root)


def make_cyl(name, r, depth, axis="X", mat=steel, loc=(0, 0, 0), parent=None, verts=32):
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


half_h = db["handle_len"] * 0.5
make_cyl("EQ_DumbbellHandle", db["handle_r"], db["handle_len"], axis="X", mat=steel, parent=db_root)
for side_s, sx in (("L", -1), ("R", 1)):
    make_cyl(
        f"EQ_DumbbellPlate.{side_s}",
        db["plate_r"], db["plate_w"],
        axis="X", mat=rubber,
        loc=(sx * (half_h + db["plate_w"] * 0.5), 0.0, 0.0),
        parent=db_root, verts=40,
    )


# --- 3. Rig és segédfüggvények ---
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


def curl_fingers(side, deg, thumb):
    for f in range(1, 6):
        for j in range(1, 4):
            n = f"finger{f}-{j}.{side}"
            if n in arm.pose.bones:
                b = arm.pose.bones[n]
                b.rotation_mode = "XYZ"
                b.rotation_euler = (math.radians(thumb if f == 1 else deg), 0.0, 0.0)


# --- 4. Ülő póz felépítése és pontos belső comb–felkar támaszpóz rögzítése ---
for b in arm.pose.bones:
    b.rotation_mode = "QUATERNION"

ACT = P["active_side"]
SUP = P["support_side"]
ASIGN = -1.0 if ACT == "R" else 1.0  # R = -X, L = +X

rest_root = aw @ bones["root"].matrix_local
hip_loc = Vector(P["hip_loc"])


def set_seated_torso():
    for b in arm.pose.bones:
        if not b.name.startswith("finger"):
            b.rotation_quaternion = Quaternion()
            b.location = Vector()
    bpy.context.view_layer.update()
    m = (
        Matrix.Translation(hip_loc)
        @ Matrix.Rotation(math.radians(P["torso_lean_deg"]), 4, "X")
        @ Matrix.Translation(-rest_root.to_translation())
        @ rest_root
    )
    pbm("root").matrix = aw.inverted() @ m
    bpy.context.view_layer.update()
    # Combcsonthajlítás ülő helyzetbe (csípőhajlítás és enyhe terpesz)
    for s, sx in (("L", 1.0), ("R", -1.0)):
        thigh = pbm(f"upperleg01.{s}")
        rotate_world(thigh, "X", -78.0 - P["torso_lean_deg"])
        rotate_world(thigh, "Z", sx * 18.0)
    # Fej enyhe felemelése a koncentrációhoz
    rotate_world(pbm("neck01"), "X", P["head_pitch_deg"] * 0.6)
    rotate_world(pbm("head"), "X", P["head_pitch_deg"] * 0.4)


# Ideiglenes lábkontaktusok kalibrálása az ülő combhosszhoz
ankle_rest_z = (aw @ bones["lowerleg02.L"].tail_local).z
foot_t, pole = {}, {}
for s, sx in (("L", 1.0), ("R", -1.0)):
    rest_f = aw @ bones[f"foot.{s}"].matrix_local
    foot_t[s] = empty(f"CT_Foot.{s}", (sx * P["feet_x"], P["feet_y"], ankle_rest_z))
    foot_t[s].rotation_euler = rest_f.to_euler()
    pole[f"knee.{s}"] = empty(f"CT_Pole.knee.{s}", (sx * (P["feet_x"] + 0.15), P["feet_y"] - 0.85, 0.48))
    add_ik(f"lowerleg02.{s}", f"upperleg01.{s}", foot_t[s], pole[f"knee.{s}"], 4, Vector((sx * 0.08, -0.6, 0)))
    cr = pbm(f"foot.{s}").constraints.new("COPY_ROTATION")
    cr.target = foot_t[s]

# Pózoljuk be egyszer az ülő törzset és lábakat, hogy megkapjuk a valós váll- és belső comb koordinátákat
set_seated_torso()
bpy.context.view_layer.update()

shoulder_act = aw @ pbm(f"upperarm01.{ACT}").head
knee_act = aw @ pbm(f"lowerleg01.{ACT}").head
thigh_inner_pt = (aw @ pbm(f"upperleg01.{ACT}").head).lerp(knee_act, 0.72) + Vector((-ASIGN * 0.055, 0.02, -0.02))
upper_arm_len = bones[f"upperarm01.{ACT}"].length + bones[f"upperarm02.{ACT}"].length
forearm_len = bones[f"lowerarm01.{ACT}"].length + bones[f"lowerarm02.{ACT}"].length

# A felkar fix iránya: a válltól a belső comb támaszpárnája felé (végig változatlan!)
upper_dir = (thigh_inner_pt - shoulder_act).normalized()
elbow_world = shoulder_act + upper_dir * upper_arm_len

# Kontaktusmarker a felkar–belső comb érintkezéshez (QA számára explicit célpont)
arm_support_tgt = empty(f"CT_UpperArmSupport.{ACT}", thigh_inner_pt, size=0.03)

# Támasz kéz (bal kéz a bal combon)
knee_sup = aw @ pbm(f"lowerleg01.{SUP}").head
sup_hand_pos = (aw @ pbm(f"upperleg01.{SUP}").head).lerp(knee_sup, 0.78) + Vector((0.0, 0.02, 0.065))
hand_t, hand_rot = {}, {}
hand_t[SUP] = empty(f"CT_Hand.{SUP}", sup_hand_pos)
hand_rot[SUP] = empty(f"CT_HandRot.{SUP}", sup_hand_pos, size=0.025)
hand_rot[SUP].rotation_euler = Euler((math.radians(78.0), 0.0, math.radians(-18.0 * (-ASIGN))))

# Aktív kéz célpontok az EQ_Dumbbell gyermekeként (szupinált bicepsz-fogás: tenyér felfelé-befelé)
palm_up_dir = Vector((0.0, -0.35, 1.0)).normalized()
wrist_b = bones[f"wrist.{ACT}"]
hy_rest = (bones[f"finger3-1.{ACT}"].head_local - wrist_b.head_local).normalized()
th_rest = bones[f"finger2-1.{ACT}"].head_local - bones[f"finger5-1.{ACT}"].head_local
th_rest = (th_rest - hy_rest * th_rest.dot(hy_rest)).normalized()
rest_hand_mat = Matrix((hy_rest, th_rest, hy_rest.cross(th_rest))).transposed()

# Lokális súlyzótérben: rúd tengelye X, kéztengely +Y (tenyér felfelé/előre hajlításkor)
des_hand_axis = Vector((0.0, 1.0, 0.0)).normalized()
des_thumb_axis = Vector((1.0, 0.0, 0.0)).normalized()  # hüvelykujj a +X irányba
des_hand_mat = Matrix((des_hand_axis, des_thumb_axis, des_hand_axis.cross(des_thumb_axis))).transposed()
hand_rot_local = (des_hand_mat @ rest_hand_mat.inverted()).to_4x4() @ wrist_b.matrix_local

hand_t[ACT] = empty(f"CT_Hand.{ACT}", (0.0, -0.075, -0.01), parent=db_root)
hand_rot[ACT] = empty(f"CT_HandRot.{ACT}", (0.0, -0.075, -0.01), parent=db_root, size=0.025)
hand_rot[ACT].rotation_euler = hand_rot_local.to_euler()

# Könyök póluscélpontok: az aktív könyök szigorúan a belső comb támaszpontjánál marad
pole[f"elbow.{ACT}"] = empty(f"CT_Pole.elbow.{ACT}", elbow_world + Vector((0.0, 0.45, -0.35)))
pole[f"elbow.{SUP}"] = empty(f"CT_Pole.elbow.{SUP}", (-ASIGN * 0.48, 0.30, 0.72))

for s, sx in (("L", 1.0), ("R", -1.0)):
    add_ik(f"lowerarm02.{s}", f"upperarm01.{s}", hand_t[s], pole[f"elbow.{s}"], 4, Vector((sx * 0.15, 0.6, 0)))
    cw = pbm(f"wrist.{s}").constraints.new("COPY_ROTATION")
    cw.target = hand_rot[s]

# Ujjak fogása csak az aktív kézen záródik teljesen, a támaszkéz enyhén nyitott
curl_fingers(ACT, P["finger_curl_deg"], P["thumb_curl_deg"])
curl_fingers(SUP, 24.0, 18.0)


def key_pose(frame):
    for b in arm.pose.bones:
        if b.name.startswith("finger"):
            continue
        b.keyframe_insert("rotation_quaternion", frame=frame)
        b.keyframe_insert("location", frame=frame)


# --- 5. Kulcskockák generálása: koncentrált könyökhajlítás ---
# Az alkar a felkar irányától (upper_dir) a test előre/felfelé irányába hajlik egy állandó könyöktengely körül.
flex_plane_fwd = Vector((0.0, -0.35, 1.0))
flex_plane_fwd = (flex_plane_fwd - upper_dir * flex_plane_fwd.dot(upper_dir)).normalized()
curl_hinge_axis = upper_dir.cross(flex_plane_fwd).normalized()

for frame, phase in P["phases"]:
    scn.frame_set(frame)
    set_seated_torso()
    ang_deg = P["elbow_bottom_deg"] if phase == "bottom" else P["elbow_peak_deg"]
    # Szög a nyújtott felkar-tengelyhez képest (0 = egyenes kar, 128 = felhajlított)
    fore_dir = (upper_dir * math.cos(math.radians(ang_deg)) + flex_plane_fwd * math.sin(math.radians(ang_deg))).normalized()
    wrist_world = elbow_world + fore_dir * forearm_len
    # A súlyzó központja a tenyér előtt ~0.075 m-rel helyezkedik el
    db_loc = wrist_world + fore_dir * 0.075
    db_root.location = db_loc
    # Súlyzó orientációja: tengely X körül forogjon a hajlítás szögével, tenyér a felkar felé nézzen
    db_y = fore_dir
    db_x = curl_hinge_axis
    db_z = db_x.cross(db_y).normalized()
    db_x = db_y.cross(db_z).normalized()
    db_rot = Matrix((db_x, db_y, db_z)).transposed().to_euler()
    db_root.rotation_euler = db_rot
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

# --- 6. Kamera ---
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
print("TP_SCENE_OK", SPEC["exercise_id"], "frames", P["frames"], "elbow", P["elbow_bottom_deg"], "->", P["elbow_peak_deg"])
