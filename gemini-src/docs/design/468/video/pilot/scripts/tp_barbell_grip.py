"""Kétkezes rúdfogások a nyomásokhoz."""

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
