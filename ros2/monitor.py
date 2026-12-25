#!/usr/bin/env python3
"""Muestra en vivo medidas, decisión del modelo y resultado de ejecución."""
import json
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from comun import PREFIJO


def main():
    rclpy.init()
    nodo = Node("monitor_practica_ia")
    for sufijo in ["pieza", "decision", "estado"]:
        def recibir(msg, canal=sufijo):
            try:
                obj = json.loads(msg.data)
                print(f"[{canal.upper():8}] {json.dumps(obj, ensure_ascii=False)}", flush=True)
            except (ValueError, TypeError):
                print(f"[{canal.upper():8}] mensaje inválido", flush=True)
        nodo.create_subscription(String, PREFIJO + "/" + sufijo, recibir, 10)
    print("Monitor activo: pieza -> decisión -> estado. Ctrl+C para salir.", flush=True)
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
