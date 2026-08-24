# Registro de compras y BOM

Registro de componentes comprados para el Chalkin Sense y lista de pendientes para la rev 0.3.

## Pedido LCSC (WM2608020176)

| LCSC | MPN | Fabricante | Package | Descripción | Cant |
| :--- | :--- | :--- | :--- | :--- | ---: |
| C28323 | CL21B105KBFNNNE | Samsung Electro-Mechanics | 0805 | Condensador cerámico 1uF ±10% 50V X7R | 20 |
| C15195 | CL05B103KB5NNNC | Samsung Electro-Mechanics | 0402 | Condensador cerámico 10nF ±10% 50V X7R | 100 |
| C1525 | CL05B104KO5NNNC | Samsung Electro-Mechanics | 0402 | Condensador cerámico 100nF ±10% 16V X7R | 100 |
| C440198 | GRM21BR61H106KE43L | muRata | 0805 | Condensador cerámico 10uF ±10% 50V X5R | 5 |
| C84256 | NCD0805R1 | NationStar | 0805 | LED rojo 630nm | 50 |
| C84259 | NCD0805B2 | NationStar | 0805 | LED azul 465nm | 20 |
| C27834 | 0805W8F5101T5E | UNI-ROYAL | 0805 | Resistencia 5.1kΩ ±1% | 100 |
| C17513 | 0805W8F1001T5E | UNI-ROYAL | 0805 | Resistencia 1kΩ ±1% | 100 |
| C17604 | 0805W8F2001T5E | UNI-ROYAL | 0805 | Resistencia 2kΩ ±1% | 100 |
| C17414 | 0805W8F1002T5E | UNI-ROYAL | 0805 | Resistencia 10kΩ ±1% | 100 |
| C48263 | ADS1220IPWR | TI | TSSOP-16 | ADC SPI 24 bits | 3 |
| C23380830 | AP2112K-3.3TRG1 | TECH PUBLIC | SOT-23-5 | LDO 3.3V | 5 |
| C51940125 | XY-B2B-PH-K-S | XYECONN | THT P=2mm | Header macho 1x2P (JST PH compatible) | 50 |
| C3037697 | DG301-5.0-04P | DEGSON | THT P=5mm | Borna de cable 1x4P | 5 |
| C725790 | TP4056 | UMW | ESOP-8 | Cargador Li-ion 1A | 5 |
| C5187472 | TYPE-C 16P QTWT | SHOU HAN | SMD | Conector USB-C 16 posiciones | 5 |

## Pedidos AliExpress (ago 2026)

| Tienda | Artículo | Ref. pedido | Cant | Total |
| :--- | :--- | :--- | :--- | ---: |
| stemedu | Célula de carga tipo S YZC-516C **300KG** | 3075167858945088 | 1 | 32,83 € |
| CHANZON | Headers hembra 2.54mm dorados, 15 pines | 3075167858965088 | 10 uds | 7,50 € |
| Flybee | Batería LiPo 1S 3.7V 1000mAh con conector JST | 3075167858985088 | 2 uds | 8,45 € |
| Shop1104077326 | ESP32-C3-DevKitM-1 soldado | 3075167859005088 | 2 uds | ~16 € |

## Pendientes de comprar para la rev 0.3 (load sharing)

| LCSC | MPN | Package | Función | Cant | Precio aprox |
| :--- | :--- | :--- | :--- | ---: | ---: |
| **C15127** | AO3401A | SOT-23 | MOSFET canal-P (power path) | 3 | ~0,10 €/ud |
| **C8598** | 1N5819W | SOD-123 | Diodo Schottky 40V 1A (USB→sistema) | 5 | ~0,03 €/ud |
| — | Resistencia 100k 0805 *(opcional)* | 0805 | Pull-down puerta MOSFET | 10 | ~0,01 €/ud |

> La resistencia de puerta puede sustituirse por una de 10kΩ ya en stock (C17414).

## Cambios de diseño que incorporan (rev 0.3)

1. **Power path**: con USB presente, el sistema se alimenta por el diodo desde 5V y el MOSFET desconecta la batería → permite funcionar **sin batería montada** y carga limpia.
2. **Interruptor MSK12C02 (C431540)** entre nodo SYS y el LDO: apagado real del sistema manteniendo la carga.
3. Nuevas redes: `/VBAT` (batería+cargador+MOSFET.S) → `/VSYS` (MOSFET.D + diodo.K + SW1) → `/VBAT_SW` (SW2 + LDO).
