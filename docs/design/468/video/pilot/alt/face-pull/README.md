# `face-pull` — Köteles húzás archoz

- **Katalógus-ID:** `face-pull` (Cable Face Pull)
- **Batch / Szerepkör:** Batch 11 (ALT) (`ALTERNATIVE_GEMINI_CANDIDATE`)
- **Prioritás / Sablon:** `P0-07` / `cable-high` (`rear-delt`)
- **Eszköz:** csiga + kötél
- **Változat:** Kötél arc felé, két kéz arc mellé
- **Kritikus kontaktus / mozdulat:** Kötél két vége külön, nem metszi arcot
- **Kimeneti célformátum:** 784×576, 24 fps CFR, 96 frame (4.0 s), néma H.264/yuv420p MP4 + WebP poster
- **Státusz:** `CODE_READY` / `RENDER_BLOCKED` (Blender 4.3.2 nem elérhető ebben a környezetben)

## Futtatás Blender 4.3.2 alatt
```bash
D="docs/design/468/video/pilot/alt/face-pull"
blender -b docs/design/468/video/pilot/shared/character.blend --python "$D/build_scene.py" -- docs/design/468/video/pilot/shared/studio.blend "$D/blender/scene.blend" "$D/spec.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
```
