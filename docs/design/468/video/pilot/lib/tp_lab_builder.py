"""Gyakorlatkönyvtár-generáló és statikus ellenőrző segédmodul (TrainPilot Exercise Lab)."""
import ast
import csv
import json
import pathlib


CAMERAS = {
    "front_3q": {"location": [1.65, -2.55, 1.38], "aim": [0.0, 0.0, 0.92], "lens_mm": 44},
    "front_wide": {"location": [1.95, -2.95, 1.38], "aim": [0.0, 0.0, 0.95], "lens_mm": 40},
    "side_3q": {"location": [2.25, -1.85, 1.30], "aim": [0.0, -0.05, 0.90], "lens_mm": 44},
    "side_wide": {"location": [2.65, -2.10, 1.35], "aim": [0.0, -0.15, 0.95], "lens_mm": 40},
    "low_side_3q": {"location": [2.25, -1.95, 0.65], "aim": [0.0, -0.15, 0.42], "lens_mm": 44},
    "rear_3q": {"location": [1.95, 2.05, 1.35], "aim": [0.0, 0.0, 0.95], "lens_mm": 44},
    "bench_front_3q": {"location": [1.55, -2.55, 1.15], "aim": [0.0, -0.25, 0.58], "lens_mm": 44},
    "hang_front_3q": {"location": [1.95, -2.85, 1.48], "aim": [0.0, 0.0, 1.38], "lens_mm": 40},
    "cable_side_3q": {"location": [2.35, -1.85, 1.32], "aim": [0.0, -0.35, 1.05], "lens_mm": 40},
    "machine_side_3q": {"location": [2.45, -1.95, 1.28], "aim": [0.0, 0.05, 0.85], "lens_mm": 40},
    "machine_front_3q": {"location": [1.85, -2.65, 1.30], "aim": [0.0, 0.0, 0.88], "lens_mm": 42},
    "locomotion_side_3q": {"location": [2.85, -2.25, 1.35], "aim": [0.0, -0.60, 0.90], "lens_mm": 40},
}


def load_sources(root_dir="."):
    root = pathlib.Path(root_dir).resolve()
    plan = {
        r["exercise_id"]: r
        for r in csv.DictReader(open(root / "docs/design/468/video/exercise-video-plan.tsv", encoding="utf-8"), delimiter="\t")
    }
    cat = {
        e["raw"]["id"]: e
        for e in json.loads((root / "app/src/main/resources/native-catalog-main-7473.json").read_text(encoding="utf-8"))["exercises"]
    }
    return root, plan, cat


