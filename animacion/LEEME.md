# Animación: valle verde → tableta gráfica

Escena 3D en Blender/Cycles (bpy 5.3.1, Python 3.13). Una sola toma continua de 17,5 s, 420 cuadros a 24 fps (108 de arranque mirando al cielo + 312 de la toma), salida 1080×1110.

Pasos, desde una carpeta de trabajo con `scripts/`, `work/` y `assets/`:

1. `pip install bpy==5.3.1 scipy pillow opencv-python-headless`
2. Guardar la imagen de referencia (600×617) como `work/ref.png`. No está en el repositorio.
3. Bajar los modelos CC0 de Poly Haven listados en `work/dl.txt` y `work/dl2.txt` (URL y destino por línea), y el cielo
   `https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/kloofendal_48d_partly_cloudy_puresky.jpg`
   en `assets/sky/kloofendal_48d_partly_cloudy.jpg`.
4. `python3 scripts/screen.py` (pantalla) y `python3 scripts/sky.py` (cielo).
5. `bash scripts/farm.sh` (toma, en `frames/`) y `bash scripts/preludio.sh` (arranque, en `frames_pre/`). Ambos son reanudables.
6. `python3 scripts/post.py frames final` y `python3 scripts/post.py frames_pre final_pre`. La carpeta del arranque debe acabar en `_pre`: así se numeran bien sus cuadros.
   Después, juntar en `all/` los 108 de `final_pre/` (0001–0108) y los 312 de `final/` (0109–0420).
7. `ffmpeg -framerate 24 -i all/%04d.png -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 17 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart valle-tableta.mp4`

Estado: terminada. El resultado es `valle-tableta.mp4`. El render completo tarda unas 4 horas en 4 núcleos, sin GPU.
