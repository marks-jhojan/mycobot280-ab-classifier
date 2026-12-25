#!/usr/bin/env python3
"""Ejecuta home -> A/B -> pausa -> home. Un backend activo por grupo."""
import argparse
import json
import math
import time
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from comun import (RAIZ, PREFIJO, cargar_config, cerca, decodificar,
                   ruta_grados, validar_pieza, vector)


class Destinos(Node):
    def __init__(self, args):
        super().__init__("destinos_piezas")
        self.modo = args.modo
        self.cfg = cargar_config(args.config, fisico=self.modo == "fisico")
        self.pub = self.create_publisher(String, PREFIJO + "/estado", 10)
        self.actual = None
        self.vistos = set()
        self.robot = None
        self.goal_handle = None
        self.habilitado = False
        self.fallo_ejecucion = False
        if self.modo == "fisico":
            if not args.habilitar_hardware:
                raise ValueError("El modo físico requiere --habilitar-hardware y poses registradas")
            from pymycobot import MyCobot280
            self.robot = MyCobot280(self.cfg["puerto"], self.cfg["baudrate"])
            self.q_actual = vector(self.robot.get_angles(), "lectura del robot")
            if not cerca(self.q_actual, self.cfg["poses_deg"]["home"], 5):
                raise ValueError("Coloque el robot en home con el control habitual antes de iniciar")
            self.habilitado = True
        if self.modo == "gazebo":
            from rclpy.action import ActionClient
            from control_msgs.action import FollowJointTrajectory
            self.tipo_accion = FollowJointTrajectory
            self.cliente = ActionClient(self, FollowJointTrajectory,
                                       args.accion or self.cfg["action_name"])
            if not self.cliente.wait_for_server(timeout_sec=8):
                raise RuntimeError("No hay controlador de trayectoria. Arranque Gazebo y sus controladores")
        self.create_subscription(String, PREFIJO + "/decision", self.recibir, 10)
        self.create_timer(0.1, self.actualizar)
        self.get_logger().info(f"Ejecutor preparado. Backend: {self.modo}. No se mueve al iniciar.")

    def estado(self, estado, detalle="", pieza=None):
        p = pieza or self.actual or {}
        out = {"id": p.get("id", "desconocido"), "clase": p.get("clase"),
               "backend": self.modo, "estado": estado, "detalle": detalle}
        self.pub.publish(String(data=json.dumps(out)))
        self.get_logger().info(json.dumps(out, ensure_ascii=False))

    def recibir(self, msg):
        obj = {}
        try:
            obj = decodificar(msg.data)
            pieza = validar_pieza(obj)
            clase = obj.get("clase")
            if clase not in {"A", "B"}:
                raise ValueError("Clase inválida")
            pieza["clase"] = clase
            if pieza["id"] in self.vistos:
                return
            if self.actual is not None:
                self.estado("rechazado_ocupado", "Espere a que termine el ciclo anterior", pieza)
                return
            if self.fallo_ejecucion:
                raise RuntimeError("Reinicie el ejecutor tras revisar el controlador y volver a home")
            if self.modo == "fisico":
                q = vector(self.robot.get_angles(), "lectura del robot")
                if not cerca(q, self.cfg["poses_deg"]["home"], 5):
                    raise ValueError("El robot no está en home; no se envía movimiento")
            self.vistos.add(pieza["id"])
            if len(self.vistos) > 10000:
                self.vistos = {pieza["id"]}
            self.actual = pieza
            self.inicio = time.monotonic()
            self.ruta = ruta_grados(self.cfg, clase)
            self.estado("iniciado", f"home -> {clase} -> home")
            if self.modo == "consola":
                self.fin_consola = time.monotonic() + 1.0
            elif self.modo == "gazebo":
                self.enviar_gazebo()
            else:
                self.indice = -1
                self.iniciar_tramo()
        except Exception as exc:
            if self.actual is not None and obj.get("id") == self.actual.get("id"):
                self.fallar(str(exc))
            else:
                self.estado("rechazado", str(exc), obj)

    def enviar_gazebo(self):
        from trajectory_msgs.msg import JointTrajectoryPoint
        from builtin_interfaces.msg import Duration
        goal = self.tipo_accion.Goal()
        goal.trajectory.joint_names = self.cfg["joint_names"]
        tramo = self.cfg["segundos_por_tramo"]
        for i, grados in enumerate(self.ruta, start=1):
            punto = JointTrajectoryPoint()
            punto.positions = [math.radians(v) for v in grados]
            total = tramo * i
            secs = int(total)
            punto.time_from_start = Duration(sec=secs, nanosec=int((total - secs) * 1e9))
            goal.trajectory.points.append(punto)
        goal.goal_time_tolerance.sec = 5
        self.cliente.send_goal_async(goal).add_done_callback(self.aceptacion_gazebo)

    def aceptacion_gazebo(self, future):
        try:
            self.goal_handle = future.result()
            if not self.goal_handle.accepted:
                self.fallar("El controlador rechazó la trayectoria")
                return
            if self.actual is None:
                self.goal_handle.cancel_goal_async()
                return
            self.goal_handle.get_result_async().add_done_callback(self.resultado_gazebo)
        except Exception as exc:
            self.fallar(str(exc))

    def resultado_gazebo(self, future):
        if self.actual is None:
            return
        try:
            result = future.result().result
            self.goal_handle = None
            if result.error_code == 0:
                self.terminar()
            else:
                self.fallar(f"Controlador: {result.error_code}: {result.error_string}")
        except Exception as exc:
            self.fallar(str(exc))

    def iniciar_tramo(self):
        self.indice += 1
        if self.indice >= len(self.ruta):
            self.terminar()
            return
        self.objetivo = self.ruta[self.indice]
        self.t_tramo = time.monotonic()
        self.lecturas_estables = 0
        self.robot.send_angles(self.objetivo, self.cfg["velocidad_porcentaje"])

    def actualizar(self):
        if self.actual is None:
            return
        ahora = time.monotonic()
        if self.modo == "consola" and ahora >= self.fin_consola:
            self.terminar()
        elif self.modo == "gazebo":
            maximo = self.cfg["segundos_por_tramo"] * len(self.ruta) + 20
            if ahora - self.inicio > maximo:
                if self.goal_handle:
                    self.goal_handle.cancel_goal_async()
                self.fallar("Tiempo excedido en simulación; se solicitó cancelación. Revise el controlador")
        elif self.modo == "fisico":
            try:
                q = vector(self.robot.get_angles(), "lectura del robot")
                self.lecturas_estables = self.lecturas_estables + 1 if cerca(q, self.objetivo) else 0
                if self.lecturas_estables >= 2 and ahora - self.t_tramo >= self.cfg["segundos_por_tramo"]:
                    self.iniciar_tramo()
                elif ahora - self.t_tramo > 15:
                    self.fallar("El robot no confirmó la pose dentro de 15 s")
            except Exception as exc:
                self.fallar(f"Comunicación física: {exc}")

    def terminar(self):
        if self.actual is None:
            return
        detalle = "Ciclo confirmado por el controlador" if self.modo != "consola" else "Solo consola; no hubo movimiento"
        self.estado("completado", detalle)
        self.actual = None

    def fallar(self, detalle):
        self.fallo_ejecucion = self.modo != "consola"
        if self.modo == "fisico":
            try:
                self.robot.stop()
            except Exception:
                pass
        self.estado("error", detalle)
        self.actual = None

    def cerrar(self):
        if self.goal_handle:
            self.goal_handle.cancel_goal_async()
        if self.habilitado and self.actual is not None:
            try:
                self.robot.stop()
            except Exception:
                pass
        if self.robot and hasattr(self.robot, "close"):
            self.robot.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--modo", choices=["consola", "gazebo", "fisico"], default="consola")
    p.add_argument("--config", default=str(RAIZ / "config/gazebo.json"))
    p.add_argument("--accion", help="Nombre de FollowJointTrajectory de una escena existente")
    p.add_argument("--habilitar-hardware", action="store_true")
    args, rosargs = p.parse_known_args()
    rclpy.init(args=rosargs)
    nodo = None
    try:
        nodo = Destinos(args)
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        if nodo:
            nodo.cerrar()
            nodo.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
