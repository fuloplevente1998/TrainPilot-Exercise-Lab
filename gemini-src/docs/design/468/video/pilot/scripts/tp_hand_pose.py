"""Finger and palm pose conventions for the mirrored MakeHuman armature."""

import math
from mathutils import Vector


# Positive flexion is toward the palm on both hands. The local X axes are mirrored.
FLEXION_SIGN = {"L": 1.0, "R": -1.0}


def curl_fingers(rig, deg, thumb_deg, sides="LR"):
    for side in sides:
        sign = FLEXION_SIGN[side]
        for finger in range(1, 6):
            angle = math.radians(sign * (thumb_deg if finger == 1 else deg))
            for joint in range(1, 4):
                bone = rig.arm.pose.bones.get(f"finger{finger}-{joint}.{side}")
                if bone is not None:
                    bone.rotation_mode = "XYZ"
                    bone.rotation_euler = (angle, 0.0, 0.0)


def curl_bar_grip(rig):
    """Wrap each finger around the shaft according to its length and rest pose."""
    # Joints ordered from palm to fingertip; the index and middle fingers
    # need a deeper bend to bring their longer tips back toward the shaft.
    angles = (
        (-25.0, -30.0, -44.0),
        (94.0, 98.0, 53.0),
        (92.0, 100.0, 59.0),
        (75.0, 95.0, 48.0),
        (75.0, 80.0, 41.0),
    )
    for side, sign in FLEXION_SIGN.items():
        for finger, bend in enumerate(angles, start=1):
            for joint, angle in enumerate(bend, start=1):
                bone = rig.arm.pose.bones.get(f"finger{finger}-{joint}.{side}")
                if bone is not None:
                    bone.rotation_mode = "XYZ"
                    bone.rotation_euler = (math.radians(sign * angle), 0.0, 0.0)


def keyframe_bar_curl(rig, frame, props):
    """Keep the grip on the X-axis bar while fitting the wrist to the solved forearm."""
    for _ in range(2):
        rig.solve_frame(props)
        for side in "LR":
            forearm = rig.arm.pose.bones[f"lowerarm02.{side}"]
            direction = rig.aw.to_3x3() @ (forearm.tail - forearm.head)
            fingers = Vector((0.0, direction.y, direction.z)).normalized()
            if fingers.length > 1e-6:
                palm = (0.0, fingers.z, -fingers.y)
                rig.hand_rot[side].rotation_euler = rig.wrist_euler_for_dirs(side, fingers, palm)
    rig.keyframe_all(frame, props)
