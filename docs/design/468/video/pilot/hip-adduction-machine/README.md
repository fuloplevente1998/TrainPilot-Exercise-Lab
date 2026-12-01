# `hip-adduction-machine` — Csípőközelítés gépen

- **Katalógus-ID:** `hip-adduction-machine` (Hip Adduction Machine)
- **Batch / Szerepkör:** Batch 09 (`PRIMARY_GEMINI`)
- **Prioritás / Sablon:** `P1` / `machine-hip` (`squat`)
- **Eszköz:** csípőközelítő gép
- **Változat:** Ülve combpárnák összezárása, nem guggolás
- **Kritikus kontaktus / mozdulat:** Párnák comb belső oldalán, medence fix
- **Kimeneti célformátum:** 784×576, 24 fps CFR, 96 frame (4.0 s), néma H.264/yuv420p MP4 + WebP poster
- **Státusz:** `CODE_READY` / `RENDER_BLOCKED` (Blender 4.3.2 nem elérhető ebben a környezetben)

## Futtatás Blender 4.3.2 alatt
```bash
D="docs/design/468/video/pilot/hip-adduction-machine"
blender -b docs/design/468/video/pilot/shared/character.blend --python "$D/build_scene.py" -- docs/design/468/video/pilot/shared/studio.blend "$D/blender/scene.blend" "$D/spec.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
```
