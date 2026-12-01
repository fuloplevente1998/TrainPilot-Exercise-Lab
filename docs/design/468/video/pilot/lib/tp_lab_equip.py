"""Közös procedurális eszköz-geometriák a TrainPilot Exercise Labhoz (Blender 4.3.2).

Minden eszköz az 'equipment' gyűjteménybe kerül EQ_* névvel, méterben,
merev komponensek külön objektumokként, a kábeles/szalagos eszközök valós
deformálódó vagy csigán vezetett szegmensekkel.
"""
import math
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


def _mats():
    def m(name, rgb, metal=0.0, rough=0.5):
        mat = bpy.data.materials.get(name)
        if mat:
            return mat
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1.0)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        return mat

    return {
        "steel": m("EQ_Steel", (0.60, 0.62, 0.64), 1.0, 0.30),
        "dark": m("EQ_DarkMetal", (0.04, 0.042, 0.046), 0.45, 0.50),
        "rubber": m("EQ_Rubber", (0.015, 0.016, 0.018), 0.0, 0.72),
        "pad": m("EQ_BenchPad", (0.025, 0.028, 0.032), 0.0, 0.64),
        "rope": m("EQ_Rope", (0.08, 0.075, 0.065), 0.0, 0.85),
        "band": m("EQ_Band", (0.04, 0.28, 0.32), 0.0, 0.55),
        "wood": m("EQ_PlyoWood", (0.42, 0.30, 0.18), 0.0, 0.62),
        "accent": m("EQ_AccentTeal", (0.02, 0.32, 0.36), 0.2, 0.40),
    }


def _link_eq(col, ob):
    for c in ob.users_collection:
        c.objects.unlink(ob)
    col["equipment"].objects.link(ob)
    return ob


def make_cyl(col, name, r, depth, axis="X", mat=None, loc=(0, 0, 0), parent=None, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth)
    ob = _link_eq(col, bpy.context.active_object)
    ob.name = name
    ob.data.name = name
    if axis == "X":
        ob.data.transform(Matrix.Rotation(math.radians(90), 4, "Y"))
    elif axis == "Y":
        ob.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))
    bpy.ops.object.shade_smooth()
    if mat:
        ob.data.materials.append(mat)
    if parent:
        ob.parent = parent
    ob.location = loc
    return ob


def make_box(col, name, dims, loc=(0, 0, 0), rot_deg=(0, 0, 0), mat=None, parent=None, bevel=0.006):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*dims, 1.0)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col["equipment"].objects.link(ob)
    if mat:
        ob.data.materials.append(mat)
    if parent:
        ob.parent = parent
    ob.location = loc
    ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if bevel > 0:
        bv = ob.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments = bevel, 2
    return ob


def make_dumbbell(col, suffix="", axis="X", handle_len=0.13, handle_r=0.015, plate_r=0.068, plate_w=0.042):
    mats = _mats()
    tag = f".{suffix}" if suffix else ""
    root = bpy.data.objects.new(f"EQ_Dumbbell{tag}", None)
    root.empty_display_type = "ARROWS"
    root.empty_display_size = 0.05
    col["equipment"].objects.link(root)
    make_cyl(col, f"EQ_DumbbellHandle{tag}", handle_r, handle_len, axis=axis, mat=mats["steel"], parent=root)
    half = handle_len * 0.5 + plate_w * 0.5
    for end_s, sign in (("A", -1), ("B", 1)):
        loc = (sign * half, 0, 0) if axis == "X" else ((0, sign * half, 0) if axis == "Y" else (0, 0, sign * half))
        make_cyl(col, f"EQ_DumbbellPlate{tag}.{end_s}", plate_r, plate_w, axis=axis, mat=mats["rubber"], loc=loc, parent=root, verts=40)
    return root


def make_barbell(col, bar_len=2.0, bar_r=0.0145, plate_r=0.20, plate_w=0.045, ez=False):
    mats = _mats()
    root = bpy.data.objects.new("EQ_Barbell", None)
    root.empty_display_type = "ARROWS"
    root.empty_display_size = 0.08
    col["equipment"].objects.link(root)
    if ez:
        # W-alakú EZ rúd középvonallal
        bm = bmesh.new()
        pts = [(-0.56, 0, 0), (-0.34, 0, 0), (-0.22, -0.028, 0), (-0.08, 0.025, 0), (0.08, 0.025, 0), (0.22, -0.028, 0), (0.34, 0, 0), (0.56, 0, 0)]
        for a, b in zip(pts, pts[1:]):
            va, vb = Vector(a), Vector(b)
            seg = vb - va
            mid = (va + vb) * 0.5
            quat = Vector((0, 0, 1)).rotation_difference(seg.normalized())
            bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=16,
                radius1=bar_r, radius2=bar_r, depth=seg.length,
                matrix=Matrix.Translation(mid) @ quat.to_matrix().to_4x4(),
            )
        me = bpy.data.meshes.new("EQ_Bar")
        bm.to_mesh(me)
        bm.free()
        bar = bpy.data.objects.new("EQ_Bar", me)
        bar.data.materials.append(mats["steel"])
        col["equipment"].objects.link(bar)
        bar.parent = root
        plate_x = 0.44
    else:
        make_cyl(col, "EQ_Bar", bar_r, bar_len, axis="X", mat=mats["steel"], parent=root)
        plate_x = bar_len * 0.5 - 0.22
    for side, sx in (("L", 1), ("R", -1)):
        make_cyl(col, f"EQ_Sleeve.{side}", 0.025, 0.30, axis="X", mat=mats["steel"], loc=(sx * (plate_x + 0.08), 0, 0), parent=root)
        make_cyl(col, f"EQ_Plate.{side}", plate_r, plate_w, axis="X", mat=mats["rubber"], loc=(sx * plate_x, 0, 0), parent=root, verts=48)
    return root


