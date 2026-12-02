"""TrainPilot #468 – Univerzális jelenetépítő mind a 140 gyakorlathoz.

Futtatás Blenderben:
  blender -b shared/character.blend --python scripts/build_exercise_scene.py -- \
    shared/studio.blend <exercise_id>/spec.json <exercise_id>/<exercise_id>.blend
"""
import json
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(__file__))
import tp_rig  # noqa: E402
import tp_props  # noqa: E402
import tp_templates  # noqa: E402
import tp_support  # noqa: E402
import tp_templates_fix  # noqa: E402
import tp_camera  # noqa: E402
import tp_backdrop  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if len(argv) < 3:
        raise SystemExit(
            "Használat: blender -b shared/character.blend --python scripts/build_exercise_scene.py -- "
            "<studio.blend> <spec.json> <out.blend>"
        )

    studio_blend, spec_path, out_blend = argv[0], argv[1], argv[2]
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)

    tpl = spec["template"]
    if tpl not in tp_templates.TEMPLATE_BUILDERS:
        raise ValueError(f"Ismeretlen sablon: {tpl} ({spec.get('exercise_id')})")

    scn = bpy.context.scene
    rig = tp_rig.AthleteRig(scn, studio_blend, spec)
    props = tp_props.PropFactory(rig.col["equipment"])
    tp_support.install_settle(rig, spec)  # deklarált ülő/fekvő támaszra ültetés minden megoldott kulcskockán

    # Javított (template, subvariant) változat, ha van; különben az eredeti sablon.
    builder = tp_templates_fix.override(spec) or tp_templates.TEMPLATE_BUILDERS[tpl]
    extra_objs = builder(rig, props, spec)
    rig.refine_inbetweens()
    tp_support.declare(scn, spec)  # ülő/fekvő sablon támasz-deklarációja (strict QA lebegés-kapu)
    tp_camera.auto_frame(rig, spec)  # klipenkénti keretezés: teljes test + eszköz, takarásmentes irány
    tp_backdrop.apply(scn)  # semleges stúdióháttér (felhasználói döntés)

    scn.frame_set(1)
    bpy.context.view_layer.update()

    os.makedirs(os.path.dirname(os.path.abspath(out_blend)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_blend))
    print(
        f"[BUILD OK] id={spec.get('exercise_id')} template={tpl} "
        f"frames={scn.frame_start}..{scn.frame_end} extra_objs={len(extra_objs)} -> {out_blend}"
    )


if __name__ == "__main__":
    main()
