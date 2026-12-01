# farmer-carry — Farmer séta (Batch 01)

- **Katalógus ID:** `farmer-carry` (`core-bracing`, `cycle-gait`, `P1`)
- **Pontos változat (`exercise-video-plan.tsv`):** Két súlyzó mellett járás, nem álló tartás (`2 kézisúlyzó`)
- **Kamera:** Oldalról 3/4, teljes test és talaj kamerakövetéssel (`784×576`, `24 fps`, `4.0 s` / `96` képkocka)
- **Mozgás:** 2 teljes járásciklus (`4` lépés, ~`2.0 m` előrehaladás `-Y` irányba), váltott támasz- és lendítőfázissal (csúszásmentes talajkontaktus a támaszfázisban), vállak hátra-le húzva, törzs egyenes, mindkét kézisúlyzó fix fogással.
- **Státusz:** Kód és statikus QA elkészült; **renderelés és futásidejű QA `BLOCKED` (Blender nem elérhető)**.

## Futtatási parancsok (Blender 4.3.2 + FFmpeg)

```bash
BLENDER=blender
ID=farmer-carry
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
ffmpeg -v error -y -ss 1.25 -i "$D/blender/clip.mp4" -frames:v 1 -c:v libwebp -quality 82 "$D/blender/poster.webp"
```
