# `db-pullover` — Kézisúlyzós pullover

- **Katalógus-ID:** `db-pullover` (Dumbbell Pullover)
- **Batch / Szerepkör:** Batch 02 (`PRIMARY_GEMINI`)
- **Prioritás / Sablon:** `P2` / `pullover` (`vertical-pull`)
- **Eszköz:** 1 kézisúlyzó
- **Változat:** Hanyatt, két kézzel súlyzó fej mögé, vissza mellkas fölé
- **Kritikus kontaktus / mozdulat:** Két kéz közös fogása, nincs fejkontaktus
- **Kimeneti célformátum:** 784×576, 24 fps CFR, 96 frame (4.0 s), néma H.264/yuv420p MP4 + WebP poster
- **Státusz:** `CODE_READY` / `RENDER_BLOCKED` (Blender 4.3.2 nem elérhető ebben a környezetben)

## Futtatás Blender 4.3.2 alatt
```bash
D="docs/design/468/video/pilot/db-pullover"
blender -b docs/design/468/video/pilot/shared/character.blend --python "$D/build_scene.py" -- docs/design/468/video/pilot/shared/studio.blend "$D/blender/scene.blend" "$D/spec.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
```
