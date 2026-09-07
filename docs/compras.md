# BOM y guía de compra

## Electrónica — LCSC

### Circuitos integrados

| LCSC | MPN | Package | Función | Cant |
| :--- | :--- | :--- | :--- | ---: |
| C48263 | ADS1220IPWR | TSSOP-16 | ADC SPI 24 bits | 1 |
| C23380830 | AP2112K-3.3TRG1 | SOT-23-5 | LDO 3.3V | 1 |
| C725790 | TP4056 | ESOP-8 | Cargador Li-ion 1A | 1 |
| C15127 | AO3401A | SOT-23 | MOSFET canal-P (power path) | 2 |
| C2838502 | ESP32-C3-MINI-1-N4 | Módulo SMD 13.2×16.6 | MCU WiFi/BLE (U4) | 1 |

### Conector USB-C (mini: J1)

| LCSC | MPN | Package | Cant |
| :--- | :--- | :--- | ---: |
| C165948 | HRO TYPE-C-31-M-12 | SMD 16P | 1 |

> rev 0.4 usaba C5187472 (QTWT). Para la mini se pide **C165948**.

### Conectores SMD (mini: J2 batería, X1 célula)

| LCSC | MPN | Package | Cant |
| :--- | :--- | :--- | ---: |
| C3029440 | JST-PH 2.0mm 2P wafer | SMD | 1 |
| C18077874 | XH 4P clon | SMD 2.50mm | 1 |

### Pulsadores (mini: SW2 BOOT, SW3 EN)

| LCSC | MPN | Package | Cant |
| :--- | :--- | :--- | ---: |
| C318884 | TS-1187A | SMD 4P | 2 |

### Interruptor encendido

| LCSC | MPN | Package | Cant |
| :--- | :--- | :--- | ---: |
| C431540 | MSK12C02 (SHOU HAN) | SMD 8×2.8mm | 1 |

### Diodo

| LCSC | MPN | Package | Cant |
| :--- | :--- | :--- | ---: |
| C8598 | B5819W SL | SOD-123 | 1 |

### Protección ESD USB (D4)

| LCSC | MPN | Package | Función | Cant |
| :--- | :--- | :--- | :--- | ---: |
| C7519 | USBLC6-2SC6 (ST) | SOT-23-6L | Array TVS 2 líneas + VBUS para D+/D- (extended) | 1 |

### Pasivos

| LCSC | Valor | Package | Cant usada | Cant recomendada |
| :--- | :--- | :--- | ---: | ---: |
| C28323 | 1uF | 0805 | 3 | 10 |
| C161362 | 100nF 6.3V X5R (Murata GRM022) | 01005 | 2 | 20 |
| C913610 | 10nF (Murata GRM022) | 01005 | 2 | 20 |
| C440198 | 10uF | 0805 | 2 | 5 |
| C27834 | 5.1kΩ | 0805 | 2 | 10 |
| C17513 | 1kΩ | 0805 | 5 | 10 |
| C17604 | 2kΩ | 0805 | 1 | 10 |
| C17414 | 10kΩ | 0805 | 5 | 10 |

### LEDs

| LCSC | Color | Package | Posición | Función | Cant |
| :--- | :--- | :--- | :--- | :--- | ---: |
| C98222 | Azul 468nm (Lite-On) | 0805 | D2 (mini) | **Cargando** (CHRG del TP4056, activo en bajo) | 1 |
| C94868 | Rojo 639nm (Lite-On) | 0805 | D3 (mini) | Carga completa (STDBY del TP4056, activo en bajo) | 1 |
| C2296 | Amarillo ~590nm | 0805 | D5 (mini) | **Power 3.3V** (siempre encendido con LDO, ~1.3mA con 1k) | 1 |

> **Nota de montaje (rev 0.3):** en lugar del rojo habitual, se montó el LED azul en D1. Por tanto, **azul encendido = cargando** y **rojo encendido = carga completa**. Si se monta según BOM original (rojo en D1), los colores se invierten.

### Conectores THT (solo rev 0.4, la mini no los usa)

| LCSC | Componente | Cant |
| :--- | :--- | ---: |
| C51940125 | Header macho 1x2P P=2mm (batería JST PH) | 1 |
| C3037697 | Borna de cable 1x4P P=5mm (célula de carga) | 1 |

## Mecánica — AliExpress / cualquier marketplace

| Artículo | Notas |
| :--- | :--- |
| Célula de carga tipo S **YZC-516C 300KG** | Con cable de 4 hilos (rojo/negro/verde/blanco) |
| ESP32-C3-DevKitM-1 | Soldado, para insertar en headers de la placa |
| Batería LiPo 1S 3.7V 500-1000mAh con conector JST-PH 2.0mm | Verificar polaridad del conector |
| Headers hembra 2.54mm (2×15 pines) | Para zócalo del devkit |

## Renders de la PCB rev 0.4

| Vista | Imagen |
| :--- | :--- |
| Superior | ![Top](../imgs/pcb/pcb_top.png) |
| Inferior | ![Bottom](../imgs/pcb/pcb_bottom.png) |
| Isométrica | ![Iso](../imgs/pcb/pcb_iso.png) |

Modelo STEP 3D: `hardware/kicad/chalkin_sense/output/step/chalkin_sense.step`

## Renders de la Mini rev 1.0

| Vista | Imagen |
| :--- | :--- |
| Superior | ![Top](../imgs/pcb/mini_top.png) |
| Inferior | ![Bottom](../imgs/pcb/mini_bottom.png) |
| Isométrica | ![Iso](../imgs/pcb/mini_iso.png) |

Modelo STEP 3D: `hardware/kicad/chalkin_sense_mini/output/3d/pcb.step`
