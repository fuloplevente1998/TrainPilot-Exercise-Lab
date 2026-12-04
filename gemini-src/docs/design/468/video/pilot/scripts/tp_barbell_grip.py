"""Kétkezes rúdfogások a nyomásokhoz és az elülső guggoláshoz."""

import math

import bpy
from mathutils import Matrix, Vector


def press_grip(rig):
    """A tenyértő a rúd alatt, a kéz hossztengelye az alkar közelében marad."""
    for side in "LR":
        grip = rig.hand_t[side].location.copy()
        hand = rig.hand_rot[side]
        # A CT_Hand bemenete később a rúdközép, az IK előnézetéhez a csukló kell.
        for _ in range(2):
            rig.hand_t[side].location = grip - hand.rotation_euler.to_matrix() @ rig.palm_off[side]
            bpy.context.view_layer.update()
            bone = rig.arm.pose.bones[f"lowerarm02.{side}"]
            fa = rig.aw.to_3x3() @ (bone.tail - bone.head)
            fa.x = 0.0  # a tenyér keresztiránya végig a vízszintes rúd tengelye
            fa.normalize()
            fingers = Matrix.Rotation(math.radians(-18.0), 3, "X") @ fa
            normal = Vector((0.0, -fingers.z, fingers.y))
            hand.rotation_euler = rig.wrist_euler_for_dirs(side, fingers, normal)
        rig.hand_t[side].location = grip


def front_rack(rig, bar, top, up, back, depth):
    """A vállöv előtt vezetett rúd, előremutató könyökkel."""
    center = top + up * 0.005 - back * 0.093
    # Állásban a rúd közelebb fekszik a vállhoz, mélyen a döntött vállövvel együtt mozog.
    center.z -= 0.032 * (1.0 - depth)
    bar.location = (0.0, center.y, center.z)
    fingers = (0.0, 0.50, 0.866)
    hand_back = (0.0, -0.866, 0.50)
    direction = Vector((0.0, -1.0, -math.tan(math.radians(12.0))))
    elbows = {}
    for side, sign in (("L", 1.0), ("R", -1.0)):
        rig.hand_t[side].location = (sign * 0.33, center.y, center.z)
        rig.hand_rot[side].rotation_euler = rig.wrist_euler_for_dirs(side, fingers, hand_back)
        rig.pole[f"elbow.{side}"].location = (sign * 0.17, center.y - 0.34, center.z - 0.05)
        elbows[side] = direction
    return elbows
