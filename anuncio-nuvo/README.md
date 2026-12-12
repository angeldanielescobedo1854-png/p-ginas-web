# Anuncio NUVO · 9:16 · 19 s

Video promocional vertical para TikTok, Instagram Reels y WhatsApp Estados, hecho con la información y el diseño de la página de NUVO.

**Archivo final:** `nuvo-anuncio-9x16.mp4` (1080×1920, 30 fps, H.264 + AAC).

## Concepto: "Tan claras que se ve todo lo que vales"

La identidad de NUVO es el **cristal que refracta la luz**: el esqueleto de vidrio de la portada, el halo arcoíris de los botones y el fondo casi negro (#07040e). El anuncio convierte esa metáfora en una historia: un haz de luz azul eléctrico atraviesa un celular de cristal y se descompone en un espectro. Así se ve la promesa de NUVO: una página clara hace visible tu negocio.

## Escenas

| Tiempo | Escena | Cámara e iluminación | Texto | Transición |
|---|---|---|---|---|
| 0–2 s | **Gancho**: un haz de luz corta la oscuridad y la cámara atraviesa un campo de cristales flotantes. | Avance rápido con giro (*roll*), FOV de 40° a 33°, desenfoque en primer plano. | "¿Tu negocio *se ve?*" | Destello, desenfoque radial y aberración cromática. |
| 2–6 s | **Presentación**: el celular de cristal gira de espaldas (logo NUVO) hacia el frente. El haz lo golpea y se abre en arcoíris; la pantalla enciende con la portada real del sitio. | Órbita y acercamiento, foco en el teléfono. | "Tan claras que se ve *todo lo que vales.*" | Continuo. |
| 6–12 s | **Demostración**: 3 beneficios, 2 s cada uno. De la pantalla salen tarjetas de cristal: la página se arma sola, se ve perfecta en el celular, y con un clic llega un mensaje de WhatsApp. | La cámara sigue al teléfono; las tarjetas entran con rebote. | "7 días", "100%", "1 clic" | Destellos de cristal en la pantalla. |
| 12–15 s | **Impacto**: la cámara se mete en la pantalla y aparece un prisma gigante dentro del haz, con todo el espectro. | Inmersión, *warp* y golpe de luz. | "Tu negocio, *bien visto.*" | Flash blanco con golpe de sonido. |
| 15–19 s | **Cierre**: el prisma sube y aparecen la marca y la llamada a la acción. | Acercamiento lento; fundido a negro al final. | NUVO · Páginas web para negocios · **Cotiza tu página por WhatsApp** · 866 135 2460 | Fundido. |

**Sonido:** música a 120 BPM en re menor con cambios de acorde cada 2 s, alineados a los cortes. Lleva efectos sincronizados: el corte del haz, campanas de cristal, *whooshes* de las tarjetas, un clic y notificaciones del chat, un *riser* antes del impacto y golpes de bajo en 0, 2, 12 y 15 s.

## Cómo volver a renderizar

Requiere Node, Chromium y Playwright, ffmpeg, y Python con numpy.

```bash
npm install                       # three + fuentes Fraunces/Inter
node render.mjs preview 3 7 13    # cuadros sueltos en preview/
WORKERS=2 WORKER=0 node render.mjs full & WORKERS=2 WORKER=1 node render.mjs full
python3 audio.py                  # genera audio.wav
ffmpeg -framerate 30 -i frames/f%04d.jpg -i audio.wav -c:v libx264 -preset slow -crf 16 \
  -pix_fmt yuv420p -profile:v high -c:a aac -b:a 192k -shortest -movflags +faststart nuvo-anuncio-9x16.mp4
```

Toda la animación se calcula a partir del tiempo (`renderAt(t)` en `main.js`), así cada cuadro sale idéntico en cada render. Los textos, horarios y datos de contacto están en `main.js`, en la sección "capa de textos".
