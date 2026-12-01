# `band-chest-press` — Gumiszalagos mellnyomás

- **Katalógus-ID:** `band-chest-press` (Resistance Band Chest Press)
- **Batch / Szerepkör:** Batch 09 (`PRIMARY_GEMINI`)
- **Prioritás / Sablon:** `P1` / `band-anchor` (`horizontal-push`)
- **Eszköz:** gumiszalag + stabil rögzítés
- **Változat:** Hátul rögzített szalag, nyomás előre
- **Kritikus kontaktus / mozdulat:** Horgony hátul, bordakosár stabil
- **Kimeneti célformátum:** 784×576, 24 fps CFR, 96 frame (4.0 s), néma H.264/yuv420p MP4 + WebP poster
- **Státusz:** `CODE_READY` / `RENDER_BLOCKED` (Blender 4.3.2 nem elérhető ebben a környezetben)

## Futtatás Blender 4.3.2 alatt
```bash
D="docs/design/468/video/pilot/band-chest-press"
blender -b docs/design/468/video/pilot/shared/character.blend --python "$D/build_scene.py" -- docs/design/468/video/pilot/shared/studio.blend "$D/blender/scene.blend" "$D/spec.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
blender -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
```
