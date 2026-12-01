"""TrainPilot #468 pilot – közös, riggelt sportoló a MakeHuman CC0 alapjaiból.

Futtatás (Blender 4.3.2, háttérben):
  blender -b --factory-startup --python tp_character.py -- <mh_root> <out.blend>

Bemenet (CC0, MakeHuman commit a8bc2d54, lásd assets-lock.json):
  makehuman/data/3dobjs/base.obj, rigs/default.mhskel, rigs/default_weights.mhw,
  targets/macrodetails/universal-male-young-{averagemuscle,maxmuscle}-averageweight.target
Kimenet: egy 'TP_Athlete' armatúra + 'TP_Body' bőrözött háló + szem/haj, méterben,
Z-fel, a karakter -Y felé néz. A ruha egyszínű, régió szerinti anyag (márkajel nélkül).
"""
import json
import math
import sys
from collections import defaultdict

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
MH, OUT = argv[0], argv[1]
D = MH + "/makehuman/data/"
SCALE = 0.1  # MakeHuman deciméter -> méter
TARGET_HEIGHT = 1.80
TARGETS = [("universal-male-young-averagemuscle-averageweight", 0.45),
           ("universal-male-young-maxmuscle-averageweight", 0.55)]


def mh_to_bl(x, y, z):
    return Vector((x * SCALE, -z * SCALE, y * SCALE))


# --- OBJ beolvasás (a vertexsorrend kell a súlyokhoz és a csontvégpontokhoz) ---
verts, groups, grp = [], defaultdict(list), None
for line in open(D + "3dobjs/base.obj", encoding="utf-8"):
    if line.startswith("v "):
        _, x, y, z = line.split()[:4]
        verts.append([float(x), float(y), float(z)])
    elif line.startswith("g "):
        grp = line.split()[1]
    elif line.startswith("f ") and grp:
        groups[grp].append([int(t.split("/")[0]) - 1 for t in line.split()[1:]])