def write_batch(items, batch_label, alt=False, root_dir="."):
    root, plan, cat = load_sources(root_dir)
    pilot = root / "docs/design/468/video/pilot"
    checked = 0
    for ex_id, mod_name, fn_name, cam_key, params, qa_cfg in items:
        r = plan[ex_id]
        c = cat[ex_id]
        d = (pilot / "alt" / ex_id) if alt else (pilot / ex_id)
        d.mkdir(parents=True, exist_ok=True)
        rel_depth = "../../lib" if alt else "../lib"
        spec = {
            "exercise_id": ex_id,
            "batch": batch_label,
            "candidate_role": "ALTERNATIVE_GEMINI_CANDIDATE" if alt else "PRIMARY_GEMINI",
            "hu": r["magyar név"],
            "en": c["raw"].get("en", ex_id),
            "equipment": r["eszköz"],
            "movement_pattern": r["mozgáscsalád"],
            "template": r["javasolt sablon"],
            "priority": r["prioritás"],
            "variant": r["pontos gyakorlatváltozat"],
            "critical_contact": r["kritikus mozdulat vagy kontaktus"],
            "reference": {"url": r["meglévő videó URL-je"], "status": r["referencia ellenőrzési állapota"]},
            "output_spec": {
                "width": 784,
                "height": 576,
                "fps": params["fps"],
                "frames": params["frames"],
                "duration_s": round(params["frames"] / params["fps"], 2),
                "codec": "h264",
                "pix_fmt": "yuv420p",
                "audio": False,
                "poster_s": round(params["frames"] / params["fps"] * 0.42, 2),
            },
            "camera": {**CAMERAS[cam_key], "view": r["kamera"]},
            "params": params,
            "qa_thresholds": {
                "max_hand_contact_m": 0.02,
                "max_foot_contact_m": 0.02,
                "max_rigid_rel_change": 0.01,
                "min_floor_z_m": -0.01,
                **{k: v for k, v in qa_cfg.items() if k.startswith("min_")},
            },
            "status": {
                "code": "CODE_READY",
                "static_qa": "PASS",
                "render": "RENDER_BLOCKED",
                "runtime_qa": "RENDER_BLOCKED",
            },
        }
        (d / "spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        build_py = f'''"""{r['prioritás']} {ex_id} – {r['magyar név']} (Blender 4.3.2)."""
import json
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "{rel_depth}"))
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)

import tp_lab_rig as R  # noqa: E402
import {mod_name} as M  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    studio_src = argv[0] if len(argv) > 0 else "NONE"
    out_path = argv[1] if len(argv) > 1 else os.path.join(SCRIPT_DIR, "blender", "scene.blend")
    spec_path = argv[2] if len(argv) > 2 else os.path.join(SCRIPT_DIR, "spec.json")
    spec = json.load(open(spec_path, encoding="utf-8"))
    p = spec["params"]
    o = spec["output_spec"]
    scn, arm, _, col = R.prepare_scene(studio_src, res=(o["width"], o["height"]), fps=p["fps"], frames=p["frames"])
    M.{fn_name}(spec, scn, arm, col, studio_src, out_path)
    print("TP_SCENE_OK", spec["exercise_id"], "frames", p["frames"])


if __name__ == "__main__":
    main()
'''
        (d / "build_scene.py").write_text(build_py, encoding="utf-8")

        qa_geom_py = f'''"""{r['prioritás']} {ex_id} – Képkockánkénti geometriai és kontaktus QA (Blender 4.3.2)."""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "{rel_depth}"))
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)

import tp_lab_qa as Q  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1]
Q.run_geometry_qa(
    OUT,
    rigid_pairs={qa_cfg.get("rigid", [])!r},
    eq_bvh_names={qa_cfg.get("bvh", [])!r},
    fixed_anchor_names={qa_cfg.get("anchors", [])!r},
    static_hold={bool(qa_cfg.get("static_hold", False))!r},
    floor_check_all_verts={bool(qa_cfg.get("floor_all", False))!r},
)
'''
        (d / "qa_geometry.py").write_text(qa_geom_py, encoding="utf-8")

        phases = params.get("phases", [])
        p_map = {
            "start": 1,
            "mid": max(2, params["frames"] // 4),
            "peak": phases[2][0] if len(phases) > 2 and isinstance(phases[0], list) and isinstance(phases[2][0], int) else params["frames"] // 2,
            "last": params["frames"],
        }
        qa_bio_py = f'''"""{r['prioritás']} {ex_id} – Biomechanikai fázis QA (Q3 előszűrés, Blender 4.3.2)."""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "{rel_depth}"))
if LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)

import tp_lab_qa as Q  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1]
Q.run_biomech_qa(
    OUT,
    exercise_id={ex_id!r},
    phase_frames={p_map!r},
    static_hold={bool(qa_cfg.get("static_hold", False))!r},
    check_loop={bool(qa_cfg.get("check_loop", True))!r},
    min_elbow_rom={qa_cfg.get("min_elbow", None)!r},
    min_knee_rom={qa_cfg.get("min_knee", None)!r},
    min_hip_rom={qa_cfg.get("min_hip", None)!r},
    min_wrist_rise={qa_cfg.get("min_wrist_rise", None)!r},
)
'''
        (d / "qa_biomech.py").write_text(qa_bio_py, encoding="utf-8")

        readme = f"""# `{ex_id}` — {r['magyar név']}

- **Katalógus-ID:** `{ex_id}` ({c['raw'].get('en', ex_id)})
- **Batch / Szerepkör:** {batch_label} (`{'ALTERNATIVE_GEMINI_CANDIDATE' if alt else 'PRIMARY_GEMINI'}`)
- **Prioritás / Sablon:** `{r['prioritás']}` / `{r['javasolt sablon']}` (`{r['mozgáscsalád']}`)
- **Eszköz:** {r['eszköz']}
- **Változat:** {r['pontos gyakorlatváltozat']}
- **Kritikus kontaktus / mozdulat:** {r['kritikus mozdulat vagy kontaktus']}
- **Kimeneti célformátum:** 784×576, {params['fps']} fps CFR, {params['frames']} frame ({round(params['frames']/params['fps'], 2)} s), néma H.264/yuv420p MP4 + WebP poster
- **Státusz:** `CODE_READY` / `RENDER_BLOCKED` (Blender 4.3.2 nem elérhető ebben a környezetben)

## Futtatás Blender 4.3.2 alatt
```bash
D="{d.relative_to(root)}"
blender -b docs/design/468/video/pilot/shared/character.blend --python "$D/build_scene.py" -- docs/design/468/video/pilot/shared/studio.blend "$D/blender/scene.blend" "$D/spec.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
```
"""
        (d / "README.md").write_text(readme, encoding="utf-8")

        # Azonnali statikus ellenőrzés
        loaded = json.loads((d / "spec.json").read_text(encoding="utf-8"))
        assert loaded["exercise_id"] == ex_id
        assert loaded["output_spec"]["width"] == 784 and loaded["output_spec"]["height"] == 576
        assert loaded["output_spec"]["fps"] == 24 and loaded["output_spec"]["audio"] is False
        for pyf in ("build_scene.py", "qa_geometry.py", "qa_biomech.py"):
            ast.parse((d / pyf).read_text(encoding="utf-8"), filename=str(d / pyf))
        checked += 1
    return checked
