"""P0-01 t-bar-row – új Blender-jelenet a közös karakterrel (B jelölt).

blender -b shared/character.blend --python scripts/build_tbar_scene.py -- <old_tbar.blend> <out_scene.blend> [spec.json]

Felépítés (méter, Z-fel, a sportoló -Y felé néz):
  equipment: EQ_Pivot (fix hátsó csap, X körüli forgás) > EQ_Bar (merev rúd), EQ_Plate, EQ_HandleHinge > EQ_Handle
  contacts:  CT_Hand.L/R (a fogantyú gyermekei), CT_Foot.L/R (padlón fix), CT_Pole.* (térd/könyök irány)
  athlete:   TP_Athlete armatúra, kéz- és láb-IK, csípő (root) kulcskockák
Mozgás: alsó tartás → koncentrikus húzás a mellkas alsó része felé → felső tartás → lassabb
visszaengedés → alsó tartás. Nincs fordított lejátszás; minden fázis saját kulcskocka.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(__file__))
import tp_studio  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
OLD, OUT = argv[0], argv[1]
SPEC = json.load(open(argv[2])) if len(argv) > 2 else {}

P = {  # sablonparaméterek (spec.json felülírhatja)
    "fps": 24, "frames": 108,
    "phases": [[1, "bottom"], [13, "bottom"], [43, "top"], [55, "top"], [103, "bottom"], [109, "bottom"]],
    "pivot_z": 0.06, "bar_len": 2.10, "bar_r": 0.0145, "handle_r": 1.92, "handle_drop": 0.10,
    "plate_r": 2.03, "plate_radius": 0.165, "plate_w": 0.045,
    "grip_halfwidth": 0.036, "wrist_above_grip": 0.075,
    "hip": [0.0, 0.0, 0.86], "hinge_deg": 52.0, "feet_x": 0.17, "feet_y": -0.16,
    "grip_bottom": [-0.43, 0.62], "grip_top_z": 0.88, "scap_retract_deg": 10.0,
    "head_up_deg": 34.0, "finger_curl_deg": 62.0, "thumb_curl_deg": 35.0,
}
P.update(SPEC.get("params", {}))

scn = bpy.context.scene
arm = bpy.data.objects["TP_Athlete"]
body = bpy.data.objects["TP_Body"]
for ob in list(scn.collection.objects):
    scn.collection.objects.unlink(ob)
col = {n: tp_studio.collection(scn, n) for n in ("athlete", "equipment", "contacts", "camera", "lights")}
for ob in (arm, body, bpy.data.objects["TP_Eyes"]):
    col["athlete"].objects.link(ob)

# --- Stúdió és a régi csapágybak újrahasznosítása ---
studio, world = tp_studio.append_from(OLD, tp_studio.STUDIO_OBJECTS, col["lights"])
scn.world = world
floor = studio["Stúdiópadló"]
pivot_parts, _ = tp_studio.append_from(OLD, tp_studio.PIVOT_OBJECTS, col["equipment"])
tp_studio.setup_render(scn, samples=SPEC.get("samples", 48))
scn.frame_start, scn.frame_end = 1, P["frames"]
scn.render.fps = P["fps"]

# --- Geometriai megoldás: fogantyú pontja a rúd ívén ---
r_h, drop, pz = P["handle_r"], P["handle_drop"], P["pivot_z"]
gy0, gz0 = P["grip_bottom"]
if P.get("auto_bottom"):
    # váll a csípő-dőlés után (a kar IK-tól független), alsó fogás a nyújtott kar alatt
    _bones = arm.data.bones
    _rr = arm.matrix_world @ _bones["root"].matrix_local
    _m = Matrix.Translation(Vector(P["hip"])) @ Matrix.Rotation(math.radians(P["hinge_deg"]), 4, "X") @ \
        Matrix.Translation(-_rr.to_translation()) @ _rr
    _sh = _m @ (_rr.inverted() @ (arm.matrix_world @ _bones["upperarm01.L"].head_local))
    _reach = sum(_bones[f"{n}.L"].length for n in ("upperarm01", "upperarm02", "lowerarm01", "lowerarm02"))
    gy0 = _sh.y + P.get("arm_fwd", 0.0)
    gz0 = _sh.z - math.sqrt(max(0.0, (_reach * P.get("reach_frac", 0.97)) ** 2 - P.get("arm_fwd", 0.0) ** 2)) \
        - P["wrist_above_grip"]
    P["grip_bottom"] = [gy0, gz0]
    if P.get("top_rise"):
        P["grip_top_z"] = gz0 + P["top_rise"]
s0 = (gz0 + drop - pz) / r_h
th0 = math.asin(s0)
pivot_y = gy0 + r_h * math.cos(th0)
th1 = math.asin((P["grip_top_z"] + drop - pz) / r_h)
PIVOT = Vector((0.0, pivot_y, pz))
# régi csapágybak a hátsó forgáspontra (régi jelenet: y=-1.30, itt +Y oldalon)
for ob in pivot_parts.values():
    ob.location.y = pivot_y + (ob.location.y + 1.30)

# --- Eszközök ---
def mesh_cylinder(name, r, length, verts=32, axis_neg_y=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=length)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    for c in ob.users_collection:
        c.objects.unlink(ob)
    col["equipment"].objects.link(ob)
    # tengely: lokális -Y, kezdete 0-nál
    ob.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))
    ob.data.transform(Matrix.Translation((0, -length / 2, 0)))
    bpy.ops.object.shade_smooth()
    return ob


def material(name, rgb, metal, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m


steel = material("EQ_Steel", (0.62, 0.63, 0.64), 1.0, 0.32)
dark = material("EQ_Dark", (0.035, 0.037, 0.04), 0.2, 0.55)
rubber = material("EQ_Rubber", (0.015, 0.016, 0.018), 0.0, 0.7)

pivot = bpy.data.objects.new("EQ_Pivot", None)
pivot.empty_display_type = "ARROWS"
pivot.empty_display_size = 0.1
pivot.location = PIVOT
col["equipment"].objects.link(pivot)

bar = mesh_cylinder("EQ_Bar", P["bar_r"], P["bar_len"])
bar.data.materials.append(steel)
bar.parent = pivot
sleeve = mesh_cylinder("EQ_Sleeve", P.get("sleeve_r", 0.025), 0.28)
sleeve.data.materials.append(steel)
sleeve.parent = pivot
sleeve.location = (0, -(P["bar_len"] - 0.28), 0)
collar = mesh_cylinder("EQ_Collar", 0.045, 0.03)
collar.data.materials.append(steel)
collar.parent = pivot
collar.location = (0, -(P["plate_r"] - P["plate_w"] / 2 - 0.03), 0)
plate = mesh_cylinder("EQ_Plate", P["plate_radius"], P["plate_w"], verts=64)
plate.data.materials.append(rubber)
plate.parent = pivot
plate.location = (0, -(P["plate_r"] - P["plate_w"] / 2), 0)

hinge = bpy.data.objects.new("EQ_HandleHinge", None)
hinge.empty_display_size = 0.05
col["equipment"].objects.link(hinge)
hinge.parent = pivot
hinge.location = (0, -r_h, 0)

# V-fogantyú (semleges fogás): akasztó a rúdon, függőleges lemez, két Y-irányú markolat
import bmesh  # noqa: E402
bm = bmesh.new()
def box(bm, cx, cy, cz, sx, sy, sz):
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1)))
box(bm, 0, 0, 0.0, 0.02, 0.06, 0.06)                     # akasztó a rúd körül
box(bm, 0, 0, -drop / 2 - 0.01, 0.018, 0.05, drop - 0.01)  # szár
box(bm, 0, 0, -drop + 0.005, 2 * P["grip_halfwidth"] + 0.03, 0.05, 0.016)  # kereszt
handle_me = bpy.data.meshes.new("EQ_Handle")
bm.to_mesh(handle_me)
bm.free()
handle = bpy.data.objects.new("EQ_Handle", handle_me)
handle.data.materials.append(dark)
col["equipment"].objects.link(handle)
handle.parent = hinge
bev = handle.modifiers.new("Bevel", "BEVEL")
bev.width, bev.segments = 0.004, 2
grips = []
for side, sx in (("L", 1), ("R", -1)):
    g = mesh_cylinder(f"EQ_Grip.{side}", 0.016, 0.13)
    g.data.transform(Matrix.Translation((0, 0.065, 0)))
    g.data.materials.append(rubber)
    g.parent = hinge
    g.location = (sx * P["grip_halfwidth"], 0, -drop)
    grips.append(g)


def set_theta(theta, frame):
    pivot.rotation_euler = (-theta, 0, 0)
    pivot.keyframe_insert("rotation_euler", index=0, frame=frame)
    hinge.rotation_euler = (theta, 0, 0)  # a fogantyú függőlegesen lóg
    hinge.keyframe_insert("rotation_euler", index=0, frame=frame)


# --- Kontaktus-célpontok ---
def empty(name, loc, parent=None, size=0.04):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "SPHERE"
    e.empty_display_size = size
    col["contacts"].objects.link(e)
    if parent:
        e.parent = parent
    e.location = loc
    return e


# Semleges fogás: kéztengely lefelé-kissé előre, hüvelykujj előre (-Y), tenyér befelé a markolat felé.
HAND_DOWN = Vector(P.get("hand_axis", [0.0, -0.30, -1.0])).normalized()
THUMB_FWD = (Vector((0, -1, 0)) - HAND_DOWN * Vector((0, -1, 0)).dot(HAND_DOWN)).normalized()
hand_t, hand_rot = {}, {}
for s, sx in (("L", 1), ("R", -1)):
    b = arm.data.bones
    wrist = b[f"wrist.{s}"].head_local
    hy = (b[f"finger3-1.{s}"].head_local - wrist).normalized()
    th = b[f"finger2-1.{s}"].head_local - b[f"finger5-1.{s}"].head_local
    th = (th - hy * th.dot(hy)).normalized()
    rest = Matrix((hy, th, hy.cross(th))).transposed()
    des = Matrix((HAND_DOWN, THUMB_FWD, HAND_DOWN.cross(THUMB_FWD))).transposed()
    R = des @ rest.inverted()
    palm = (HAND_DOWN.cross(THUMB_FWD)) * (1 if s == "L" else -1)  # tenyér a markolat (befelé) irányába
    grip = Vector((sx * P["grip_halfwidth"], 0.0, -drop))
    wrist_loc = grip - HAND_DOWN * P.get("wrist_to_grip", 0.085) - palm * P.get("palm_to_grip", 0.03)
    hand_t[s] = empty(f"CT_Hand.{s}", wrist_loc, hinge)
    rot = R.to_4x4() @ b[f"wrist.{s}"].matrix_local
    hand_rot[s] = empty(f"CT_HandRot.{s}", wrist_loc, hinge, size=0.03)
    hand_rot[s].rotation_euler = rot.to_euler()
# a csukló forgatási célpontja: tenyér befelé, ujjak lefelé-előre a markolat körül
bones = arm.data.bones
aw = arm.matrix_world
foot_t, pole = {}, {}
hip = Vector(P["hip"])
for s, sx in (("L", 1), ("R", -1)):
    rest = aw @ bones[f"foot.{s}"].matrix_local
    ankle_rest = aw @ bones[f"lowerleg02.{s}"].tail_local
    foot_t[s] = empty(f"CT_Foot.{s}", (sx * P["feet_x"], P["feet_y"], ankle_rest.z))
    foot_t[s].rotation_euler = rest.to_euler()
    pole[f"knee.{s}"] = empty(f"CT_Pole.knee.{s}", (sx * (P["feet_x"] + P.get("knee_out", 0.12)), P["feet_y"] - 1.0, 0.45))
    pole[f"elbow.{s}"] = empty(f"CT_Pole.elbow.{s}", (sx * 0.30, 0.90, 1.05))

# --- IK és megkötések ---
def signed_angle(u, v, normal):
    a = u.angle(v)
    if u.cross(v).angle(normal) < 1:
        a = -a
    return a


def rest_pole_angle(base, tip, pole_dir):
    """Pólusszög a nyugalmi pózból: a lánc a megadott irányba hajlik (térd előre, könyök hátra)."""
    bb, tb = arm.data.bones[base], arm.data.bones[tip]
    head, tail, end = bb.head_local, bb.tail_local, tb.tail_local
    pole_loc = (head + end) / 2 + pole_dir
    pole_normal = (end - head).cross(pole_loc - head)
    projected = pole_normal.cross(tail - head)
    x_axis = bb.matrix_local.to_3x3() @ Vector((1, 0, 0))
    return signed_angle(x_axis, projected, tail - head)


def ik(bone, base, target, pole_t, chain, pole_dir):
    pb = arm.pose.bones[bone]
    c = pb.constraints.new("IK")
    c.target = target
    c.pole_target = pole_t
    c.pole_angle = rest_pole_angle(base, bone, pole_dir)
    c.chain_count = chain
    c.use_tail = True
    c.iterations = 500
    return c


for s, sx in (("L", 1), ("R", -1)):
    # nyugalmi póz: a sportoló -Y felé néz; térd előre (-Y), könyök hátra (+Y) és kissé kifelé
    ik(f"lowerarm02.{s}", f"upperarm01.{s}", hand_t[s], pole[f"elbow.{s}"], 4, Vector((sx * 0.15, 0.6, 0)))
    ik(f"lowerleg02.{s}", f"upperleg01.{s}", foot_t[s], pole[f"knee.{s}"], 4, Vector((sx * 0.08, -0.6, 0)))
    cr = arm.pose.bones[f"foot.{s}"].constraints.new("COPY_ROTATION")
    cr.target = foot_t[s]
    cw = arm.pose.bones[f"wrist.{s}"].constraints.new("COPY_ROTATION")
    cw.target = hand_rot[s]

# --- Pózoló segédek (világtérben) ---
def pbm(name):
    return arm.pose.bones[name]


def rotate_world(pb, axis, angle_deg):
    """A csontot a világ egy tengelye körül forgatja a jelenlegi pózához képest."""
    bpy.context.view_layer.update()
    m = aw.inverted() @ (aw @ pb.matrix)
    loc = m.to_translation()
    rot = Matrix.Rotation(math.radians(angle_deg), 4, axis)
    new = Matrix.Translation(loc) @ rot @ Matrix.Translation(-loc) @ m
    pb.matrix = new
    bpy.context.view_layer.update()


def curl_fingers(deg, thumb):
    for s in "LR":
        for f in range(1, 6):
            for j in range(1, 4):
                n = f"finger{f}-{j}.{s}"
                if n in arm.pose.bones:
                    b = arm.pose.bones[n]
                    b.rotation_mode = "XYZ"
                    b.rotation_euler = (math.radians(thumb if f == 1 else deg), 0, 0)


root = pbm("root")
root.rotation_mode = "QUATERNION"
rest_root = aw @ bones["root"].matrix_local
for b in arm.pose.bones:
    b.rotation_mode = "QUATERNION" if b.name != "root" else b.rotation_mode


def pose_body(retract):
    for b in arm.pose.bones:
        if not b.name.startswith("finger"):
            b.rotation_quaternion = Quaternion()
            b.location = Vector()
    bpy.context.view_layer.update()
    # csípő: elhelyezés + előredöntés a csípő körül (a láb IK-val a padlón marad)
    m = Matrix.Translation(hip) @ Matrix.Rotation(math.radians(P["hinge_deg"]), 4, "X") @ \
        Matrix.Translation(-rest_root.to_translation()) @ rest_root
    root.matrix = aw.inverted() @ m
    bpy.context.view_layer.update()
    # fej: semleges nyak, tekintet a padló felé ~1 m-re (túlnyújtás nélkül)
    rotate_world(pbm("neck01"), "X", -P["head_up_deg"] * 0.6)
    rotate_world(pbm("head"), "X", -P["head_up_deg"] * 0.4)
    # lapockazárás: kulcscsontok hátra a felső helyzetben
    for s, sx in (("L", 1), ("R", -1)):
        rotate_world(pbm(f"clavicle.{s}"), "Z", -sx * P["scap_retract_deg"] * retract)


def key_pose(frame):
    for b in arm.pose.bones:
        if b.name.startswith("finger"):
            continue
        b.keyframe_insert("rotation_quaternion", frame=frame)
        b.keyframe_insert("location", frame=frame)


curl_fingers(P["finger_curl_deg"], P["thumb_curl_deg"])
for frame, phase in P["phases"]:
    th = th0 if phase == "bottom" else th1
    set_theta(th, frame)
    scn.frame_set(frame)
    pose_body(1.0 if phase == "top" else 0.0)
    key_pose(frame)

# sima, de ütemes görbék: kezdés/lassítás a fordulóknál
for ob in (pivot, hinge, arm):
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.easing = "AUTO"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"

# --- Kamera: oldalról 3/4, hátsó csap és teljes rúd a képben ---
cam_d = bpy.data.cameras.new("Camera")
cam_d.lens = SPEC.get("lens", 42)
cam = bpy.data.objects.new("Camera", cam_d)
col["camera"].objects.link(cam)
scn.camera = cam
cam.location = Vector(SPEC.get("cam_loc", [3.55, -1.25, 1.28]))
aim = Vector(SPEC.get("cam_aim", [0.0, 0.42, 0.62]))
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()

scn["tp_exercise_id"] = "t-bar-row"
scn["tp_params"] = json.dumps(P)
scn["tp_theta_deg"] = json.dumps([math.degrees(th0), math.degrees(th1)])
scn.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("TP_SCENE_OK pivot", tuple(round(x, 3) for x in PIVOT), "theta", round(math.degrees(th0), 2),
      round(math.degrees(th1), 2))
