# BOM y guía de compra

## Electrónica — LCSC

### Circuitos integrados

| LCSC | MPN | Package | Función | Cant |
| :--- | :--- | :--- | :--- | ---: |
| C48263 | ADS1220IPWR | TSSOP-16 | ADC SPI 24 bits | 1 |
| C23380830 | AP2112K-3.3TRG1 | SOT-23-5 | LDO 3.3V | 1 |
| C725790 | TP4056 | ESOP-8 | Cargador Li-ion 1A | 1 |
| C15127 | AO3401A | SOT-23 | MOSFET canal-P (power path) | 1 |

### Conector USB-C

| LCSC | MPN | Package | Cant |
| :--- | :--- | :--- | ---: |
| C5187472 | TYPE-C 16P QTWT (SHOU HAN) | SMD | 1 |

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
| C28323 | 1uF | 0805 | 1 | 10 |
| C1525 | 100nF | 0402 | 2 | 20 |
| C15195 | 10nF | 0402 | 2 | 20 |
| C440198 | 10uF | 0805 | 2 | 5 |
| C27834 | 5.1kΩ | 0805 | 2 | 10 |
| C17513 | 1kΩ | 0805 | 5 | 10 |
| C17604 | 2kΩ | 0805 | 1 | 10 |
| C17414 | 10kΩ | 0805 | 2 | 10 |

### LEDs

| LCSC | Color | Package | Posición | Función | Cant |
| :--- | :--- | :--- | :--- | :--- | ---: |
| C84259 | Azul 465nm | 0805 | D1 | **Cargando** (CHRG del TP4056, activo en bajo) | 1 |
| C84256 | Rojo 630nm | 0805 | D2 | Carga completa (STDBY del TP4056, activo en bajo) | 1 |
| C2296 | Amarillo ~590nm | 0805 | D5 (mini) | **Power 3.3V** (siempre encendido con LDO, ~1.3mA con 1k) | 1 |

> **Nota de montaje (rev 0.3):** en lugar del rojo habitual, se montó el LED azul en D1. Por tanto, **azul encendido = cargando** y **rojo encendido = carga completa**. Si se monta según BOM original (rojo en D1), los colores se invierten.

### Conectores THT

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