def make_kettlebell(col, body_r=0.095, handle_r=0.016):
    mats = _mats()
    root = bpy.data.objects.new("EQ_Kettlebell", None)
    root.empty_display_type = "ARROWS"
    root.empty_display_size = 0.05
    col["equipment"].objects.link(root)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=body_r, location=(0, 0, 0))
    sphere = _link_eq(col, bpy.context.active_object)
    sphere.name = "EQ_KBBody"
    sphere.scale = (1.0, 0.92, 0.95)
    bpy.ops.object.shade_smooth()
    sphere.data.materials.append(mats["dark"])
    sphere.parent = root
    # Felső U-alakú fogantyú + oldalsó szárak
    make_cyl(col, "EQ_KBHandleTop", handle_r, 0.14, axis="X", mat=mats["dark"], loc=(0, 0, body_r + 0.065), parent=root)
    for s, sx in (("L", 1), ("R", -1)):
        make_cyl(col, f"EQ_KBHorn.{s}", handle_r, 0.08, axis="Z", mat=mats["dark"], loc=(sx * 0.065, 0, body_r + 0.025), parent=root)
    return root


def make_bench(col, loc=(0, 0, 0), seat_z=0.45, length=1.18, width=0.30, incline_deg=0.0, axis="Y"):
    mats = _mats()
    root = bpy.data.objects.new("EQ_BenchRoot", None)
    col["equipment"].objects.link(root)
    root.location = loc
    sx_pad, sy_pad = (length, width) if axis == "X" else (width, length)
    if abs(incline_deg) < 1.0:
        make_box(col, "EQ_Bench", (sx_pad, sy_pad, 0.06), loc=(0, 0, seat_z - 0.03), mat=mats["pad"], parent=root)
    else:
        # Ülőpárna + döntött háttámla
        make_box(col, "EQ_BenchSeat", (width, 0.36, 0.06), loc=(0, -0.34, seat_z - 0.03), mat=mats["pad"], parent=root)
        back_len = 0.80
        rad = math.radians(incline_deg)
        bc_y = -0.10 + (back_len * 0.5) * math.cos(rad)
        bc_z = seat_z + (back_len * 0.5) * math.sin(rad)
        make_box(col, "EQ_Bench", (width, back_len, 0.06), loc=(0, bc_y, bc_z), rot_deg=(-incline_deg, 0, 0), mat=mats["pad"], parent=root)
    leg_h = seat_z - 0.06
    make_box(col, "EQ_BenchFrame", (0.06, length * 0.85, 0.05) if axis == "Y" else (length * 0.85, 0.06, 0.05), loc=(0, 0, leg_h - 0.025), mat=mats["dark"], parent=root)
    for end_s, sign in (("F", -1), ("B", 1)):
        ly = sign * (length * 0.38) if axis == "Y" else 0
        lx = sign * (length * 0.38) if axis == "X" else 0
        make_box(col, f"EQ_BenchLeg.{end_s}", (0.05, 0.05, leg_h), loc=(lx, ly, leg_h * 0.5), mat=mats["dark"], parent=root)
        make_box(col, f"EQ_BenchFoot.{end_s}", (0.38, 0.06, 0.04) if axis == "Y" else (0.06, 0.38, 0.04), loc=(lx, ly, 0.02), mat=mats["dark"], parent=root)
    return root


def make_rack(col, width=1.18, height=2.05, jhook_z=1.32, y=0.0):
    mats = _mats()
    root = bpy.data.objects.new("EQ_Rack", None)
    col["equipment"].objects.link(root)
    for s, sx in (("L", 1), ("R", -1)):
        make_box(col, f"EQ_RackPost.{s}", (0.06, 0.06, height), loc=(sx * width * 0.5, y, height * 0.5), mat=mats["dark"], parent=root)
        make_box(col, f"EQ_RackBase.{s}", (0.07, 0.90, 0.05), loc=(sx * width * 0.5, y, 0.025), mat=mats["dark"], parent=root)
        make_box(col, f"EQ_RackHook.{s}", (0.05, 0.12, 0.05), loc=(sx * width * 0.5, y - 0.07, jhook_z), mat=mats["steel"], parent=root)
    make_cyl(col, "EQ_RackTopBar", 0.016, width + 0.06, axis="X", mat=mats["steel"], loc=(0, y, height - 0.04), parent=root)
    return root


