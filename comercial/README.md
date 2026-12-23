# TESLA — The Future Is Now (spot de 30 s)

Pieza conceptual no oficial. No está afiliada a Tesla, Inc. ni aprobada por ella;
el nombre y el logotipo TESLA son marcas de Tesla, Inc.

## Créditos que deben acompañar al vídeo al publicarlo

- "Tesla Roadster 2020" (https://sketchfab.com/3d-models/tesla-roadster-2020-1fbf29e297bd4a17ac39a00a378441d8)
  de metarex.4d, licencia CC BY 4.0 (permite uso comercial con atribución). Materiales modificados.
- "Tesla Model S" (https://sketchfab.com/3d-models/tesla-model-s-1360e3cf7323487eaba8ce94279229b6)
  de OneSteven, licencia **CC BY-NC 4.0: prohíbe el uso comercial**. Aparece en la escena 2 (4–9 s). Malla suavizada y materiales modificados.
- HDRI y asfalto: Poly Haven (CC0). Tipografía: Montserrat (SIL OFL).
- Logotipo: archivo de Wikimedia Commons.
- Música y efectos: síntesis original (`src/music.py`), sin muestras ni voces.

## Cómo se genera

| Paso | Archivo |
| --- | --- |
| Tiempos de cada toma | `src/config.py` |
| Textos y animación | `src/anim.py` |
| Escenas 3D (Blender/Cycles) | `src/lib.py`, `src/shots.py` |
| Render | `src/render.py TOMA`, o `src/all.sh SALIDA final` para todas |
| Composición 4K | `src/comp.py F0 F1` |
| Banda sonora | `src/music.py` |

Requiere Python 3.13 con `bpy==5.3.1 numpy scipy pillow opencv-python-headless OpenEXR mmh3`.
Los modelos y texturas no se incluyen; las rutas se fijan con `SPOT_BASE` y `SPOT_MODELS`.
