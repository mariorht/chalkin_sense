# Contribuyendo a Chalkin Sense

¡Gracias por querer contribuir! Este es un proyecto open source / open hardware y toda ayuda es bienvenida: firmware, diseño de PCB, carcasa 3D, documentación, tests o ideas.

## Índice

- [Código de conducta](#código-de-conducta)
- [Cómo empezar](#cómo-empezar)
- [Cómo contribuir](#cómo-contribuir)
- [Estándares de calidad](#estándares-de-calidad)
- [Licencias](#licencias)

## Código de conducta

Sé respetuoso e inclusivo. Cualquier comportamiento abusivo, discriminatorio o de acoso no será tolerado.

## Cómo empezar

1. Instala el entorno de desarrollo: consulta [docs/instalacion.md](docs/instalacion.md).
2. Haz un *fork* del repositorio.
3. Crea una rama descriptiva: `git checkout -b feat/nombre-corto` o `fix/descripcion`.
4. Realiza tus cambios.
5. Comprueba que el firmware compila (ver [Estándares](#estándares-de-calidad)).
6. Abre un Pull Request describiendo qué cambia y por qué.

## Cómo contribuir

### Firmware (`firmware/`)

- Compila con PlatformIO: `pio run` desde `firmware/`.
- Mantén el formato del código existente.
- Añade tests si modificas lógica (cálculos, calibración, formato de datos).

### Hardware (`hardware/`)

- PCB en KiCad: esquemático y layout de 2 capas siguiendo [docs/especificacion.md](docs/especificacion.md).
- Mecánica: exporta STL/STEP y aporta el archivo editable de origen.
- Documenta cualquier decisión de diseño en el PR.

### Documentación (`docs/`, `README.md`)

- En español, tono claro y conciso.
- Actualiza la tabla de contenidos si añades documentos.

## Estándares de calidad

- El firmware debe compilar sin errores: `pio run` en `firmware/`.
- No se aceptan cambios que rompan la calibración o el protocolo BLE sin actualizar `docs/protocolo-ble.md`.
- Las contribuciones de hardware deben incluir las pautas de layout (star ground, filtrado RC, antena).

## Licencias

Al contribuir aceptas que tu trabajo se distribuye bajo las licencias del proyecto:

- **Firmware/software**: [GPL-3.0](LICENSE)
- **Hardware**: [CERN-OHL-S-2.0](LICENSE-HARDWARE)
- **Documentación**: bajo las mismas licencias que el componente al que se refiere.