for name, weight in TARGETS:
    for line in open(D + f"targets/macrodetails/{name}.target", encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        i, dx, dy, dz = line.split()
        v = verts[int(i)]
        v[0] += weight * float(dx); v[1] += weight * float(dy); v[2] += weight * float(dz)

skel = json.load(open(D + "rigs/default.mhskel", encoding="utf-8"))
weights = json.load(open(D + "rigs/default_weights.mhw", encoding="utf-8"))["weights"]

body_idx = sorted({i for f in groups["body"] for i in f})
ys = [verts[i][1] for i in body_idx]
height_mh = (max(ys) - min(ys)) * SCALE
fit = TARGET_HEIGHT / height_mh
foot_y = min(ys)

co = [mh_to_bl(v[0], v[1] - foot_y, v[2]) * fit for v in verts]


def joint(name):
    idx = skel["joints"][name]
    return sum((co[i] for i in idx), Vector()) / len(idx)


bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.unit_settings.system = "METRIC"

# --- Armatúra ---
arm_data = bpy.data.armatures.new("TP_Athlete")
arm = bpy.data.objects.new("TP_Athlete", arm_data)
scn.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for bname, b in skel["bones"].items():
    eb = arm_data.edit_bones.new(bname)
    eb.head, eb.tail = joint(b["head"]), joint(b["tail"])
    if (eb.tail - eb.head).length < 1e-4:
        eb.tail = eb.head + Vector((0, 0, 0.01))
    plane = skel["planes"].get(b.get("rotation_plane") or "")
    if plane:
        p1, p2, p3 = (joint(j) for j in plane)
        n = (p2 - p1).cross(p3 - p2)
        if n.length > 1e-8:
            eb.align_roll(n.normalized())
for bname, b in skel["bones"].items():
    if b.get("parent"):
        arm_data.edit_bones[bname].parent = arm_data.edit_bones[b["parent"]]
        arm_data.edit_bones[bname].use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")

# --- Hálók: test, szemek, haj ---
dominant = {}
for bname, pairs in weights.items():
    for i, w in pairs:
        if w > dominant.get(i, ("", 0))[1]:
            dominant[i] = (bname, w)

BONE = {n: (joint(b["head"]), joint(b["tail"])) for n, b in skel["bones"].items()}
HIP_Z = BONE["upperleg01.L"][0].z
KNEE_Z = BONE["lowerleg01.L"][0].z
THIGH_CUT = KNEE_Z + 0.45 * (HIP_Z - KNEE_Z)
WAIST_Z = HIP_Z + 0.11
ANKLE_Z = BONE["foot.L"][0].z
SHOULDER = {s: BONE["upperarm01." + s][0] for s in "LR"}
EYE = sum((co[i] for g in ("helper-l-eye", "helper-r-eye") for f in groups[g] for i in f), Vector()) / \
    sum(len(f) for g in ("helper-l-eye", "helper-r-eye") for f in groups[g])


NECK_Z = BONE["neck01"][0].z
ARM_LOW = ("lowerarm", "wrist", "finger", "metacarpal")


def region(face):
    """Arcközéppont alapú régió: egyenes ruhahatárok, márkajel nélküli egyszínű ruha."""
    c = sum((co[i] for i in face), Vector()) / len(face)
    votes = defaultdict(int)
    for i in face:
        votes[dominant.get(i, ("", 0))[0]] += 1
    b = max(votes, key=votes.get)
    if c.z < ANKLE_Z + 0.035 and not b.startswith(ARM_LOW):
        return "TP_Shoe"
    if b.startswith(ARM_LOW):
        return "TP_Skin"
    if b.startswith(("upperarm", "shoulder01", "clavicle")):
        side = b[-1]
        return "TP_Shirt" if (c - SHOULDER[side]).length < 0.14 else "TP_Skin"
    if b.startswith(("head", "neck", "temporalis", "oculi", "jaw", "eye", "levator", "orbicularis",
                     "cheek", "nose", "lip", "ear", "brow", "tongue", "special", "risorius", "mouth")):
        if c.z > EYE.z - 0.07 and (c.z > EYE.z + 0.05 or c.y > EYE.y + 0.085):
            return "TP_Hair"
        return "TP_Skin"
    if THIGH_CUT < c.z < WAIST_Z:
        return "TP_Shorts"
    if WAIST_Z <= c.z < NECK_Z - 0.02:
        return "TP_Shirt"
    return "TP_Skin"


def make_mesh(name, gnames, mats_fn, mat_names):
    faces = [f for g in gnames for f in groups[g]]
    used = sorted({i for f in faces for i in f})
    remap = {old: new for new, old in enumerate(used)}
    me = bpy.data.meshes.new(name)
    me.from_pydata([co[i] for i in used], [], [[remap[i] for i in f] for f in faces])
    me.update()
    for m in mat_names:
        me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    for poly, f in zip(me.polygons, faces):
        poly.material_index = mat_names.index(mats_fn(f))
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    scn.collection.objects.link(ob)
    for bname, pairs in weights.items():
        vg = None
        for i, w in pairs:
            if i in remap:
                vg = vg or ob.vertex_groups.new(name=bname)
                vg.add([remap[i]], w, "REPLACE")
    ob.parent = arm
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    return ob


def mat(name, rgb, rough, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    if sss:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Radius"].default_value = (0.9, 0.45, 0.3)
        bsdf.inputs["Subsurface Scale"].default_value = 0.01
    return m


mat("TP_Skin", (0.42, 0.25, 0.17), 0.5, 0.08)
mat("TP_Shirt", (0.018, 0.06, 0.065), 0.85)
mat("TP_Shorts", (0.025, 0.027, 0.03), 0.8)
mat("TP_Shoe", (0.32, 0.33, 0.34), 0.6)
mat("TP_Hair", (0.02, 0.013, 0.009), 0.6)
mat("TP_Eye", (0.03, 0.03, 0.035), 0.15)

body = make_mesh("TP_Body", ["body"], region, ["TP_Skin", "TP_Shirt", "TP_Shorts", "TP_Shoe", "TP_Hair"])
sub = body.modifiers.new("Subsurf", "SUBSURF")
sub.levels, sub.render_levels = 0, 1
make_mesh("TP_Eyes", ["helper-l-eye", "helper-r-eye"], lambda f: "TP_Eye", ["TP_Eye"])
arm["tp_height_m"] = TARGET_HEIGHT
arm["tp_source"] = "MakeHuman CC0 base.obj/default.mhskel/default_weights.mhw @a8bc2d54"
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("TP_CHARACTER_OK", len(skel["bones"]), "bones", len(body.data.vertices), "body verts",
      "height_m", round(TARGET_HEIGHT, 3), "fit", round(fit, 4))
