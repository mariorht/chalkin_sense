# Guía de desarrollo

Procedimiento completo para desarrollar el firmware del Chalkin Sense desde cero,
**con solo la placa de desarrollo ESP32-C3** (sin célula de carga ni ADC).

## 1. Qué tienes que tener instalado

```bash
pip3 install --user platformio bleak   # PlatformIO + test BLE en Python
export PATH="$HOME/.local/bin:$PATH"  # añádelo a tu ~/.bashrc
pio --version
```

- **Chrome/Edge** para la web de test (Web Bluetooth). En Linux, BlueZ activo:
  `rfkill list` y `systemctl status bluetooth`.
- La devkit usa un puente **CP2102**. Se accede por el enlace fijo `/dev/chalkin`
  (regla udev, ver `firmware/platformio.ini`), así no importa si aparece como
  `ttyUSB0`, `ttyUSB1`, etc.

## 2. Entornos de compilación

El firmware tiene **dos entornos** en `firmware/platformio.ini`:

| Entorno | Cuándo usarlo | Fuente de datos |
| :--- | :--- | :--- |
| `esp32-c3-sim` (por defecto) | Desarrollo sin electrónica | `SimSource` (señal sintética) |
| `esp32-c3` | Hardware real | `Ads1220Source` (ADS1220 vía SPI) |

La única diferencia es un flag de compilación (`CHALKIN_SIM`); **todo lo demás
(BLE, calibración, métricas, streaming) es idéntico**, así que puedes desarrollar
y probar el 100 % de la lógica sin ningún sensor.

## 3. Comandos de uso diario

```bash
cd firmware

pio run                       # compila el entorno por defecto (simulación)
pio run -e esp32-c3           # compila el entorno real
pio run -t upload             # flashea la placa (USB)
pio run -e esp32-c3 -t upload # flashea el entorno real
pio device monitor            # monitor serie (115200 baud)
```

Si cambias entre entornos, PlatformIO limpia y recompila solo lo necesario.

## 4. Cómo probar sin sensores (modo simulación)

1. Conecta la devkit por USB y flashea: `pio run -t upload`.
2. Abre el monitor: `pio device monitor`. Verás el arranque y "Modo SIMULACION".
3. La fuente sintética genera "pulls" automáticos cada 6 s (subida rápida,
   sostenimiento y caída) con ruido. Si no hay cliente BLE, no se notifica nada.

Para probar el streaming BLE:

1. Sirve la web de test: `cd app && python3 -m http.server 8080`.
2. Abre `http://localhost:8080` en **Chrome/Edge** (localhost es un contexto
   seguro, requisito de Web Bluetooth).
3. Pulsa **Conectar** y elige "ChalkinSense" en la lista.
4. Verás la gráfica en tiempo real con los pulls sintéticos.

> **Linux**: Web Bluetooth no está activado por defecto en Chrome. Si la web
> dice "Web Bluetooth: false", activa `chrome://flags/#experimental-web-platform-features`
> y reinicia el navegador.

### Probar desde el móvil (misma red WiFi)

1. El servidor ya escucha en todas las interfaces (`0.0.0.0`). Averigua la IP
   de tu PC: `hostname -I` (p. ej. `192.168.1.139`).
2. Abre en el móvil `http://<IP>:8080`.

Pero Web Bluetooth exige un **contexto seguro**, y una IP con HTTP plano no lo
es (en el PC se usa `localhost`). En **Android (Chrome)** se habilita así:

1. En el móvil abre `chrome://flags` → busca **`Insecure origins treated as secure`**.
2. Actívalo y añade la línea `http://<IP>:8080`.
3. **Relaunch** (o cierra Chrome del todo desde "recientes" y vuelve a abrirlo).
4. Abre `http://<IP>:8080` → **Conectar** → ChalkinSense.

> **iPhone/iOS**: Safari **no soporta Web Bluetooth**, así que desde un iPhone
> no se puede usar la web (haría falta una app nativa).

Alternativa desde el PC (script en Python, útil para CI/automatización):

```bash
pip install bleak
python3 scripts/test_ble.py 8   # conecta, mide 8 s de streaming y prueba comandos
```

### Comandos de control (desde la web o cualquier cliente BLE)

Escritos en la característica de control (ASCII):

| Comando | Descripción |
| :--- | :--- |
| `TARA` | Registra el valor actual como cero |
| `CAL <masa_kg>` | Calibra el factor de escala con una masa conocida |
| `GETCAL` | Devuelve `zero` y `scale` actuales |
| `STATS` | Métricas del pull en curso (peak, RFD, TUT, paquetes perdidos) |
| `RESET` | Reinicia el dispositivo |
| `SIM_PULL` | Dispara un pull sintético (solo sim) |
| `SIM_AUTO <0\|1>` | Activa/desactiva los pulls automáticos (solo sim) |

