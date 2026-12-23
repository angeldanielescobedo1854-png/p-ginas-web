# Animación: valle verde → tableta gráfica

Escena 3D en Blender/Cycles (bpy 5.3.1, Python 3.13). Una sola toma continua de 13 s, 312 cuadros a 24 fps, salida 1080×1110.

Pasos, desde una carpeta de trabajo con `scripts/`, `work/` y `assets/`:

1. `pip install bpy==5.3.1 scipy pillow opencv-python-headless`
2. Guardar la imagen de referencia (600×617) como `work/ref.png`. No está en el repositorio.
3. Bajar los modelos CC0 de Poly Haven listados en `work/dl.txt` y `work/dl2.txt` (URL y destino por línea), y el cielo
   `https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/kloofendal_48d_partly_cloudy_puresky.jpg`
   en `assets/sky/kloofendal_48d_partly_cloudy.jpg`.
4. `python3 scripts/screen.py` (pantalla) y `python3 scripts/sky.py` (cielo).
5. `bash scripts/farm.sh` (render reanudable en `frames/`).
6. `python3 scripts/post.py frames final` y montar con ffmpeg.

Estado: escena, luz y recorrido listos. Falta revisar el cuadro 312 con los últimos ajustes, renderizar los 312 cuadros y montar el MP4.
