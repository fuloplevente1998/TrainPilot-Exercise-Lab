"""P0-06 cycling – Képkockánkénti geometriai és kontaktus QA (Blender 4.3.2)."""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "../../lib"))
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)

import tp_lab_qa as Q  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1]
Q.run_geometry_qa(
    OUT,
    rigid_pairs=[['crank', 'EQ_Pedal.L', 'EQ_Pedal.R']],
    eq_bvh_names=['EQ_BikeSeat', 'EQ_BikeHandlebar'],
    fixed_anchor_names=['EQ_BikeSeat', 'CT_Hand.L', 'CT_Hand.R'],
    static_hold=False,
    floor_check_all_verts=False,
)
