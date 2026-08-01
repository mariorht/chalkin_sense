#!/usr/bin/env bash
# Instala KiCad 9.x desde el PPA oficial (Ubuntu 22.04 / Pop!_OS 22.04)
# Ejecutar con: sudo bash install_kicad_ppa.sh

set -euo pipefail

echo "==> Añadiendo PPA oficial de KiCad 9.0..."
add-apt-repository -y ppa:kicad/kicad-9.0-releases

echo "==> Actualizando lista de paquetes..."
apt-get update

echo "==> Instalando KiCad + python3-venv (necesario para el MCP)..."
DEBIAN_FRONTEND=noninteractive apt-get install -y kicad python3.10-venv

echo "==> Verificando..."
kicad --version || true
kicad-cli version || true
python3 -c "import kicad" 2>/dev/null && echo "bindings python kicad OK" || echo "AVISO: no hay bindings python kicad (análisis PCB limitado en el MCP)"

echo "==> KiCad instalado correctamente."
