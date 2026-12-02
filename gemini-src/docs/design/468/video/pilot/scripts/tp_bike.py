"""TrainPilot #468 – Edzőkerékpár a versenyző lábhosszához illesztett nyeregmagassággal.

A tp_props.build_bicycle helyett a cycling sablon használja: ugyanazok az EQ_Bike_* nevek (váz, nyereg,
kormány, hajtókar, pedál), de a kerék abroncs + agy + küllők (nem tömör korong), a nyereg elöl keskenyedő,
és a nyeregcső-kitolás (EQ_Bike_SeatPost) a mért csípő–pedál távolsághoz állítja a nyereg magasságát.
"""
import math

import bpy
from mathutils import Vector

CRANK = Vector((0.0, 0.04, 0.32))
CRANK_R = 0.17
PEDAL_X = 0.15
WHEEL_R = 0.30
BASE_TOP = 0.04


def tube(props, name, p0, p1, radius, parent, mat_key="dark", verts=16):
    """Henger két pont között (a szülő lokális terében)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    ob = props.cylinder(name, radius, d.length, axis="Z", loc=(p0 + p1) * 0.5, parent=parent, mat_key=mat_key, verts=verts)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized())
    return ob


def torus(props, name, major, minor, loc, parent, mat_key="rubber"):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=48, minor_segments=12)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.name = name
    ob.rotation_euler = (0.0, math.radians(90.0), 0.0)  # a kerék síkja YZ (tengely X)
    bpy.ops.object.shade_smooth()
    ob.location = Vector(loc)
    return props._link(ob, parent, mat_key)


def wheel(props, name, hub, parent):
    """Abroncs (tórusz) + felni + agy + 16 küllő; a fő objektum neve változatlan (EQ_Bike_WheelF/R)."""
    tire = torus(props, name, WHEEL_R - 0.018, 0.018, hub, parent, "rubber")
    torus(props, f"{name}_Rim", WHEEL_R - 0.040, 0.007, hub, parent, "steel")
    props.cylinder(f"{name}_Hub", 0.026, 0.07, axis="X", loc=hub, parent=parent, mat_key="steel", verts=16)
    hub = Vector(hub)
    for i in range(16):
        a = 2.0 * math.pi * i / 16.0
        side = 0.022 if i % 2 else -0.022
        rim = hub + Vector((0.0, math.cos(a), math.sin(a))) * (WHEEL_R - 0.045)
        tube(props, f"{name}_Spoke.{i:02d}", hub + Vector((side, 0.0, 0.0)), rim, 0.0022, parent, "steel", verts=6)
    return tire


def saddle_mesh(props, name, center, parent):
    """Elöl keskenyedő nyereg (hátul 0,15 m, az orrnál 0,05 m széles), hogy a comb a nyereg orra mellett fusson."""
    ob = props.box(name, (0.15, 0.26, 0.05), loc=center, parent=parent, mat_key="pad", bevel=0.012)
    for v in ob.data.vertices:
        if v.co.y < 0.0:  # elülső (−Y) fél: a sportoló −Y felé néz
            v.co.x *= 0.30
    ob.data.update()
    return ob


def build_fitted_bicycle(props, saddle_top, saddle_y=0.28):
    """saddle_top: a nyereg felső síkjának magassága (a sablon a mért lábhosszból számolja)."""
    root = props.empty("EQ_Bike", (0.0, 0.0, 0.0))
    props.box("EQ_Bike_Base", (0.44, 1.35, BASE_TOP), loc=(0.0, 0.0, BASE_TOP / 2.0), parent=root, mat_key="dark")
    hub_z = BASE_TOP + WHEEL_R + 0.004
    front_hub = Vector((0.0, -0.64, hub_z))
    rear_hub = Vector((0.0, 0.56, hub_z))
    wheel(props, "EQ_Bike_WheelF", front_hub, root)
    wheel(props, "EQ_Bike_WheelR", rear_hub, root)

    seat_dir = Vector((0.0, saddle_y - 0.03 - CRANK.y, saddle_top - 0.05 - CRANK.z)).normalized()
    top_len = min(0.42, (saddle_top - 0.12 - CRANK.z) / seat_dir.z)
    seat_top = CRANK + seat_dir * top_len
    saddle_bot = CRANK + seat_dir * ((saddle_top - 0.045 - CRANK.z) / seat_dir.z)
    tube(props, "EQ_Bike_SeatTube", CRANK, seat_top, 0.024, root)
    tube(props, "EQ_Bike_SeatPost", seat_top, saddle_bot, 0.015, root, "steel")
    saddle_mesh(props, "EQ_Bike_Saddle", (0.0, saddle_bot.y + 0.02, saddle_top - 0.025), root)

    bar_z = saddle_top + 0.235
    # Az eredeti modellhez hasonlóan felső cső nélküli (átlépős) váz, alacsony elülső csővel: az 1. körben
    # hozzáadott felső cső a combbal ütközött, ezért ebben a tervben nincs (az eredeti kerékpáron sem volt).
    head_bot = Vector((0.0, -0.52, 0.46))
    head_top = Vector((0.0, -0.45, bar_z - 0.07))
    tube(props, "EQ_Bike_HeadTube", head_bot, head_top, 0.026, root)
    tube(props, "EQ_Bike_Fork", front_hub, head_bot, 0.016, root)
    tube(props, "EQ_Bike_DownTube", head_bot, CRANK, 0.026, root)
    tube(props, "EQ_Bike_ChainStay", CRANK, rear_hub, 0.012, root)
    tube(props, "EQ_Bike_Stem", head_top, Vector((0.0, -0.39, bar_z)), 0.020, root)
    props.cylinder("EQ_Bike_Handlebar", 0.016, 0.44, axis="X", loc=(0.0, -0.39, bar_z), parent=root, mat_key="steel")

    crank = props.empty("EQ_Bike_Crank", CRANK, parent=root, size=0.04)
    torus(props, "EQ_Bike_Chainring", 0.085, 0.006, (-0.05, 0.0, 0.0), crank, "steel")
    pedals = {}
    for s, sx in (("L", 1.0), ("R", -1.0)):
        arm_y = -CRANK_R if s == "L" else CRANK_R
        props.cylinder(f"EQ_Bike_CrankArm.{s}", 0.014, CRANK_R, axis="Y", loc=(sx * (PEDAL_X - 0.04), arm_y / 2.0, 0.0),
                       parent=crank, mat_key="steel")
        p = props.empty(f"EQ_Bike_Pedal.{s}", (sx * PEDAL_X, arm_y, 0.0), parent=crank, size=0.03)
        props.box(f"EQ_Bike_PedalPad.{s}", (0.09, 0.11, 0.022), loc=(0.0, 0.0, 0.0), parent=p, mat_key="rubber")
        pedals[s] = p
    return root, crank, pedals, bar_z
