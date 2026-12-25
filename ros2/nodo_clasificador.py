#!/usr/bin/env python3
"""Carga una vez el Pipeline y predice sobre nuevas medidas."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from actividad import clasificar_pieza
from comun import RAIZ, PREFIJO, cargar_modelo, decodificar, validar_pieza


class Clasificador(Node):
    def __init__(self, ruta):
        super().__init__("clasificador_piezas")
        self.modelo = cargar_modelo(ruta)
        self.ids = set()
        self.pub = self.create_publisher(String, PREFIJO + "/decision", 10)
        self.estado = self.create_publisher(String, PREFIJO + "/estado", 10)
        self.create_subscription(String, PREFIJO + "/pieza", self.recibir, 10)
        self.get_logger().info("Modelo cargado. Esperando medidas nuevas.")

    def recibir(self, msg):
        obj = {}
        try:
            obj = decodificar(msg.data)
            pieza = validar_pieza(obj)
            if pieza["id"] in self.ids:
                return
            self.ids.add(pieza["id"])
            if len(self.ids) > 10000:
                self.ids = {pieza["id"]}
            clase = clasificar_pieza(self.modelo, pieza["ancho_mm"], pieza["largo_mm"])
            if clase not in {"A", "B"}:
                raise ValueError("clasificar_pieza debe devolver el texto A o B")
            pieza["clase"] = clase
            self.pub.publish(String(data=json.dumps(pieza)))
            self.get_logger().info(f"{pieza['id']}: {pieza['ancho_mm']} x {pieza['largo_mm']} mm -> {clase}")
        except Exception as exc:
            error = {"id": str(obj.get("id", "desconocido")), "estado": "rechazado", "detalle": str(exc)}
            self.estado.publish(String(data=json.dumps(error)))
            self.get_logger().error(str(exc))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modelo", default=str(RAIZ / "modelos/modelo.joblib"))
    args, rosargs = parser.parse_known_args()
    rclpy.init(args=rosargs)
    nodo = None
    try:
        nodo = Clasificador(args.modelo)
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        if nodo:
            nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
