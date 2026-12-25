#!/usr/bin/env python3
"""Lee una pose del robot. No energiza, libera servos ni envía movimiento."""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ros2"))
from comun import RAIZ, vector, numero


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("nombre", choices=["home", "A", "B"])
    p.add_argument("--config", default=str(RAIZ / "config/robot_fisico.json"))
    args = p.parse_args()
    from pymycobot import MyCobot280
    ruta = Path(args.config)
    cfg = json.loads(ruta.read_text(encoding="utf-8"))
    robot = MyCobot280(cfg["puerto"], cfg["baudrate"])
    try:
        time.sleep(0.5)
        q = vector(robot.get_angles(), "pose leída")
        for valor, limite in zip(q, cfg["limites_deg"]):
            if not numero(limite[0], "mínimo") <= valor <= numero(limite[1], "máximo"):
                raise ValueError("Pose fuera de los límites configurados")
        cfg["poses_deg"][args.nombre] = q
        cfg["validado_en_robot"] = False
        ruta.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{args.nombre} registrada: {q}. La validación del recorrido sigue pendiente.")
    finally:
        if hasattr(robot, "close"):
            robot.close()


if __name__ == "__main__":
    main()
