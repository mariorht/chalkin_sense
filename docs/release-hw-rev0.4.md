# Release hardware rev 0.4 — Chalkin Sense

Placa validada en banco el 2026-09-06. Tag: `hw-rev0.4`.

## Qué cambia respecto a rev 0.3

- **Corregido el cruce USB_D+/USB_D− hacia el DevKit (U4).**
  Ahora `/USB_D+` (J1.A6/B6) llega a `U4.17` = GPIO19 = D+,
  y `/USB_D−` (J1.A7/B7) llega a `U4.18` = GPIO18 = D−.
  Ya **no hace falta el hilo de cruce** que necesitaba la rev 0.3.

## Validado en hardware (rev 0.3 + hilo ≡ cobre rev 0.4)

- El USB-C enumera en Linux como `USB JTAG/serial debug unit` (Espressif) → `/dev/ttyACM*`.
- Consola del firmware visible por el USB-C nativo y por el micro-USB del DevKit a la vez.
- **Flasheo completo por el USB-C** con `pio run -e esp32-c3-usb -t upload` (reset a download automático).
- R1/R2 = 5,05 kΩ a GND; VBUS = 5 V; sin cortos VBUS-GND ni D+/D−.
- DRC limpio salvo 1 aviso benigno (`lib_footprint_mismatch` en SW1);
  ERC limpio salvo 2 avisos benignos (`lib_symbol_mismatch` en J1 y SW1:
  símbolos retocados localmente a propósito).

## Pedir la PCB pelada en JLCPCB

1. Subir `ChalkinSense_rev04_JLCPCB.zip`
   (`hardware/kicad/chalkin_sense/output/jlcpcb/`) tal cual al formulario de JLCPCB.
   El ZIP contiene: `F_Cu`, `B_Cu`, `F_Mask`, `B_Mask`, `F_Silkscreen`,
   `B_Silkscreen`, `Edge_Cuts`, taladros Excellon, `bom.csv` y `position.csv`.
2. Parámetros: PCB de **2 capas, 90 × 60 mm**, valores estándar
   (1,6 mm, 1 oz, HASL sin plomo). Color de máscara a elegir.
3. El resto de `bom.csv`/`position.csv` es informativo (montaje manual).

## Montaje manual

- SMD: J1 (USB-C QTWT), R1/R2 (5,1 kΩ), U1 (TP4056), U2 (ADS1220),
  U3 (AP2112K-3.3), Q1, D1–D3, C1–C7, R3–R10, SW1. Guía de compra: `docs/compras.md`.
- THT: zócalos hembra 2,54 mm para el DevKit, J2 (batería JST-PH), X1 (borna célula).
- DevKit válido: ESP32-C3-DevKitM-1 o clon compatible con GPIO18/19 en su sitio
  (verificado con un clon con CP2102; la serigrafía 18/19 coincidía con los GPIO reales).

## Firmware recomendado

`v0.2.1-usb` (consola dual UART0 + USB nativo). Flasheo inicial por el micro-USB
del DevKit (`pio run -e esp32-c3 -t upload`); a partir de ahí también por USB-C
(`pio run -e esp32-c3-usb -t upload`). El número `ttyACM*` varía entre conexiones;
usar `/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_*-if00`.

## Archivos de esta release

- `hardware/kicad/chalkin_sense/output/jlcpcb/ChalkinSense_rev04_JLCPCB.zip` — fabricación.
- `hardware/kicad/chalkin_sense/output/docs/schematic.pdf` — esquema.
- `hardware/kicad/chalkin_sense/output/docs/pcb_top.pdf`,
  `pcb_bottom.pdf`, `pcb_top_assembly.pdf`, `pcb_bottom_assembly.pdf`.
- `hardware/kicad/chalkin_sense/output/step/chalkin_sense.step` — modelo 3D.
- `hardware/kicad/chalkin_sense/output/images/render_top.png`,
  `render_bottom.png` — renders (el iso de `imgs/pcb/` es de rev 0.3, sin cambios visibles).
- `hardware/kicad/export_release.sh` — regenera todo lo anterior con kicad-cli 9.
