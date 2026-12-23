#!/usr/bin/env bash
# Reconstruye el comercial completo (varias horas en CPU). Requiere Python 3.13 y ffmpeg.
set -euo pipefail; cd "$(dirname "$0")"
pip install bpy==5.3.1 scipy opencv-python-headless numba scikit-image fonttools soundfile pillow OpenEXR
[ -d assets/tex ] || python descargar_recursos.py
python sdfmodels.py
python audio.py audio.wav
W="s1b s2a s2b s2c s2d s2e s2f s4a s4b s4c s4d s4e s5a portal"; M="city fantasy space race ruins"
{ for s in $W; do echo "$s 67 9"; done; for s in $M; do echo "$s 60 7"; done; echo "s1a 100 9"; echo "s5b 100 9"; } |
  xargs -P4 -L1 sh -c 'python render.py $0 --pct $1 --spp $2 --threads 1'
for r in "0 161" "162 323" "324 485" "486 647"; do python post.py $r --frames frames --out post & done; wait
ffmpeg -y -framerate 24 -i post/%04d.png -i audio.wav -c:v libx264 -preset slow -crf 17 -maxrate 28M -bufsize 56M -pix_fmt yuv420p \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 320k -movflags +faststart lumbra-comercial-4k.mp4
