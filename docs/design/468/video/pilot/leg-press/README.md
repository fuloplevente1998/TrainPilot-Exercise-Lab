# `leg-press` — Lábtoló gép

- **Katalógus-ID:** `leg-press` (Leg Press)
- **Batch / Szerepkör:** Batch 08 (`PRIMARY_GEMINI`)
- **Prioritás / Sablon:** `P1` / `machine-linear` (`squat`)
- **Eszköz:** lábtoló gép
- **Változat:** Kétlábas lábtoló, gépkialakítás rögzítendő
- **Kritikus kontaktus / mozdulat:** Derék támlán, láb platformon, térd nem zár
- **Kimeneti célformátum:** 784×576, 24 fps CFR, 96 frame (4.0 s), néma H.264/yuv420p MP4 + WebP poster
- **Státusz:** `CODE_READY` / `RENDER_BLOCKED` (Blender 4.3.2 nem elérhető ebben a környezetben)

## Futtatás Blender 4.3.2 alatt
```bash
D="docs/design/468/video/pilot/leg-press"
blender -b docs/design/468/video/pilot/shared/character.blend --python "$D/build_scene.py" -- docs/design/468/video/pilot/shared/studio.blend "$D/blender/scene.blend" "$D/spec.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
```
