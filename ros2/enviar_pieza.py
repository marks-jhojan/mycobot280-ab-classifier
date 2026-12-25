#!/usr/bin/env python3
"""Envíe una pieza nueva y espere la respuesta del sistema."""
import argparse
import json
import time
import uuid
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from comun import PREFIJO, validar_pieza


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ancho", type=float, required=True)
    p.add_argument("--largo", type=float, required=True)
    p.add_argument("--espera", type=float, default=75.0)
    args, rosargs = p.parse_known_args()
    rclpy.init(args=rosargs)
    nodo = Node("entrada_pieza_" + uuid.uuid4().hex[:8])
    pub = nodo.create_publisher(String, PREFIJO + "/pieza", 10)
    pieza_id = uuid.uuid4().hex[:12]
    terminado = {"valor": False, "codigo": 1}

    def clasificador_disponible():
        # El monitor también escucha /pieza; esperar al consumidor del modelo.
        return any(info.node_name == "clasificador_piezas"
                   for info in nodo.get_subscriptions_info_by_topic(PREFIJO + "/pieza"))

    def recibir(msg):
        obj = json.loads(msg.data)
        if obj.get("id") != pieza_id:
            return
        print(json.dumps(obj, ensure_ascii=False), flush=True)
        if obj.get("estado") in {"completado", "rechazado", "error", "rechazado_ocupado"}:
            terminado["valor"] = True
            terminado["codigo"] = 0 if obj["estado"] == "completado" else 1

    nodo.create_subscription(String, PREFIJO + "/estado", recibir, 10)
    try:
        limite = time.monotonic() + 8
        while not clasificador_disponible() and time.monotonic() < limite:
            rclpy.spin_once(nodo, timeout_sec=0.1)
        if not clasificador_disponible():
            raise RuntimeError("No hay clasificador. Compruebe terminal, modelo y ROS_DOMAIN_ID")
        # Permite descubrir también la suscripción de estado antes del envío.
        limite = time.monotonic() + 0.5
        while time.monotonic() < limite:
            rclpy.spin_once(nodo, timeout_sec=0.05)
        pieza = validar_pieza({"id": pieza_id, "timestamp": time.time(),
                              "ancho_mm": args.ancho, "largo_mm": args.largo})
        print("Enviando", json.dumps(pieza), flush=True)
        pub.publish(String(data=json.dumps(pieza)))
        limite = time.monotonic() + args.espera
        while not terminado["valor"] and time.monotonic() < limite:
            rclpy.spin_once(nodo, timeout_sec=0.1)
        if not terminado["valor"]:
            raise TimeoutError("Sin resultado. Compruebe que nodo_destinos está activo")
        codigo = terminado["codigo"]
    except (ValueError, RuntimeError, TimeoutError) as exc:
        print("ERROR:", exc)
        codigo = 1
    except KeyboardInterrupt:
        codigo = 130
    finally:
        nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    raise SystemExit(codigo)


if __name__ == "__main__":
    main()
