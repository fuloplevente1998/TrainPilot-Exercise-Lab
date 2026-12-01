# reverse-crunch — Fordított hasprés (Batch 01)

- **Katalógus ID:** `reverse-crunch` (`core-flexion`, `core-floor`, `P2`)
- **Pontos változat (`exercise-video-plan.tsv`):** Hanyatt hajlított térd, medence felgördítése (`testsúly`)
- **Kamera:** Talajközeli oldalról 3/4, egész test (`784×576`, `24 fps`, `4.0 s` / `96` képkocka)
- **Mozgásfázisok:** Hanyatt 90/90 kiinduló helyzet (`1–9`) → medence felgördítése a mellkas felé (`9–37`) → csúcstartás (`37–47`) → lassú visszaengedés derékhomorítás nélkül (`47–87`) → tartás (`87–96`). Felső hát és tenyerek a padlón maradnak.
- **Státusz:** Kód és statikus QA elkészült; **renderelés és futásidejű QA `BLOCKED` (Blender nem elérhető)**.

## Futtatási parancsok (Blender 4.3.2 + FFmpeg)

```bash
BLENDER=blender
ID=reverse-crunch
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
ffmpeg -v error -y -ss 1.67 -i "$D/blender/clip.mp4" -frames:v 1 -c:v libwebp -quality 82 "$D/blender/poster.webp"
```
