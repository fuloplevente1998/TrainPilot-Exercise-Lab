"""P1 lying-barbell-triceps-extension – Biomechanikai fázis QA (Q3 előszűrés, Blender 4.3.2)."""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "../lib"))
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)

import tp_lab_qa as Q  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1]
Q.run_biomech_qa(
    OUT,
    exercise_id='lying-barbell-triceps-extension',
    phase_frames={'start': 1, 'mid': 24, 'peak': 41, 'last': 96},
    static_hold=False,
    check_loop=True,
    min_elbow_rom=85.0,
    min_knee_rom=None,
    min_hip_rom=None,
    min_wrist_rise=None,
)
