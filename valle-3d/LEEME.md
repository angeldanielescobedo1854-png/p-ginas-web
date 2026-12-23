# Valle verde en 3D

| Archivo | Qué es |
| --- | --- |
| `render.png` / `render.jpg` | Render final fotorrealista (2560×1440) desde el ángulo bajo |
| `valle.blend` | Escena completa de Blender 5.3: pasto, colina, árboles, cielo, sol y cámara |
| `valle.glb` | Modelo 3D ligero (terreno + pasto) para Unity, Unreal, visores 3D, etc. |
| `index.html` + `valle.js` + `cielo.jpg` | Visor interactivo para el navegador |
| `fuente/` | Scripts de Python que generan todo |

Para ver el visor en la computadora: `python3 -m http.server` dentro de esta carpeta y abrir `http://localhost:8000`.

## Cambiar la colina

En `fuente/terreno.py`, la línea `COLINA`: `x`, `y` son su posición en metros (derecha, al frente),
`rx`, `ry` su tamaño y `h` su altura. Los mismos números están en `valle.js`.

## Volver a renderizar

```
pip install bpy numpy pillow
cd fuente
python escena.py --cielo cielo_8k.jpg --salida final --ancho 2560 --muestras 72 --blend ../valle.blend
python revelado.py final.exr ../render.png
python exportar_glb.py ../valle.glb
```

Cielo: [Scythian Tombs](https://polyhaven.com/a/scythian_tombs), de Sergej Majboroda, Poly Haven (CC0).
