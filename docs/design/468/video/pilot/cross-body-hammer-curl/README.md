# cross-body-hammer-curl — Keresztfogású kalapács bicepszhajlítás (Batch 01)

- **Katalógus ID:** `cross-body-hammer-curl` (`elbow-flexion`, `curl-free`, `P1`)
- **Pontos változat (`exercise-video-plan.tsv`):** Semleges fogás, súly az ellentétes váll felé (`2 kézisúlyzó`)
- **Megjegyzés a variációhoz:** A `hammer-curl` közös YouTube URL-je (`zC3nLlEvin4`) miatt ez a jelenet szigorúan a keresztirányú, váltott karos pályát valósítja meg.
- **Kamera:** Elölről 3/4 (`784×576`, `24 fps`, `5.0 s` / `120` képkocka)
- **Mozgásfázisok:** Kiinduló állás (`1–9`) → jobb kéz keresztben bal váll felé (`9–31`, csúcstartás `31–39`) → vissza (`39–61`) → bal kéz keresztben jobb váll felé (`61–83`, csúcstartás `83–91`) → vissza (`91–120`).
- **Státusz:** Kód és statikus QA elkészült; **renderelés és futásidejű QA `BLOCKED` (Blender nem elérhető)**.

## Futtatási parancsok (Blender 4.3.2 + FFmpeg)

```bash
BLENDER=blender
ID=cross-body-hammer-curl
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
ffmpeg -v error -y -ss 1.45 -i "$D/blender/clip.mp4" -frames:v 1 -c:v libwebp -quality 82 "$D/blender/poster.webp"
```
