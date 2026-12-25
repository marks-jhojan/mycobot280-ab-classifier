#!/usr/bin/env python3
"""Comprueba el modelo y la función del estudiante, sin ROS ni movimiento."""
import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "ros2"))
from comun import cargar_modelo
from actividad import clasificar_pieza


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--modelo", default=str(RAIZ / "modelos/modelo.joblib"))
    args = p.parse_args()
    modelo = cargar_modelo(args.modelo)
    for ancho, largo in [(20.0, 45.0), (42.0, 25.0)]:
        resultado = clasificar_pieza(modelo, ancho, largo)
        if resultado not in {"A", "B"}:
            raise ValueError("La función debe devolver A o B")
        print(f"{ancho} x {largo} mm -> {resultado}")
    print("Modelo y función preparados. Continúe con ROS 2.")


if __name__ == "__main__":
    main()
