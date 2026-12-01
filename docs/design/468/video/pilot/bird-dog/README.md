# `bird-dog` — Bird dog – négykézláb kar-láb nyújtás

- **Katalógus-ID:** `bird-dog` (Bird Dog)
- **Batch / Szerepkör:** Batch 07 (`PRIMARY_GEMINI`)
- **Prioritás / Sablon:** `P2` / `core-quadruped` (`core-stability`)
- **Eszköz:** testsúly
- **Változat:** Négykézláb ellentétes kar-láb nyújtás
- **Kritikus kontaktus / mozdulat:** Támaszkéz és térd fix, medence vízszintes
- **Kimeneti célformátum:** 784×576, 24 fps CFR, 96 frame (4.0 s), néma H.264/yuv420p MP4 + WebP poster
- **Státusz:** `CODE_READY` / `RENDER_BLOCKED` (Blender 4.3.2 nem elérhető ebben a környezetben)

## Futtatás Blender 4.3.2 alatt
```bash
D="docs/design/468/video/pilot/bird-dog"
blender -b docs/design/468/video/pilot/shared/character.blend --python "$D/build_scene.py" -- docs/design/468/video/pilot/shared/studio.blend "$D/blender/scene.blend" "$D/spec.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
```
