# db-triceps-kickback — Tricepsznyújtás hátrafelé (Batch 01)

- **Katalógus ID:** `db-triceps-kickback` (`elbow-extension`, `extension-hinge`, `P2`)
- **Pontos változat (`exercise-video-plan.tsv`):** Támaszos döntött törzs, egykaros hátranyújtás (`1 kézisúlyzó + támasz`)
- **Kamera:** Oldalról 3/4 az aktív jobb kar felől (`784×576`, `24 fps`, `4.0 s` / `96` képkocka)
- **Mozgásfázisok:** Kiinduló 94° könyökhajlítás (`1–9`) → koncentrikus hátranyújtás `8°`-ig (`9–37`) → csúcstartás (`37–47`) → kontrollált visszaengedés (`47–87`) → tartás (`87–96`). A jobb felkar végig a törzzsel párhuzamosan rögzített, a bal kéz fixen támaszkodik az `EQ_Bench` padon.
- **Státusz:** Kód és statikus QA elkészült; **renderelés és futásidejű QA `BLOCKED` (Blender nem elérhető)**.

## Futtatási parancsok (Blender 4.3.2 + FFmpeg)

```bash
BLENDER=blender
ID=db-triceps-kickback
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