## 5. Arquitectura del firmware

```
src/main.cpp        orquestación (tareas y arranque)
include/source.h    interfaz "fuente de muestras" (real o simulada)
src/sim_source.cpp  señal sintética (pulls + ruido)  ← CHALKIN_SIM
src/ads1220.cpp     driver SPI + DRDY del ADC real   ← sin CHALKIN_SIM
include/ringbuffer.h buffer FIFO de muestras
src/signal.cpp      detección de pulls y métricas (peak, RFD, TUT)
src/calibration.cpp tara y escala persistentes en NVS (Preferences)
src/ble.cpp         servidor NimBLE (streaming + comandos)
include/config.h    pines, UUIDs, tasas, calibración por defecto
```

Pipeline de datos:

```
[Fuente: SIM | ADS1220] --raw--> [Calibración -> kg] --> [Métricas]
                                \--> [RingBuffer] --> [BLE batched -> notif]
```

La tarea `sampler` lee la fuente y empuja muestras; `loop()` drena el buffer y
envía notificaciones BLE cuando hay `SAMPLES_PER_BATCH` muestras o tras un
timeout de 25 ms.

## 6. Pines

| Señal | GPIO | Nota |
| :--- | :--- | :--- |
| SPI SCLK | 4 | |
| SPI MOSI | 3 | |
| SPI MISO | 2 | |
| ADS1220 CS | 5 | |
| ADS1220 DRDY | 6 | |

El mismo mapeo vale para la devkit (con cables dupont) y para la placa final.

## 7. Formato de datos BLE

Característica **fuerza** (NOTIFY). Frame batched, little-endian:

| Offset | Tamaño | Tipo | Descripción |
| :---: | :---: | :--- | :--- |
| 0 | 2 | `uint16` | Nº de secuencia del frame |
| 2 | 1 | `uint8` | Nº de muestras (`count`) |
| 3 | 8·count | `uint32` + `float` | Por muestra: `ts_ms` + fuerza en kg |

- Se envían `SAMPLES_PER_BATCH` (8) muestras por notificación para caber en el
  MTU negociado (mínimo 256). El cliente debe usar el `ts_ms` de cada muestra,
  no el momento de llegada.
- El `seq` permite al cliente detectar paquetes perdidos.

Característica **control**: READ/WRITE/WRITE_NR/NOTIFY. Los comandos se escriben
en ASCII terminados en `\n` y la respuesta llega como notificación.

## 8. Calibración

- Se guarda en NVS (namespace `chalkin`): `adc_zero` y `adc_scale`.
- En modo simulación la escala por defecto es 1000 raw/kg, así el valor que se
  ve es directamente kg.
- Proceso completo en [calibracion.md](calibracion.md).

## 9. Pasar al hardware real

Cuando tengas el ADS1220 (y luego la célula):

1. Conecta el breakout a los pines de la devkit según la tabla de pines.
2. Compila y flashea el entorno real: `pio run -e esp32-c3 -t upload`.
3. Calibra: con la célula sin carga, `TARA`; después `CAL <masa_kg>`.
4. El driver `ads1220.cpp` está escrito pero **pendiente de probar con
   hardware**: revisa la ganancia y referencia antes de confiar en los valores.

## 10. Problemas comunes

| Síntoma | Solución |
| :--- | :--- |
| `Permission denied: '/dev/ttyS0'` | PlatformIO eligió el puerto del PC: comprueba que la placa esté conectada (`ls /dev/ttyUSB*`) y el `upload_port` en `platformio.ini` (usa `/dev/chalkin`) |
| `No such file or directory: '/dev/ttyUSB0'` | La placa se re-enumeró en otro puerto. Con el enlace `/dev/chalkin` de udev instalado esto no ocurre |
| Web Bluetooth no disponible | Linux: activa `chrome://flags/#experimental-web-platform-features` y reinicia. Móvil Android: flag `Insecure origins treated as secure`. iOS no soporta Web Bluetooth |
| El PC deja de escanear (no ve nada, ni otros dispositivos) | El adaptador Bluetooth se cuelga: `sudo systemctl restart bluetooth`, o `sudo modprobe -r btusb && sudo modprobe btusb` |
| Web no encuentra el dispositivo | `rfkill unblock bluetooth`, recarga la página y pulsa Conectar |
| Se conecta pero no hay datos | Pulsa **Conectar** de nuevo (hay que suscribirse a notificaciones) |
| Errores de subida a la placa | Revisa el cable USB (usa uno de datos) |
