# Cargar con source desde la raíz: source herramientas/activar.sh 1
PRACTICA_RAIZ="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PRACTICA_GRUPO="${1:-1}"
if ! [[ "$PRACTICA_GRUPO" =~ ^([1-9]|1[0-9]|20)$ ]]; then
  echo 'Use un número de grupo entre 1 y 20.'
  return 1
fi
if [[ -z "${ROS_DISTRO:-}" ]]; then
  if [[ -f /opt/ros/humble/setup.bash ]]; then
    source /opt/ros/humble/setup.bash
  elif [[ -f /opt/ros/jazzy/setup.bash ]]; then
    source /opt/ros/jazzy/setup.bash
  else
    echo 'Cargue la distribución ROS 2 del laboratorio.'
    return 1
  fi
fi
if [[ ! -f "$PRACTICA_RAIZ/.venv/bin/activate" ]]; then
  echo 'Falta .venv: el responsable debe ejecutar preparar_entorno.sh antes de clase.'
  return 1
fi
source "$PRACTICA_RAIZ/.venv/bin/activate"
export ROS_DOMAIN_ID="$((40 + PRACTICA_GRUPO))"
cd "$PRACTICA_RAIZ"
printf 'Grupo %s | ROS_DOMAIN_ID=%s | ROS=%s\n' "$PRACTICA_GRUPO" "$ROS_DOMAIN_ID" "$ROS_DISTRO"
