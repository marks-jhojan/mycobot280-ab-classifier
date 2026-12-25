#!/usr/bin/env bash
# Ejecutar antes de clase, en Ubuntu con ROS 2 ya instalado.
set -euo pipefail
PRACTICA_RAIZ="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PRACTICA_RAIZ"
if [[ -z "${ROS_DISTRO:-}" ]]; then
  echo 'Primero cargue ROS 2: source /opt/ros/humble/setup.bash (o jazzy).'
  exit 1
fi
/usr/bin/python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m ipykernel install --user --name practica-ia --display-name 'Practica IA'
printf '%s\n' 'Entorno preparado. En cada terminal: source herramientas/activar.sh NUMERO_GRUPO'
