# `calf-raise` — Álló vádliemelés

- **Katalógus-ID:** `calf-raise` (Standing Bodyweight Calf Raise)
- **Batch / Szerepkör:** Batch 07 (`PRIMARY_GEMINI`)
- **Prioritás / Sablon:** `P2` / `calf-free` (`calf`)
- **Eszköz:** testsúly + stabil támasz
- **Változat:** Állva támasz mellett sarokemelés
- **Kritikus kontaktus / mozdulat:** Előláb fix, bokamozgás
- **Kimeneti célformátum:** 784×576, 24 fps CFR, 84 frame (3.5 s), néma H.264/yuv420p MP4 + WebP poster
- **Státusz:** `CODE_READY` / `RENDER_BLOCKED` (Blender 4.3.2 nem elérhető ebben a környezetben)

## Futtatás Blender 4.3.2 alatt
```bash
D="docs/design/468/video/pilot/calf-raise"
blender -b docs/design/468/video/pilot/shared/character.blend --python "$D/build_scene.py" -- docs/design/468/video/pilot/shared/studio.blend "$D/blender/scene.blend" "$D/spec.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
```
