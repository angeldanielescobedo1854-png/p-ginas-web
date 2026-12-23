#!/bin/bash
# Render final reanudable: omite los cuadros que ya existen. Uso: TZ_WORK=/ruta ./render.sh
cd "$(dirname "$0")"; : "${TZ_WORK:?define TZ_WORK}"; N=$(nproc)
for i in $(seq 0 $((N-1))); do ( python3 shots.py --res 1600x900 --spp 8 --threads 1 --out $TZ_WORK/fr --skip logo --part $i/$N; python3 shots.py --res 2560x1440 --spp 12 --threads 1 --out $TZ_WORK/fr --shots logo --part $i/$N ) > $TZ_WORK/r$i.log 2>&1 & done; wait; echo "cuadros: $(ls $TZ_WORK/fr/[0-9]*.exr | wc -l)"
