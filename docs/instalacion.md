# Guía de instalación

Software necesario para trabajar en el proyecto **Chalkin Sense**: KiCad para el diseño de PCB, el MCP de KiCad para opencode, y PlatformIO para el firmware.

## Requisitos del sistema

- **Linux** (Pop!_OS / Ubuntu 22.04, probado)
- Usuario con permisos `sudo`
- ~4 GB de espacio libre en disco (KiCad ocupa ~2 GB)

---

## 1. KiCad 9 (diseño de PCB)

KiCad es el software EDA donde se dibuja el esquemático y el layout de la PCB. Necesitamos **v9.0 o superior** porque el MCP lo requiere (en apt de Ubuntu 22.04 solo hay la 6.0.2, demasiado vieja).

### Instalación automática (recomendada)

En el repositorio hay un script que hace todo: añade el PPA oficial, instala KiCad, `kicad-cli` y `python3-venv`.

```bash
sudo bash scripts/install_kicad_ppa.sh
```

El script:

1. Añade el PPA oficial `ppa:kicad/kicad-9.0-releases`.
2. `apt-get update`.
3. Instala `kicad` y `python3-venv`.
4. Verifica `kicad --version` y `kicad-cli version`.

### Instalación manual (alternativa)

```bash
sudo add-apt-repository -y ppa:kicad/kicad-9.0-releases
sudo apt-get update
sudo apt-get install -y kicad python3.10-venv
```

### Verificación

```bash
kicad --version
kicad-cli version
```

Debe mostrar una versión `9.x` o superior.

> **Nota:** KiCad se instala con `sudo`. Es normal que la instalación tarde unos minutos.

---

## 2. MCP de KiCad para opencode

El servidor MCP de KiCad permite que opencode analice esquemáticos, ejecute ERC/DRC, genere netlists, etc. Se usa el proyecto [Seeed-Studio/kicad-mcp-server](https://github.com/Seeed-Studio/kicad-mcp-server) (Python, en PyPI como `kicad-mcp-server`).

### 2.1 Instalar el paquete en un entorno virtual

Se recomienda un entorno virtual dedicado para no tocar el Python del sistema.

```bash
# Requiere python3-venv (lo instala el script de KiCad)
python3 -m venv --system-site-packages ~/.venvs/kicad-mcp
~/.venvs/kicad-mcp/bin/pip install --upgrade pip
~/.venvs/kicad-mcp/bin/pip install kicad-mcp-server
```

> **`--system-site-packages` es importante:** el paquete `kicad` de apt instala los bindings `pcbnew` en el Python del sistema (`/usr/lib/python3/dist-packages/pcbnew.py`). Con esta opción el MCP ve `pcbnew` y tiene análisis de PCB completo. Sin ella, el MCP solo funciona en "modo texto" (menos preciso).

### 2.2 Verificar la instalación

```bash
~/.venvs/kicad-mcp/bin/python -c "import kicad_mcp_server; print('MCP KiCad OK')"
~/.venvs/kicad-mcp/bin/python -c "import pcbnew; print('pcbnew OK', pcbnew.GetBuildVersion())"
```

La salida correcta al arrancar el MCP debe incluir `pcbnew API: available`.

### 2.3 Configurar el MCP en opencode

Añade el bloque `mcp` a tu configuración de opencode (global en `~/.config/opencode/opencode.json` o del proyecto en `./opencode.json`):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "kicad": {
      "type": "local",
      "command": ["/home/TU_USUARIO/.venvs/kicad-mcp/bin/python", "-m", "kicad_mcp_server"],
      "enabled": true,
      "environment": {
        "KICAD_MCP_PROJECTS_BASE": "/home/TU_USUARIO/proyectos",
        "KICAD_MCP_TASKS_DIR": "/home/TU_USUARIO/proyectos/.kicad-mcp-tasks"
      }
    }
  }
}
```

Ajusta `/home/TU_USUARIO/` a tu ruta real.

#### Variables de entorno del MCP

| Variable | Por defecto | Descripción |
| :--- | :--- | :--- |
| `KICAD_MCP_PROJECTS_BASE` | `/root/pcb/projects` | Directorio donde buscar proyectos KiCad |
| `KICAD_MCP_TASKS_DIR` | `/root/pcb/tasks` | Directorio de tareas (autoroute, etc.) |
| `KICAD_MCP_KICAD_CLI` | `kicad-cli` | Ruta al ejecutable `kicad-cli` |
| `KICAD_MCP_FREEROUTING_JAR` | `/opt/freerouting.jar` | JAR de FreeRouting (opcional) |
| `KICAD_MCP_DEFAULT_TIMEOUT` | `300` | Timeout de herramientas (seg) |
| `KICAD_MCP_AUTOROUTE_TIMEOUT` | `600` | Timeout de autoroute (seg) |

> **Importante:** tras editar la configuración hay que **cerrar y reiniciar opencode** para que cargue el MCP.

### 2.4 Funcionamiento

- Con **solo** este paquete: análisis básico (footprints, nets, ERC/DRC vía `kicad-cli`).
- Con los bindings `pcbnew` (vía `--system-site-packages`): análisis avanzado (longitudes de pista, integridad de señal, potencia) y rendimiento 3D.
- La config del venv usa `--system-site-packages`, así que el análisis avanzado está activo en cuanto KiCad está instalado.

### 2.5 Comprobación desde opencode

Una vez reiniciado, preguntar:

> "¿Qué herramientas de KiCad hay disponibles?"

Deberían listarse ~23 herramientas (`list_projects`, `run_drc`, `run_erc`, `list_schematic_components`, `generate_netlist`, etc.).

---

## 3. PlatformIO (firmware)

El firmware del ESP32-C3 se compila con PlatformIO + Arduino.

### Instalar el core

```bash
pip3 install --user platformio
export PATH="$PATH:$HOME/.local/bin"   # añadir a ~/.bashrc
pio --version
```

### Compilar el firmware

```bash
cd firmware
pio run
```

> Alternativa: extensión [PlatformIO IDE](https://platformio.org/install/ide) para VS Code.

---

## Resumen de paquetes

| Software | Para qué | Cómo | Estado |
| :--- | :--- | :--- | :--- |
| KiCad 9 | Esquemático + PCB | `sudo bash scripts/install_kicad_ppa.sh` | Obligatorio |
| python3-venv | Entorno del MCP | (incluido en el script de KiCad) | Obligatorio |
| kicad-mcp-server | MCP de KiCad para opencode | `pip install kicad-mcp-server` | Obligatorio |
| PlatformIO | Compilar firmware ESP32-C3 | `pip install platformio` | Para firmware |
| KiCad Python (pcbnew) | Análisis avanzado del MCP | Paquete `kicad-python` de KiCad | Opcional |
