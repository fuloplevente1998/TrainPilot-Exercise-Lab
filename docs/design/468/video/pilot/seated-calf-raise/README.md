# `seated-calf-raise` — Ülő vádliemelés

- **Katalógus-ID:** `seated-calf-raise` (Seated Calf Raise)
- **Batch / Szerepkör:** Batch 09 (`PRIMARY_GEMINI`)
- **Prioritás / Sablon:** `P1` / `machine-calf` (`calf`)
- **Eszköz:** ülő vádligép
- **Változat:** Ülő gépi bokaemelés combpárnával
- **Kritikus kontaktus / mozdulat:** Előláb és combpárna kontaktus, sarok szabad
- **Kimeneti célformátum:** 784×576, 24 fps CFR, 84 frame (3.5 s), néma H.264/yuv420p MP4 + WebP poster
- **Státusz:** `CODE_READY` / `RENDER_BLOCKED` (Blender 4.3.2 nem elérhető ebben a környezetben)

## Futtatás Blender 4.3.2 alatt
```bash
D="docs/design/468/video/pilot/seated-calf-raise"
blender -b docs/design/468/video/pilot/shared/character.blend --python "$D/build_scene.py" -- docs/design/468/video/pilot/shared/studio.blend "$D/blender/scene.blend" "$D/spec.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
```
