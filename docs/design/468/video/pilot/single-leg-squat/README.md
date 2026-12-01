# `single-leg-squat` — Egylábas guggolás támasz mellett

- **Katalógus-ID:** `single-leg-squat` (Single-Leg Squat)
- **Batch / Szerepkör:** Batch 05 (`PRIMARY_GEMINI`)
- **Prioritás / Sablon:** `P1` / `squat-free` (`squat`)
- **Eszköz:** testsúly + opcionális stabil támasz
- **Változat:** Egy lábon, opcionális kéztámasz; pilothoz támaszos változat javasolt
- **Kritikus kontaktus / mozdulat:** Támaszláb és opcionális kéz fix, medence stabil
- **Kimeneti célformátum:** 784×576, 24 fps CFR, 96 frame (4.0 s), néma H.264/yuv420p MP4 + WebP poster
- **Státusz:** `CODE_READY` / `RENDER_BLOCKED` (Blender 4.3.2 nem elérhető ebben a környezetben)

## Futtatás Blender 4.3.2 alatt
```bash
D="docs/design/468/video/pilot/single-leg-squat"
blender -b docs/design/468/video/pilot/shared/character.blend --python "$D/build_scene.py" -- docs/design/468/video/pilot/shared/studio.blend "$D/blender/scene.blend" "$D/spec.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
```
