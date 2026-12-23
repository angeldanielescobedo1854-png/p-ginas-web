#!/bin/bash
# Cola de render: 312 cuadros en 12 tramos de 26. Reanudable: scene.py salta los que ya existen en frames/.
cd "$(dirname "$0")/.."
for k in $(seq 0 11); do
  a=$((k*26+1)); b=$((k*26+26))
  r=$((760+ (k>4 ? (k-4)*20 : 0))); [ $r -gt 900 ] && r=900   # mas resolucion hacia la revelacion final
  python3 scripts/scene.py --frames $a-$b --res $r --spp 14 --out frames 2>&1 | grep "cuadro\|Error\|Trace"
done
