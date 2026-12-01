# db-shrug — Vállvonogatás kézisúlyzóval (Batch 01)

- **Katalógus ID:** `db-shrug` (`horizontal-pull`, `shrug`, `P2`)
- **Pontos változat (`exercise-video-plan.tsv`):** Nyújtott karral vállöv függőleges emelése (`2 kézisúlyzó`)
- **Kamera:** Elölről 3/4, vállöv és nyújtott kar (`784×576`, `24 fps`, `4.0 s` / `96` képkocka)
- **Mozgásfázisok:** Alsó tartás (`1–9`) → függőleges vállöv-emelés (`9–33`) → rövid felső tartás (`33–49`) → kontrollált visszaengedés (`49–85`) → alsó tartás (`85–96`). Nincs vállkörzés.
- **Kontaktusok:** Mindkét talp padlón (`CT_Foot.L/R`), mindkét kéz semleges fogással az `EQ_Dumbbell.L` / `EQ_Dumbbell.R` gyermekeként (`CT_Hand.L/R`), könyök nyújtva marad (`<= 15°`).
- **Státusz:** Kód és statikus QA elkészült; **renderelés és futásidejű QA `BLOCKED` (Blender nem elérhető ebben a környezetben)**.

## Futtatási parancsok (Blender 4.3.2 + FFmpeg)

```bash
BLENDER=blender
ID=db-shrug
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
