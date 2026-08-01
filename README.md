# Chalkin Sense

> Dinamómetro BLE de tracción para escalada. Mide fuerza máxima (Peak Force), tasa de desarrollo de fuerza (RFD) y tiempo bajo tensión (TUT) con una célula de carga tipo S, un ADC de 24 bits y un ESP32-C3.

![Licencia firmware](https://img.shields.io/badge/licencia-GPL--3.0-blue.svg)
![Licencia hardware](https://img.shields.io/badge/licencia-CERN--OHL--S--2.0-green.svg)

Chalkin Sense es un proyecto **open source / open hardware** inspirado en el *Tindeq Progressor*: un dinamómetro de alta precisión y muestreo rápido (100–200 Hz) que envía los datos por **Bluetooth Low Energy (BLE)** a un smartphone o navegador web.

Todo el proyecto (PCB, firmware, mecánica y documentación) es libre para usar, estudiar, modificar y compartir.

---

## Características

- **Fuerza máxima** en kg / N.
- **RFD** (Rate of Force Development) en los primeros 100–200 ms.
- **TUT** (Time Under Tension) y perfiles de fatiga en suspensiones.
- Muestreo a **175 o 330 SPS** mediante ADC de 24 bits (ADS1220).
- Comunicación **BLE** (Web Bluetooth / app móvil en desarrollo).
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
│   └── mechanical/       # Carcasa y piezas 3D (STL / CAD)
├── firmware/
│   ├── platformio.ini    # Configuración de PlatformIO (ESP32-C3 + Arduino)
│   ├── src/              # Código fuente del firmware
│   └── include/          # Cabeceras
├── scripts/              # Scripts de instalación del entorno
├── app/                  # Aplicación BLE (Web / móvil — en desarrollo)
├── LICENSE               # GPL-3.0 (firmware y software)
└── LICENSE-HARDWARE      # CERN-OHL-S-2.0 (PCB, mecánica y diseño de hardware)
```

## Documentación

| Documento | Descripción |
| :--- | :--- |
| [Instalación](docs/instalacion.md) | Qué instalar y cómo: KiCad, MCP, PlatformIO |
| [Especificación técnica](docs/especificacion.md) | Arquitectura completa, pautas de PCB y BOM |
| [Calibración](docs/calibracion.md) | Proceso de tara y factor de escala |
| [Protocolo BLE](docs/protocolo-ble.md) | Servicios, características y formato de datos |

## Firmware

```bash
cd firmware
pio run                    # Compilar
pio run -t upload          # Flashear el ESP32-C3
pio device monitor         # Monitor serie (115200 baud)
```

Requisitos: [PlatformIO Core](https://platformio.org/) (o VSCode con la extensión PlatformIO).

## Hardware

- PCB de **2 capas** diseñada en [KiCad](https://www.kicad.org/).
- BOM y enlaces de compra en [docs/especificacion.md](docs/especificacion.md).
- Carcasa impresa en 3D (PETG/PLA).

## Roadmap

- [x] Especificación técnica y BOM
- [x] Boceto de arquitectura de firmware (PlatformIO)
- [ ] Esquemático y layout de PCB en KiCad
- [ ] Driver del ADS1220 (SPI, modo continuo, interrupción DRDY)
- [ ] Perfil BLE (streaming de fuerza + tara + calibración)
- [ ] Carcasa 3D
- [ ] App BLE (Web / móvil — por decidir)

## Licencias

- **Firmware y software**: [GPL-3.0](LICENSE)
- **Hardware (PCB, mecánica)**: [CERN-OHL-S-2.0](LICENSE-HARDWARE)

## Contribuciones

¡Las contribuciones son bienvenidas! Consulta [CONTRIBUTING.md](CONTRIBUTING.md).

## Descargo de responsabilidad

Este proyecto es de uso educativo y deportivo. No es un dispositivo médico; no debe utilizarse como base para diagnósticos ni para entrenamiento que ponga en riesgo la integridad física del usuario.