def make_pullup_rig(col, bar_z=2.22, width=1.16, y=0.0):
    mats = _mats()
    root = bpy.data.objects.new("EQ_PullupRig", None)
    col["equipment"].objects.link(root)
    for s, sx in (("L", 1), ("R", -1)):
        make_box(col, f"EQ_PullupPost.{s}", (0.06, 0.06, bar_z + 0.06), loc=(sx * width * 0.5, y, (bar_z + 0.06) * 0.5), mat=mats["dark"], parent=root)
        make_box(col, f"EQ_PullupBase.{s}", (0.08, 1.00, 0.05), loc=(sx * width * 0.5, y, 0.025), mat=mats["dark"], parent=root)
    make_cyl(col, "EQ_PullupBar", 0.017, width, axis="X", mat=mats["steel"], loc=(0, y, bar_z), parent=root)
    return root


def make_dip_bars(col, width=0.56, bar_z=1.18, bar_len=0.90, y=0.0):
    mats = _mats()
    root = bpy.data.objects.new("EQ_DipBars", None)
    col["equipment"].objects.link(root)
    for s, sx in (("L", 1), ("R", -1)):
        px = sx * width * 0.5
        make_cyl(col, f"EQ_DipHandle.{s}", 0.020, bar_len, axis="Y", mat=mats["steel"], loc=(px, y, bar_z), parent=root)
        for end_s, sy in (("F", -1), ("B", 1)):
            make_box(col, f"EQ_DipPost.{s}.{end_s}", (0.05, 0.05, bar_z), loc=(px, y + sy * (bar_len * 0.45), bar_z * 0.5), mat=mats["dark"], parent=root)
        make_box(col, f"EQ_DipBase.{s}", (0.08, bar_len + 0.14, 0.05), loc=(px, y, 0.025), mat=mats["dark"], parent=root)
    return root


def make_plyo_box(col, sx=0.60, sy=0.50, sz=0.45, loc=(0, 0, 0), mat_type="wood"):
    mats = _mats()
    return make_box(col, "EQ_PlyoBox", (sx, sy, sz), loc=(loc[0], loc[1], sz * 0.5), mat=mats[mat_type], bevel=0.01)


