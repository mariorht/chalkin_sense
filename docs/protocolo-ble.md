# Protocolo BLE

Protocolo de comunicación Bluetooth Low Energy entre el Chalkin Sense y el cliente (app web / móvil).

> Estado: **congelado v1.0.0**. A partir de aquí los UUIDs y el formato de las
> tramas no cambian sin subir de versión *major* del protocolo (`PROTOCOL_VERSION`
> en `sdk/js/protocol.js`).

## Servicio

| Elemento | UUID |
| :--- | :--- |
| Servicio de Fuerza | `8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e5f` |

## Características

| Característica | UUID | Propiedades | Descripción |
| :--- | :--- | :--- | :--- |
| Fuerza (streaming) | `8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e60` | NOTIFY | Fuerza a 100–200 Hz, en frames batched |
| Control | `8f3a2b1e-5c4a-4d6e-9f20-4a1b2c3d4e61` | WRITE / WRITE_NR / READ / NOTIFY | Tara, calibración, comandos. La respuesta se envía como notificación |

## Formato de datos (fuerza)

La característica de fuerza envía tramas binarias **batched** (little-endian),
con varias muestras por notificación para aprovechar el MTU negociado:

| Offset | Tamaño | Tipo | Descripción |
| :---: | :---: | :--- | :--- |
| 0 | 2 | `uint16` | Nº de secuencia del frame |
| 2 | 1 | `uint8` | Nº de muestras (`count`) |
| 3 | 8·count | `uint32` + `float` | Por muestra: time-stamp en ms + fuerza en kg |

- `count` está limitado por `SAMPLES_PER_BATCH` (8) en `firmware/include/config.h`.
- El cliente debe usar el time-stamp de cada muestra (no el momento de llegada)
  y el `seq` para detectar paquetes perdidos.

## Comandos de control

Comandos escritos en la característica de control (ASCII, terminados en `\n`):

| Comando | Descripción |
| :--- | :--- |
| `TARA` | Registrar tara actual (valor sin carga) |
| `CAL <masa_kg>` | Calibrar factor de escala con la masa indicada |
| `GETCAL` | Devolver parámetros de calibración |
| `STATS` | Métricas del pull en curso (peak, RFD, TUT, paquetes perdidos) |
| `RESET` | Reiniciar el dispositivo |
| `SIM_PULL` | Disparar un pull sintético (solo simulación) |
| `SIM_AUTO <0\|1>` | Activar/desactivar pulls automáticos (solo simulación) |

## Frecuencia de muestreo

- ADS1220 configurado a **175 o 330 SPS** (definido por `SAMPLES_PER_SECOND` en `firmware/include/config.h`).
- El dispositivo notifica a la tasa efectiva del ADC en frames batched; el cliente no debe asumir una tasa fija y debe usar el time-stamp.
