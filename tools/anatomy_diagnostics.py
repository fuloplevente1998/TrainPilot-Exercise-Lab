"""Read evaluated poses on all frames. These diagnostics do not set the strict QA verdict.

blender -b <scene.blend> --python tools/anatomy_diagnostics.py -- <exercise-id> <out.json>
"""

import json
import math
from collections import Counter
from pathlib import Path
import sys

import bpy
from mathutils import Vector


CURL_IDS = {"barbell-curl", "cable-curl"}
TWO_HAND_GRIP_IDS = CURL_IDS | {"bulgarian-split-squat"}
FLEXION_SIGN = {"L": 1, "R": -1}
FRONT = Vector((0.0, -1.0, 0.0))
UP = Vector((0.0, 0.0, 1.0))
RIGHT = Vector((1.0, 0.0, 0.0))


def degrees(a, b):
    return round(math.degrees(a.angle(b)), 2)


def vector_data(vector):
    return [round(component, 5) for component in vector]


def projected(vector, axis):
    return vector - axis * vector.dot(axis)


def hand_pose(bones, world, side):
    wrist = world @ bones[f"wrist.{side}"].head
    elbow = world @ bones[f"lowerarm01.{side}"].head
    fingers = (world @ bones[f"finger3-1.{side}"].head - wrist).normalized()
    across = world @ bones[f"finger2-1.{side}"].head - world @ bones[f"finger5-1.{side}"].head
    palm = fingers.cross(projected(across, fingers)).normalized() * (-1 if side == "L" else 1)
    forearm = (wrist - elbow).normalized()
    flexion = {}
    for finger in range(1, 6):
        angles = []
        for joint in range(1, 4):
            bone = bones.get(f"finger{finger}-{joint}.{side}")
            if bone is not None:
                angle = bone.matrix_basis.to_euler("XYZ").x * FLEXION_SIGN[side]
                angles.append(round(math.degrees(angle), 2))
        flexion[str(finger)] = angles

    thumb = world @ bones[f"finger1-3.{side}"].tail
    middle = world @ bones[f"finger3-3.{side}"].tail
    curl_plane_normal = Vector((0.0, forearm.z, -forearm.y))
    return {
        "signed_finger_flexion_deg": flexion,
        "wrist_to_forearm_deg": degrees(fingers, forearm),
        "palm_direction": vector_data(palm),
        "palm_toward_curl_deg": degrees(palm, curl_plane_normal) if curl_plane_normal.length > 1e-6 else None,
        "thumb_to_middle_tip_mm": round((thumb - middle).length * 1000, 2),
    }


def leg_pose(arm, side, lateral):
    bones = arm.pose.bones
    world = arm.matrix_world
    hip = world @ bones[f"upperleg01.{side}"].head
    knee = world @ bones[f"lowerleg01.{side}"].head
    ankle = world @ bones[f"lowerleg02.{side}"].tail
    thigh = (knee - hip).normalized()
    shin = (ankle - knee).normalized()
    foot = bones[f"foot.{side}"]
    foot_rest = (world @ foot.bone.matrix_local).to_3x3()
    foot_motion = (world @ foot.matrix).to_3x3() @ foot_rest.inverted()
    toe = (foot_motion @ FRONT).normalized()
    instep = (foot_motion @ UP).normalized()
    roll_reference = projected(lateral, shin)
    roll_shoe = projected((foot_motion @ RIGHT).normalized(), shin)
    return {
        "knee_flexion_deg": degrees(thigh, shin),
        "shin_to_toe_deg": degrees(shin, toe),
        "ankle_roll_deg": degrees(roll_reference, roll_shoe) if min(roll_reference.length, roll_shoe.length) > 1e-6 else None,
        "toe_direction": vector_data(toe),
        "sole_direction": vector_data(-instep),
        "ankle_m": vector_data(ankle),
        "knee_m": vector_data(knee),
    }


def rear_shoe_probe(scene):
    body = scene.objects["TP_Body"]
    names = {vg.index: vg.name for vg in body.vertex_groups}
    indices = []
    for vertex in body.data.vertices:
        dominant = max(vertex.groups, key=lambda group: group.weight, default=None)
        name = names.get(dominant.group, "") if dominant else ""
        if name.endswith(".R") and name.startswith(("foot", "toe")):
            indices.append(vertex.index)
    pad = scene.objects["EQ_Bench_Pad"]
    corners = [pad.matrix_world @ Vector(corner) for corner in pad.bound_box]
    low = [min(c[i] for c in corners) for i in range(2)]
    high = [max(c[i] for c in corners) for i in range(3)]
    return body, indices, low, high


def rear_shoe_gap(probe):
    body, indices, low, high = probe
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        points = [evaluated.matrix_world @ mesh.vertices[i].co for i in indices]
        over_pad = [p.z - high[2] for p in points if all(low[axis] <= p[axis] <= high[axis] for axis in (0, 1))]
        return round(min(over_pad) * 1000, 2) if over_pad else None
    finally:
        evaluated.to_mesh_clear()


def inspect(scene, exercise_id):
    arm = scene.objects["TP_Athlete"]
    bones, world = arm.pose.bones, arm.matrix_world
    frames, counts = [], Counter()
    probe = rear_shoe_probe(scene) if exercise_id == "bulgarian-split-squat" else None
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        lateral = (world @ bones["upperleg01.L"].head - world @ bones["upperleg01.R"].head).normalized()
        hands = {side: hand_pose(bones, world, side) for side in "LR"}
        legs = {side: leg_pose(arm, side, lateral) for side in "LR"}
        warnings = []
        for side in "LR":
            hand, leg = hands[side], legs[side]
            if exercise_id in TWO_HAND_GRIP_IDS and any(
                angle < -5.0 for finger, joints in hand["signed_finger_flexion_deg"].items()
                if finger != "1" for angle in joints
            ):
                warnings.append(f"{side}:fingers_extended_in_grip")
            if exercise_id in CURL_IDS and hand["palm_toward_curl_deg"] is not None and hand["palm_toward_curl_deg"] > 90.0:
                warnings.append(f"{side}:palm_facing_away_from_curl")
            if exercise_id == "bird-dog" and leg["ankle_m"][2] > 0.18 and (leg["ankle_roll_deg"] or 0) > 35.0:
                warnings.append(f"{side}:raised_ankle_roll")
        counts.update(warnings)
        row = dict(frame=frame, hands=hands, legs=legs, warnings=warnings)
        if probe is not None:
            row["rear_shoe_vertical_gap_mm"] = rear_shoe_gap(probe)
        frames.append(row)
    return dict(exercise_id=exercise_id, samples=len(frames), warnings=dict(counts), frames=frames)


if __name__ == "__main__":
    exercise_id, output = sys.argv[sys.argv.index("--") + 1 :]
    result = inspect(bpy.context.scene, exercise_id)
    Path(output).write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"ANATOMY {exercise_id}: {result['samples']} frames, {result['warnings']}")
