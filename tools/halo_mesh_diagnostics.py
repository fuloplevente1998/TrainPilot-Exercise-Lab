"""Report rendered mesh intersections in the halo pose, including hair and hands."""

from collections import Counter

import bpy
from mathutils.bvhtree import BVHTree


ARMS = ("upper.L", "upper.R", "forearm.L", "forearm.R", "hand.L", "hand.R")
SKIN_PAIRS = (
    *(("head", arm) for arm in ARMS),
    *(("trunk", arm) for arm in ARMS if not arm.startswith("upper.")),
    *((left, right) for left in ARMS if left.endswith(".L")
      for right in ARMS if right.endswith(".R")),
)


def _region(name):
    if name.startswith(("head", "jaw", "eye", "tongue", "neck")):
        return "head"
    if name.startswith("upperarm"):
        return f"upper.{name[-1]}"
    if name.startswith("lowerarm"):
        return f"forearm.{name[-1]}"
    if name.startswith(("wrist", "finger", "metacarpal")):
        return f"hand.{name[-1]}"
    return "trunk"


def probe(scene):
    body = scene.objects["TP_Body"]
    groups = {g.index: _region(g.name) for g in body.vertex_groups}
    regions = []
    for vertex in body.data.vertices:
        dominant = max(vertex.groups, key=lambda group: group.weight, default=None)
        regions.append(groups[dominant.group] if dominant is not None else "trunk")
    faces = {k: [] for k in ("head", "trunk", *ARMS)}
    for polygon in body.data.polygons:
        face = tuple(polygon.vertices)
        region = Counter(regions[index] for index in face).most_common(1)[0][0]
        faces[region].append(face)
    bell = [ob for ob in scene.objects["EQ_Kettlebell.C"].children_recursive if ob.type == "MESH"]
    return body, faces, scene.objects.get("TP_HairMesh"), bell


def _evaluated_mesh(obj, depsgraph):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        points = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
        return points, [tuple(polygon.vertices) for polygon in mesh.polygons]
    finally:
        evaluated.to_mesh_clear()


def _mesh_tree(obj, depsgraph):
    return BVHTree.FromPolygons(*_evaluated_mesh(obj, depsgraph))


def overlaps(data):
    body, faces, hair, bell = data
    depsgraph = bpy.context.evaluated_depsgraph_get()
    points, _ = _evaluated_mesh(body, depsgraph)
    skin = {name: BVHTree.FromPolygons(points, polygons) for name, polygons in faces.items()}
    hair_tree = _mesh_tree(hair, depsgraph) if hair is not None else None
    found = {}
    for a, b in SKIN_PAIRS:
        pairs = skin[a].overlap(skin[b])
        count = sum(not set(faces[a][i]).intersection(faces[b][j]) for i, j in pairs)
        if count:
            found[f"{a}/{b}"] = count
    if hair_tree is not None:
        for region in ARMS:
            count = len(hair_tree.overlap(skin[region]))
            if count:
                found[f"hair/{region}"] = count
    for part in bell:
        tree = _mesh_tree(part, depsgraph)
        label = part.name.removeprefix("EQ_Kettlebell.C_")
        for region, region_tree in skin.items():
            # Hands wrap around the tubes. The solid bell body must clear every region.
            if region.startswith("hand.") and label != "Body":
                continue
            count = len(tree.overlap(region_tree))
            if count:
                found[f"bell.{label}/{region}"] = count
        if hair_tree is not None:
            count = len(tree.overlap(hair_tree))
            if count:
                found[f"bell.{label}/hair"] = count
    return found
