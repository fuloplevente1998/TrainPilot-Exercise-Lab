"""A közös karakter texturált változata: character.blend -> character-textured.blend (TP_Body geometriája változatlan).

blender -b shared/character.blend --python-exit-code 1 --python scripts/tp_texture_character.py -- \
    <makehuman_root> <makehuman_system_assets_dir> <textures_dir> <out.blend>

<makehuman_root>: a MakeHuman forrás (makehuman/data/3dobjs/base.obj, targets/macrodetails, rigs/default_weights.mhw)
ugyanabból a commitból, mint a tp_character.py (a8bc2d54); <makehuman_system_assets_dir>: a CC0 system assets
csomag (hair/short02, clothes/shoes06). Csak a hálók és MHCLO-illesztések kellenek; a shoes06 diffúz textúrája
(gyártói jelzés-szerű csíkok) NEM kerül be.

Mit csinál (és mit NEM):
- TP_Athlete (163 csont), TP_Body, TP_Eyes: objektum, csont, vertex-csoport, módosító, csúcs- és lapszám,
  csúcspozíció és lapanyag-index VÁLTOZATLAN (ellenőrizve; eltérésnél leáll). A QA a TP_Body pózolt csúcsait és
  az EQ_ hálókat méri, ezekhez nem nyúlunk.
- TP_Body: 'UVMap' a MakeHuman base.obj-ból (a lapsorrend azonos, mert a tp_character.py ugyanebből a 'body'
  csoportból épít) + rest-pózú pont-attribútumok: tp_rest (rest-pozíció), tp_arm (karcsont-súlyösszeg),
  tp_scalp (a hajháló alatti fejbőr), tp_hidden (a cipő alá kerülő lábfej, a shoes06 delete_verts listája).
  A ruhahatárt a shader pixelenként számolja a tp_rest-ből ugyanazokkal a síkokkal, mint a tp_character.py
  régió-szabálya (comb, derék, nyak, váll) -> egyenes szegély a lépcsős lap-határ helyett, ugyanaz a ruha.
- TP_Eyes: tp_eye_dir (rest-irány a szemgolyó középpontjától) -> procedurális sclera/írisz/pupilla.
- Új objektumok a 'TP_Attire' gyűjteményben (a tp_rig.py a scene gyökér-gyűjteményének közvetlen objektumait
  leválasztja, a gyűjteményt nem): TP_HairMesh (MH short02) és TP_ShoesMesh (MH shoes06 háló, saját anyag),
  MHCLO-illesztéssel a morfolt alaphálóra, Armature módosítóval a TP_Athlete-re.
- Képek (becsomagolva): skin_albedo.jpg, hair_short02_albedo.png (prep_textures.py, MakeHuman CC0). Minden más
  saját procedurális csomópont, pixel alatti finom minta nélkül (16 mintás render villogásmentessége).
"""
import hashlib
import json
import sys
from collections import defaultdict

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
MH, MHSYS, TEX, OUT = argv[0], argv[1], argv[2], argv[3]
D = MH + "/makehuman/data/"
SCALE, TARGET_HEIGHT = 0.1, 1.80
TARGETS = [("universal-male-young-averagemuscle-averageweight", 0.45),
           ("universal-male-young-maxmuscle-averageweight", 0.55)]
BASE_SHA = "6630a6c99b8a09cacda4dc957d518409da1b195685fbe1daa579e41333e3ff9e"
assert hashlib.sha256(open(bpy.data.filepath, "rb").read()).hexdigest() == BASE_SHA, "nem a rögzített alap"

arm = bpy.data.objects["TP_Athlete"]
body = bpy.data.objects["TP_Body"]
eyes = bpy.data.objects["TP_Eyes"]
scn = bpy.context.scene
me = body.data


def fingerprint(o):
    return (len(o.data.vertices), len(o.data.polygons), [g.name for g in o.vertex_groups],
            [(m.name, m.type, getattr(m, "levels", None), getattr(m, "render_levels", None)) for m in o.modifiers],
            [tuple(v.co) for v in o.data.vertices], [p.material_index for p in o.data.polygons],
            [m.name for m in o.data.materials], o.parent.name if o.parent else None, tuple(map(tuple, o.matrix_world)))


