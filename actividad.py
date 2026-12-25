"""Parte que completa cada pareja después de entrenar su Pipeline."""
import pandas as pd


def clasificar_pieza(pipeline, ancho_mm, largo_mm):
    """Devuelva 'A' o 'B' usando el modelo recibido y las medidas nuevas.

    Construya un DataFrame de una fila con las columnas ancho_mm, largo_mm,
    en ese orden. Aplique predict() y devuelva la primera predicción como str.
    No reentrene el modelo aquí ni sustituya la predicción por condiciones.
    """
    # TODO 6: una fila con los mismos nombres y orden de columnas usados en fit().
    # El Pipeline aplica el escalado aprendido en Train y luego la regresión logística.
    pieza = pd.DataFrame([[float(ancho_mm), float(largo_mm)]], columns=["ancho_mm", "largo_mm"])
    return str(pipeline.predict(pieza)[0])
