#!/bin/bash
# Render final por planos (reanudable: omite fotogramas ya hechos). Uso: render_all.sh <carpeta> <plano:spp[:rango]> ...
cd "$(dirname "$0")"; out=$1; shift
for j in "$@"; do IFS=: read -r s spp a b <<< "$j"; python -u -W ignore shots.py $s --frames ${a:-0}:${b:-999} --res 1440 --spp $spp --out $out 2>&1 | grep --line-buffered -E "Error|line |setup|^s[0-9]"; done; echo FIN
