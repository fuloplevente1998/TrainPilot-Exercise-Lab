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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import halo_mesh_diagnostics


CURL_IDS = {"barbell-curl", "cable-curl"}
PRESS_IDS = {"bench-press", "close-grip-bench", "incline-bench-press", "barbell-floor-press", "barbell-overhead-press"}
STRAIGHT_BAR_IDS = CURL_IDS | PRESS_IDS
TWO_HAND_GRIP_IDS = STRAIGHT_BAR_IDS | {"bulgarian-split-squat"}
PUSHUP_IDS = {"pushup", "close-pushup", "diamond-pushup", "incline-pushup", "decline-pushup", "modified-pushup",
              "archer-pushup", "pike-pushup", "pseudo-planche-pushup", "plyo-pushup"}
ONE_HAND_SUPPORT_IDS = {"one-arm-row", "db-triceps-kickback", "side-plank"}
PAD_SUPPORT_IDS = {"incline-pushup", "bench-dip", "one-arm-row", "db-triceps-kickback"}
HAND_SUPPORT_IDS = PUSHUP_IDS | ONE_HAND_SUPPORT_IDS | PAD_SUPPORT_IDS | {"plank", "mountain-climber"}
KETTLEBELL_IDS = {"kb-halo", "kb-swing", "kb-deadlift"}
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


