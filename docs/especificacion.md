# Especificación técnica

> Versión consolidada de la especificación del dinamómetro BLE.

## 1. Visión general

Dinamómetro de alta precisión y muestreo rápido (100–200 Hz) para escalada que mide:

- **Fuerza máxima (Peak Force)** en kg / N.
- **RFD** en los primeros 100–200 ms.
- **TUT** y perfiles de fatiga en suspensiones.

Toda la electrónica se integra en una **PCB custom de 2 capas** adosada al lateral de una célula de carga tipo "S", enviando datos vía **BLE** a smartphone o navegador (Web Bluetooth).

## 2. Arquitectura

```
[ Célula de Carga Tipo S (200 kg) ]
                 │ (mV/V diferencial)
                 ▼
     [ Filtro RC Pasa-Bajo ]
                 │
                 ▼
 [ ADC 24-bits ADS1220 (SPI) ] ─── VREF limpia (REF3333 / LDO)
                 │ (SPI + DRDY)
                 ▼
   [ ESP32-C3-MINI-1 ] ────► BLE / App (100–200 SPS)
                 │
  ┌──────────────┼──────────────┐
[ USB-C (TP4056) ] [ LiPo 3.7V ] [ LDO AP2112K-3.3 ]
```


## 4. Pautas de diseño de PCB (KiCad)

1. **Separación de planos de masa** (digital/analógico) con star ground bajo el ADS1220.
2. **Filtro RC diferencial** antes de `AIN0`/`AIN1`: 1 kΩ en serie por línea, 100 nF diferencial, 10 nF modo común.
3. **Configuración ratiométrica**: alimentar la célula con `AVDD`.
4. **Antena del ESP32**: fuera del plano de masa, sin cobre debajo en ninguna capa.

## 5. Firmware

- **Entorno:** PlatformIO + Arduino (ESP32-C3).
- **Muestreo:** ADS1220 en modo continuo a 175 o 330 SPS.
- **DRDY:** pin de interrupción GPIO para leer cada muestra sin perder ciclos.
- **BLE:** servicio de fuerza, característica de notificación (streaming 100–200 Hz) y característica de control (tara + calibración).

## 6. Calibración

Ver [calibracion.md](calibracion.md).

## BOM

Ver [compras.md](compras.md) para el BOM completo.