def make_cable_rig(col, pulley_loc=(0.0, -0.90, 2.05), stack_loc=(0.0, -1.15, 0.0), handle_type="bar"):
    """Csigás torony + rögzített csigakerék + animálható fogantyú (EQ_CableHandle) + dinamikus kábel."""
    mats = _mats()
    root = bpy.data.objects.new("EQ_CableStation", None)
    col["equipment"].objects.link(root)
    px, py, pz = pulley_loc
    make_box(col, "EQ_CableColumn", (0.10, 0.10, max(2.15, pz + 0.12)), loc=(px, py - 0.10, max(2.15, pz + 0.12) * 0.5), mat=mats["dark"], parent=root)
    make_box(col, "EQ_CableStack", (0.28, 0.22, 1.35), loc=(stack_loc[0], stack_loc[1], 0.675), mat=mats["dark"], parent=root)
    make_cyl(col, "EQ_Pulley", 0.055, 0.03, axis="X", mat=mats["steel"], loc=pulley_loc, parent=root)

    handle = bpy.data.objects.new("EQ_CableHandle", None)
    handle.empty_display_type = "ARROWS"
    handle.empty_display_size = 0.05
    col["equipment"].objects.link(handle)
    if handle_type == "bar":
        make_cyl(col, "EQ_CableBar", 0.015, 0.44, axis="X", mat=mats["steel"], parent=handle)
    elif handle_type == "wide_bar":
        make_cyl(col, "EQ_CableBar", 0.015, 0.92, axis="X", mat=mats["steel"], parent=handle)
    elif handle_type == "rope":
        make_cyl(col, "EQ_CableRope.L", 0.016, 0.24, axis="Z", mat=mats["rope"], loc=(0.09, 0, -0.10), parent=handle)
        make_cyl(col, "EQ_CableRope.R", 0.016, 0.24, axis="Z", mat=mats["rope"], loc=(-0.09, 0, -0.10), parent=handle)
    else:
        make_box(col, "EQ_CableStirrup", (0.14, 0.03, 0.14), mat=mats["steel"], parent=handle)

    # Kábel (Curve objektum két ponttal, Hook módosító nélkül külön helper vagy polyline frissítve)
    cu = bpy.data.curves.new("EQ_Cable", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.005
    sp = cu.splines.new("POLY")
    sp.points.add(1)
    sp.points[0].co = (*pulley_loc, 1.0)
    sp.points[1].co = (px, py + 0.30, pz - 0.30, 1.0)
    cable_ob = bpy.data.objects.new("EQ_Cable", cu)
    cable_ob.data.materials.append(mats["steel"])
    col["equipment"].objects.link(cable_ob)
    return root, handle, cable_ob


def add_cable_hook_driver(cable_ob, handle_ob, pulley_loc):
    """Hook módosító a kábel második végpontjára, hogy mindig kövesse az EQ_CableHandle-t."""
    if bpy.context.active_object and bpy.context.active_object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.objects.active = cable_ob
    bpy.ops.object.mode_set(mode="EDIT")
    for p in cable_ob.data.splines[0].points:
        p.select = False
    cable_ob.data.splines[0].points[1].select = True
    mod = cable_ob.modifiers.new("FollowHandle", "HOOK")
    mod.object = handle_ob
    bpy.ops.object.hook_assign(modifier="FollowHandle")
    bpy.ops.object.mode_set(mode="OBJECT")
    cable_ob.data.splines[0].points[0].co = (*pulley_loc, 1.0)


def make_band_rig(col, anchor_loc=(0.0, -0.95, 1.0), handle_name="EQ_BandHandle", two_ends=False):
    mats = _mats()
    anchor = make_box(col, "EQ_BandAnchor", (0.08, 0.08, 0.08), loc=anchor_loc, mat=mats["dark"])
    handle = bpy.data.objects.new(handle_name, None)
    handle.empty_display_type = "ARROWS"
    handle.empty_display_size = 0.05
    col["equipment"].objects.link(handle)
    make_cyl(col, f"{handle_name}Grip", 0.016, 0.14, axis="X", mat=mats["rubber"], parent=handle)

    cu = bpy.data.curves.new("EQ_Band", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.011
    sp = cu.splines.new("POLY")
    sp.points.add(1)
    sp.points[0].co = (*anchor_loc, 1.0)
    sp.points[1].co = (anchor_loc[0], anchor_loc[1] + 0.4, anchor_loc[2], 1.0)
    band_ob = bpy.data.objects.new("EQ_Band", cu)
    band_ob.data.materials.append(mats["band"])
    col["equipment"].objects.link(band_ob)
    add_cable_hook_driver(band_ob, handle, anchor_loc)
    return anchor, handle, band_ob


def make_underfoot_band_rig(col, foot_span_x=0.32, foot_y=0.0):
    """Talp alatt átvezetett gumiszalag (két oldalsó fogantyúval és dinamikus kétoldali szárral)."""
    mats = _mats()
    root = bpy.data.objects.new("EQ_BandUnderfoot", None)
    col["equipment"].objects.link(root)
    anchors = {}
    handles = {}
    bands = {}
    sx_map = (("L", 1.0), ("R", -1.0))
    # Talp alatti közös híd
    make_box(col, "EQ_BandFootBridge", (foot_span_x + 0.06, 0.045, 0.010), loc=(0.0, foot_y, 0.005), mat=mats["band"], parent=root, bevel=0.002)
    for s, sx in sx_map:
        aloc = (sx * (foot_span_x * 0.5), foot_y, 0.010)
        anc = make_box(col, f"EQ_BandAnchor.{s}", (0.04, 0.04, 0.015), loc=aloc, mat=mats["dark"], parent=root, bevel=0.002)
        h = bpy.data.objects.new(f"EQ_BandHandle.{s}", None)
        h.empty_display_type = "ARROWS"
        h.empty_display_size = 0.04
        col["equipment"].objects.link(h)
        make_cyl(col, f"EQ_BandGrip.{s}", 0.014, 0.12, axis="X", mat=mats["rubber"], parent=h)
        cu = bpy.data.curves.new(f"EQ_Band.{s}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 0.009
        sp = cu.splines.new("POLY")
        sp.points.add(1)
        sp.points[0].co = (*aloc, 1.0)
        sp.points[1].co = (aloc[0], aloc[1], 0.9, 1.0)
        bob = bpy.data.objects.new(f"EQ_Band.{s}", cu)
        bob.data.materials.append(mats["band"])
        col["equipment"].objects.link(bob)
        add_cable_hook_driver(bob, h, aloc)
        anchors[s], handles[s], bands[s] = anc, h, bob
    return root, anchors, handles, bands


def make_dual_cable_rig(col, pulley_l=(0.95, -0.25, 1.35), pulley_r=(-0.95, -0.25, 1.35), handle_type="stirrup"):
    """Kétoldali csigás állvány (cable-fly számára)."""
    mats = _mats()
    root = bpy.data.objects.new("EQ_DualCableStation", None)
    col["equipment"].objects.link(root)
    handles, cables = {}, {}
    for s, ploc in (("L", pulley_l), ("R", pulley_r)):
        px, py, pz = ploc
        make_box(col, f"EQ_CableColumn.{s}", (0.10, 0.10, 2.15), loc=(px + (0.08 if px > 0 else -0.08), py, 1.075), mat=mats["dark"], parent=root)
        make_cyl(col, f"EQ_Pulley.{s}", 0.05, 0.03, axis="Y", mat=mats["steel"], loc=ploc, parent=root)
        h = bpy.data.objects.new(f"EQ_CableHandle.{s}", None)
        h.empty_display_type = "ARROWS"
        h.empty_display_size = 0.04
        col["equipment"].objects.link(h)
        make_box(col, f"EQ_CableStirrup.{s}", (0.03, 0.13, 0.13), mat=mats["steel"], parent=h)
        cu = bpy.data.curves.new(f"EQ_Cable.{s}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 0.0045
        sp = cu.splines.new("POLY")
        sp.points.add(1)
        sp.points[0].co = (*ploc, 1.0)
        sp.points[1].co = (px * 0.5, py, pz, 1.0)
        cob = bpy.data.objects.new(f"EQ_Cable.{s}", cu)
        cob.data.materials.append(mats["steel"])
        col["equipment"].objects.link(cob)
        add_cable_hook_driver(cob, h, ploc)
        handles[s], cables[s] = h, cob
    make_box(col, "EQ_DualCableCrossbar", (abs(pulley_l[0] - pulley_r[0]) + 0.20, 0.08, 0.08), loc=(0.0, pulley_l[1], 2.15), mat=mats["dark"], parent=root)
    return root, handles, cables


def make_preacher_bench(col, seat_z=0.45, pad_center_y=-0.38, pad_z=0.90):
    """Scott-pad ülőpárnával és 45°-ban döntött felkartámasz-párnával."""
    mats = _mats()
    root = bpy.data.objects.new("EQ_PreacherBench", None)
    col["equipment"].objects.link(root)
    make_box(col, "EQ_BenchSeat", (0.32, 0.34, 0.06), loc=(0.0, 0.02, seat_z - 0.03), mat=mats["pad"], parent=root)
    make_box(col, "EQ_PreacherPad", (0.52, 0.32, 0.06), loc=(0.0, pad_center_y, pad_z), rot_deg=(-45.0, 0.0, 0.0), mat=mats["pad"], parent=root)
    make_box(col, "EQ_PreacherBase", (0.58, 0.90, 0.05), loc=(0.0, -0.18, 0.025), mat=mats["dark"], parent=root)
    make_box(col, "EQ_PreacherPostRear", (0.06, 0.06, seat_z - 0.06), loc=(0.0, 0.02, (seat_z - 0.06) * 0.5), mat=mats["dark"], parent=root)
    make_box(col, "EQ_PreacherPostFront", (0.06, 0.06, pad_z - 0.04), loc=(0.0, pad_center_y, (pad_z - 0.04) * 0.5), mat=mats["dark"], parent=root)
    return root


def make_hyperextension_bench(col, pad_loc=(0.0, -0.05, 0.78)):
    """45 fokos hátnyújtó pad csípőpárnával és hátsó bokagörgővel."""
    mats = _mats()
    root = bpy.data.objects.new("EQ_HyperBench", None)
    col["equipment"].objects.link(root)
    make_box(col, "EQ_HyperBase", (0.56, 1.08, 0.05), loc=(0.0, 0.25, 0.025), mat=mats["dark"], parent=root)
    make_box(col, "EQ_HyperHipPad", (0.42, 0.26, 0.08), loc=pad_loc, rot_deg=(45.0, 0.0, 0.0), mat=mats["pad"], parent=root)
    make_box(col, "EQ_HyperColumn", (0.07, 0.07, 0.85), loc=(0.0, 0.14, 0.42), rot_deg=(45.0, 0.0, 0.0), mat=mats["dark"], parent=root)
    make_box(col, "EQ_HyperFootPlate", (0.44, 0.24, 0.04), loc=(0.0, 0.62, 0.16), rot_deg=(45.0, 0.0, 0.0), mat=mats["steel"], parent=root)
    make_cyl(col, "EQ_HyperAnkleRoller", 0.065, 0.42, axis="X", mat=mats["pad"], loc=(0.0, 0.52, 0.29), parent=root)
    return root


def make_landmine_rig(col, pivot_loc=(0.0, 1.38, 0.05), bar_len=2.15):
    """Fix hátsó csapágy + forgatható landmine rúd + elülső tárcsa + V-fogantyú."""
    mats = _mats()
    base = make_box(col, "EQ_LandmineBase", (0.36, 0.36, 0.04), loc=(pivot_loc[0], pivot_loc[1], 0.02), mat=mats["dark"])
    pivot = bpy.data.objects.new("EQ_LandminePivot", None)
    pivot.empty_display_type = "ARROWS"
    pivot.empty_display_size = 0.07
    col["equipment"].objects.link(pivot)
    pivot.location = pivot_loc
    make_cyl(col, "EQ_PivotPin", 0.028, 0.14, axis="X", mat=mats["steel"], loc=(0, 0, 0), parent=pivot)
    make_cyl(col, "EQ_LandmineBar", 0.015, bar_len, axis="Y", mat=mats["steel"], loc=(0, -bar_len * 0.5, 0), parent=pivot)
    make_cyl(col, "EQ_LandminePlate", 0.19, 0.045, axis="Y", mat=mats["rubber"], loc=(0, -bar_len + 0.18, 0), parent=pivot, verts=48)
    handle = bpy.data.objects.new("EQ_LandmineHandle", None)
    handle.empty_display_type = "ARROWS"
    handle.empty_display_size = 0.05
    col["equipment"].objects.link(handle)
    handle.parent = pivot
    handle.location = (0, -bar_len + 0.34, 0.03)
    make_cyl(col, "EQ_LandmineGrip.L", 0.016, 0.15, axis="Y", mat=mats["steel"], loc=(0.11, 0, 0.05), parent=handle)
    make_cyl(col, "EQ_LandmineGrip.R", 0.016, 0.15, axis="Y", mat=mats["steel"], loc=(-0.11, 0, 0.05), parent=handle)
    make_cyl(col, "EQ_LandmineVBridge", 0.015, 0.24, axis="X", mat=mats["steel"], loc=(0, 0, 0.05), parent=handle)
    return base, pivot, handle


def make_machine_linear(col, mode="leg_press"):
    """45°-os sínpályás lábtoló vagy hack guggoló gép mozgó EQ_Sled szánnal."""
    mats = _mats()
    root = bpy.data.objects.new(f"EQ_Machine_{mode}", None)
    col["equipment"].objects.link(root)
    make_box(col, "EQ_MachineBase", (0.86, 1.85, 0.06), loc=(0.0, -0.25, 0.03), mat=mats["dark"], parent=root)
    # 45°-os vezetősínek
    for s, sx in (("L", 1), ("R", -1)):
        make_box(col, f"EQ_Rail.{s}", (0.05, 1.55, 0.05), loc=(sx * 0.34, -0.35, 0.72), rot_deg=(-45.0, 0.0, 0.0), mat=mats["steel"], parent=root)
    sled = bpy.data.objects.new("EQ_Sled", None)
    sled.empty_display_type = "ARROWS"
    sled.empty_display_size = 0.08
    col["equipment"].objects.link(sled)
    if mode == "hack_squat":
        make_box(col, "EQ_MachineFootPlate", (0.64, 0.44, 0.04), loc=(0.0, -0.68, 0.20), rot_deg=(-45.0, 0.0, 0.0), mat=mats["steel"], parent=root)
        make_box(col, "EQ_SledBackPad", (0.44, 0.06, 0.78), loc=(0.0, 0.08, 0.0), rot_deg=(45.0, 0.0, 0.0), mat=mats["pad"], parent=sled)
        for s, sx in (("L", 1), ("R", -1)):
            make_box(col, f"EQ_SledShoulderPad.{s}", (0.12, 0.20, 0.10), loc=(sx * 0.16, -0.02, 0.32), mat=mats["pad"], parent=sled)
    else:
        make_box(col, "EQ_MachineSeat", (0.48, 0.42, 0.06), loc=(0.0, 0.35, 0.44), mat=mats["pad"], parent=root)
        make_box(col, "EQ_MachineBackrest", (0.46, 0.06, 0.68), loc=(0.0, 0.62, 0.72), rot_deg=(28.0, 0.0, 0.0), mat=mats["pad"], parent=root)
        make_box(col, "EQ_SledFootPlate", (0.66, 0.05, 0.48), loc=(0.0, 0.0, 0.0), rot_deg=(-45.0, 0.0, 0.0), mat=mats["steel"], parent=sled)
    return root, sled


def make_machine_pivot(col, mode="chest_press"):
    """Forgókaros erőgép (mellnyomó, vállnyomó, pec-deck, csípőtávolító/közelítő)."""
    mats = _mats()
    root = bpy.data.objects.new(f"EQ_Machine_{mode}", None)
    col["equipment"].objects.link(root)
    make_box(col, "EQ_MachineBase", (0.78, 1.15, 0.05), loc=(0.0, 0.0, 0.025), mat=mats["dark"], parent=root)
    make_box(col, "EQ_MachineSeat", (0.42, 0.40, 0.06), loc=(0.0, 0.0, 0.46), mat=mats["pad"], parent=root)
    make_box(col, "EQ_MachineBackrest", (0.36, 0.06, 0.74), loc=(0.0, 0.24, 0.84), rot_deg=(6.0, 0.0, 0.0), mat=mats["pad"], parent=root)
    make_box(col, "EQ_MachineTower", (0.28, 0.24, 1.65), loc=(0.0, 0.44, 0.825), mat=mats["dark"], parent=root)
    arms = {}
    if mode in ("hip_abduction", "hip_adduction"):
        for s, sx in (("L", 1), ("R", -1)):
            piv = bpy.data.objects.new(f"EQ_Pivot.{s}", None)
            col["equipment"].objects.link(piv)
            piv.location = (sx * 0.14, 0.04, 0.48)
            make_cyl(col, f"EQ_ArmBar.{s}", 0.018, 0.44, axis="Y", mat=mats["steel"], loc=(0, -0.22, 0), parent=piv)
            off_x = sx * 0.07 if mode == "hip_abduction" else -sx * 0.07
            make_box(col, f"EQ_ThighPad.{s}", (0.07, 0.18, 0.14), loc=(off_x, -0.34, 0.04), mat=mats["pad"], parent=piv)
            arms[s] = piv
    else:
        for s, sx in (("L", 1), ("R", -1)):
            piv = bpy.data.objects.new(f"EQ_Pivot.{s}", None)
            col["equipment"].objects.link(piv)
            piv.location = (sx * 0.26, 0.18, 1.48 if mode == "shoulder_press" else 1.25)
            h_loc = (0.0, -0.44, -0.18) if mode != "pec_deck" else (0.0, -0.46, -0.16)
            make_cyl(col, f"EQ_MachineArm.{s}", 0.018, 0.50, axis="Y", mat=mats["steel"], loc=(0.0, -0.24, -0.14), parent=piv)
            h = bpy.data.objects.new(f"EQ_Handle.{s}", None)
            h.empty_display_type = "ARROWS"
            h.empty_display_size = 0.04
            col["equipment"].objects.link(h)
            h.parent = piv
            h.location = h_loc
            make_cyl(col, f"EQ_Grip.{s}", 0.016, 0.16, axis="Z", mat=mats["rubber"], loc=(0, 0, 0), parent=h)
            arms[s] = (piv, h)
    return root, arms


def make_machine_knee(col, mode="seated_curl"):
    """Térdhajlító / lábnyújtó gép fix térdtengellyel és forgó EQ_LeverArm karral."""
    mats = _mats()
    root = bpy.data.objects.new(f"EQ_Machine_{mode}", None)
    col["equipment"].objects.link(root)
    make_box(col, "EQ_MachineBase", (0.76, 1.30, 0.05), loc=(0.0, -0.05, 0.025), mat=mats["dark"], parent=root)
    if mode == "lying_curl":
        make_box(col, "EQ_MachinePad", (0.44, 1.15, 0.07), loc=(0.0, 0.05, 0.56), mat=mats["pad"], parent=root)
        pivot_loc = (0.0, -0.42, 0.56)
    else:
        make_box(col, "EQ_MachineSeat", (0.46, 0.44, 0.06), loc=(0.0, 0.02, 0.54), mat=mats["pad"], parent=root)
        make_box(col, "EQ_MachineBackrest", (0.40, 0.06, 0.68), loc=(0.0, 0.26, 0.90), rot_deg=(8.0, 0.0, 0.0), mat=mats["pad"], parent=root)
        if mode == "seated_curl":
            make_cyl(col, "EQ_ThighRestraint", 0.065, 0.46, axis="X", mat=mats["pad"], loc=(0.0, -0.18, 0.72), parent=root)
        pivot_loc = (0.0, -0.24, 0.54)
    make_cyl(col, "EQ_KneeAxisHub", 0.045, 0.52, axis="X", mat=mats["steel"], loc=pivot_loc, parent=root)
    lever = bpy.data.objects.new("EQ_LeverArm", None)
    lever.empty_display_type = "ARROWS"
    lever.empty_display_size = 0.06
    col["equipment"].objects.link(lever)
    lever.location = pivot_loc
    make_box(col, "EQ_LeverBar", (0.04, 0.04, 0.44), loc=(0.24, 0.0, -0.22), mat=mats["steel"], parent=lever)
    make_cyl(col, "EQ_RollerPad", 0.065, 0.46, axis="X", mat=mats["pad"], loc=(0.0, 0.0, -0.40), parent=lever)
    return root, lever


def make_machine_calf(col, mode="standing"):
    """Álló vagy ülő vádligép."""
    mats = _mats()
    root = bpy.data.objects.new(f"EQ_CalfMachine_{mode}", None)
    col["equipment"].objects.link(root)
    make_box(col, "EQ_CalfBase", (0.72, 0.95, 0.05), loc=(0.0, -0.10, 0.025), mat=mats["dark"], parent=root)
    make_box(col, "EQ_CalfFootBlock", (0.50, 0.18, 0.12), loc=(0.0, -0.04, 0.06), mat=mats["steel"], parent=root)
    pad_mover = bpy.data.objects.new("EQ_CalfMover", None)
    col["equipment"].objects.link(pad_mover)
    if mode == "seated":
        make_box(col, "EQ_CalfSeat", (0.42, 0.36, 0.06), loc=(0.0, 0.34, 0.46), mat=mats["pad"], parent=root)
        make_cyl(col, "EQ_CalfKneePad", 0.065, 0.46, axis="X", mat=mats["pad"], loc=(0.0, -0.02, 0.64), parent=pad_mover)
    else:
        make_box(col, "EQ_CalfTower", (0.56, 0.10, 1.95), loc=(0.0, -0.35, 0.975), mat=mats["dark"], parent=root)
        for s, sx in (("L", 1), ("R", -1)):
            make_box(col, f"EQ_ShoulderYoke.{s}", (0.12, 0.24, 0.08), loc=(sx * 0.17, 0.0, 1.54), mat=mats["pad"], parent=pad_mover)
    return root, pad_mover


def make_assisted_pullup_machine(col, bar_z=2.16):
    """Rásegítéses húzódzkodógép fix magas fogantyúkkal és mozgó EQ_AssistPad támaszplatformmal."""
    mats = _mats()
    root = make_pullup_rig(col, bar_z=bar_z, width=1.12, y=-0.04)
    make_box(col, "EQ_AssistTower", (0.30, 0.24, bar_z), loc=(0.0, -0.34, bar_z * 0.5), mat=mats["dark"], parent=root)
    pad = make_box(col, "EQ_AssistPad", (0.42, 0.34, 0.06), loc=(0.0, -0.10, 0.56), mat=mats["pad"])
    return root, pad


def make_stationary_bike(col):
    """Ergonomikus szobakerékpár: fix váz/nyereg/kormány + forgó hajtókar és pedálok."""
    mats = _mats()
    root = bpy.data.objects.new("EQ_Bike", None)
    col["equipment"].objects.link(root)
    make_box(col, "EQ_BikeBase", (0.52, 1.18, 0.05), loc=(0.0, -0.05, 0.025), mat=mats["dark"], parent=root)
    make_box(col, "EQ_BikeFrameSeatPost", (0.06, 0.06, 0.82), loc=(0.0, 0.20, 0.44), rot_deg=(-12.0, 0.0, 0.0), mat=mats["dark"], parent=root)
    make_box(col, "EQ_BikeSeat", (0.20, 0.28, 0.06), loc=(0.0, 0.28, 0.88), mat=mats["pad"], parent=root)
    make_box(col, "EQ_BikeStem", (0.06, 0.06, 0.96), loc=(0.0, -0.36, 0.50), rot_deg=(16.0, 0.0, 0.0), mat=mats["dark"], parent=root)
    make_cyl(col, "EQ_BikeHandlebar", 0.016, 0.48, axis="X", mat=mats["rubber"], loc=(0.0, -0.44, 0.98), parent=root)
    make_cyl(col, "EQ_BikeFlywheel", 0.22, 0.07, axis="X", mat=mats["steel"], loc=(0.0, -0.36, 0.34), parent=root, verts=40)

    crank_loc = (0.0, -0.04, 0.34)
    crank = bpy.data.objects.new("EQ_BikeCrank", None)
    crank.empty_display_type = "ARROWS"
    crank.empty_display_size = 0.06
    col["equipment"].objects.link(crank)
    crank.location = crank_loc
    make_cyl(col, "EQ_CrankAxle", 0.022, 0.22, axis="X", mat=mats["steel"], loc=(0, 0, 0), parent=crank)

    pedals = {}
    for s, sx, sy in (("L", 1.0, 1.0), ("R", -1.0, -1.0)):
        make_box(col, f"EQ_CrankArm.{s}", (0.02, 0.17, 0.03), loc=(sx * 0.11, sy * 0.085, 0.0), mat=mats["steel"], parent=crank)
        p = bpy.data.objects.new(f"EQ_Pedal.{s}", None)
        col["equipment"].objects.link(p)
        p.parent = crank
        p.location = (sx * 0.14, sy * 0.17, 0.0)
        make_box(col, f"EQ_PedalPad.{s}", (0.10, 0.11, 0.025), mat=mats["rubber"], parent=p, bevel=0.003)
        pedals[s] = p
    return root, crank, pedals


def make_inline_skates(col):
    """Görkorcsolya cipők és görgősorok mindkét lábra."""
    mats = _mats()
    skates = {}
    for s in "LR":
        sk = bpy.data.objects.new(f"EQ_Skate.{s}", None)
        col["equipment"].objects.link(sk)
        make_box(col, f"EQ_SkateBoot.{s}", (0.10, 0.26, 0.10), loc=(0.0, -0.04, 0.07), mat=mats["dark"], parent=sk, bevel=0.008)
        make_box(col, f"EQ_SkateFrame.{s}", (0.03, 0.28, 0.03), loc=(0.0, -0.04, 0.025), mat=mats["steel"], parent=sk, bevel=0.002)
        for idx, wy in enumerate((-0.15, -0.075, 0.0, 0.075)):
            make_cyl(col, f"EQ_SkateWheel.{s}.{idx}", 0.032, 0.024, axis="X", mat=mats["accent"], loc=(0.0, wy, 0.032), parent=sk, verts=24)
        skates[s] = sk
    return skates


def make_incline_ramp(col, slope_deg=9.0, length=5.0, width=2.4):
    """Enyhe emelkedő terepszint túrázáshoz."""
    mats = _mats()
    rad = math.radians(slope_deg)
    cy = -1.2
    cz = -cy * math.sin(rad) * 0.5
    return make_box(col, "EQ_HikeRamp", (width, length, 0.08), loc=(0.0, cy, cz - 0.04), rot_deg=(slope_deg, 0.0, 0.0), mat=mats["pad"], bevel=0.01)

