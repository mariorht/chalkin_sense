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

## 3. BOM (lista de materiales)

| Categoría | Componente / Descripción | Cant. | Enlace principal | Alternativa UE (nº de pieza) | Precio est. (€) |
| :--- | :--- | :---: | :--- | :--- | :---: |
| Mecánica | Célula de carga tipo "S" (S-Beam) 200 kg M8 | 1 | [AliExpress](https://es.aliexpress.com/w/wholesale-s-beam-load-cell-200kg.html) | — | 15.50 |
| Mecánica | Cáncamo de elevación hembra M8 (DIN 582) | 2 | [Amazon](https://www.amazon.es/s?k=cancamo+hembra+m8+din+582) | — | 5.80 |
| Electrónica | MCU ESP32-C3-MINI-1-N4 (SMD con antena) | 1 | [LCSC C2838502](https://www.lcsc.com/product-detail/C2838502.html) | `ESP32-C3-MINI-1-N4` | 2.30 |
| Electrónica | ADC 24-bit ADS1220IPWR (TSSOP-16, SPI, PGA) | 1 | [LCSC C48263](https://www.lcsc.com/product-detail/C48263.html) | `ADS1220IPWR` | 4.20 |
| Alimentación | Cargador LiPo TP4056 / MCP73831T-2ACI/OT (SOT-23-5) | 1 | [LCSC C424093](https://www.lcsc.com/product-detail/C424093.html) | `MCP73831T-2ACI/OT` | 0.80 |
| Alimentación | Regulador LDO AP2112K-3.3TRG1 (600 mA, SOT-23-5) | 1 | [LCSC C51118](https://www.lcsc.com/product-detail/C51118.html) | `AP2112K-3.3TRG1` | 0.40 |
| Alimentación | Conector USB-C 16 pines SMD (TYPE-C-31-M-12) | 1 | [LCSC C165948](https://www.lcsc.com/product-detail/C165948.html) | `TYPE-C-31-M-12` | 0.35 |
| Alimentación | Batería LiPo 3.7V 500 mAh (JST-PH 2.0 mm) | 1 | [Amazon](https://www.amazon.es/s?k=bateria+lipo+3.7v+500mah+jst) | — | 4.50 |
| PCB & Pasivos | Fabricación de PCB (lote 5 uds. JLCPCB) | 1 | [JLCPCB](https://jlcpcb.com/) | — | 5.00 |
| PCB & Pasivos | Componentes SMD pasivos (R, C 0805, LEDs, switch) | 1 | [LCSC](https://www.lcsc.com/) | — | 2.50 |
| Carcasa | Impresión 3D de carcasa lateral (PETG/PLA) | 1 | Impresión propia | — | 1.00 |
| **TOTAL** | | | | | **~42.35** |

#### Cómo comprar en la UE

- **LCSC** es la opción más económica, pero aplica control anti-bot por IP: si devuelve *error 500*, prueba desde otra red, VPN o incógnito.
- **Alternativa UE:** busca el nº de pieza indicado en la columna *Alternativa UE* en [Mouser](https://www.mouser.es/c/?q=ADS1220IPWR), [DigiKey](https://www.digikey.es/es/products/result?keywords=ADS1220IPWR), [Farnell](https://es.farnell.com/search?st=ADS1220IPWR) o [TME](https://www.tme.eu/es/katalog/search/?q=ADS1220IPWR) (sustituye el código de la URL por el del componente).

> **Nota de verificación de enlaces (01/08/2026):** los enlaces de LCSC son directos a ficha de producto y responden correctamente desde un servidor fuera de España; **Mouser, DigiKey, Farnell, TME y AliExpress bloquean la verificación automática** (CAPTCHA/anti-bot), por lo que no pueden comprobarse programáticamente. Se recomienda abrirlos en un navegador normal.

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
