#!/usr/bin/env bash
# §7 technikai CLI kapu + kontaktlapok egy jelöltmappára: qa_technical.sh <D> <poster_s>
set -euo pipefail
D=$1; POSTER_S=$2; Q=${QA_DIR:-/tmp/tp468-qa/$(basename "$(dirname "$D")")-$(basename "$D")}
mkdir -p "$Q/qa-frames"
ffmpeg -v error -y -ss "$POSTER_S" -i "$D/clip.mp4" -frames:v 1 -c:v libwebp -quality 82 "$D/poster.webp"
ffprobe -v error -show_streams -show_format -count_frames -of json "$D/clip.mp4" > "$D/ffprobe.json"
ffmpeg -v error -xerror -i "$D/clip.mp4" -f null -
ffmpeg -v error -xerror -i "$D/poster.webp" -f null -
(cd "$D" && sha256sum clip.mp4 driver.mp4 poster.webp scene.blend > SHA256SUMS)
python3 - "$D/ffprobe.json" <<'PY'
import json,sys
from fractions import Fraction
p=json.load(open(sys.argv[1])); s=p['streams']; v=[x for x in s if x['codec_type']=='video']
assert len(v)==1 and len(s)==1
v=v[0]; assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p'
assert (v['width'],v['height'])==(784,576)
assert Fraction(v['avg_frame_rate'])==Fraction(v['r_frame_rate'])==24
assert int(v['nb_read_frames'])>0
print('PASS metadata:',v['nb_read_frames'],p['format']['duration'],p['format']['size'])
PY
ffprobe -v error -select_streams v:0 -show_frames -show_entries frame=best_effort_timestamp_time -of csv=p=0 "$D/clip.mp4" > "$D/frame-times.csv"
python3 - "$D/frame-times.csv" <<'PY'
import sys
t=[float(x.split(',')[0]) for x in open(sys.argv[1]) if x.strip()]
d=[b-a for a,b in zip(t,t[1:])]
bad=[x for x in d if abs(x-1/24)>0.0011]
print('CFR', 'PASS' if not bad else 'FAIL', 'frames',len(t),'min_dt',round(min(d),5),'max_dt',round(max(d),5))
PY
ffmpeg -v error -y -i "$D/clip.mp4" "$Q/qa-frames/frame_%04d.png"
# kontaktlapok: 12 kocka/lap, a teljes sorozat
ffmpeg -v error -y -i "$D/clip.mp4" -vf "scale=392:288,tile=4x3" "$Q/contact_%02d.png"
ls "$Q"/contact_*.png | wc -l
echo "QA_DIR=$Q"
