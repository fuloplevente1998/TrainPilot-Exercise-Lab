"""P0-01 t-bar-row – Képkockánkénti geometriai és kontaktus QA (Blender 4.3.2)."""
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
    rigid_pairs=[['tbar', 'EQ_LandminePivot', 'EQ_LandminePlate']],
    eq_bvh_names=['EQ_LandmineBar', 'EQ_LandminePlate'],
    fixed_anchor_names=['EQ_LandminePivot', 'CT_Foot.L', 'CT_Foot.R'],
    static_hold=False,
    floor_check_all_verts=False,
)
