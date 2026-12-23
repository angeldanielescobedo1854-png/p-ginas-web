# Spot "Every moment has a sound" (30 s, 4K, 24 FPS)

Portadas, interfaz, personajes y música originales. Sin voces. El logotipo se extruye con `logo_trace.py <imagen>` a partir del archivo aportado por el cliente (no incluido). Pieza no oficial.

Orden de trabajo (las rutas apuntan a la carpeta `W` definida en `lib.py` y `post.py`):

1. `pip install bpy scipy pillow opencv-python-headless fonttools brotli scikit-image soundfile OpenEXR` y `npm i @fontsource-variable/archivo` dentro de `npm/`
2. `fonts.py`, `art.py`, `walkers.py`, `music.py`
3. `render.py final out/fin 1920 1 2 s1a s1b s4b s4a s3a s6 s3b s3c`
4. `render.py final out/fin 1600 1 2 s4e s4c s5c s5a s5b s4d s2b s2c s2a`
5. `post.py salida.mkv 3840 0 720` y unir con `out/music.wav`

`render.py final` salta los fotogramas que ya existen, así que se puede pausar y retomar.
