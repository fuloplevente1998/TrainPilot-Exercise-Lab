"""P2 chest-supported-db-row – Képkockánkénti geometriai és kontaktus QA (Blender 4.3.2)."""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "../lib"))
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)

import tp_lab_qa as Q  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1]
Q.run_geometry_qa(
    OUT,
    rigid_pairs=[['db_L', 'EQ_DumbbellPlate.L.A', 'EQ_DumbbellPlate.L.B'], ['db_R', 'EQ_DumbbellPlate.R.A', 'EQ_DumbbellPlate.R.B']],
    eq_bvh_names=['EQ_DumbbellHandle.L', 'EQ_DumbbellPlate.L.A', 'EQ_DumbbellPlate.L.B', 'EQ_DumbbellHandle.R', 'EQ_DumbbellPlate.R.A', 'EQ_DumbbellPlate.R.B'],
    fixed_anchor_names=['CT_Foot.L', 'CT_Foot.R', 'EQ_Bench'],
    static_hold=False,
    floor_check_all_verts=False,
)