FP = {o.name: fingerprint(o) for o in (body, eyes)}
BONES = [(b.name, tuple(b.head_local), tuple(b.tail_local)) for b in arm.data.bones]

# --- MakeHuman base.obj: UV + morfolt MH-térbeli csúcsok (ugyanúgy, mint a tp_character.py) ---
verts, vts, faces = [], [], defaultdict(list)
grp = None
for line in open(D + "3dobjs/base.obj", encoding="utf-8"):
    if line.startswith("v "):
        verts.append([float(x) for x in line.split()[1:4]])
    elif line.startswith("vt "):
        vts.append([float(x) for x in line.split()[1:3]])
    elif line.startswith("g "):
        grp = line.split()[1]
    elif line.startswith("f ") and grp:
        tok = [t.split("/") for t in line.split()[1:]]
        faces[grp].append(([int(p[0]) - 1 for p in tok], [int(p[1]) - 1 for p in tok]))
for name, weight in TARGETS:
    for line in open(D + f"targets/macrodetails/{name}.target", encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        i, dx, dy, dz = line.split()
        v = verts[int(i)]
        v[0] += weight * float(dx); v[1] += weight * float(dy); v[2] += weight * float(dz)
body_faces = faces["body"]
body_idx = sorted({i for f, _ in body_faces for i in f})
ys = [verts[i][1] for i in body_idx]
fit = TARGET_HEIGHT / ((max(ys) - min(ys)) * SCALE)
foot_y = min(ys)


def mh_to_bl(v):
    return Vector((v[0] * SCALE, -v[2] * SCALE, (v[1] - foot_y) * SCALE)) * fit


remap = {old: new for new, old in enumerate(body_idx)}
assert len(me.polygons) == len(body_faces) and len(me.vertices) == len(body_idx)
for poly, (vi, _) in zip(me.polygons, body_faces):
    assert list(poly.vertices) == [remap[i] for i in vi], "lapsorrend eltér"
morph_err = max((mh_to_bl(verts[old]) - me.vertices[new].co).length for old, new in remap.items())
assert morph_err < 1e-4, f"morfolt csúcs-rekonstrukció eltér: {morph_err}"

uv = me.uv_layers.new(name="UVMap")
for poly, (_, ti) in zip(me.polygons, body_faces):
    for li, t in zip(poly.loop_indices, ti):
        uv.data[li].uv = vts[t]


# --- MHCLO proxy-illesztés (MakeHuman proxy.py getCoords képlete) ---
def ranges(tokens):
    out, i = set(), 0
    while i < len(tokens):
        a = int(tokens[i])
        if i + 2 < len(tokens) and tokens[i + 1] == "-":
            out.update(range(a, int(tokens[i + 2]) + 1)); i += 3
        else:
            out.add(a); i += 1
    return out


def read_mhclo(path):
    d = {"scale": {}, "refs": [], "w": [], "off": [], "delete": set()}
    mode = None
    for line in open(path, encoding="utf-8"):
        s = line.split("#")[0].strip()
        if not s:
            continue
        t = s.split()
        if t[0][0].isalpha():
            if t[0] in ("x_scale", "y_scale", "z_scale"):
                d["scale"][t[0][0]] = (int(t[1]), int(t[2]), float(t[3]))
            elif t[0] == "verts":
                mode = "v"
            elif t[0] == "delete_verts":
                mode = "d"
            continue
        if mode == "v":
            if len(t) == 1:
                d["refs"].append((int(t[0]),) * 3); d["w"].append((1.0, 0.0, 0.0)); d["off"].append((0.0, 0.0, 0.0))
            else:
                d["refs"].append(tuple(int(x) for x in t[0:3]))
                d["w"].append(tuple(float(x) for x in t[3:6]))
                d["off"].append(tuple(float(x) for x in t[6:9]))
        elif mode == "d":
            d["delete"] |= ranges(t)
    return d


attire = bpy.data.collections.new("TP_Attire")
scn.collection.children.link(attire)
base_w = json.load(open(D + "rigs/default_weights.mhw", encoding="utf-8"))["weights"]


def proxy(folder, stem, obj_name, mhw=None):
    clo = read_mhclo(f"{folder}/{stem}.mhclo")
    sc = []
    for ax, k in (("x", 0), ("y", 1), ("z", 2)):
        a, b, den = clo["scale"][ax]
        sc.append(abs(verts[a][k] - verts[b][k]) / den)
    nv, pvt, pf = 0, [], []
    for line in open(f"{folder}/{stem}.obj", encoding="utf-8"):
        if line.startswith("v "):
            nv += 1
        elif line.startswith("vt "):
            pvt.append([float(x) for x in line.split()[1:3]])
        elif line.startswith("f "):
            tok = [t.split("/") for t in line.split()[1:]]
            pf.append(([int(p[0]) - 1 for p in tok], [int(p[1]) - 1 if len(p) > 1 and p[1] else -1 for p in tok]))
    assert nv == len(clo["refs"]), (stem, nv, len(clo["refs"]))
    co = [mh_to_bl([sum(w[j] * verts[r[j]][k] for j in range(3)) + o[k] * sc[k] for k in range(3)])
          for r, w, o in zip(clo["refs"], clo["w"], clo["off"])]
    pm = bpy.data.meshes.new(obj_name)
    pm.from_pydata(co, [], [vi for vi, _ in pf])
    pm.update()
    if pvt:
        puv = pm.uv_layers.new(name="UVMap")
        for poly, (_, ti) in zip(pm.polygons, pf):
            for li, t in zip(poly.loop_indices, ti):
                puv.data[li].uv = pvt[t] if t >= 0 else (0.0, 0.0)
    for poly in pm.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(obj_name, pm)
    attire.objects.link(ob)
    if mhw:  # a proxy saját súlyfájlja
        for bname, pairs in json.load(open(f"{folder}/{mhw}", encoding="utf-8"))["weights"].items():
            if pairs:
                g = ob.vertex_groups.new(name=bname)
                for i, w in pairs:
                    g.add([i], w, "REPLACE")
    else:  # a referenciacsúcsok súlyaiból interpolálva
        per = defaultdict(dict)
        for bname, pairs in base_w.items():
            for i, w in pairs:
                per[i][bname] = w
        groups = {}
        for vi_, (r, w) in enumerate(zip(clo["refs"], clo["w"])):
            acc = defaultdict(float)
            for j in range(3):
                for bname, bw in per.get(r[j], {}).items():
                    acc[bname] += w[j] * bw
            tot = sum(x for x in acc.values() if x >= 1e-3) or 1.0
            for bname, x in acc.items():
                if x >= 1e-3:
                    groups[bname] = groups.get(bname) or ob.vertex_groups.new(name=bname)
                    groups[bname].add([vi_], x / tot, "REPLACE")
    assert all(g.name in arm.data.bones for g in ob.vertex_groups), stem
    ob.parent = arm
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    rz = pm.attributes.new("tp_rest", "FLOAT_VECTOR", "POINT")
    for v in pm.vertices:
        rz.data[v.index].vector = v.co
    return ob, clo


hair, _ = proxy(MHSYS + "/hair/short02", "short02", "TP_HairMesh")
shoes, shoe_clo = proxy(MHSYS + "/clothes/shoes06", "shoes06", "TP_ShoesMesh", mhw="shoes06.mhw")

# --- TP_Body rest-attribútumok ---
B = arm.data.bones
mw = arm.matrix_world


def jz(n, end="head"):
    return mw @ (B[n].head_local if end == "head" else B[n].tail_local)


HIP_Z, KNEE_Z = jz("upperleg01.L").z, jz("lowerleg01.L").z
THIGH_CUT = KNEE_Z + 0.45 * (HIP_Z - KNEE_Z)
WAIST_Z = HIP_Z + 0.11
ANKLE_Z = jz("foot.L").z
NECK = jz("neck01")
SH = {s: jz("upperarm01." + s) for s in "LR"}
ADIR = {s: (jz("lowerarm01." + s) - SH[s]).normalized() for s in "LR"}

for an, at in (("tp_rest", "FLOAT_VECTOR"), ("tp_arm", "FLOAT"), ("tp_hidden", "FLOAT"), ("tp_scalp", "FLOAT")):
    me.attributes.new(an, at, "POINT")
# (új attribútum létrehozása érvényteleníti a korábbi Python-hivatkozásokat, ezért csak utána kérjük le)
rest, armw, hid, scalp = (me.attributes[an] for an in ("tp_rest", "tp_arm", "tp_hidden", "tp_scalp"))
gname = {g.index: g.name for g in body.vertex_groups}
ARMB = ("upperarm", "lowerarm", "wrist", "finger", "metacarpal")
EYE_Z = sum(v.co.z for v in eyes.data.vertices) / len(eyes.data.vertices)
hbvh = BVHTree.FromPolygons([v.co for v in hair.data.vertices], [p.vertices for p in hair.data.polygons])
inv = {new: old for old, new in remap.items()}
n_hidden = 0
for v in me.vertices:
    rest.data[v.index].vector = v.co
    tot = sum(g.weight for g in v.groups) or 1.0
    armw.data[v.index].value = sum(g.weight for g in v.groups if gname[g.group].startswith(ARMB)) / tot
    h = 1.0 if inv[v.index] in shoe_clo["delete"] else 0.0
    hid.data[v.index].value = h
    n_hidden += int(h)
    hit = hbvh.ray_cast(v.co + v.normal * 0.0005, v.normal, 0.035)
    # homlok/arc: a frufru alatti bőr nem sötét (csak a hajvonal fölött és oldalt/hátul)
    face = v.co.z < EYE_Z + (0.075 if v.normal.y < -0.3 else 0.03)
    scalp.data[v.index].value = 1.0 if hit[0] is not None and not face else 0.0

# szem
em = eyes.data
side = [0 if v.co.x > 0 else 1 for v in em.vertices]
cen = [sum((v.co for v in em.vertices if side[v.index] == s), Vector()) / max(1, side.count(s)) for s in (0, 1)]
ed = em.attributes.new("tp_eye_dir", "FLOAT_VECTOR", "POINT")
for v in em.vertices:
    ed.data[v.index].vector = (v.co - cen[side[v.index]]).normalized()


# --- anyagok ---
def image(name):
    img = bpy.data.images.load(TEX + "/" + name, check_existing=False)
    img.name = name
    img.pack()
    return img


class N:
    """Rövid csomópont-építő (anyaghoz vagy csomópont-csoporthoz)."""

    def __init__(self, tree, out):
        self.nt, self.out = tree, out

    @classmethod
    def material(cls, mat):
        mat.use_nodes = True
        mat.node_tree.nodes.clear()
        n = cls(mat.node_tree, None)
        n.out = n.new("ShaderNodeOutputMaterial").inputs["Surface"]
        return n

    def new(self, kind, **props):
        x = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(x, k, v)
        return x

    def link(self, a, b):
        if isinstance(a, (int, float)):
            b.default_value = a
        elif isinstance(a, tuple):
            b.default_value = (*a, 1.0) if len(a) == 3 and len(b.default_value) == 4 else a
        else:
            self.nt.links.new(a, b)

    def math(self, op, a, b=0.0, clamp=False):
        m = self.new("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.link(a, m.inputs[0])
        self.link(b, m.inputs[1])
        return m.outputs[0]

    def attr(self, name, out="Fac"):
        return self.new("ShaderNodeAttribute", attribute_name=name).outputs[out]

    def xyz(self, vec):
        s = self.new("ShaderNodeSeparateXYZ")
        self.link(vec, s.inputs[0])
        return s.outputs

    def step(self, x, edge, width=0.0015, above=True):
        """Puha lépcső (élsimított szegély): x > edge -> 1 (above), szélesség ~1,5 mm rest-térben."""
        mr = self.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.link(x, mr.inputs["Value"])
        self.link(edge - width, mr.inputs["From Min"])
        self.link(edge + width, mr.inputs["From Max"])
        return mr.outputs["Result"] if above else self.math("SUBTRACT", 1.0, mr.outputs["Result"])

    def maprange(self, x, a, b, lo, hi):
        mr = self.new("ShaderNodeMapRange")
        self.link(x, mr.inputs["Value"])
        for k, v in (("From Min", a), ("From Max", b), ("To Min", lo), ("To Max", hi)):
            self.link(v, mr.inputs[k])
        return mr.outputs["Result"]

    def mixrgb(self, fac, a, b):
        m = self.new("ShaderNodeMix", data_type="RGBA")
        self.link(fac, m.inputs["Factor"])
        self.link(a, m.inputs[6])
        self.link(b, m.inputs[7])
        return m.outputs[2]

    def mixsh(self, fac, a, b):
        m = self.new("ShaderNodeMixShader")
        self.link(fac, m.inputs["Fac"])
        self.link(a, m.inputs[1])
        self.link(b, m.inputs[2])
        return m.outputs[0]

    def uv(self):
        return self.new("ShaderNodeUVMap", uv_map="UVMap").outputs["UV"]

    def noise(self, vec, scale, detail=2.0):
        x = self.new("ShaderNodeTexNoise")
        x.inputs["Scale"].default_value = scale
        x.inputs["Detail"].default_value = detail
        self.link(vec, x.inputs["Vector"])
        return x.outputs["Fac"]

    def bsdf(self, color, **inp):
        b = self.new("ShaderNodeBsdfPrincipled")
        self.link(color, b.inputs["Base Color"])
        for k, v in inp.items():
            self.link(v, b.inputs[k])
        return b

    def fabric(self, rgb, var, scale, **inp):
        """Egyszínű, márkajel nélküli szövet: széles (~2-3 cm) tónusingadozás + sheen; pixel alatti minta nincs."""
        f = self.maprange(self.noise(self.uv(), scale), 0.3, 0.7, 1.0 - var, 1.0 + var)
        c = self.new("ShaderNodeCombineColor")
        for i in range(3):
            self.link(self.math("MULTIPLY", f, rgb[i]), c.inputs[i])
        base = {"Sheen Roughness": 0.45, "Sheen Tint": (0.75, 0.8, 0.8), "Specular IOR Level": 0.3}
        base.update(inp)
        return self.bsdf(c.outputs[0], **base).outputs[0]


HAIR_RGB = (0.030, 0.020, 0.014)
SHIRT_RGB, SHORTS_RGB = (0.018, 0.06, 0.065), (0.025, 0.027, 0.03)   # a base TP_Shirt / TP_Shorts színe
SOCK_RGB = (0.62, 0.62, 0.60)

# Egy közös test-felület csoport: a TP_Body minden anyaghelye ezt használja; a régió pixelenként a tp_rest-ből.
grp = bpy.data.node_groups.new("TP_BodySurface", "ShaderNodeTree")
grp.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
g = N(grp, None)
g.out = g.new("NodeGroupOutput").inputs[0]
px, py, pz = g.xyz(g.attr("tp_rest", "Vector"))
armw_ = g.attr("tp_arm")
torso = g.step(armw_, 0.5, 0.05, above=False)     # törzs/láb (a kar nem)
arm_core = g.step(armw_, 0.8, 0.05)                # biztosan kar: a hónalj-átmenet (0,5–0,8) a pólóhoz tartozik
# rövid ujj: a vállízülettől a felkar irányában mért távolság (bal/jobb a rest-x előjele szerint)
sl = []
for s in "LR":
    d = g.new("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    sub = g.new("ShaderNodeVectorMath", operation="SUBTRACT")
    g.link(g.attr("tp_rest", "Vector"), sub.inputs[0])
    sub.inputs[1].default_value = SH[s]
    g.link(sub.outputs[0], d.inputs[0])
    d.inputs[1].default_value = ADIR[s]
    sl.append(d.outputs["Value"])
left = g.step(px, 0.0, 0.001)
along = g.math("ADD", g.math("MULTIPLY", sl[0], left), g.math("MULTIPLY", sl[1], g.math("SUBTRACT", 1.0, left)))
bare_arm = g.math("MULTIPLY", arm_core, g.step(along, 0.105))
# kerek nyakkivágás: a nyak tengelyétől mért vízszintes távolság (elöl kissé mélyebb), a nyak fölött bőr
dx = g.math("SUBTRACT", px, NECK.x)
dy = g.math("SUBTRACT", py, NECK.y - 0.012)
radial = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", dx, dx), g.math("MULTIPLY", dy, dy)))
neck_skin = g.math("MULTIPLY", g.step(radial, 0.068, 0.004, above=False), g.step(pz, NECK.z - 0.08, 0.01))
neck_skin = g.math("MAXIMUM", neck_skin, g.step(pz, NECK.z + 0.03))
shirt = g.math("MULTIPLY", g.step(pz, WAIST_Z), g.math("SUBTRACT", 1.0, bare_arm))
shirt = g.math("MULTIPLY", shirt, g.math("SUBTRACT", 1.0, neck_skin))
shorts = g.math("MULTIPLY", g.math("MULTIPLY", torso, g.step(pz, THIGH_CUT)), g.step(pz, WAIST_Z, above=False))
SOCK_TOP = ANKLE_Z + 0.07   # rövid sportzokni: a shoes06 zokniszára e fölött nem látszik, a láb bőre igen
sock = g.math("MULTIPLY", torso, g.step(pz, SOCK_TOP, above=False))
hidden = g.math("MULTIPLY", g.step(g.attr("tp_hidden"), 0.5, 0.25), g.step(pz, SOCK_TOP - 0.006, above=False))
# bőr: CC0 albedó + fejbőr-sötétítés a haj alatt; mérsékelt Christensen-Burley SSS (16 mintán kis zaj)
tex = g.new("ShaderNodeTexImage", interpolation="Linear")
tex.image = image("skin_albedo.jpg")
g.link(g.uv(), tex.inputs["Vector"])
skin_col = g.mixrgb(g.attr("tp_scalp"), tex.outputs["Color"], HAIR_RGB)
skin = g.bsdf(skin_col, **{"Roughness": 0.52, "Specular IOR Level": 0.45, "IOR": 1.4, "Subsurface Weight": 0.25,
                          "Subsurface Radius": (1.0, 0.40, 0.22), "Subsurface Scale": 0.006})
skin.subsurface_method = "BURLEY"
sh = skin.outputs[0]
sh = g.mixsh(sock, sh, g.fabric(SOCK_RGB, 0.04, 55.0, **{"Roughness": 0.9, "Sheen Weight": 0.5}))
sh = g.mixsh(shorts, sh, g.fabric(SHORTS_RGB, 0.06, 55.0, **{"Roughness": 0.78, "Sheen Weight": 0.45}))
sh = g.mixsh(shirt, sh, g.fabric(SHIRT_RGB, 0.06, 55.0, **{"Roughness": 0.82, "Sheen Weight": 0.55}))
sh = g.mixsh(hidden, sh, g.new("ShaderNodeBsdfTransparent").outputs[0])
g.link(sh, g.out)

for m in me.materials:
    n = N.material(m)
    gn = n.new("ShaderNodeGroup")
    gn.node_tree = grp
    n.link(gn.outputs[0], n.out)

# hajháló: CC0 short02 albedó; az alfa bináris küszöb (0,5) -> nincs sztochasztikus áttetszőség-zaj
hm = bpy.data.materials.new("TP_HairCard")
hair.data.materials.append(hm)
n = N.material(hm)
tex = n.new("ShaderNodeTexImage", interpolation="Linear")
tex.image = image("hair_short02_albedo.png")
tex.image.alpha_mode = "STRAIGHT"
n.link(n.uv(), tex.inputs["Vector"])
b = n.bsdf(tex.outputs["Color"], **{"Roughness": 0.55, "Specular IOR Level": 0.3, "IOR": 1.55,
                                    "Alpha": n.math("GREATER_THAN", tex.outputs["Alpha"], 0.5)})
n.link(b.outputs[0], n.out)

# cipő (shoes06 háló, saját anyag): sötétszürke felsőrész, világos gumitalp, fehér zokni (UV-sziget), SOCK_TOP fölött levágva
sm = bpy.data.materials.new("TP_ShoeUpper")
shoes.data.materials.append(sm)
n = N.material(sm)
sx, sy, sz = n.xyz(n.attr("tp_rest", "Vector"))
sole = n.step(sz, 0.022, 0.002, above=False)
# a shoes06 zokni-része külön UV-sziget (u > 0,74, v < 0,17) -> zokni; a többi cipő
su, sv, _ = n.xyz(n.uv())
cuff = n.math("MULTIPLY", n.step(su, 0.74, 0.002), n.step(sv, 0.17, 0.002, above=False))
upper = n.bsdf((0.10, 0.105, 0.11), **{"Roughness": 0.55, "Specular IOR Level": 0.4, "Sheen Weight": 0.2})
rub = n.bsdf((0.72, 0.72, 0.70), **{"Roughness": 0.75, "Specular IOR Level": 0.35})
sockb = n.fabric(SOCK_RGB, 0.04, 55.0, **{"Roughness": 0.9, "Sheen Weight": 0.5})
x = n.mixsh(cuff, n.mixsh(sole, upper.outputs[0], rub.outputs[0]), sockb)
cut = n.math("LESS_THAN", sz, SOCK_TOP)  # bináris (determinisztikus) levágás, nincs áttetszőség-zaj
n.link(n.mixsh(cut, n.new("ShaderNodeBsdfTransparent").outputs[0], x), n.out)

# szem: procedurális sclera/írisz/pupilla a rest-irányból (-Y a tekintet)
n = N.material(bpy.data.materials["TP_Eye"])
dot = n.new("ShaderNodeVectorMath", operation="DOT_PRODUCT")
n.link(n.attr("tp_eye_dir", "Vector"), dot.inputs[0])
dot.inputs[1].default_value = (0.0, -1.0, 0.0)
ramp = n.new("ShaderNodeValToRGB")
el = ramp.color_ramp.elements
el[0].position, el[0].color = 0.80, (0.62, 0.58, 0.54, 1.0)
el[1].position, el[1].color = 0.82, (0.10, 0.055, 0.03, 1.0)
el.new(0.955).color = (0.07, 0.04, 0.02, 1.0)
el.new(0.965).color = (0.004, 0.004, 0.004, 1.0)
n.link(dot.outputs["Value"], ramp.inputs["Fac"])
b = n.bsdf(ramp.outputs["Color"], **{"Roughness": 0.08, "Specular IOR Level": 0.6, "IOR": 1.376,
                                     "Coat Weight": 0.5, "Coat Roughness": 0.02})
n.link(b.outputs[0], n.out)

# --- változatlanság-ellenőrzés + mentés ---
for o in (body, eyes):
    assert fingerprint(o) == FP[o.name], f"{o.name} megváltozott"
assert [(b.name, tuple(b.head_local), tuple(b.tail_local)) for b in arm.data.bones] == BONES and len(BONES) == 163
assert [o.name for o in scn.collection.objects] == ["TP_Athlete", "TP_Body", "TP_Eyes"]
arm["tp_character_variant"] = "textured"
arm["tp_textures"] = "skin_albedo.jpg, hair_short02_albedo.png (MakeHuman CC0, becsomagolva)"
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print("TP_TEXTURED_OK", f"morph_err={morph_err:.1e}", f"hair_v={len(hair.data.vertices)}",
      f"shoe_v={len(shoes.data.vertices)}", f"hidden_v={n_hidden}",
      f"scalp_v={sum(1 for d in scalp.data if d.value > 0)}",
      f"ANKLE_Z={ANKLE_Z:.3f} THIGH_CUT={THIGH_CUT:.3f} WAIST_Z={WAIST_Z:.3f} NECK_Z={NECK.z:.3f}")
