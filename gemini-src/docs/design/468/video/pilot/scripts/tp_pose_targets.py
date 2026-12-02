"""Világtérbeli anatómiai célpontok a kézzel felépített pózokhoz."""


def joint_position(rig, bone, side=None):
    """A beállított póz ízületi középpontja."""
    name = f"{bone}.{side}" if side else bone
    return rig.aw @ rig.arm.pose.bones[name].head


def forearm_grip(rig, side, elbow, direction, palm):
    """Fogáspont egy könyökközéppontból és a karakter alkarhosszából."""
    length = sum(rig.bones[f"lowerarm0{i}.{side}"].length for i in (1, 2))
    rotation = rig.wrist_euler_for_dirs(side, direction, palm)
    wrist = elbow + direction * length
    return wrist + rotation.to_matrix() @ rig.palm_off[side], rotation
