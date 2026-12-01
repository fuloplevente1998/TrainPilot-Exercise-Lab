# russian-twist — Ülő törzsfordítás (Batch 01)

- **Katalógus ID:** `russian-twist` (`core-flexion`, `core-rotation`, `P1`)
- **Pontos változat (`exercise-video-plan.tsv`):** Ülő hajlított térd, vállöv váltott forgatása; lábtámasz tisztázandó (`testsúly`)
- **Változatdöntés:** A kezdőbarát (`beginnerSafe: true`) katalógusbesorolás alapján saroktámaszos ülő helyzet rögzített sarokkal a padlón.
- **Kamera:** Elölről 3/4, medence és vállöv (`784×576`, `24 fps`, `4.5 s` / `108` képkocka)
- **Mozgásfázisok:** Közép (`1–7`) → balra vállöv-forgatás `+36°` (`7–25`, tartás `25–33`) → közép (`33–53`) → jobbra `-36°` (`53–73`, tartás `73–81`) → közép (`81–108`). Medence fix (`<= 6°` elfordulás), valódi gerinc/vállöv rotáció.
- **Státusz:** Kód és statikus QA elkészült; **renderelés és futásidejű QA `BLOCKED` (Blender nem elérhető)**.

## Futtatási parancsok (Blender 4.3.2 + FFmpeg)

```bash
BLENDER=blender
ID=russian-twist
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
ffmpeg -v error -y -ss 0.92 -i "$D/blender/clip.mp4" -frames:v 1 -c:v libwebp -quality 82 "$D/blender/poster.webp"
```
