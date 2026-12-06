# Chalkin Sense

> Dinamómetro BLE de tracción para escalada. Mide fuerza máxima (Peak Force), tasa de desarrollo de fuerza (RFD) y tiempo bajo tensión (TUT) con una célula de carga tipo S, un ADC de 24 bits y un ESP32-C3.

![Licencia firmware](https://img.shields.io/badge/licencia-GPL--3.0-blue.svg)
![Licencia hardware](https://img.shields.io/badge/licencia-CERN--OHL--S--2.0-green.svg)

Chalkin Sense es un proyecto **open source / open hardware** inspirado en el *Tindeq Progressor*: un dinamómetro de alta precisión y muestreo rápido (100–200 Hz) que envía los datos por **Bluetooth Low Energy (BLE)** a un smartphone o navegador web.

Todo el proyecto (PCB, firmware, mecánica y documentación) es libre para usar, estudiar, modificar y compartir.

---

## Releases

| Componente | Versión | Fecha | Contenido |
| :--- | :--- | :--- | :--- |
| **App Android** | [v0.1.0](https://github.com/mariorht/chalkin_sense/releases/tag/app-v0.1.0) | 6 dic 2026 | APK firmada, app BLE de laboratorio con historial local |
| **Caja / hardware** | [Mini v3](https://github.com/mariorht/chalkin_sense/releases/tag/hw-caja-mini-v3) | 29 nov 2026 | STL, STEP y vídeo promocional |
| **PCB Mini** | [rev 1.0](https://github.com/mariorht/chalkin_sense/releases/tag/hw-mini-rev1.0) | 7 sep 2026 | Gerbers JLCPCB, BOM, STEP y render |
| **PCB completa** | [rev 0.4](https://github.com/mariorht/chalkin_sense/releases/tag/hw-rev0.4) | 6 sep 2026 | Gerbers, esquemático, STEP y renders |
| **Firmware + SDK** | [v1.0.0](https://github.com/mariorht/chalkin_sense/releases/tag/fw-v1.0.0) | 25 sep 2026 | Firmware, SDK JS y archivos de fabricación Mini |

[Ver todas las releases](https://github.com/mariorht/chalkin_sense/releases)

## Novedades

### App Android v0.1.0 · 6 dic 2026

Primera versión de la app Android nativa de Chalkin Sense:

- Conexión BLE directa con el sensor y protocolo v1.0.0.
- Fuerza en vivo, gráfica de 6 s, pico, RFD, TUT y duración de cada pull.
- Calibración guiada, panel avanzado e historial local con etiquetas y notas.
- Sesión automática, onboarding, ajustes y español/inglés.
- Modo demo para probar sin sensor.
- Vídeo promocional actualizado (36 s) con una escena de la app Android y móviles 3D.

[Descargar APK](https://github.com/mariorht/chalkin_sense/releases/download/app-v0.1.0/ChalkinSense-0.1.0.apk) ·
[Notas del release](https://github.com/mariorht/chalkin_sense/releases/tag/app-v0.1.0) ·
[Documentación de la app](android/README.md)

> Validación actual: emulador Android 15, arranque en Android 10 y móvil real
> Android 17. Pendiente: conexión BLE con el sensor físico.

---

## Vídeo

[![Chalkin Sense — promo](imgs/promo/preview.gif)](https://github.com/mariorht/chalkin_sense/releases/download/hw-caja-mini-v3/chalkin_sense_promo.mp4)

Promo de 36 s (1080p, 30 fps) renderizada con los STL reales del montaje y una escena de la app Android con móviles 3D:
**[ver el vídeo completo (MP4, 14 MB)](https://github.com/mariorht/chalkin_sense/releases/download/hw-caja-mini-v3/chalkin_sense_promo.mp4)** ·
[así se genera](docs/promo/) (Three.js + ffmpeg, con las piezas y la banda sonora).

## La caja

![Chalkin Sense Mini v3 montada](imgs/promo/mini_v3.png)

Caja de **68 × 58 × 22 mm** imprimible sin soportes, en **5 piezas** (base, tapa, cuna,
botón deslizante y clip), con la célula S de 200 kg alojada dentro y el nombre en relieve.

![Despiece de la caja](imgs/promo/mini_v3_despiece.png)

Detalles, tolerancias, tornillería y montaje en
[hardware/mechanical/caja_mini_v3](hardware/mechanical/caja_mini_v3/README.md).

## Electrónica

![PCB rev 0.3](imgs/pcb/pcb_top.png)

![PCB Mini rev 1.0](imgs/pcb/mini_top.png)

## Características

- **Fuerza máxima** en kg / N.
- **RFD** (Rate of Force Development) en los primeros 100–200 ms.
- **TUT** (Time Under Tension) y perfiles de fatiga en suspensiones.
- Muestreo a **175 o 330 SPS** mediante ADC de 24 bits (ADS1220).
- Comunicación **BLE** (app Android nativa y cliente Web Bluetooth de laboratorio).
- **Tara y calibración** guardadas en memoria NVS del ESP32.
- Alimentación por **LiPo 3.7V** con carga **USB-C**.

## Arquitectura del sistema

```
[ Célula de Carga Tipo S (200 kg) ]
                 │ (Señal analógica diferencial mV/V)
                 ▼
     [ Filtro RC Pasa-Bajo ]
                 │
                 ▼
 [ ADC 24-bits ADS1220 (SPI) ] ─── (VREF limpia desde REF3333 / LDO)
                 │ (Datos SPI + DRDY)
                 ▼
   [ MCU ESP32-C3-MINI-1 ] ──────► [ BLE / App (100-200 SPS) ]
                 │
  ┌──────────────┼──────────────┐
  │              │              │
[ Carga USB-C ] [ LiPo 3.7V ]  [ LDO AP2112K-3.3 ]
  (TP4056)       (500 mAh)
```

## Estructura del repositorio

```
chalkin_sense/
├── chalkin_sense.kicad_pro/.sch/.pcb   # Proyecto KiCad (en la raíz, requerido por el MCP)
├── docs/                 # Documentación (instalación, especificación, calibración, BLE)
├── hardware/
│   └── mechanical/       # Carcasa y piezas 3D (STL)
├── firmware/
│   ├── platformio.ini    # Configuración de PlatformIO (ESP32-C3 + Arduino)
│   ├── src/              # Código fuente del firmware
│   └── include/          # Cabeceras
├── scripts/              # Scripts de instalación del entorno
├── app/                  # Cliente BLE de prueba (Web Bluetooth)
├── sdk/js/               # SDK JS del protocolo y las métricas
├── android/              # App Android nativa (Kotlin + Compose)
├── LICENSE               # GPL-3.0 (firmware y software)
└── LICENSE-HARDWARE      # CERN-OHL-S-2.0 (PCB, mecánica y diseño de hardware)
```

## Documentación

| Documento | Descripción |
| :--- | :--- |
| [Instalación](docs/instalacion.md) | Qué instalar y cómo: KiCad, MCP, PlatformIO |
| [Guía de desarrollo](docs/guia-desarrollo.md) | Cómo desarrollar el firmware solo con la devkit (modo simulación) |
| [Especificación técnica](docs/especificacion.md) | Arquitectura completa, pautas de PCB y BOM |
| [Calibración](docs/calibracion.md) | Proceso de tara y factor de escala |
| [Protocolo BLE](docs/protocolo-ble.md) | Servicios, características y formato de datos |
| [App Android](android/README.md) | App nativa, instalación, firma y capturas |

## App Android

App nativa para el laboratorio Chalkin Sense: conexión BLE directa, métricas en
vivo, calibración, sesión automática e historial local, offline y con la estética
de Chalkin.

[Documentación, capturas y compilación](android/README.md) ·
[APK v0.1.0](https://github.com/mariorht/chalkin_sense/releases/download/app-v0.1.0/ChalkinSense-0.1.0.apk)

```bash
./scripts/android-emulator.sh   # arranca el emulador con la app instalada
```

[![Pantalla Medir](android/docs/screenshots/measure.png)](android/README.md)

## Firmware

```bash
cd firmware
pio run                    # Compilar (entorno real por defecto)
pio run -e esp32-c3-sim    # Compilar entorno simulación
pio run -t upload          # Flashear el ESP32-C3
pio device monitor         # Monitor serie (115200 baud)
```

- Dos entornos: `esp32-c3` (ADS1220 real, por defecto) y `esp32-c3-sim`
  (fuente sintética, desarrollo sin sensores). Solo cambia la fuente de datos;
  BLE, calibración y métricas son idénticos.
- Cliente de prueba: Web Bluetooth en `app/index.html`
  (`cd app && python3 -m http.server 8080`).
- Probarlo desde el móvil (misma WiFi): [guia-desarrollo.md](docs/guia-desarrollo.md) § 4.

Requisitos: [PlatformIO Core](https://platformio.org/) (o VSCode con la extensión PlatformIO).
Detalle completo en [docs/guia-desarrollo.md](docs/guia-desarrollo.md).

## Hardware

- PCB de **2 capas** diseñada en [KiCad](https://www.kicad.org/).
- BOM y enlaces de compra en [docs/especificacion.md](docs/especificacion.md).
- Carcasa impresa en 3D (PETG/PLA).

## Roadmap

- [x] Especificación técnica y BOM
- [x] Boceto de arquitectura de firmware (PlatformIO)
- [x] Esquemático y layout de PCB en KiCad (pedida)
- [x] Firmware de juguete: pipeline completo en modo simulación + NimBLE (streaming batched, comandos, NVS, métricas)
- [x] Perfil BLE final v1.0.0 (streaming de fuerza + tara + calibración)
- [x] Carcasa 3D (caja mini v3)
- [x] Cliente BLE de laboratorio en Chalkin y SDK JS con tests
- [x] App Android nativa v0.1.0 ([`android/`](android/README.md))
- [ ] Validación de la app Android con el sensor físico

## Licencias

- **Firmware y software**: [GPL-3.0](LICENSE)
- **Hardware (PCB, mecánica)**: [CERN-OHL-S-2.0](LICENSE-HARDWARE)

## Contribuciones

¡Las contribuciones son bienvenidas! Consulta [CONTRIBUTING.md](CONTRIBUTING.md).

## Descargo de responsabilidad

Este proyecto es de uso educativo y deportivo. No es un dispositivo médico; no debe utilizarse como base para diagnósticos ni para entrenamiento que ponga en riesgo la integridad física del usuario.
