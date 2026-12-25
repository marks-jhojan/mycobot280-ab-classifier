# Clasificación A/B con pick and place en myCobot 280

Un modelo de scikit-learn clasifica piezas por ancho y largo, y un myCobot 280 simulado en Gazebo con ROS 2 las coloca en la bandeja A o B.

- **Modelo:** `StandardScaler` + `LogisticRegression`, 59 de 60 aciertos en Test (98,33 %).
- **Integración:** diez ciclos en simulación, con diez clasificaciones y diez colocaciones correctas.
- **Entorno:** Ubuntu 22.04, ROS 2 Humble y Gazebo Classic 11.

**Límites:** los datos son sintéticos, el agarre usa una unión ideal y la prueba con el robot físico quedó pendiente.

La instalación y el uso están en [LEEME_PRIMERO.md](LEEME_PRIMERO.md). El informe en PDF que menciona ese archivo no se incluye.

## Créditos

- Jhojan Vicente Jiménez Armijos y Cristian Emmanuel Lara Chacón.
- Modelo del robot: Elephant Robotics, licencia BSD de 2 cláusulas, en `simulacion/modelos_oficiales/`.

## English summary

A scikit-learn pipeline classifies parts as A or B from width and length, and a myCobot 280 simulated in Gazebo (ROS 2 Humble) places them in the matching tray. Test accuracy: 59/60. Ten simulated pick-and-place cycles were completed. Data are synthetic, grasping uses an ideal joint, and the physical robot test is pending. Robot model by Elephant Robotics (BSD-2-Clause).
