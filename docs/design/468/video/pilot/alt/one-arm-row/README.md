# `one-arm-row` — Egykezes evezés

- **Katalógus-ID:** `one-arm-row` (One-Arm Dumbbell Row)
- **Batch / Szerepkör:** Batch 11 (ALT) (`ALTERNATIVE_GEMINI_CANDIDATE`)
- **Prioritás / Sablon:** `P0-08` / `row-supported` (`horizontal-pull`)
- **Eszköz:** 1 kézisúlyzó + támasz
- **Változat:** Egykezes, stabil támasz, húzás csípő/bordák felé
- **Kritikus kontaktus / mozdulat:** Támaszkéz rögzített, törzs nem fordul
- **Kimeneti célformátum:** 784×576, 24 fps CFR, 96 frame (4.0 s), néma H.264/yuv420p MP4 + WebP poster
- **Státusz:** `CODE_READY` / `RENDER_BLOCKED` (Blender 4.3.2 nem elérhető ebben a környezetben)

## Futtatás Blender 4.3.2 alatt
```bash
D="docs/design/468/video/pilot/alt/one-arm-row"
blender -b docs/design/468/video/pilot/shared/character.blend --python "$D/build_scene.py" -- docs/design/468/video/pilot/shared/studio.blend "$D/blender/scene.blend" "$D/spec.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
```
