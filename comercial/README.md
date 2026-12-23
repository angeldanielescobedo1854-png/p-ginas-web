# TURBAZO — UNLEASH THE SPEED

Comercial original de 30 s para una marca ficticia de autos de juguete. Marca, logotipo, autos,
pista, escenarios y música son diseños propios.

- 3D: Blender/Cycles por código (`src/`), con motion blur y materiales PBR.
- Edición: 144 BPM a 24 fps, 1 golpe = 10 cuadros.
- Render a 1600×900 (cierre a 2560×1440), acabado y entrega en 3840×2160.
- Cielos y texturas: Poly Haven (CC0). Tipografía: Kanit (OFL).

## Reproducir
```
pip install bpy scipy opencv-python-headless OpenEXR
export TZ_WORK=/ruta/de/trabajo      # con tex/ (HDRI y texturas) y fonts/kanit.ttf
src/render.sh                        # reanudable
python3 src/audio.py $TZ_WORK/audio.wav
python3 src/finish.py $TZ_WORK/fr $TZ_WORK/audio.wav turbazo_4k.mp4

# Cierre sin marca (solo el lema, con espacio arriba para un logotipo propio)
TZ_CIERRE=sin_marca python3 src/shots.py --shots logo --res 2560x1440 --spp 12 --out $TZ_WORK/fr2
```
