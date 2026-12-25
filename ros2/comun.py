"""Contratos y validación compartidos. No depende de ROS 2."""
import json
import math
import re
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FEATURES = ["ancho_mm", "largo_mm"]
CLASES = {"A", "B"}
PREFIJO = "/practica_ia"


def numero(value, nombre):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{nombre} debe ser un número")
    if not math.isfinite(value):
        raise ValueError(f"{nombre} debe ser finito")
    return float(value)


def vector(value, nombre="ángulos"):
    if not isinstance(value, list) or len(value) != 6:
        raise ValueError(f"{nombre}: se necesitan seis valores")
    return [numero(v, nombre) for v in value]


def decodificar(texto):
    if len(texto) > 4096:
        raise ValueError("Mensaje demasiado largo")
    obj = json.loads(texto)
    if not isinstance(obj, dict):
        raise ValueError("El mensaje debe ser un objeto JSON")
    return obj


def validar_pieza(obj, ahora=None):
    if not isinstance(obj, dict):
        raise ValueError("Pieza inválida")
    identificador = obj.get("id", "")
    if not isinstance(identificador, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", identificador):
        raise ValueError("id inválido")
    ts = numero(obj.get("timestamp"), "timestamp")
    actual = time.time() if ahora is None else ahora
    if not -5 <= actual - ts <= 30:
        raise ValueError("Mensaje vencido o relojes sin sincronizar")
    medidas = {k: numero(obj.get(k), k) for k in FEATURES}
    if any(not 10 <= v <= 60 for v in medidas.values()):
        raise ValueError("Medidas fuera del dominio de aula: 10 a 60 mm")
    return {"id": identificador, "timestamp": ts, **medidas}


def cargar_modelo(ruta):
    import joblib
    import sklearn
    from sklearn.pipeline import Pipeline
    from sklearn.utils.validation import check_is_fitted

    bundle = joblib.load(ruta)
    if not isinstance(bundle, dict) or bundle.get("formato") != 1:
        raise ValueError("Exporte el diccionario modelo del cuaderno")
    if bundle.get("features") != FEATURES or set(bundle.get("clases", [])) != CLASES:
        raise ValueError("Columnas o clases incompatibles")
    if bundle.get("sklearn_version") != sklearn.__version__:
        raise ValueError("Entrene y ejecute con la misma versión de scikit-learn")
    pipeline = bundle.get("pipeline")
    if not isinstance(pipeline, Pipeline):
        raise ValueError("El archivo debe contener un Pipeline")
    check_is_fitted(pipeline)
    if set(map(str, pipeline.classes_)) != CLASES:
        raise ValueError("El clasificador debe reconocer A y B")
    return pipeline


def cargar_config(ruta, fisico=False):
    cfg = json.loads(Path(ruta).read_text(encoding="utf-8"))
    nombres = cfg.get("joint_names")
    if not isinstance(nombres, list) or len(nombres) != 6 or len(set(nombres)) != 6:
        raise ValueError("Se necesitan seis nombres articulares diferentes")
    if not all(isinstance(x, str) and x for x in nombres):
        raise ValueError("Nombres articulares inválidos")
    limites = cfg.get("limites_deg")
    if not isinstance(limites, list) or len(limites) != 6:
        raise ValueError("Faltan los límites de las seis articulaciones")
    for par in limites:
        if not isinstance(par, list) or len(par) != 2:
            raise ValueError("Límite inválido")
        if not numero(par[0], "mínimo") < numero(par[1], "máximo"):
            raise ValueError("Límite invertido")
    for nombre in ["home", "A", "B"]:
        q = vector(cfg.get("poses_deg", {}).get(nombre), nombre)
        if any(not lo <= a <= hi for a, (lo, hi) in zip(q, limites)):
            raise ValueError(f"Pose {nombre} fuera de límites")
    segmento = numero(cfg.get("segundos_por_tramo"), "segundos_por_tramo")
    if not 2 <= segmento <= 15:
        raise ValueError("Cada tramo debe durar de 2 a 15 segundos")
    if fisico:
        if cfg.get("validado_en_robot") is not True:
            raise ValueError("El responsable debe registrar y validar home, A y B en este robot")
        velocidad = cfg.get("velocidad_porcentaje")
        if isinstance(velocidad, bool) or not isinstance(velocidad, int) or not 1 <= velocidad <= 20:
            raise ValueError("Velocidad física de aula: entero de 1 a 20 %")
        if not isinstance(cfg.get("puerto"), str) or not cfg["puerto"]:
            raise ValueError("Configure el puerto del myCobot")
        if cfg.get("baudrate") not in [115200, 1000000]:
            raise ValueError("Baudrate esperado: 115200 o 1000000; compruebe la variante")
    return cfg


def cerca(a, b, tolerancia=3.0):
    return len(a) == len(b) == 6 and all(abs(x - y) <= tolerancia for x, y in zip(a, b))


def ruta_grados(cfg, clase):
    if clase not in CLASES:
        raise ValueError("Clase desconocida")
    p = cfg["poses_deg"]
    return [p["home"], p[clase], p[clase], p["home"]]