def hand_pose(bones, world, side, shaft_center):
    wrist = world @ bones[f"wrist.{side}"].head
    elbow = world @ bones[f"lowerarm01.{side}"].head
    shoulder = world @ bones[f"upperarm01.{side}"].head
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

    shaft_distances = {}
    if shaft_center is not None:
        for finger in range(1, 6):
            tip = world @ bones[f"finger{finger}-3.{side}"].tail - shaft_center
            shaft_distances[str(finger)] = round(math.hypot(tip.y, tip.z) * 1000, 2)
    thumb = world @ bones[f"finger1-3.{side}"].tail
    middle = world @ bones[f"finger3-3.{side}"].tail
    curl_plane_normal = Vector((0.0, forearm.z, -forearm.y))
    return {
        "signed_finger_flexion_deg": flexion,
        "elbow_flexion_deg": degrees(elbow - shoulder, forearm),
        "wrist_to_forearm_deg": degrees(fingers, forearm),
        "palm_direction": vector_data(palm),
        "palm_toward_curl_deg": degrees(palm, curl_plane_normal) if curl_plane_normal.length > 1e-6 else None,
        "thumb_to_middle_tip_mm": round((thumb - middle).length * 1000, 2),
        "thumb_tip_to_shaft_axis_mm": shaft_distances.get("1"),
        "fingertips_to_shaft_axis_mm": shaft_distances,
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


def kettlebell_grip(scene, bones, world, handle, axis_index, side):
    matrix = handle.matrix_world
    center = matrix.translation
    axis = matrix.to_3x3().col[axis_index].normalized()
    goal = scene.objects[f"CT_HandRot.{side}"].matrix_world.translation
    fingertips = {}
    for finger in range(1, 6):
        tip = world @ bones[f"finger{finger}-3.{side}"].tail
        fingertips[str(finger)] = round(projected(tip - center, axis).length * 1000, 2)
    return {
        "target_to_handle_axis_mm": round(projected(goal - center, axis).length * 1000, 2),
        "fingertips_to_handle_axis_mm": fingertips,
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


def palm_probe(scene, exercise_id):
    body = scene.objects["TP_Body"]
    names = {vg.index: vg.name for vg in body.vertex_groups}
    indices = {side: [] for side in ("R" if exercise_id in ONE_HAND_SUPPORT_IDS else "LR")}
    for vertex in body.data.vertices:
        dominant = max(vertex.groups, key=lambda group: group.weight, default=None)
        name = names.get(dominant.group, "") if dominant else ""
        if name.startswith(("wrist", "metacarpal")) and name[-1] in indices:
            indices[name[-1]].append(vertex.index)
    bounds = None
    if exercise_id in PAD_SUPPORT_IDS:
        pad = scene.objects["EQ_Bench_Pad"]
        corners = [pad.matrix_world @ Vector(corner) for corner in pad.bound_box]
        bounds = ([min(p[axis] for p in corners) for axis in range(2)],
                  [max(p[axis] for p in corners) for axis in range(3)])
    return body, indices, bounds


def palm_gaps(probe, bones, world):
    body, indices, bounds = probe
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    gaps = {}
    try:
        for side, part in indices.items():
            wrist = world @ bones[f"wrist.{side}"].head
            palm = world @ bones[f"finger3-1.{side}"].head - wrist
            levels = []
            for index in part:
                point = evaluated.matrix_world @ mesh.vertices[index].co
                along = (point - wrist).dot(palm) / palm.length_squared
                if not 0.15 < along < 0.80:
                    continue
                if bounds is not None and not all(bounds[0][i] <= point[i] <= bounds[1][i] for i in range(2)):
                    continue
                levels.append((point.z - (bounds[1][2] if bounds else 0.0)) * 1000)
            gaps[side] = round(min(levels), 2) if levels else None
    finally:
        evaluated.to_mesh_clear()
    return gaps


def inspect(scene, exercise_id):
    arm = scene.objects["TP_Athlete"]
    bones, world = arm.pose.bones, arm.matrix_world
    frames, counts = [], Counter()
    probe = rear_shoe_probe(scene) if exercise_id == "bulgarian-split-squat" else None
    halo_probe = halo_mesh_diagnostics.probe(scene) if exercise_id == "kb-halo" else None
    hand_support = palm_probe(scene, exercise_id) if exercise_id in HAND_SUPPORT_IDS else None
    shaft = None
    if exercise_id in STRAIGHT_BAR_IDS:
        shaft = scene.objects["EQ_CableBar" if exercise_id == "cable-curl" else "EQ_Barbell_Shaft"]
    bell = scene.objects["EQ_Kettlebell.C"] if exercise_id in KETTLEBELL_IDS else None
    if bell is not None:
        handle_axis = 2 if exercise_id == "kb-halo" else 0
        handles = {side: scene.objects[f"{bell.name}_HornSide.{side}" if exercise_id == "kb-halo"
                                      else f"{bell.name}_HornTop"] for side in "LR"}
        scene.frame_set(scene.frame_end)
        previous_bell = bell.matrix_world.translation.copy()
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        lateral = (world @ bones["upperleg01.L"].head - world @ bones["upperleg01.R"].head).normalized()
        center = shaft.matrix_world.translation if shaft is not None else None
        hands = {side: hand_pose(bones, world, side, center) for side in "LR"}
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
            if center is not None and hand["thumb_tip_to_shaft_axis_mm"] > 45.0:
                warnings.append(f"{side}:thumb_away_from_shaft")
            if exercise_id == "bird-dog" and leg["ankle_m"][2] > 0.18 and (leg["ankle_roll_deg"] or 0) > 35.0:
                warnings.append(f"{side}:raised_ankle_roll")
        row = dict(frame=frame, hands=hands, legs=legs, warnings=warnings)
        if halo_probe is not None:
            row["halo_mesh_overlaps"] = halo_mesh_diagnostics.overlaps(halo_probe)
            warnings.extend(f"halo_overlap:{pair}" for pair in row["halo_mesh_overlaps"])
        if bell is not None:
            position = bell.matrix_world.translation.copy()
            row["kettlebell_step_mm"] = round((position - previous_bell).length * 1000, 2)
            row["kettlebell_grips"] = {side: kettlebell_grip(scene, bones, world, handles[side], handle_axis, side)
                                       for side in "LR"}
            previous_bell = position
        if hand_support is not None:
            row["palm_vertical_gap_mm"] = palm_gaps(hand_support, bones, world)
            reference = (frame - scene.frame_start) / (scene.frame_end - scene.frame_start) * 107 + 1
            planted = exercise_id != "plyo-pushup" or reference <= 46 or reference >= 58
            row["palms_expected_planted"] = planted
            if planted:
                warnings.extend(f"{side}:palm_off_support" for side, gap in row["palm_vertical_gap_mm"].items()
                                if gap is None or gap > 12.0)
        if probe is not None:
            row["rear_shoe_vertical_gap_mm"] = rear_shoe_gap(probe)
        counts.update(warnings)
        frames.append(row)
    return dict(exercise_id=exercise_id, samples=len(frames), warnings=dict(counts), frames=frames)


if __name__ == "__main__":
    exercise_id, output = sys.argv[sys.argv.index("--") + 1 :]
    result = inspect(bpy.context.scene, exercise_id)
    Path(output).write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"ANATOMY {exercise_id}: {result['samples']} frames, {result['warnings']}")
