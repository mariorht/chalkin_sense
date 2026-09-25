# SDK JavaScript — Chalkin Sense BLE

SDK **ES module, sin dependencias y agnóstico de UI** que encapsula el protocolo
BLE del Chalkin Sense. Se puede usar directamente en el navegador con
`<script type="module">`, sin bundler ni paso de build.

- **`protocol.js`** — constantes del protocolo, parser de la trama de fuerza y
  codificación/decodificación de comandos. Puro (sin Web Bluetooth ni DOM).
- **`metrics.js`** — cálculo de métricas a partir de muestras (peak, RFD, TUT,
  media, duración). Puro.
- **`client.js`** — orquestación de Web Bluetooth (conectar, notificaciones,
  comandos) y emisión de eventos.
- **`index.js`** — punto de entrada único.

Licencia: **GPL-3.0**.

> **Protocolo congelado: v1.0.0.** `PROTOCOL_VERSION = "1.0.0"`.
> Los UUIDs y el formato no cambian sin subir de versión *major*. Los
> consumidores pueden comprobar `PROTOCOL_VERSION` y fallar de forma explícita
> si no les encaja.

## Quickstart (navegador)

Copia la carpeta `sdk/js/` a tu proyecto y sirve la página por HTTP:

```html
<script type="module">
  import {
    SenseClient, SenseEvent, PROTOCOL_VERSION, WINDOW_MS,
  } from './sdk/js/index.js';

  const client = new SenseClient();

  client.addEventListener(SenseEvent.METRICS, (e) => {
    console.log('pico', e.detail.peakKg, 'kg  RFD', e.detail.rfdKgS);
  });
  client.addEventListener(SenseEvent.PULL_END, (e) => {
    console.log('pull terminado', e.detail);
  });

  document.querySelector('#go').addEventListener('click', () => client.connect());
  document.querySelector('#tara').addEventListener('click', () => client.tare());
  document.querySelector('#cal').addEventListener('click', () => client.calibrate(20));
</script>
```

Web Bluetooth exige **contexto seguro**: `https://` o `http://localhost`.
Para probarlo en local:

```bash
# desde la RAÍZ del repo (la app importa ../sdk/js/index.js)
python3 -m http.server 8000
# abre http://localhost:8000/app/
```

## API

### `new SenseClient(options?)`

| Opción | Por defecto | Descripción |
| :--- | :--- | :--- |
| `bluetooth` | `navigator.bluetooth` | Inyección de Web Bluetooth (para tests o mocks). |
| `deviceName` | `"ChalkinSense"` | Filtro de emparejamiento. |
| `serviceUuid` / `forceCharUuid` / `ctrlCharUuid` | (protocolo) | Permiten sobrescribir los UUIDs. |
| `metrics` | `{}` | Opciones de `Metrics` (umbrales, ventana). |

Propiedades: `isConnected`, `lostPackets`, `samples` (ventana actual),
`metrics` (instancia de `Metrics`).

Métodos:

| Método | Descripción |
| :--- | :--- |
| `connect()` | Pide dispositivo, conecta y se suscribe. Lanza error si no hay Web Bluetooth. |
| `disconnect()` | Desconecta. |
| `sendCommand(cmd)` | Envía un comando de control en crudo. |
| `tare()` | `TARA`. |
| `calibrate(kg)` | `CAL <kg>` (rechaza masas ≤ 0). |
| `getCalibration()` | `GETCAL`. |
| `requestStats()` | `STATS`. |
| `reset()` | `RESET`. |
| `simPull()` | `SIM_PULL` (simulación). |
| `setSimAuto(on)` | `SIM_AUTO <0|1>` (simulación). |

### Eventos

Se registran con `addEventListener` (`SenseEvent.*`):

| Evento | `detail` |
| :--- | :--- |
| `sample` | `{ ts, kg, seq }` — una muestra. |
| `metrics` | snapshot acumulado (`peakKg`, `meanKg`, `rfdKgS`, `rfdMaxKgS`, `tutS`, `durationS`, `rateHz`, `sampleCount`, `lostPackets`, `active`). |
| `pullEnd` | `{ peakKg, rfdKgS, tutS, durationS }` al soltar (kg < 1.0). |
| `command` | `{ text }` — respuesta de la característica de control. |
| `status` | `{ connected, name?, mtu? }`. |
| `error` | `{ error, fatal? }`. |

