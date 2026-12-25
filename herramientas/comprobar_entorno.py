#!/usr/bin/env python3
"""Diagnóstico de dependencias. No modifica el sistema ni mueve el robot."""
import importlib
import os
import shutil
import subprocess
import sys


def main():
    print("Python:", sys.version.split()[0])
    print("ROS_DISTRO:", os.getenv("ROS_DISTRO", "no cargado"))
    print("ROS_DOMAIN_ID:", os.getenv("ROS_DOMAIN_ID", "0 (valor predeterminado)"))
    errores = 0
    for nombre in ["numpy", "pandas", "sklearn", "joblib", "matplotlib", "yaml", "rclpy",
                   "std_msgs.msg", "trajectory_msgs.msg", "control_msgs.action"]:
        try:
            modulo = importlib.import_module(nombre)
            print("OK ", nombre, getattr(modulo, "__version__", ""))
            if nombre == "sklearn" and modulo.__version__ != "1.5.2":
                print("AVISO: requirements.txt usa scikit-learn 1.5.2; alinee entrenamiento e inferencia")
        except ImportError as exc:
            print("FALTA", nombre, str(exc))
            errores += 1
    if shutil.which("ros2"):
        for nombre in ["gazebo_ros", "gazebo_ros2_control", "controller_manager", "robot_state_publisher"]:
            r = subprocess.run(["ros2", "pkg", "prefix", nombre], capture_output=True, text=True)
            print("GAZEBO", nombre, "OK" if r.returncode == 0 else "no disponible")
    else:
        print("FALTA ros2 en PATH")
        errores += 1
    print("Faltantes esenciales:", errores)
    print("Este diagnóstico no comprueba puertos, poses ni ejecución de Gazebo.")
    return 1 if errores else 0


if __name__ == "__main__":
    raise SystemExit(main())
