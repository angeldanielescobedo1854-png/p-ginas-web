#!/bin/bash
# Arranque mirando al cielo: 108 cuadros (de -107 a 0) que enlazan con el cuadro 1 de la toma. Reanudable.
cd "$(dirname "$0")/.."
python3 scripts/scene.py --pre=-107:0 --res 760 --spp 14 --out frames_pre 2>&1 | grep "cuadro\|Error:\|Trace"
