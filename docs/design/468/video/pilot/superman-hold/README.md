# superman-hold — Superman tartás (Batch 01)

- **Katalógus ID:** `superman-hold` (`core-stability`, `hold-floor`, `P2`)
- **Pontos változat (`exercise-video-plan.tsv`):** Hason kis emeléssel statikus kar-láb tartás (`testsúly`)
- **Kamera:** Oldalról 3/4, teljes test és talajkontaktus (`784×576`, `24 fps`, `4.0 s` / `96` képkocka)
- **Mozgás:** Valós statikus izometrikus tartás (`1–96`), mesterséges ismétlés nélkül. Has/medence támasz a padlón, kar és láb enyhén megemelve, nyak semleges (nincs túlnyújtás).
- **Státusz:** Kód és statikus QA elkészült; **renderelés és futásidejű QA `BLOCKED` (Blender nem elérhető)**.

## Futtatási parancsok (Blender 4.3.2 + FFmpeg)

```bash
BLENDER=blender
ID=superman-hold
D=docs/design/468/video/pilot/$ID
STUDIO=docs/design/468/video/pilot/shared/studio.blend

mkdir -p "$D/blender/frames"
"$BLENDER" -b docs/design/468/video/pilot/shared/character.blend \
  --python "$D/build_scene.py" -- "$STUDIO" "$D/blender/scene.blend" "$D/spec.json"
"$BLENDER" -b "$D/blender/scene.blend" --python "$D/qa_geometry.py" -- "$D/blender/qa-geometry.json"
"$BLENDER" -b "$D/blender/scene.blend" --python "$D/qa_biomech.py" -- "$D/blender/qa-biomech.json"
"$BLENDER" -b "$D/blender/scene.blend" -o "$(pwd)/$D/blender/frames/frame_####" -F PNG -a > "$D/blender/render.log" 2>&1
ffmpeg -v error -y -framerate 24 -start_number 1 -i "$D/blender/frames/frame_%04d.png" \
  -an -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -movflags +faststart "$D/blender/clip.mp4"
ffmpeg -v error -y -ss 2.0 -i "$D/blender/clip.mp4" -frames:v 1 -c:v libwebp -quality 82 "$D/blender/poster.webp"
```
