"""Semleges stúdióháttér (a felhasználó választása: „semleges stúdió"): közepes szürke, lágy vignetta,
világos és sötét alkalmazástémában is használható. Csak megjelenés: a geometriát, az EQ_/CT_ objektumokat
és a QA-t nem érinti.

Kamerasugárra: ernyőtérbeli sugárgradiens (középen világosabb, a szélek felé sötétebb szürke).
Globális megvilágításra: egyenletes semleges szürke (a bőrt és a ruhát nem színezi).
Padló: semleges szürke, lágy, enyhén fényes (finom kontaktárnyék és visszatükröződés a fényekből).
"""
import bpy

BG_CENTER = (0.46, 0.46, 0.46)   # lineáris, a kép közepe fent
BG_EDGE = (0.20, 0.20, 0.20)     # a kép széle
FLOOR = (0.30, 0.30, 0.30)
ENV_GI = (0.45, 0.45, 0.45)


def _world(scn):
    w = scn.world or bpy.data.worlds.new("Stúdió")
    scn.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    light_path = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    gi = nt.nodes.new("ShaderNodeBackground")
    gi.inputs["Color"].default_value = (*ENV_GI, 1.0)
    gi.inputs["Strength"].default_value = 0.9
    cam = nt.nodes.new("ShaderNodeBackground")
    cam.inputs["Strength"].default_value = 1.0
    texc = nt.nodes.new("ShaderNodeTexCoord")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.58, 0.0)
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.05
    ramp.color_ramp.elements[0].color = (*BG_CENTER, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (*BG_EDGE, 1.0)
    nt.links.new(texc.outputs["Window"], sub.inputs[0])
    nt.links.new(sub.outputs["Vector"], ln.inputs[0])
    nt.links.new(ln.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], cam.inputs["Color"])
    nt.links.new(light_path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(gi.outputs["Background"], mix.inputs[1])
    nt.links.new(cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def _floor():
    ob = bpy.data.objects.get("Stúdiópadló")
    if ob is None:
        return
    mat = None
    if ob.material_slots and ob.material_slots[0].material:
        mat = ob.material_slots[0].material
    if mat is None:
        mat = bpy.data.materials.new("Stúdiópadló")
        ob.data.materials.append(mat)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None) or nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*FLOOR, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    for k in ("Specular IOR Level", "Specular"):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = 0.35
            break
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _lights():
    for ob in bpy.data.objects:
        if ob.type == "LIGHT":
            ob.data.color = (1.0, 1.0, 1.0)


def apply(scn):
    _world(scn)
    _floor()
    _lights()
