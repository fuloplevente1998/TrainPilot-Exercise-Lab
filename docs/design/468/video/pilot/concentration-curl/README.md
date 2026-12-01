# concentration-curl — Koncentrált bicepszhajlítás (Batch 01)

- **Katalógus ID:** `concentration-curl` (`elbow-flexion`, `curl-supported`, `P2`)
- **Pontos változat (`exercise-video-plan.tsv`):** Ülő egykezes, felkar belső combon (`1 kézisúlyzó`)
- **Kamera:** Oldalról 3/4, pad/comb és könyök látható (`784×576`, `24 fps`, `4.0 s` / `96` képkocka)
- **Mozgásfázisok:** Alsó tartás (`1–9`) → koncentrikus könyökhajlítás (`9–39`, `18° → 128°`) → csúcstartás (`39–49`) → lassabb excentrikus visszaengedés (`49–89`) → záró tartás (`89–96`)
- **Kontaktusok:** Ülőmedence a padon (`EQ_Bench`), mindkét talp padlón (`CT_Foot.L/R`), támaszkéz a bal combon (`CT_Hand.L`), aktív jobb felkar a belső comb támaszpontján (`CT_UpperArmSupport.R`), jobb kéz szupinált fogással az `EQ_Dumbbell` gyermekeként (`CT_Hand.R`).
- **Státusz:** Kód és statikus QA elkészült; **renderelés és futásidejű QA `BLOCKED` (Blender nem elérhető ebben a környezetben)**.

## Futtatási parancsok (Blender 4.3.2 + FFmpeg)

```bash
BLENDER=blender
ID=concentration-curl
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