### `protocol.js`

- `PROTOCOL_VERSION`, `DEVICE_NAME`, `SERVICE_UUID`, `FORCE_CHAR_UUID`,
  `CTRL_CHAR_UUID`, `SAMPLES_PER_BATCH`, `COMMANDS`, `PROTOCOL`.
- `parseForceFrame(data)` → `{ seq, count, samples: [{ts, kg}] }` (lanza
  `ProtocolError` si está truncada).
- `encodeForceFrame({seq, samples})` (para tests/simuladores).
- `sequenceGap(prevSeq, seq)` → frames perdidos.
- `encodeCommand(cmd)` / `decodeResponse(data)`.

### `metrics.js`

- Constantes: `PULL_THRESHOLD_KG = 2.0`, `RELEASE_THRESHOLD_KG = 1.0`,
  `WINDOW_MS = 6000`, `RFD_WINDOW_MS = 200`.
- `new Metrics(options)` con `addSample(tsMs, kg)` → snapshot,
  `addLostPackets(n)`, `get()`, `samples`, `reset()`.

Reglas (idénticas al cliente de prueba): pull si `kg > 2.0`; termina si
`kg < 1.0`; pico y media sobre la ventana de 6 s; RFD = máxima pendiente en
los primeros 200 ms del pull; `durationS` = tiempo transcurrido en la ventana.
No se asume tasa fija: se usa el timestamp de cada muestra y se reinicia la
ventana si el contador retrocede.

## Protocolo (resumen)

- Servicio `8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e5f`
- Fuerza (NOTIFY) `…4e60`: `uint16 seq` + `uint8 count` + `count × (uint32 ts_ms + float32 kg)` (little-endian).
- Control (WRITE/READ/NOTIFY) `…4e61`: comandos ASCII + `\n`.

Detalle completo en [`docs/protocolo-ble.md`](../../docs/protocolo-ble.md).

## Tests

No requieren hardware ni Web Bluetooth (el cliente admite inyección de
`bluetooth`):

```bash
cd sdk/js
node --test
```

## Soporte de navegador

Web Bluetooth funciona en **Chrome / Edge / Opera de escritorio y Chrome en
Android**. **No** está disponible en Firefox, Safari ni iOS. Requiere contexto
seguro (`https://` o `http://localhost`).

## Usar el SDK desde otro proyecto (vendorizado)

El SDK no se publica en npm ni tiene build: **se copia la carpeta `js/` tal cual**
y se sirve como estáticos. Pasos:

1. Copia `sdk/js/` a tu proyecto (p. ej. `static/sdk/js/`).
2. Sírvelo por HTTP e impórtalo como módulo.

Ejemplo con **FastAPI + frontend vanilla**:

```
mi_proyecto/
├── app/main.py
└── static/
    ├── sdk/js/…        # copiado de Chalkin Sense
    └── index.html
```

```python
# app/main.py
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
```

```html
<!-- static/index.html -->
<script type="module">
  import { SenseClient, SenseEvent, PROTOCOL_VERSION } from '/static/sdk/js/index.js';

  const client = new SenseClient();
  client.addEventListener(SenseEvent.METRICS, (e) => pintar(e.detail));
  document.querySelector('#conectar').onclick = () => client.connect();
</script>
```

Puntos a tener en cuenta:
- **Web Bluetooth exige contexto seguro**: `https://` o `http://localhost`.
  Si el frontend se sirve desde otro origen que el backend, da igual: el SDK solo
  habla con el navegador.
- La ruta del `import` debe ser alcanzable por HTTP (relativa o absoluta). No uses
  rutas fuera del raíz del servidor estático.
- **Comprueba `PROTOCOL_VERSION`** contra la versión que esperas y falla de forma
  explícita si no coincide.
- Para guardar datos en el servidor, hazlo **desde tu app**, no desde el SDK (el SDK
  no usa `fetch` ni `localStorage`).

## Versionado

El protocolo está **congelado en `1.0.0`** (`PROTOCOL_VERSION`). A partir de
aquí, los UUIDs ni el formato cambian sin subir la versión *major* y
documentarlo aquí.
