"""Közös stúdió: a korábbi T-rúd pilot világa, padlója és három area-fénye (újrahasznosítva).

A régi `t-bar-row/t-bar-row.blend` fájlból csak ezek kerülnek át; a régi, alakváltozatokba
sütött karakter és rúd nem. Minden pilotjelenet ugyanezt a stúdiót használja.
"""
import bpy

STUDIO_OBJECTS = ["Stúdiópadló", "Area", "Area.001", "Area.002"]
PIVOT_OBJECTS = ["Talplemez", "Csapágybak", "Csapágybak.001"]


def append_from(blend, names, collection):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in names]
        dst.worlds = [w for w in src.worlds if w == "Stúdió"]
    for ob in dst.objects:
        collection.objects.link(ob)
    return {ob.name: ob for ob in dst.objects}, (dst.worlds[0] if dst.worlds else None)


def setup_render(scene, res=(784, 576), fps=24, samples=48):
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = res[0], res[1], 100
    r.fps, r.fps_base = fps, 1.0
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.film_transparent = False
    c = scene.cycles
    c.device = "CPU"
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.03
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces = 6
    c.seed = 468
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.6


def collection(scene, name):
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col
