#!/usr/bin/env bash
# Interfaz y simulación únicamente. No conecta con el myCobot físico.
set -eo pipefail
ROOT="$(cd -- "$(dirname -- "$0")" && pwd)"
cd "$ROOT"
source /opt/ros/humble/setup.bash
if [[ -f "$ROOT/.venv/bin/activate" ]]; then
 source "$ROOT/.venv/bin/activate"
elif [[ -f "$HOME/ia/practica_ia_mycobot280/.venv/bin/activate" ]]; then
 source "$HOME/ia/practica_ia_mycobot280/.venv/bin/activate"
else
 echo 'Prepara primero el entorno de la práctica con scikit-learn 1.5.2. Consulta LEEME_PRIMERO.md.'
 exit 1
fi
export ROS_DOMAIN_ID=41
export GAZEBO_MASTER_URI=http://127.0.0.1:11365
NODES="$(timeout -k 2 5 ros2 node list 2>/dev/null || true)"
if grep -q '^/orquestador_cartones$' <<< "$NODES"; then
 echo 'El simulador ya está activo. Abriendo otra vista de la interfaz.'
 exec python interactivo/interfaz.py "$@"
fi
if grep -q '/controller_manager' <<< "$NODES"; then
 echo 'Hay otra escena en el grupo 1. Ciérrala antes de iniciar esta variante.'
 exit 1
fi
mkdir -p evidencias/pick_place/logs
cmake -S plugin -B plugin/build > evidencias/pick_place/logs/cmake.log 2>&1
cmake --build plugin/build -j2 > evidencias/pick_place/logs/compilar.log 2>&1
ros2 launch ./simulacion/pick_place.launch.py > evidencias/pick_place/logs/escena.log 2>&1 & SCENE=$!
CLASSIFIER='';EXECUTOR=''
trap 'kill -INT "$SCENE" ${CLASSIFIER:-} ${EXECUTOR:-} 2>/dev/null || true' EXIT
READY=0
for i in $(seq 1 25); do
 timeout -k 2 5 ros2 control list_controllers > evidencias/pick_place/logs/controladores.txt 2>&1 || true
 grep -Eq 'gripper_trajectory_controller.*active' evidencias/pick_place/logs/controladores.txt && { READY=1; break; }
 grep -q 'process has died' evidencias/pick_place/logs/escena.log && break
 sleep 2
done
if [[ "$READY" != 1 ]]; then echo 'Gazebo no quedó listo. Consulta evidencias/pick_place/logs/escena.log.';exit 1;fi
python -u ros2/nodo_clasificador.py > evidencias/pick_place/logs/clasificador.log 2>&1 & CLASSIFIER=$!
python -u interactivo/orquestador.py > evidencias/pick_place/logs/orquestador.log 2>&1 & EXECUTOR=$!
sleep 3
python interactivo/interfaz.py "$@"
