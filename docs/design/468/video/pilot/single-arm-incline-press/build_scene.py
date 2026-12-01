"""P2 single-arm-incline-press – Egykezes ferdepados kézisúlyzós nyomás (Blender 4.3.2)."""
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "../lib"))
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)

import tp_lab_rig as R  # noqa: E402
import tp_lab_motion_upper as M  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    studio_src = argv[0] if len(argv) > 0 else "NONE"
    out_path = argv[1] if len(argv) > 1 else os.path.join(SCRIPT_DIR, "blender", "scene.blend")
    spec_path = argv[2] if len(argv) > 2 else os.path.join(SCRIPT_DIR, "spec.json")
    spec = json.load(open(spec_path, encoding="utf-8"))
    p = spec["params"]
    o = spec["output_spec"]
    scn, arm, _, col = R.prepare_scene(studio_src, res=(o["width"], o["height"]), fps=p["fps"], frames=p["frames"])
    M.build_bench_press(spec, scn, arm, col, studio_src, out_path)
    print("TP_SCENE_OK", spec["exercise_id"], "frames", p["frames"])


if __name__ == "__main__":
    main()
