"""Kábelek, kötelek és markolatok folytonos, kockánként kiértékelt bekötése."""
import math

from mathutils import Matrix, Vector


def _stretch(line, start, end):
    line.parent = start
    line.location = (0.0, 0.0, 0.0)
    line.data.transform(Matrix.Translation((0.0, 0.5, 0.0)) @ Matrix.Rotation(-math.pi / 2.0, 4, "X"))
    stretch = line.constraints.new("STRETCH_TO")
    stretch.target = end
    stretch.rest_length = 1.0
    stretch.volume = "NO_VOLUME"
    stretch.keep_axis = "SWING_Y"


def _rope_fork(props, pulley, line, handles):
    # Középpont a két kötélvég között. A csatlakozó innen a csiga felé esik,
    # hogy mindkét kötélág látszódjon a közeli fogásban is.
    mid = props.empty("EQ_RopeDirection")
    for handle, influence in zip(handles, (1.0, 0.5)):
        follow = mid.constraints.new("COPY_LOCATION")
        follow.target = handle
        follow.influence = influence
    aim = mid.constraints.new("DAMPED_TRACK")
    aim.track_axis = "TRACK_Y"
    aim.target = pulley
    junction = props.empty("EQ_RopeJunction", loc=(0.0, 0.15, 0.0), parent=mid)
    _stretch(line, pulley, junction)
    for i, handle in enumerate(handles):
        rope = props.cylinder(f"EQ_Cable.Rope.{i}", 0.006, 1.0, mat_key="cable", verts=12)
        _stretch(rope, junction, handle)


def _handle(props, hand, rotation, pulley):
    grip = props.empty(f"EQ_CableHandle.{hand.name[-1]}", parent=hand)
    grip.rotation_euler = rotation
    swivel = grip.constraints.new("LOCKED_TRACK")
    swivel.target = pulley
    swivel.track_axis = "TRACK_Z"
    swivel.lock_axis = "LOCK_Y"
    props.cylinder(f"{grip.name}_Grip", 0.014, 0.12, axis="Y", parent=grip, mat_key="rubber", verts=16)

    eye = Vector((0.0, 0.0, 0.066))
    for offset in (-0.06, 0.06):
        end = Vector((0.0, offset, 0.0))
        arm = props.cylinder(f"{grip.name}_Frame", 0.007, (eye - end).length,
                             loc=(eye + end) / 2.0, parent=grip, mat_key="steel", verts=12)
        arm.rotation_euler = (eye - end).to_track_quat("Z", "Y").to_euler()
    return props.empty(f"{grip.name}_Eye", loc=eye, parent=grip)


def _second_tower(props, root, anchor):
    tx = anchor[0] - 0.14
    ty = anchor[1]
    props.box("EQ_Cable_Base.R", (0.55, 0.55, 0.05), loc=(tx, ty, 0.025), parent=root)
    props.box("EQ_Cable_Column.R", (0.10, 0.12, 2.25), loc=(tx, ty, 1.125), parent=root)
    props.box("EQ_Cable_Stack.R", (0.26, 0.18, 1.35), loc=(tx, ty - 0.16, 0.72),
              parent=root, mat_key="rubber")


def connect(rig, props, root, pulleys, lines, handle, subvariant):
    """A meglévő kábelvégeket a tényleges rúdhoz, kötélhez vagy markolathoz köti."""
    if subvariant == "cable_fly":
        _second_tower(props, root, pulleys[1].location)
    for i, pulley in enumerate(pulleys):
        x, y, z = pulley.location
        if abs(x) > 0.25:
            axle_x = x + math.copysign(0.07, x)
            props.cylinder(f"EQ_PulleyAxle.{i}", 0.018, 0.14, axis="X", loc=(axle_x, y, z),
                           parent=root, mat_key="steel", verts=16)
    if isinstance(handle, list):
        for side, rope_end in zip(("L", "R"), handle):
            rope_end.parent = rig.hand_rot[side]
            rope_end.location = (0.0, 0.0, 0.0)
        _rope_fork(props, pulleys[0], lines[0], handle)
        return
    if handle is not None:
        rig.hold(handle)
        _stretch(lines[0], pulleys[0], handle)
        return
    for side, pulley, line in zip(("L", "R"), pulleys, lines):
        end = _handle(props, rig.hand_rot[side], rig.grip_rot_db[side], pulley)
        _stretch(line, pulley, end)
