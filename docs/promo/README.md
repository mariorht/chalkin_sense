# Chalkin Sense — vídeo promocional

Vídeo de 36 s (1920×1080, 30 fps) renderizado a partir de los STL reales de la caja
mini v3 y de dos móviles 3D con capturas reales de la app Android, con Three.js +
una capa de Canvas2D para la tipografía, y codificado con ffmpeg.
La banda sonora se sintetiza en Node (`audio.mjs`), sin samples.

Resultado: `out/chalkin_sense_promo.mp4` (H.264 + AAC). El vídeo publicado está como
asset del release [`hw-caja-mini-v3`](https://github.com/mariorht/chalkin_sense/releases/tag/hw-caja-mini-v3).

## Guion (36 s)

| s | escena | dónde se toca |
|---|--------|---------------|
| 0.0–1.9 | intro con glitch, CHALKIN / SENSE | `drawOverlay` → bloque intro |
| 1.9–6.2 | órbita héroe + sellos 200 KG · ADS1220 · 175–330 SPS | `stamps` |
| 6.2–14.3 | despiece (tapa, botón, PCB, base, cuna, célula) | `EXPLODE` + `explodeAmount` |
| 11.0–14.4 | inmersión en la PCB, LEDs encendidos | `K` (claves de cámara) |
| 14.4–15.4 | reencaje de golpe | `explodeAmount` |
| 15.4–18.4 | macro del interruptor ON/OFF | `sliderAmount` |
| 18.4–25.3 | órbita lenta + tabla de datos | `rows` |
| 25.3–31.2 | app Android: móviles 3D con capturas reales y enlace BLE | `loadPhones` + bloque app |
| 31.2–36.0 | título final + URL del repo | bloque final |

## Estructura

- `main.js` — escena, materiales, claves de cámara (`K`), línea de tiempo, overlay, grabador.
- `index.html` — lienzos `#gl` (WebGL) y `#out` (composición final).
- `assets/*.stl` — piezas en coordenadas de montaje (las del vídeo, no las de impresión).
- `assets/app/*.png` — capturas reales de la app Android para las pantallas de los móviles 3D.
- `capture.mjs` — captura determinista de fotogramas por CDP (`window.__renderAt(t)`).
- `shot.mjs` — una sola imagen fija, para revisar composición (`T=12.5 node shot.mjs`).
- `audio.mjs` — sintetizador de la banda sonora → `out/promo.wav`.
- `server.js` — servidor estático en `:8123` (+ `POST /upload`).
- `render.sh` — servidor + Chrome headless + captura + codificado, todo de una vez.

## Renderizar

```sh
./render.sh                 # 36 s -> out/chalkin_sense_promo.mp4
FPS=60 ./render.sh          # más suave (más lento: ~4 min de captura)
```

Requiere Node 22+, `google-chrome` y los paquetes de `package.json` (`three`,
`ffmpeg-static`; `render.sh` los instala si faltan). En esta máquina Chrome necesita
GPU real: `--use-angle=gl` (SwiftShader tarda ~10× más). Si no hay GPU, quita esos
flags en `render.sh`.

Para revisar un fotograma sin renderizar todo:

```sh
node server.js &
google-chrome --headless=new --remote-debugging-port=9222 --window-size=1920,1080 \
  --use-angle=gl --user-data-dir=/tmp/opencode/chrome-prof &
# navegador normal: http://localhost:8123/?t=12.5   (congela ese instante)
T=12.5 node shot.mjs                                # -> ./shot_12.5.png
```

## Cambiar cosas

- **Duración**: `DURATION` en `main.js`, `DUR` en `render.sh` y `DUR` en `audio.mjs`. Todo lo demás está en segundos absolutos.
- **Cámara**: lista `K` — `key(t, azimut, elevación, distancia, objetivos, fov)`. Los saltos
  bruscos son dos claves separadas por centésimas (whip pan), no un corte real.
- **Despiece**: `EXPLODE` (desplazamiento por pieza en Z del modelo) y la curva `explodeAmount`.
- **Botón**: `sliderAmount` (recorrido 1.6 mm, exagerado ×1.2 en pantalla).
- **LEDs**: `ledLevels` fija el brillo de cada uno en cada tramo (0..1). Los cuerpos son
  los 0805 reales del modelo (1,25 × 2,0 × 1,1 mm), con emisivo propio y una `PointLight`
  del color de cada diodo. Colores y potencias, en la tabla `LEDS` de `loadAssets`.
- **Textos**: todo en `drawOverlay` (Canvas2D), fuentes Anton + JetBrains Mono desde Google Fonts.
- **Música**: `audio.mjs`, patrón de 128 BPM; los golpes están a mano en la sección *arrangement*.

## Procedencia de los STL

Exportados desde el diseño paramétrico
[`hardware/mechanical/caja_mini_v3/chalkin_mini_caja.sc`](../../hardware/mechanical/caja_mini_v3/chalkin_mini_caja.sc)
con SolidCraft, en **coordenadas de montaje** (no las orientaciones de impresión):

| archivo | cuerpos |
|---|---|
| `base.stl` | base + logo en relieve |
| `lid.stl` | tapa (nombre CHALKIN/SENSE, ventana de LEDs, ranura del botón) |
| `cradle.stl` | cuna |
| `slider.stl` | botón deslizante con horquilla en U |
| `clip.stl` | brida de retención |
| `cellbody.stl` | célula S de 200 kg |
| `eyebolts.stl` | dos cáncamos |
| `board.stl` | PCB (contorno) |
| `components.stl` | 57 cuerpos de componentes (sin los LEDs) |
| `led_blue.stl`, `led_red.stl`, `led_amber.stl` | los tres LEDs 0805 (carga, completa, power) |
| `screws_m25.stl` | 3 tornillos M2.5×16 |
| `screws_m3.stl` | 3 tornillos M3×8 |

`components.stl` se redujo a 58k triángulos (decimación quadric) para que el
repo no crezca 42 MB; a la distancia de cámara del vídeo no se nota. El original sale
de SolidCraft con `file.export_stl` en calidad `fine`.

Coordenadas: modelo `(x, y, z)` → mundo `(x, z − 1, −y)`; el grupo `device` lleva
`rotation.x = −π/2`. Base z 3–20, tapa 20–22.2, célula −19.05–0, cáncamos en ±Y.
