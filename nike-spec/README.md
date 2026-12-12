# «UN SOLO TRAZO» — comercial spec

> **Concepto spec no oficial.** Pieza de portafolio sin afiliación, patrocinio ni aprobación de Nike, Inc.
> Nike, el Swoosh y «Just Do It» son marcas registradas de Nike, Inc. El Swoosh de este video es una
> reconstrucción vectorial hecha a mano, no el archivo oficial. No se debe publicar como anuncio oficial.

**Entregable:** `out/un-solo-trazo_9x16.mp4`: vertical 1080×1920, 60 fps, 40 s, H.264 + AAC estéreo.

## Concepto
El Swoosh es la huella de un movimiento. Todo el comercial es **una sola línea de tinta que nunca se corta**:
la trayectoria de una velocista, el arco de un salto, el tiro de un balón… hasta que la línea frena, se curva
y se convierte en el Swoosh.

## Escenas
| Tiempo | Escena |
|---|---|
| 0–4 s | Papel en blanco. Un punto de tinta late (latidos). |
| 4–11 s | El punto se dispara: una velocista se dibuja y su centro de masa deja el trazo. *Tracking* lateral. |
| 11–18 s | El trazo sube y teje entre **CORRE · SALTA · LANZA**, tipografía extruida en 3D que se eleva desde el suelo con una órbita de cámara. |
| 18–20.6 s | Salto largo: el trazo dibuja el arco del vuelo. *Dolly-in*. |
| 20.6–23.2 s | Tiro de baloncesto: el balón dibuja la parábola hasta la red. |
| 23.2–26 s | Montaje con cortes cada 0.35 s: las figuras cambian, el trazo nunca se corta. |
| 26–32 s | Corte seco a silencio. **SI TIENES UN CUERPO, ERES UN ATLETA.** (idea de Bill Bowerman). |
| 32–38 s | La línea frena y se convierte en el Swoosh. Rotación 3D, impacto e inundación Volt. |
| 38–40 s | **JUST DO IT.** + aviso de concepto no oficial. |

## Cómo se produce
Todo es código: no usa fotos, *stock* ni música con licencia.

- `scene.html`: motor de animación en Canvas. `render(t)` dibuja el fotograma del segundo *t* de forma determinista
  (cámara virtual con parallax, profundidad de campo, cinemática de las atletas, tinta de ancho variable, tipografía extruida,
  partículas, desenfoque de movimiento en los barridos y grano de película). Si lo abres en el navegador, se reproduce en tiempo real.
- `render.js`: Playwright captura cada fotograma y lo pasa por tubería a FFmpeg.
- `audio.py`: diseño sonoro sintetizado con numpy (latidos, pisadas sincronizadas, percusión al tempo de la zancada,
  whooshes, bote y red, sub-impactos, reverb por convolución). Los tiempos salen de `cues.json`, exportado de la misma animación.

```bash
npm install                      # fuentes Anton / Oswald (OFL)
node render.js cues              # marcas de sonido -> cues.json
python3 audio.py                 # -> out/audio.wav
node render.js video 60          # -> out/video.mp4
ffmpeg -i out/video.mp4 -i out/audio.wav -c:v copy -c:a aac -b:a 256k -shortest out/un-solo-trazo_9x16.mp4
node render.js preview 12 30.5   # fotogramas sueltos en preview/
```

Tipografías: Anton y Oswald (SIL Open Font License), como sustitutas libres de la condensada pesada de la marca.
