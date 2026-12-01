#!/usr/bin/env bash
# Teljes B-jelölt render + export: render_export.sh <id> [samples] [driver_samples]
# Kimenet: <id>/blender/{clip.mp4,driver.mp4,poster.webp,render.log}; a PNG-képkockák a scratchben (nem git).
set -euo pipefail
ID=$1; SAMPLES=${2:-48}; DRV=${3:-12}
BLENDER=${BLENDER:-/home/user/tools/blender-4.3.2-linux-x64/blender}
FR=${FRAMES_DIR:-/tmp/tp468-frames/$ID}
D="$(cd "$(dirname "$0")/.." && pwd)/$ID/blender"
mkdir -p "$FR/final" "$FR/driver"
cat > "$FR/set.py" <<PY
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]
s = bpy.context.scene; s.cycles.samples = int(a[0])
PY
start=$(date +%s)
"$BLENDER" -b "$D/scene.blend" --python "$FR/set.py" -o "$FR/final/frame_####" -F PNG -a -- "$SAMPLES" > "$D/render.log" 2>&1
mid=$(date +%s)
"$BLENDER" -b "$D/scene.blend" --python "$FR/set.py" -o "$FR/driver/frame_####" -F PNG -a -- "$DRV" > "$D/render-driver.log" 2>&1
end=$(date +%s)
ffmpeg -v error -y -framerate 24 -start_number 1 -i "$FR/final/frame_%04d.png" -an -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -movflags +faststart "$D/clip.mp4"
ffmpeg -v error -y -framerate 24 -start_number 1 -i "$FR/driver/frame_%04d.png" -an -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -movflags +faststart "$D/driver.mp4"
echo "render_final_s=$((mid-start)) render_driver_s=$((end-mid)) samples=$SAMPLES driver_samples=$DRV" | tee "$D/render-times.txt"
