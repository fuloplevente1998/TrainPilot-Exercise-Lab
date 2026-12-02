"""TrainPilot #468 – Procedurális 3D edzőtermi eszközök könyvtára (EQ_*).

Minden objektum az 'equipment' gyűjteménybe kerül, saját Principled BSDF
anyagokkal (külső textúra és márkajel nélkül, az assets-lock.json alapján).
"""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector


class PropFactory:
    def __init__(self, col_equipment):
        self.col = col_equipment
        self.mats = {
            "steel": self._mat("EQ_Steel", (0.62, 0.63, 0.64), 1.0, 0.30),
            "dark": self._mat("EQ_Dark", (0.035, 0.037, 0.042), 0.25, 0.50),
            "rubber": self._mat("EQ_Rubber", (0.018, 0.019, 0.022), 0.0, 0.68),
            "pad": self._mat("EQ_Pad", (0.045, 0.048, 0.055), 0.0, 0.55),
            "band": self._mat("EQ_Band", (0.04, 0.26, 0.24), 0.0, 0.45),
            "cable": self._mat("EQ_Cable", (0.02, 0.02, 0.024), 0.4, 0.40),
            "wood": self._mat("EQ_Wood", (0.28, 0.19, 0.12), 0.0, 0.60),
        }

    def _mat(self, name, rgb, metal, rough):
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1.0)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        return m

    def _link(self, ob, parent=None, mat_key="dark"):
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        self.col.objects.link(ob)
        if parent is not None:
            ob.parent = parent
        if mat_key and hasattr(ob.data, "materials"):
            ob.data.materials.append(self.mats[mat_key])
        return ob

    def empty(self, name, loc=(0.0, 0.0, 0.0), parent=None, size=0.06):
        e = bpy.data.objects.new(name, None)
        e.empty_display_type = "ARROWS"
        e.empty_display_size = size
        self.col.objects.link(e)
        if parent is not None:
            e.parent = parent
        e.location = Vector(loc)
        return e

    def box(self, name, size_xyz, loc=(0.0, 0.0, 0.0), parent=None, mat_key="dark", bevel=0.006):
        bm = bmesh.new()
        bmesh.ops.create_cube(
            bm,
            size=1.0,
            matrix=Matrix.Diagonal((size_xyz[0], size_xyz[1], size_xyz[2], 1.0)),
        )
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        ob.location = Vector(loc)
        if bevel > 0:
            mod = ob.modifiers.new("Bevel", "BEVEL")
            mod.width = bevel
            mod.segments = 2
        return self._link(ob, parent, mat_key)

    def cylinder(
        self,
        name,
        radius,
        length,
        axis="Z",
        loc=(0.0, 0.0, 0.0),
        parent=None,
        mat_key="steel",
        verts=32,
        center_origin=True,
    ):
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=length)
        ob = bpy.context.active_object
        ob.name = name
        ob.data.name = name
        if axis == "X":
            ob.data.transform(Matrix.Rotation(math.radians(90.0), 4, "Y"))
            if not center_origin:
                ob.data.transform(Matrix.Translation((length / 2.0, 0.0, 0.0)))
        elif axis == "Y":
            ob.data.transform(Matrix.Rotation(math.radians(90.0), 4, "X"))
            if not center_origin:
                ob.data.transform(Matrix.Translation((0.0, -length / 2.0, 0.0)))
        else:
            if not center_origin:
                ob.data.transform(Matrix.Translation((0.0, 0.0, length / 2.0)))
        bpy.ops.object.shade_smooth()
        ob.location = Vector(loc)
        return self._link(ob, parent, mat_key)

    # --- Összetett eszközök ---

    def build_barbell(self, prefix="EQ_Barbell", bar_len=2.10, plate_radius=0.18, plate_w=0.04, ez_bar=False):
        """Kétkezes rúd (tengelye X irányú, közepe 0,0,0), tárcsákkal."""
        root = self.empty(prefix, (0.0, 0.0, 0.0))
        if not ez_bar:
            self.cylinder(f"{prefix}_Shaft", 0.014, bar_len, axis="X", parent=root, mat_key="steel")
        else:
            # EZ-rúd cikcakkos középső szakasszal
            bm = bmesh.new()
            pts = [
                (-0.62, 0.0, 0.0),
                (-0.34, 0.0, 0.0),
                (-0.22, -0.025, 0.02),
                (-0.08, 0.0, -0.01),
                (0.08, 0.0, -0.01),
                (0.22, -0.025, 0.02),
                (0.34, 0.0, 0.0),
                (0.62, 0.0, 0.0),
            ]
            for i in range(len(pts) - 1):
                p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
                seg = p1 - p0
                mid = (p0 + p1) / 2.0
                rot = Vector((0, 0, 1)).rotation_difference(seg.normalized()).to_matrix().to_4x4()
                bmesh.ops.create_cone(
                    bm,
                    cap_ends=True,
                    cap_tris=False,
                    segments=20,
                    radius1=0.014,
                    radius2=0.014,
                    depth=seg.length + 0.004,
                    matrix=Matrix.Translation(mid) @ rot,
                )
            me = bpy.data.meshes.new(f"{prefix}_Shaft")
            bm.to_mesh(me)
            bm.free()
            ob = bpy.data.objects.new(f"{prefix}_Shaft", me)
            self._link(ob, root, "steel")
            bar_len = 1.40

        sleeve_len = 0.24 if not ez_bar else 0.16
        for s, sx in (("L", 1.0), ("R", -1.0)):
            sx_sleeve = sx * (bar_len / 2.0 - sleeve_len / 2.0)
            self.cylinder(
                f"{prefix}_Sleeve.{s}", 0.024, sleeve_len, axis="X", loc=(sx_sleeve, 0.0, 0.0), parent=root, mat_key="steel"
            )
            px = sx * (bar_len / 2.0 - sleeve_len + plate_w / 2.0 + 0.02)
            if plate_radius > 0.0:
                self.cylinder(
                    f"{prefix}_Plate.{s}",
                    plate_radius,
                    plate_w,
                    axis="X",
                    loc=(px, 0.0, 0.0),
                    parent=root,
                    mat_key="rubber",
                    verts=48,
                )
                self.cylinder(
                    f"{prefix}_Collar.{s}",
                    0.036,
                    0.025,
                    axis="X",
                    loc=(px + sx * (plate_w / 2.0 + 0.016), 0.0, 0.0),
                    parent=root,
                    mat_key="steel",
                )
        return root

    def build_dumbbell(self, name="EQ_Dumbbell.L", parent=None, head_radius=0.072, head_w=0.065, handle_len=0.13):
        """Kézisúlyzó (markolat tengelye Y irányú, közepe 0,0,0)."""
        root = self.empty(name, (0.0, 0.0, 0.0), parent=parent, size=0.03)
        self.cylinder(f"{name}_Handle", 0.015, handle_len, axis="Y", parent=root, mat_key="steel", verts=20)
        for end, sy in (("F", -1.0), ("B", 1.0)):
            self.cylinder(
                f"{name}_Head.{end}",
                head_radius,
                head_w,
                axis="Y",
                loc=(0.0, sy * (handle_len / 2.0 + head_w / 2.0), 0.0),
                parent=root,
                mat_key="rubber",
                verts=6,
            )
        return root

    def build_kettlebell(self, name="EQ_Kettlebell.L", parent=None, body_r=0.095):
        """Kettlebell (fogantyú teteje 0,0,0 körül, test lefelé -Z irányban)."""
        root = self.empty(name, (0.0, 0.0, 0.0), parent=parent, size=0.03)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=body_r)
        sph = bpy.context.active_object
        sph.name = f"{name}_Body"
        sph.location = (0.0, 0.0, -(body_r + 0.075))
        bpy.ops.object.shade_smooth()
        self._link(sph, root, "dark")

        # Fogantyú felső rúd és két szár
        self.cylinder(f"{name}_HornTop", 0.016, 0.15, axis="X", loc=(0.0, 0.0, 0.0), parent=root, mat_key="dark", verts=20)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            self.cylinder(
                f"{name}_HornSide.{s}",
                0.015,
                0.095,
                axis="Z",
                loc=(sx * 0.072, 0.0, -0.045),
                parent=root,
                mat_key="dark",
                verts=16,
            )
        return root

    def build_bench(self, incline_deg=0.0, center_y=0.15, bench_h=0.45, seat_drop=0.0):
        """Vízszintes vagy állítható ferdepad (X=0, hossza Y irányú)."""
        root = self.empty("EQ_Bench", (0.0, center_y, 0.0))
        # Első és hátsó láb
        self.box("EQ_Bench_Base", (0.46, 1.18, 0.05), loc=(0.0, 0.0, 0.025), parent=root, mat_key="dark")
        self.box("EQ_Bench_FrontLeg", (0.07, 0.07, bench_h - 0.08), loc=(0.0, -0.45, (bench_h - 0.08) / 2.0 + 0.04), parent=root, mat_key="dark")
        self.box("EQ_Bench_RearLeg", (0.07, 0.07, bench_h - 0.08), loc=(0.0, 0.45, (bench_h - 0.08) / 2.0 + 0.04), parent=root, mat_key="dark")

        if incline_deg <= 2.0:
            self.box("EQ_Bench_Pad", (0.30, 1.24, 0.065), loc=(0.0, 0.0, bench_h - 0.032), parent=root, mat_key="pad", bevel=0.012)
        else:
            # Ülőpárna elöl (-Y) + dönthető háttámla hátul (+Y)
            # seat_drop: az ülés a zsanér alatt (ferde padon a fenék az ülésen, a hát a háttámlán egyszerre).
            self.box("EQ_Bench_Seat", (0.30, 0.36, 0.065), loc=(0.0, -0.38, bench_h - 0.032 - seat_drop), parent=root, mat_key="pad", bevel=0.012)
            hinge = self.empty("EQ_Bench_Hinge", (0.0, -0.18, bench_h - 0.032), parent=root, size=0.03)
            # A háttámla a zsanértól (+Y irányban) felfelé dől; negatív szögnél a padló alá fordult.
            hinge.rotation_euler = (math.radians(incline_deg), 0.0, 0.0)
            self.box("EQ_Bench_BackPad", (0.30, 0.84, 0.065), loc=(0.0, 0.42, 0.0), parent=hinge, mat_key="pad", bevel=0.012)
        return root

    def build_hyperextension_bench(self, angle_deg=45.0):
        """45 fokos hátpad (hip pad + lábakasztó)."""
        root = self.empty("EQ_HyperBench", (0.0, 0.0, 0.0))
        self.box("EQ_Hyper_Base", (0.56, 1.15, 0.05), loc=(0.0, 0.46, 0.025), parent=root, mat_key="dark")
        beam = self.box("EQ_Hyper_Beam", (0.08, 1.05, 0.08), loc=(0.0, 0.56, 0.277), parent=root, mat_key="dark")
        beam.rotation_euler = (math.radians(-26.0), 0.0, 0.0)
        pad = self.box("EQ_Hyper_HipPad", (0.44, 0.24, 0.10), loc=(0.0, 0.13, 0.56), parent=root, mat_key="pad", bevel=0.015)
        pad.rotation_euler = (math.radians(-(90.0 - angle_deg)), 0.0, 0.0)
        self.cylinder("EQ_Hyper_AnkleRoller", 0.065, 0.50, axis="X", loc=(0.0, 0.55, 0.24), parent=root, mat_key="pad")
        self.box("EQ_Hyper_FootPlate", (0.48, 0.22, 0.04), loc=(0.0, 0.40, 0.10), parent=root, mat_key="steel")
        return root

    def build_preacher_bench(self):
        """Scott-pad bicepszhajlításhoz."""
        root = self.empty("EQ_PreacherBench", (0.0, 0.0, 0.0))
        self.box("EQ_Preacher_Base", (0.58, 0.96, 0.05), loc=(0.0, 0.05, 0.025), parent=root, mat_key="dark")
        self.box("EQ_Preacher_SeatPost", (0.07, 0.07, 0.46), loc=(0.0, 0.34, 0.25), parent=root, mat_key="dark")
        self.box("EQ_Preacher_Seat", (0.34, 0.32, 0.065), loc=(0.0, 0.34, 0.49), parent=root, mat_key="pad", bevel=0.012)
        # Párna 12 cm-rel közelebb az üléshez: a hónalj a párna felső végén, a könyök a párnán (a karhossz elérje).
        self.box("EQ_Preacher_PadPost", (0.07, 0.07, 0.76), loc=(0.0, -0.10, 0.40), parent=root, mat_key="dark")
        pad = self.box("EQ_Preacher_Pad", (0.52, 0.34, 0.07), loc=(0.0, -0.10, 0.80), parent=root, mat_key="pad", bevel=0.014)
        pad.rotation_euler = (math.radians(48.0), 0.0, 0.0)
        return root

    def build_rack_and_bar(self, bar_z=2.15, width=1.18, y_pos=-0.10, with_safety=False, safety_z=0.82):
        """Erőkeret / húzódzkodó állvány."""
        root = self.empty("EQ_Rack", (0.0, y_pos, 0.0))
        h = max(bar_z + 0.12, 1.25)
        for s, sx in (("L", 1.0), ("R", -1.0)):
            x = sx * (width / 2.0)
            self.box(f"EQ_Rack_Foot.{s}", (0.08, 0.90, 0.05), loc=(x, 0.0, 0.025), parent=root, mat_key="dark")
            self.box(f"EQ_Rack_Post.{s}", (0.06, 0.06, h), loc=(x, 0.0, h / 2.0), parent=root, mat_key="dark")
            if with_safety:
                self.box(
                    f"EQ_Rack_Safety.{s}",
                    (0.05, 0.56, 0.05),
                    loc=(x, 0.24, safety_z),
                    parent=root,
                    mat_key="steel",
                )
        self.cylinder("EQ_PullupBar", 0.016, width + 0.08, axis="X", loc=(0.0, 0.0, bar_z), parent=root, mat_key="steel")
        return root

    def build_dip_station(self, bar_z=1.22, width=0.58):
        """Tolódzkodó állvány párhuzamos korláttal."""
        root = self.empty("EQ_DipStation", (0.0, 0.0, 0.0))
        for s, sx in (("L", 1.0), ("R", -1.0)):
            x = sx * (width / 2.0)
            self.box(f"EQ_Dip_Base.{s}", (0.08, 0.85, 0.05), loc=(x, 0.0, 0.025), parent=root, mat_key="dark")
            self.box(f"EQ_Dip_Post.{s}", (0.06, 0.06, bar_z), loc=(x, 0.15, bar_z / 2.0), parent=root, mat_key="dark")
            self.cylinder(
                f"EQ_Dip_Rail.{s}", 0.022, 0.68, axis="Y", loc=(x, -0.08, bar_z), parent=root, mat_key="steel"
            )
        return root

    def build_plyo_box(self, loc=(0.0, -0.58, 0.0), size_xyz=(0.62, 0.52, 0.45)):
        """Fellépő / plyo doboz."""
        return self.box(
            "EQ_PlyoBox",
            size_xyz,
            loc=(loc[0], loc[1], loc[2] + size_xyz[2] / 2.0),
            mat_key="wood",
            bevel=0.012,
        )

    def build_cable_station(self, anchor_locs, rope_ends=False, bar_width=0.0, tower_y=None):
        """Csigás torony + dinamikusan feszülő kábel-szegmensek."""
        root = self.empty("EQ_CableStation", (0.0, 0.0, 0.0))
        # Torony elhelyezése az első horgony alapján
        a0 = Vector(anchor_locs[0])
        tx = 0.0 if abs(a0.x) < 0.25 else (a0.x + (0.14 if a0.x > 0 else -0.14))
        ty = a0.y - 0.12 if a0.y < -0.2 else (a0.y + 0.12 if a0.y > 0.2 else a0.y)
        if tower_y is not None:
            # Hátrébb álló torony (ülő/térdelő gyakorlatnál a láb/fej ne érjen a súlytoronyba),
            # felső kar a toronytól a csigáig.
            ty = tower_y
            arm_len = abs(a0.y - ty) + 0.06
            self.box("EQ_Cable_Arm", (0.08, arm_len, 0.08), loc=(tx, (a0.y + ty) / 2.0, a0.z + 0.08),
                     parent=root, mat_key="dark")
        self.box("EQ_Cable_Base", (0.55, 0.55, 0.05), loc=(tx, ty, 0.025), parent=root, mat_key="dark")
        self.box("EQ_Cable_Column", (0.10, 0.12, 2.25), loc=(tx, ty, 1.125), parent=root, mat_key="dark")
        self.box("EQ_Cable_Stack", (0.26, 0.18, 1.35), loc=(tx, ty + (0.16 if ty < 0 else -0.16), 0.72), parent=root, mat_key="rubber")

        pulleys = []
        cables = []
        for idx, aloc in enumerate(anchor_locs):
            p = self.cylinder(
                f"EQ_Pulley.{idx}", 0.055, 0.025, axis="X", loc=aloc, parent=root, mat_key="steel", verts=24
            )
            pulleys.append(p)
            c = self.cylinder(
                f"EQ_Cable.{idx}", 0.004, 1.0, axis="Z", loc=aloc, parent=root, mat_key="cable", verts=12
            )
            cables.append(c)

        handle_obj = None
        if bar_width > 0.0:
            handle_obj = self.cylinder(
                "EQ_CableBar", 0.015, bar_width, axis="X", loc=(0.0, -0.35, 1.4), parent=root, mat_key="steel"
            )
        elif rope_ends:
            handle_obj = [
                self.cylinder(f"EQ_RopeEnd.{s}", 0.018, 0.16, axis="Y", parent=root, mat_key="rubber", verts=16)
                for s in ("L", "R")
            ]
        return root, pulleys, cables, handle_obj

    @staticmethod
    def update_cable_segment(cable_ob, p_start, p_end):
        """A kábel/gumiszalag hengerét pontosan p_start és p_end közé illeszti."""
        p0, p1 = Vector(p_start), Vector(p_end)
        vec = p1 - p0
        dist = max(vec.length, 1e-4)
        cable_ob.location = (p0 + p1) / 2.0
        cable_ob.scale = (1.0, 1.0, dist)
        cable_ob.rotation_euler = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized()).to_euler()

    def build_band_setup(self, anchor_locs):
        """Gumiszalag horgony + dinamikus elasztikus szalagok."""
        root = self.empty("EQ_BandSetup", (0.0, 0.0, 0.0))
        bands = []
        for idx, aloc in enumerate(anchor_locs):
            self.cylinder(
                f"EQ_BandAnchor.{idx}", 0.03, 0.08, axis="X", loc=aloc, parent=root, mat_key="dark", verts=16
            )
            b = self.cylinder(
                f"EQ_Band.{idx}", 0.012, 1.0, axis="Z", loc=aloc, parent=root, mat_key="band", verts=16
            )
            bands.append(b)
        return root, bands

    def build_bicycle(self):
        """Álló / országúti edzőkerékpár (a sportoló -Y felé néz)."""
        root = self.empty("EQ_Bike", (0.0, 0.0, 0.0))
        # Első (-Y) és hátsó (+Y) kerék
        self.cylinder("EQ_Bike_WheelF", 0.30, 0.035, axis="X", loc=(0.0, -0.64, 0.31), parent=root, mat_key="rubber", verts=40)
        self.cylinder("EQ_Bike_WheelR", 0.33, 0.035, axis="X", loc=(0.0, 0.54, 0.34), parent=root, mat_key="rubber", verts=40)
        # Vázcsövek
        self.box("EQ_Bike_Base", (0.44, 1.35, 0.04), loc=(0.0, 0.0, 0.02), parent=root, mat_key="dark")
        # Nyereg/váz a valós ülésmagassághoz (a medence nem süllyed a nyeregbe, a comb nem a vázcsőben).
        seat_post = self.cylinder("EQ_Bike_SeatTube", 0.024, 0.59, axis="Z", loc=(0.0, 0.23, 0.555), parent=root, mat_key="dark")
        seat_post.rotation_euler = (math.radians(-16.0), 0.0, 0.0)
        head_post = self.cylinder("EQ_Bike_HeadTube", 0.026, 0.84, axis="Z", loc=(0.0, -0.38, 0.70), parent=root, mat_key="dark")
        head_post.rotation_euler = (math.radians(18.0), 0.0, 0.0)
        down_tube = self.cylinder("EQ_Bike_DownTube", 0.026, 0.56, axis="Z", loc=(0.0, -0.16, 0.45), parent=root, mat_key="dark")
        down_tube.rotation_euler = (math.radians(-48.0), 0.0, 0.0)

        # Nyereg és kormány
        self.box("EQ_Bike_Saddle", (0.16, 0.25, 0.05), loc=(0.0, 0.28, 0.87), parent=root, mat_key="pad", bevel=0.015)
        self.cylinder("EQ_Bike_Stem", 0.022, 0.14, axis="Y", loc=(0.0, -0.45, 1.10), parent=root, mat_key="dark")
        self.cylinder("EQ_Bike_Handlebar", 0.016, 0.44, axis="X", loc=(0.0, -0.39, 1.13), parent=root, mat_key="steel")

        # Hajtókar középpont: (0, 0.04, 0.30)
        crank = self.empty("EQ_Bike_Crank", (0.0, 0.04, 0.30), parent=root, size=0.04)
        crank_r = 0.17
        pedals = {}
        for s, sx in (("L", 1.0), ("R", -1.0)):
            arm_y = -crank_r if s == "L" else crank_r
            self.cylinder(
                f"EQ_Bike_CrankArm.{s}",
                0.014,
                crank_r,
                axis="Y",
                loc=(sx * 0.14, arm_y / 2.0, 0.0),
                parent=crank,
                mat_key="steel",
            )
            p = self.empty(f"EQ_Bike_Pedal.{s}", (sx * 0.18, arm_y, 0.0), parent=crank, size=0.03)
            self.box(f"EQ_Bike_PedalPad.{s}", (0.09, 0.11, 0.022), loc=(0.0, 0.0, 0.0), parent=p, mat_key="rubber")
            pedals[s] = p
        return root, crank, pedals
