# Protocolo BLE

Protocolo de comunicación Bluetooth Low Energy entre el Chalkin Sense y el cliente (app web / móvil).

> Estado: borrador. Los UUIDs y el formato de datos se congelarán con la primera versión del firmware.

## Servicio

| Elemento | UUID |
| :--- | :--- |
| Servicio de Fuerza | `8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e5f` |

## Características

| Característica | UUID | Propiedades | Descripción |
| :--- | :--- | :--- | :--- |
| Fuerza (streaming) | `8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e60` | NOTIFY | Datos de fuerza a 100–200 Hz |
| Control | `8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e61` | WRITE / READ | Tara, calibración, comandos |

## Formato de datos (fuerza)

La característica de fuerza envía una trama binaria (little-endian) de 8 bytes:

| Offset | Tamaño | Tipo | Descripción |
| :---: | :---: | :--- | :--- |
| 0 | 4 | `uint32` | Time-stamp en ms |
| 4 | 4 | `float` | Fuerza en kg |

> Alternativa en estudio: `float` de 4 bytes + time-stamp. Se decidirá con la app cliente.

## Comandos de control

Comandos escritos en la característica de control (ASCII, terminados en `\n`):

| Comando | Descripción |
| :--- | :--- |
| `TARA` | Registrar tara actual (valor sin carga) |
| `CAL <masa_kg>` | Calibrar factor de escala con la masa indicada |
| `GETCAL` | Devolver parámetros de calibración |
| `RESET` | Reiniciar el dispositivo |

## Frecuencia de muestreo

- ADS1220 configurado a **175 o 330 SPS** (definido por `SAMPLES_PER_SECOND` en `firmware/include/pins.h`).
- El dispositivo notifica a la tasa efectiva del ADC; el cliente no debe asumir una tasa fija y debe usar el time-stamp.
