# Aporte del Bloque I - Grupo 1

Jhojan Vicente Jiménez Armijos y Cristian Emmanuel Lara Chacón.

## Entregables

- cuadernos/01_entrenamiento.ipynb: cuaderno ejecutado con las cinco tareas.
- actividad.py y carpetas de código: predicción, nodos ROS 2, interfaz y simulación.
- modelos/modelo.joblib: Pipeline entrenado (StandardScaler + LogisticRegression).
- modelos/metricas_test.json y matriz_confusion.png: evaluación de Test.
- evidencias/registro_pruebas.csv: diez pruebas nuevas, realizadas en simulación.
- evidencias/Informe_Breve_Grupo_1.pdf: informe breve con capturas y explicación.
- evidencias/video/Demostracion_Grupo_1_Gripper.mp4: demostración breve A/B, sin voz.
- evidencias/pick_place/interfaz_demostracion.mp4: registro completo de la interfaz.
- evidencias/Interfaz_Resultados.png, metricas_integracion.json y registros de
  eventos, trayectorias y controles: evidencia de los resultados de simulación.

datos/ contiene el conjunto original y los diez casos nuevos. Las observaciones
son sintéticas. El modelo permanece congelado tras evaluar Test.

## Abrir la interfaz de simulación

Extraer en el disco local de Ubuntu. Se requiere Ubuntu 22.04, ROS 2 Humble,
Gazebo Classic 11, gazebo_ros, gazebo_ros2_control, ros2_controllers,
robot_state_publisher, CMake, g++, cabeceras de desarrollo de Gazebo/ROS y
python3-tk. El entorno virtual no se incluye en la entrega.

Desde la carpeta extraída, con esas dependencias del sistema instaladas:

    bash herramientas/preparar_entorno.sh
    source herramientas/activar.sh 1
    python -m pip install -r requirements_interfaz.txt
    bash iniciar.sh

Se conserva scikit-learn 1.5.2 y NumPy 1.x para ROS 2 Humble. El lanzador compila
el plugin incluido. También puede usar el entorno ya preparado de la práctica.

Introducir ancho y largo entre 10 y 60 mm y pulsar Enter. La pieza aparece en
Gazebo y el brazo la coloca en A (verde) o B (azul). Esperar a que termine antes
de enviar otra. Para repetir una tanda, reiniciar la escena vacía. Se admiten
hasta siete colocaciones por categoría. Una parada o error requiere revisar y
reiniciar la escena antes de continuar. No ejecutar nodo_destinos simultáneamente
con el orquestador de la interfaz. ROS_DOMAIN_ID=41.

## Alcance de la evidencia

Test: 59/60 aciertos (98,33 %). La tanda nueva de simulación completó diez ciclos,
con diez clasificaciones correctas y diez colocaciones observadas. Se ejecutó
automáticamente usando el mismo envío de la interfaz; no son mediciones físicas.

El agarre simulado usa una unión temporal ideal. No valida fricción ni fuerzas.
El modelo oficial de Elephant Robotics y su licencia se conservan dentro de
simulacion/modelos_oficiales/.

La demostración física exigida por la guía está pendiente. La extensión de
recogida y colocación controla Gazebo. Antes de usar el robot real se necesita
confirmar equipo, conexión y pinza; adaptar el control, calibrar posiciones y
validar los recorridos en el laboratorio. config/robot_fisico.json conserva
validado_en_robot=false y poses sin registrar. Los videos son de simulación.
