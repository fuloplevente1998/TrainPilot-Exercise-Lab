# `back-extension-45` — Hátnyújtás 45 fokos padon

- **Katalógus-ID:** `back-extension-45` (45-Degree Back Extension)
- **Batch / Szerepkör:** Batch 06 (`PRIMARY_GEMINI`)
- **Prioritás / Sablon:** `P2` / `hinge-supported` (`hinge`)
- **Eszköz:** 45 fokos hátpad
- **Változat:** 45 fokos padon csípőből, egyenes vonalig
- **Kritikus kontaktus / mozdulat:** Párna csípőcsont alatt, láb fix, nincs túlnyújtás
- **Kimeneti célformátum:** 784×576, 24 fps CFR, 96 frame (4.0 s), néma H.264/yuv420p MP4 + WebP poster
- **Státusz:** `CODE_READY` / `RENDER_BLOCKED` (Blender 4.3.2 nem elérhető ebben a környezetben)

## Futtatás Blender 4.3.2 alatt
```bash
D="docs/design/468/video/pilot/back-extension-45"
blender -b docs/design/468/video/pilot/shared/character.blend --python "$D/build_scene.py" -- docs/design/468/video/pilot/shared/studio.blend "$D/blender/scene.blend" "$D/spec.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
```
