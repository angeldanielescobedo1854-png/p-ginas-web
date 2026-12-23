# ÑOMBO — comercial 3D (29 s, 24 fps, 16:9, máster 4K)

Producido con Blender (`bpy` 5.3, Cycles) y Python. Marca, símbolo, empaques, eslogan y música son originales.

| Archivo | Contenido |
|---|---|
| `foodlib.py` | Alimentos: geometría densa, color por vértice y materiales PBR con SSS |
| `brand.py` | Símbolo, logotipo, letras 3D, empaques y vaso con hielo |
| `scenes.py` | 17 planos: cámara, luces y animación (`SHOTS` es el guion técnico) |
| `render.py` | Render de un plano o rango de fotogramas (motion blur, DOF, denoise) |
| `audio.py` | Música a 120 BPM y diseño sonoro sintetizados, sin voz |
| `post.py` | Etalonaje, bloom, destellos, grano, escalado y codificación 4K |
| `descargar_assets.py` | HDRI, texturas y taburete CC0 de Poly Haven |

## Reproducir (Python 3.13)

    pip install bpy==5.3.1 numpy scipy scikit-image shapely fonttools soundfile opencv-python-headless
    python descargar_assets.py assets
    export ASSETS=$PWD/assets
    for p in s1 s2a s2b s2c s2d s3a s3b s4a s4b s4c s4d s4e s4f s4g s5 s6a s6b; do
      python render.py $p --out final --res 1600x900 --spp 20 --noise .05 --threads 4; done
    python audio.py musica.wav
    python post.py final musica.wav comercial_4k.mp4

Con GPU se puede renderizar en 4K nativo: `--res 3840x2160 --spp 128` y `c.device = 'GPU'` en `render.py`.

## Cambiar de marca

Sustituye `mark_polys()`, `WORDMARK`, `SLOGAN` y `COL` en `brand.py`. Empaques, textos y cierre se actualizan solos.

Tipografías: Unbounded y Dela Gothic One (SIL Open Font License). Recursos de Poly Haven: CC0.

## Version conceptual para portafolio (no oficial)

`MARCA=mcd python render.py ...` genera la variante conceptual con arcos, empaques y cierre de McDonald's.
Es una pieza no encargada (*spec ad*): exportala siempre con el aviso visible:

    python post.py FRAMES audio.wav salida.mp4 --nota "Proyecto conceptual no oficial, sin relación con McDonald's"

McDonald's, los arcos dorados y "I'm lovin' it" son marcas de McDonald's Corporation. Sin `MARCA`, se usa la marca original ÑOMBO.
