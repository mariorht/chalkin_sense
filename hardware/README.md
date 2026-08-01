# Hardware — Chalkin Sense

Diseño de hardware abierto (CERN-OHL-S-2.0) del dinamómetro BLE.

## Contenido

```
hardware/
├── kicad/            # Proyecto KiCad: esquemático y PCB de 2 capas
│   ├── chalkin_sense.kicad_pro
│   ├── chalkin_sense.kicad_sch
│   └── chalkin_sense.kicad_pcb
└── mechanical/       # Carcasa lateral y piezas impresas en 3D (STL / STEP)
```

> Estado: el proyecto KiCad está por crear. Ver requisitos de diseño a continuación.

## Requisitos de diseño (resumen)

Estas pautas son críticas para no degradar la señal analógica de milivoltios de la célula de carga:

1. **Separación de planos de masa**: zona digital (ESP32-C3, USB-C, TP4056) y analógica (ADS1220, conector de célula, filtrado). Unión AGND/DGND en un único punto (star ground) bajo el ADS1220.
2. **Filtrado RC en la entrada del ADC**:
   - `R = 1 kΩ` en serie en cada línea (IN+, IN−).
   - `100 nF` diferencial entre IN+ e IN−.
   - `10 nF` modo común de cada línea a AGND.
3. **Plano de referencia ratiométrica**: alimentar el puente de la célula con `AVDD` del ADS1220.
4. **Antena del ESP32-C3-MINI-1**: sobresaliendo del plano de masa, sin cobre ni pistas debajo en ninguna capa.

Ver [docs/especificacion.md](../docs/especificacion.md) para la especificación completa y BOM.

## Herramientas

- [KiCad 8+](https://www.kicad.org/)
- Impresión 3D: slicer compatible con STL (carcasa en PETG/PLA)

## Subir diseño de PCB

Para contribuir un esquemático/layout: exportar también los **PDF de fabricación** (Gerbers, BOM, positions) y los **símbolos/footprints** usados.
