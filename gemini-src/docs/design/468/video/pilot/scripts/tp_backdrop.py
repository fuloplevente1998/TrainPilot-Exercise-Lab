"""Warm off-white cyclorama. The athlete and equipment stay on the original z=0 plane."""

import math

import bpy
from mathutils import Matrix


FLOOR = (0.60, 0.55, 0.49)
WALL = (0.79, 0.74, 0.68)
ENV_GI = (0.45, 0.45, 0.45)
CURVE_RADIUS = 2.8
RADIAL_STEPS = 96
CURVE_STEPS = 12


def _world(scene):
    world = scene.world or bpy.data.worlds.new("Stúdió")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    nodes.clear()
    background = nodes.new("ShaderNodeBackground")
    background.inputs["Color"].default_value = (*ENV_GI, 1.0)
    background.inputs["Strength"].default_value = 0.9
    output = nodes.new("ShaderNodeOutputWorld")
    world.node_tree.links.new(background.outputs[0], output.inputs["Surface"])


def _material():
    material = bpy.data.materials.new("TP_WarmStudio")
    material.diffuse_color = (*FLOOR, 1.0)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.18

    position = nodes.new("ShaderNodeNewGeometry")
    xyz = nodes.new("ShaderNodeSeparateXYZ")
    blend = nodes.new("ShaderNodeMapRange")
    blend.interpolation_type = "SMOOTHSTEP"
    blend.inputs["From Max"].default_value = CURVE_RADIUS
    colors = nodes.new("ShaderNodeMixRGB")
    colors.inputs[1].default_value = (*FLOOR, 1.0)
    colors.inputs[2].default_value = (*WALL, 1.0)

    # The low wall fill is zero on the flat floor, preserving the contact shadows.
    wall_fill = nodes.new("ShaderNodeMath")
    wall_fill.operation = "MULTIPLY"
    wall_fill.inputs[1].default_value = 0.42
    bsdf.inputs["Emission Color"].default_value = (*WALL, 1.0)
    links.new(position.outputs["Position"], xyz.inputs[0])
    links.new(xyz.outputs["Z"], blend.inputs["Value"])
    links.new(blend.outputs["Result"], colors.inputs[0])
    links.new(colors.outputs[0], bsdf.inputs["Base Color"])
    links.new(blend.outputs["Result"], wall_fill.inputs[0])
    links.new(wall_fill.outputs[0], bsdf.inputs["Emission Strength"])
    return material


def _cyclorama(scene):
    stage = bpy.data.objects["Stúdiópadló"]
    camera_distance = scene.camera.location.xy.length
    floor_radius = max(4.5, camera_distance + 1.0)
    profile = []
    for step in range(CURVE_STEPS + 1):
        angle = math.pi / 2 * step / CURVE_STEPS
        profile.append((floor_radius + CURVE_RADIUS * math.sin(angle),
                        CURVE_RADIUS * (1.0 - math.cos(angle))))
    profile.append((floor_radius + CURVE_RADIUS, 8.0))

    circle = [(math.cos(a), math.sin(a))
              for a in (2 * math.pi * step / RADIAL_STEPS for step in range(RADIAL_STEPS))]
    vertices = [(radius * x, radius * y, height) for radius, height in profile for x, y in circle]
    faces = [tuple(range(RADIAL_STEPS))]
    for ring in range(len(profile) - 1):
        inner = ring * RADIAL_STEPS
        outer = inner + RADIAL_STEPS
        for i in range(RADIAL_STEPS):
            j = (i + 1) % RADIAL_STEPS
            faces.append((inner + i, outer + i, outer + j, inner + j))

    mesh = bpy.data.meshes.new("TP_StudioCyclorama")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    stage.data = mesh
    stage.matrix_world = Matrix.Identity(4)
    mesh.materials.append(_material())


def apply(scene):
    _world(scene)
    _cyclorama(scene)
    for obj in bpy.data.objects:
        if obj.type == "LIGHT":
            obj.data.color = (1.0, 1.0, 1.0)
